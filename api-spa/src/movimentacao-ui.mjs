import { isDeepStrictEqual } from 'node:util';
import { ErroSpa, origemSpa } from './spa-http.mjs';
import { controle, falhar, lerGrade, limpar, normalizar, verificarDestino } from './movimentacao-grade.mjs';

const label = {
  responsavel: /^Mover para o Responsável\s*:?$/i,
  passo: /^Mover para o Passo\s*:?$/i,
  definitivo: /^Definitivo\s*:?$/i,
  provisorio: /^Provisório\s*:?$/i,
};
const paginaInicial = '/workspace';
const paginaNativa = '/move_procedures';

function escopo(pagina, origem) {
  const atual = new URL(pagina.url());
  if (atual.origin !== origem || /\/(?:sign_in|login|entrar)\b/i.test(atual.pathname)) {
    throw new ErroSpa(503, 'sessao_spa_necessaria');
  }
  return atual;
}

async function navegar(pagina, url, origem) {
  const destino = new URL(url, origem);
  if (destino.origin !== origem || destino.username || destino.password) throw falhar('endereco_de_movimentacao_invalido');
  const resposta = await pagina.goto(destino.href, { waitUntil: 'domcontentloaded', timeout: 15_000 });
  escopo(pagina, origem);
  if (resposta?.status() === 403) throw new ErroSpa(403, 'movimentacao_nao_autorizada_pelo_spa');
  if (!resposta?.ok()) throw falhar('tela_de_movimentacao_indisponivel');
}

async function identificarSessao(pagina, origem) {
  escopo(pagina, origem);
  const nome = await controle(pagina.locator('button.app-sidebar__user-trigger .user__name'), 'sessao_nao_identificada');
  const conta = limpar(await nome.textContent());
  if (!conta) throw falhar('sessao_nao_identificada');
  return conta;
}

async function acharPagina(pagina, origem, caminhoConfigurado) {
  await navegar(pagina, paginaInicial, origem);
  const conta = await identificarSessao(pagina, origem);
  const links = await pagina.locator('a[href]').filter({ hasText: /^\s*Mover processos\s*$/i })
    .evaluateAll(links => links.filter(a => !a.hasAttribute('data-method') && !a.hasAttribute('data-turbo-method'))
      .map(a => a.getAttribute('href')).filter(h => h?.startsWith('/') && !h.startsWith('//')));
  const enderecos = [...new Set(links)];
  const paginaMovimento = caminhoConfigurado || (enderecos.length === 1 ? enderecos[0] : paginaNativa);
  if (!paginaMovimento) throw falhar('tela_de_movimentacao_indisponivel');
  await navegar(pagina, paginaMovimento, origem);
  if (await identificarSessao(pagina, origem) !== conta) throw falhar('sessao_alterada');
  return { conta, url: pagina.url() };
}

async function pesquisar(pagina, origem, ids) {
  const nativa = escopo(pagina, origem).pathname === paginaNativa;
  const formulario = pagina.locator('form[action="/move_procedures/search"][method="get" i]');
  const consulta = await controle(nativa ? formulario.locator('input#q_sql_query[name="q[sql_query]"]')
    : pagina.getByLabel(/^Consulta SQL\s*:?$/i), 'tela_de_movimentacao_indisponivel');
  const buscar = await controle(nativa ? formulario.getByRole('button', { name: 'Pesquisar', exact: true })
    : pagina.getByRole('button', { name: 'Pesquisar', exact: true }), 'pesquisa_indisponivel');
  // A interface aceita um predicado. Os únicos valores são IDs decimais, validados pelo servidor.
  await consulta.fill(`id in (${ids.join(', ')})`);
  if (nativa) {
    const [resposta] = await Promise.all([
      pagina.waitForResponse(r => new URL(r.url()).origin === origem
        && new URL(r.url()).pathname === '/move_procedures/search'
        && r.request().method() === 'GET', { timeout: 15_000 }),
      buscar.click({ timeout: 8_000 }),
    ]);
    if (!resposta.ok()) throw falhar('pesquisa_rejeitada_pelo_spa');
  } else {
    await buscar.click({ timeout: 8_000 });
  }
  escopo(pagina, origem);
  await pagina.locator('table:visible tbody input[type="checkbox"]').first().waitFor({ timeout: 8_000 });
  try {
    return await lerGrade(pagina, ids, nativa);
  } catch (erro) {
    if (erro.message !== 'lote_nao_conferido') throw erro;
    const paginacao = await controle(pagina.locator('select[name$="_length"]:visible'), 'paginacao_exige_interface', true);
    if (!paginacao) throw erro;
    const opcoes = await paginacao.locator('option').evaluateAll(els => els.filter(e => !e.disabled).map(e => e.value));
    const tamanho = opcoes.includes('-1') ? '-1' : opcoes.filter(n => Number(n) >= ids.length).sort((a,b) => Number(a) - Number(b))[0];
    if (!tamanho) throw erro;
    await paginacao.selectOption(tamanho);
    return lerGrade(pagina, ids, nativa);
  }
}

async function opcaoRemota(pagina, seletor, id, nome) {
  const campo = await seletor.getAttribute('id');
  if (!campo || !/^[\w-]+$/.test(campo)) throw falhar('seletor_indisponivel');
  const abriu = await seletor.evaluate(el => {
    const instancia = window.jQuery?.(el);
    if (!instancia?.data('select2')) return false;
    instancia.select2('open');
    return true;
  });
  if (!abriu) {
    const combo = await controle(seletor.locator('xpath=following-sibling::*[contains(concat(" ",normalize-space(@class)," ")," select2 ")]')
      .getByRole('combobox'), 'seletor_indisponivel');
    await combo.click({ timeout: 5_000 });
  }
  const busca = pagina.locator('.select2-container--open .select2-search__field:visible');
  await busca.waitFor({ timeout: 5_000 });
  await busca.fill(nome);
  const resultado = '.select2-container--open .select2-results [role="option"]:not([aria-disabled="true"])';
  try {
    const encontrado = await pagina.waitForFunction(({ resultado, id }) => {
      const util = window.jQuery?.fn?.select2?.amd?.require('select2/utils');
      const indices = [...document.querySelectorAll(resultado)].flatMap((el, i) => {
        const valor = util?.GetData(el, 'data')?.id ?? el.dataset.value ?? el.dataset.id
          ?? /-result-[\w]+-(\d+)$/.exec(el.id)?.[1];
        return String(valor) === id && el.getClientRects().length ? [i] : [];
      });
      return indices.length ? indices : false;
    }, { resultado, id }, { timeout: 10_000 });
    const indices = await encontrado.jsonValue();
    await encontrado.dispose();
    if (indices.length !== 1) throw falhar('destino_ambiguo');
    const item = pagina.locator(resultado).nth(indices[0]);
    return { nome: limpar(await item.innerText()), aplicar: () => item.click({ timeout: 5_000 }) };
  } catch {
    await busca.press('Escape').catch(() => {});
    throw falhar('destino_nao_conferido');
  }
}

async function destino(pagina, tipo, ficha, aplicar) {
  const seletor = await campoDestino(pagina, tipo);
  if (await seletor.evaluate(el => el.tagName) !== 'SELECT') throw falhar('seletor_indisponivel');
  const id = ficha?.id;
  const opcoes = await seletor.locator('option').evaluateAll(els => els.map(o => ({
    id: o.value, nome: o.label, selecionada: o.selected, habilitada: !o.matches(':disabled'),
  })));
  if (!id) {
    if (opcoes.some(o => o.id && o.selecionada)) {
      if (aplicar && opcoes.some(o => !o.id && o.habilitada)) await seletor.selectOption('');
      else if (aplicar || !opcoes.some(o => !o.id && o.habilitada)) throw falhar('destino_omitido_preenchido');
    }
    return null;
  }
  const nativas = opcoes.filter(o => o.id === id && o.habilitada);
  if (nativas.length > 1) throw falhar('destino_ambiguo');
  let nome;
  if (nativas.length) {
    nome = limpar(nativas[0].nome);
    if (aplicar) await seletor.selectOption(id);
  } else {
    const remota = await opcaoRemota(pagina, seletor, id, ficha.nome);
    nome = remota.nome;
    if (aplicar) await remota.aplicar();
    else await pagina.locator('.select2-container--open .select2-search__field:visible').press('Escape');
  }
  if (!nome || (aplicar && await seletor.inputValue() !== id)) throw falhar('destino_nao_conferido');
  return { id, nome: ficha.nome, ...(nome !== ficha.nome && { rotulo: nome }), ...(ficha.codigo && { codigo: ficha.codigo }) };
}

function campoDestino(pagina, tipo) {
  const ids = { responsavel: '#responsible_responsible_id', passo: '#responsible_step_id' };
  const locator = new URL(pagina.url()).pathname === paginaNativa ? pagina.locator(ids[tipo]) : pagina.getByLabel(label[tipo]);
  return controle(locator, 'seletor_indisponivel');
}

async function conferirOpcoes(pagina, pedido, aplicar = false) {
  const estados = {};
  for (const chave of ['definitivo', 'provisorio']) {
    const campo = await controle(pagina.getByLabel(label[chave]), 'opcao_ambigua', true);
    if (!campo && pedido[chave] !== undefined) throw falhar('opcao_indisponivel');
    estados[chave] = campo ? (pedido[chave] ?? await campo.isChecked()) : null;
    if (campo && aplicar && await campo.isChecked() !== estados[chave]) await campo.setChecked(estados[chave]);
  }
  return estados;
}

export function criarConsultaEstado(navegador) {
  return async function lerEstado(ids) {
    const pagina = await navegador.newPage();
    try {
      const { conta } = await acharPagina(pagina, origemSpa, paginaNativa);
      const linhas = await pesquisar(pagina, origemSpa, ids);
      if (await identificarSessao(pagina, origemSpa) !== conta) throw falhar('sessao_alterada');
      return linhas.map(linha => linha.estado);
    } finally {
      await pagina.close().catch(() => {});
    }
  };
}

export function criarAdaptadorMovimento(navegador, consultarDestinos, { origem = origemSpa, caminho = process.env.SPA_MOVIMENTACAO_URL } = {}) {
  return async function inspecionar(pedido) {
    const pagina = await navegador.newPage();
    const ids = pedido.procedure_ids;
    try {
      const contexto = await acharPagina(pagina, origem, caminho);
      const linhas = await pesquisar(pagina, origem, ids);
      const fichas = await consultarDestinos(pedido);
      const destinos = {
        responsavel: await destino(pagina, 'responsavel', fichas.responsavel, false),
        passo: await destino(pagina, 'passo', fichas.passo, false),
      };
      const opcoes = await conferirOpcoes(pagina, pedido);
      const nativa = escopo(pagina, origem).pathname === paginaNativa;
      const botao = await controle(nativa ? pagina.locator('#submit-move') :
        pagina.getByRole('button', { name: /^Mover(?: Processos)?$/i }), 'botao_de_movimentacao_indisponivel');
      const origemLote = linhas.map(x => x.estado);
      if (origemLote.some(item => (destinos.responsavel && !item.responsavel) || (destinos.passo && !item.passo && !item.stp))) {
        throw falhar('origem_nao_conferida');
      }
      const conferencia = { ambiente: origem, conta: contexto.conta, origem: origemLote, destino: destinos, opcoes };

      return {
        conferencia,
        fechar: () => pagina.close().catch(() => {}),
        async executar() {
          if (origemLote.every(item => verificarDestino(item, destinos, opcoes, pedido))) {
            return { status: 'ja_no_destino', verificados: ids, pendentes: [] };
          }
          const selecionados = {
            responsavel: await destino(pagina, 'responsavel', fichas.responsavel, true),
            passo: await destino(pagina, 'passo', fichas.passo, true),
          };
          const opcoesAtuais = await conferirOpcoes(pagina, pedido, true);
          for (const linha of linhas) await linha.checkbox.check({ timeout: 5_000 });
          const revalidado = await lerGrade(pagina, ids, nativa);
          const seletores = await Promise.all(['responsavel', 'passo'].map(async tipo =>
            (await campoDestino(pagina, tipo)).inputValue()));
          for (const { checkbox } of revalidado) {
            if (!await checkbox.isChecked()) throw falhar('selecao_ou_destino_alterado');
          }
          if (!isDeepStrictEqual(selecionados, destinos) || !isDeepStrictEqual(opcoesAtuais, opcoes)
              || !isDeepStrictEqual(revalidado.map(x => x.estado), origemLote)
              || seletores[0] !== (destinos.responsavel?.id ?? '')
              || seletores[1] !== (destinos.passo?.id ?? '')
              || !isDeepStrictEqual(await conferirOpcoes(pagina, {}), opcoes)
              || await identificarSessao(pagina, origem) !== contexto.conta) throw falhar('selecao_ou_destino_alterado');

          try {
            const [envio] = await Promise.all([
              pagina.waitForResponse(r => new URL(r.url()).origin === origem
                && ['POST', 'PUT', 'PATCH'].includes(r.request().method()), { timeout: 15_000 }),
              botao.click({ timeout: 10_000 }),
            ]);
            if (envio.status() >= 400) throw falhar('envio_incerto');
            await navegar(pagina, contexto.url, origem);
            if (await identificarSessao(pagina, origem) !== contexto.conta) throw falhar('sessao_alterada');
            const resultado = await pesquisar(pagina, origem, ids);
            const verificados = resultado.filter(x => verificarDestino(x.estado, destinos, opcoes, pedido)).map(x => x.estado.id);
            const pendentes = ids.filter(id => !verificados.includes(id));
            return { status: pendentes.length ? 'conferencia_pendente' : 'verificado', verificados, pendentes };
          } catch {
            return { status: 'resultado_incerto', verificados: [], pendentes: ids };
          }
        },
      };
    } catch (erro) {
      await pagina.close().catch(() => {});
      throw erro;
    }
  };
}
