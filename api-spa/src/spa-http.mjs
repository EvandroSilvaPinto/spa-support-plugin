export const origemSpa = 'https://spa.pge.mt.gov.br';

export class ErroSpa extends Error {
  constructor(status, codigo) {
    super(codigo);
    this.status = status;
  }
}

export async function consultarHtml(navegador, url) {
  let resposta;
  try {
    resposta = await navegador.request.get(url.href, {
      headers: { Accept: 'text/html, application/xhtml+xml' },
      timeout: 15_000,
      maxRedirects: 0,
    });
  } catch {
    throw new ErroSpa(502, 'falha_na_consulta_spa');
  }

  try {
    const status = resposta.status();
    if ((status >= 300 && status < 400) || status === 401) {
      throw new ErroSpa(503, 'sessao_spa_necessaria');
    }
    if (status === 403) throw new ErroSpa(403, 'consulta_nao_autorizada_pelo_spa');
    if (status === 404) return undefined;
    if (status !== 200) throw new ErroSpa(502, 'falha_na_consulta_spa');
    const tipo = resposta.headers()['content-type'] ?? '';
    if (!tipo.startsWith('text/html')) throw new ErroSpa(502, 'resposta_spa_inesperada');
    return await resposta.text();
  } finally {
    await resposta.dispose();
  }
}
