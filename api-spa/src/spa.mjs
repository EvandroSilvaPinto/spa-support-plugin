import { load } from 'cheerio';
import { chromium } from 'playwright-core';
import { join } from 'node:path';
import { numeroValido } from './catalogo.mjs';
import { consultarHtml, ErroSpa, origemSpa } from './spa-http.mjs';
import { criarConsultasFluxoPasso } from './fluxos-passos.mjs';
import { criarConsultaPessoa } from './pessoas.mjs';
import { criarMovimentacoes } from './movimentacoes.mjs';
import { criarAdaptadorMovimento, criarConsultaEstado } from './movimentacao-ui.mjs';
import { criarConsultasOperacao } from './consultas-operacao.mjs';
import { criarConsultaOrigens } from './origens-ui.mjs';

const rotaBusca = '/procedures/search';

export { ErroSpa } from './spa-http.mjs';

export function lerResultado(html, numero) {
  const $ = load(html);
  const titulo = $('header.content__title h1').text().trim();
  if (!/^resultado da pesquisa$/i.test(titulo)) {
    throw new ErroSpa(502, 'resposta_spa_inesperada');
  }

  const encontrados = new Map();
  for (const link of $('.listview__heading a[href^="/procedures/"]').toArray()) {
    const elemento = $(link);
    const caminho = elemento.attr('href');
    if (!/^\/procedures\/\d+$/.test(caminho)) continue;
    const campos = elemento.closest('.listview__content').find('p').toArray();
    const corresponde = campos.some(campo => {
      const texto = $(campo).text();
      return texto.split(/[^\p{L}\p{N}./_-]+/u).includes(numero);
    });
    if (corresponde) {
      encontrados.set(caminho, {
        id: caminho.slice('/procedures/'.length), numero, url: new URL(caminho, origemSpa).href,
      });
    }
  }

  if (encontrados.size > 1) throw new ErroSpa(409, 'mais_de_um_processo_encontrado');
  return encontrados.values().next().value;
}

export function lerFicha(html, id) {
  const $ = load(html);
  const rotulo = $('.workspace-preview__field > small').filter(
    (_, campo) => $(campo).text().trim() === 'Número judicial',
  );
  if (rotulo.length !== 1) throw new ErroSpa(502, 'resposta_spa_inesperada');
  const numero = rotulo.siblings('span').text().trim();
  const ficha = { id, url: new URL(`/procedures/${id}`, origemSpa).href };
  if (numeroValido(numero)) ficha.numero = numero;
  return ficha;
}

export async function abrirFonteSpa() {
  const perfil = process.env.SPA_PERFIL_CHROME ?? join(
    process.env.LOCALAPPDATA ?? process.cwd(), 'ApiSpa', 'Chrome',
  );
  const navegador = await chromium.launchPersistentContext(perfil, {
    channel: 'chrome',
    headless: false,
    acceptDownloads: false,
  });

  try {
    const aba = navegador.pages()[0] ?? await navegador.newPage();
    await aba.goto(new URL('/workspace', origemSpa).href, {
      waitUntil: 'domcontentloaded',
      timeout: 20_000,
    });
  } catch (erro) {
    await navegador.close();
    throw erro;
  }

  const carregar = (caminho, parametros) => {
    const url = new URL(caminho, origemSpa);
    if (parametros) url.search = new URLSearchParams(parametros);
    return consultarHtml(navegador, url);
  };
  const cadastros = criarConsultasFluxoPasso(carregar);
  const pessoa = criarConsultaPessoa(carregar);
  const inspecionar = criarAdaptadorMovimento(navegador, async pedido => {
    const [responsaveis, passos] = await Promise.all([
      pedido.responsavel_id ? pessoa({ usuario_id: pedido.responsavel_id }) : { itens: [] },
      pedido.passo_id ? cadastros.passo({ id: pedido.passo_id }) : { itens: [] },
    ]);
    if ((pedido.responsavel_id && responsaveis.itens.length !== 1)
        || (pedido.passo_id && passos.itens.length !== 1)) throw new ErroSpa(422, 'destino_nao_conferido');
    const usuario = responsaveis.itens[0];
    return {
      responsavel: usuario && { id: usuario.usuario_id, nome: usuario.nome },
      passo: passos.itens[0],
    };
  });
  return {
    ...cadastros,
    pessoa,
    operacao: criarConsultasOperacao(carregar, lerFicha, criarConsultaEstado(navegador), criarConsultaOrigens(navegador)),
    movimentacoes: criarMovimentacoes(inspecionar),
    fechar: () => navegador.close(),
    aoFechar: callback => navegador.once('close', callback),
    async get(numero) {
      const url = new URL(rotaBusca, origemSpa);
      url.search = new URLSearchParams({ utf8: '✓', gq: numero, credits_edited_data: '[]' });
      const html = await consultarHtml(navegador, url);
      if (html !== undefined) return lerResultado(html, numero);
    },
    async getPorId(id) {
      const url = new URL(`/procedures/${id}`, origemSpa);
      const html = await consultarHtml(navegador, url);
      if (html !== undefined) return lerFicha(html, id);
    },
  };
}
