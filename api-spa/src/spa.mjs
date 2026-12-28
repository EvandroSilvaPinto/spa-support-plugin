import { lerDocumento, texto } from './html.mjs';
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
import { criarFilaSpa } from './fila-spa.mjs';

const rotaBusca = '/procedures/search';

export { ErroSpa } from './spa-http.mjs';

export function lerResultado(html, numero) {
  const documento = lerDocumento(html);
  const titulo = texto(documento.querySelectorAll('header.content__title h1')).trim();
  if (!/^resultado da pesquisa$/i.test(titulo)) {
    throw new ErroSpa(502, 'resposta_spa_inesperada');
  }

  const encontrados = new Map();
  for (const link of documento.querySelectorAll('.listview__heading a[href^="/procedures/"]')) {
    const caminho = link.getAttribute('href');
    if (!/^\/procedures\/\d+$/.test(caminho)) continue;
    const campos = link.closest('.listview__content')?.querySelectorAll('p') ?? [];
    const corresponde = Array.from(campos).some(campo =>
      campo.textContent.split(/[^\p{L}\p{N}./_-]+/u).includes(numero));
    if (corresponde) {
      encontrados.set(caminho, {
        id: caminho.slice('/procedures/'.length), numero, url: new URL(caminho, origemSpa).href,
      });
    }
  }

  if (encontrados.size > 1) throw new ErroSpa(409, 'mais_de_um_processo_encontrado');
  return encontrados.values().next().value;
}

export function lerFicha(html, id, documento = lerDocumento(html)) {
  const rotulos = Array.from(documento.querySelectorAll('.workspace-preview__field > small'))
    .filter(campo => campo.textContent.trim() === 'Número judicial');
  if (rotulos.length !== 1) throw new ErroSpa(502, 'resposta_spa_inesperada');
  const numero = texto(rotulos[0].parentElement.querySelectorAll(':scope > span')).trim();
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

  const leituras = criarFilaSpa({ concorrencia: 2, limiteEspera: 32, esperaMs: 4_000 });
  const abas = criarFilaSpa({ concorrencia: 1, limiteEspera: 8, esperaMs: 15_000 });
  navegador.once('close', () => {
    leituras.fechar();
    abas.fechar();
  });

  const carregar = (caminho, parametros) => {
    const url = new URL(caminho, origemSpa);
    if (parametros) url.search = new URLSearchParams(parametros);
    return leituras.executar(() => consultarHtml(navegador, url));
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
  const lerEstado = criarConsultaEstado(navegador);
  const lerOrigens = criarConsultaOrigens(navegador);
  const movimentacoes = criarMovimentacoes(inspecionar);
  return {
    ...cadastros,
    pessoa,
    operacao: criarConsultasOperacao(carregar, lerFicha,
      ids => abas.executar(() => lerEstado(ids)),
      (fluxo, variavel) => abas.executar(() => lerOrigens(fluxo, variavel))),
    movimentacoes: {
      previa: pedido => abas.executar(() => movimentacoes.previa(pedido)),
      executar: pedido => abas.executar(() => movimentacoes.executar(pedido)),
    },
    fechar: () => navegador.close(),
    aoFechar: callback => navegador.once('close', callback),
    async get(numero) {
      const html = await carregar(rotaBusca, { utf8: '✓', gq: numero, credits_edited_data: '[]' });
      if (html !== undefined) return lerResultado(html, numero);
    },
    async getPorId(id) {
      const html = await carregar(`/procedures/${id}`);
      if (html !== undefined) return lerFicha(html, id);
    },
  };
}
