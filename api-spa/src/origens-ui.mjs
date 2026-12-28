import { ErroSpa, origemSpa } from './spa-http.mjs';

export function criarConsultaOrigens(navegador) {
  return async function consultarOrigens(fluxoId, variavelId) {
    const pagina = await navegador.newPage();
    const url = new URL(`/flows/${fluxoId}`, origemSpa);
    try {
      await pagina.route('**/*', rota => ['GET', 'HEAD', 'OPTIONS'].includes(rota.request().method())
        ? rota.continue() : rota.abort());
      const resposta = await pagina.goto(url.href, { waitUntil: 'domcontentloaded', timeout: 15_000 });
      if (resposta?.status() === 403) throw new ErroSpa(403, 'consulta_nao_autorizada_pelo_spa');
      if (!resposta?.ok() || pagina.url() !== url.href) throw new ErroSpa(503, 'sessao_spa_necessaria');
      const link = pagina.locator(`a[href="/flows/edit_variable/${variavelId}"]:not([data-method]):not([data-turbo-method]):visible`);
      if (await link.count() !== 1) throw new ErroSpa(422, 'editor_nao_conferido');
      await link.click({ timeout: 6_000 });
      const rotulo = pagina.locator('label').filter({ hasText: /^\s*Origens\s*$/i });
      await rotulo.waitFor({ timeout: 8_000 });
      const seletor = pagina.locator('select#flow_variable_value_global_ids[name="flow_variable[value_global_ids][]"]');
      if (await seletor.count() !== 1 || pagina.url() !== url.href) throw new ErroSpa(422, 'origens_nao_conferidas');
      const selecionadas = await seletor.evaluate(el => [...el.selectedOptions].map(opcao => ({
        referencia: opcao.value, nome: opcao.textContent.replace(/\s+/gu, ' ').trim(),
      })));
      const origens = selecionadas.map(item => ({
        id: /^gid:\/\/spa\/Variable\/([1-9]\d{0,19})$/.exec(item.referencia)?.[1],
        ...item,
      }));
      if (origens.some(item => !item.id || !item.nome)
        || new Set(origens.map(item => item.id)).size !== origens.length) {
        throw new ErroSpa(422, 'origens_nao_conferidas');
      }
      return origens;
    } catch (erro) {
      if (erro instanceof ErroSpa) throw erro;
      throw new ErroSpa(422, 'origens_nao_conferidas');
    } finally {
      await pagina.close().catch(() => {});
    }
  };
}
