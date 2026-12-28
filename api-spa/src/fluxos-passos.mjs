import { load } from 'cheerio';
import { ErroSpa, origemSpa } from './spa-http.mjs';
import { criarIndicePassos } from './indice-passos.mjs';

const limite = 6;
const limpar = valor => valor.replace(/\s+/gu, ' ').trim();
const normalizar = valor => limpar(valor).normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
const link = caminho => new URL(caminho, origemSpa).href;

function erroFormato() {
  return new ErroSpa(502, 'resposta_spa_inesperada');
}

export function lerFluxo($, id) {
  const rotulo = $('dl.dl-horizontal > dt').filter((_, dt) => limpar($(dt).text()) === 'Nome').first();
  const nome = limpar(rotulo.next('dd').text());
  const ficha = $(`a[href="/flows/${id}/edit"], a[href="/flows/${id}?version=full"]`).length > 0;
  if (!ficha || !nome) throw erroFormato();
  // A ficha clássica carrega o título depois de renderizar. O código FLU
  // usa o ID confirmado na ficha, com preenchimento de seis dígitos.
  const codigo = `FLU${id.padStart(6, '0')}`;
  return { id, codigo, nome, url: link(`/flows/${id}`) };
}

export function lerPasso(html, id) {
  const $ = load(html);
  const codigo = $('header.content__title small').text().match(/\bSTP\d+\b/)?.[0];
  const nome = limpar($('input[name="step[name]"]').attr('value') ?? '');
  const fluxo_id = $('a[href^="/flows/"]').toArray()
    .map(a => /^\/flows\/([1-9]\d*)$/.exec($(a).attr('href'))?.[1]).find(Boolean);
  if (!codigo || !nome || !fluxo_id) throw erroFormato();
  return { id, codigo, nome, fluxo_id, url: link(`/steps/${id}/edit`) };
}

export function listarPassos(html, fluxoId) {
  const $ = load(html);
  const tabela = $('#data-table-steps');
  lerFluxo($, fluxoId);
  if (!tabela.length) throw erroFormato();
  const encontrados = [];
  let parcial = false;
  for (const linha of tabela.find('tbody tr').toArray()) {
    const celulas = $(linha).children('td');
    if (celulas.length < 2 && !$(linha).attr('id')?.startsWith('step-')) continue;
    const nomeCelula = celulas.eq(1);
    const idLinha = /^step-([1-9]\d*)-row$/.exec($(linha).attr('id') ?? '')?.[1];
    const links = nomeCelula.find('a[href^="/steps/"]');
    const idLink = /^\/steps\/([1-9]\d*)(?:\/edit)?$/.exec(links.first().attr('href') ?? '')?.[1];
    const id = idLinha ?? idLink;
    const codigo = limpar(celulas.eq(0).text());
    const textoLink = links.filter((_, a) => [`/steps/${id}`, `/steps/${id}/edit`].includes($(a).attr('href'))).first().text();
    const textoCelula = nomeCelula.clone();
    textoCelula.find('a,button,input,select,textarea,svg,[hidden],[aria-hidden="true"]').remove();
    const nomePasso = limpar(textoLink || textoCelula.text());
    if (id && /^STP\d+$/.test(codigo) && nomePasso) {
      encontrados.push({ id, codigo, nome: nomePasso, fluxo_id: fluxoId, url: link(`/steps/${id}/edit`) });
    } else if (codigo || $(linha).attr('id')?.startsWith('step-')) {
      parcial = true;
    }
  }
  return { itens: encontrados, parcial };
}

export function criarConsultasFluxoPasso(carregar) {
  async function consultarPasso(passoId) {
    const ficha = await carregar(`/steps/${passoId}/edit`);
    if (ficha !== undefined) return lerPasso(ficha, passoId);
  }

  async function carregarPassos(fluxoId) {
    const ficha = await carregar(`/flows/${fluxoId}`);
    if (ficha === undefined) throw new ErroSpa(404, 'fluxo_nao_encontrado');
    return listarPassos(ficha, fluxoId);
  }

  async function listarFluxos() {
    const ids = new Set();
    const pendentes = new Set([1]);
    const visitadas = new Set();
    let parcial = false;
    for (const pagina of pendentes) {
      if (visitadas.size >= 30) { parcial = true; break; }
      visitadas.add(pagina);
      const html = await carregar('/flows', pagina === 1 ? undefined : { page: pagina });
      if (html === undefined) throw erroFormato();
      const $ = load(html);
      if (!/^Fluxos de Trabalho$/i.test(limpar($('header.content__title h1').text()))) throw erroFormato();
      for (const a of $('.listview__heading a[href^="/flows/"]').toArray()) {
        const id = /^\/flows\/([1-9]\d*)$/.exec($(a).attr('href'))?.[1];
        if (id) ids.add(id);
      }
      for (const a of $('.pagination a[href], a[rel="next"][href]').toArray()) {
        const proxima = /^(?:\/flows)?\?page=([1-9]\d{0,3})$/.exec($(a).attr('href'))?.[1];
        if (proxima) pendentes.add(Number(proxima));
        else parcial = true;
      }
    }
    return { ids: [...ids], parcial };
  }

  const buscarGlobal = criarIndicePassos({ listarFluxos, carregarPassos, consultarPasso, normalizar });
  async function buscarNoFluxo(fluxoId, corresponde) {
    try {
      const { itens, parcial } = await carregarPassos(fluxoId);
      const encontrados = itens.filter(corresponde);
      return {
        itens: encontrados.slice(0, limite),
        ...(encontrados.length > limite && { mais: true }),
        ...(parcial && { parcial: true }),
      };
    } catch (erro) {
      if (erro.status === 404) return { itens: [] };
      throw erro;
    }
  }

  return {
    async fluxo({ id, codigo, nome }) {
      if (!nome) {
        const fluxoId = id ?? codigo.slice(3).replace(/^0+/, '');
        const ficha = await carregar(`/flows/${fluxoId}`);
        if (ficha === undefined) return { itens: [] };
        const fluxo = lerFluxo(load(ficha), fluxoId);
        return { itens: !codigo || fluxo.codigo === codigo ? [fluxo] : [] };
      }

      const lista = await carregar('/flows');
      if (lista === undefined) throw erroFormato();
      const $ = load(lista);
      if (!/^Fluxos de Trabalho$/i.test(limpar($('header.content__title h1').text()))) throw erroFormato();
      const ids = new Set();
      for (const a of $('.listview__heading a[href^="/flows/"]').toArray()) {
        const idLista = /^\/flows\/([1-9]\d*)$/.exec($(a).attr('href'))?.[1];
        if (idLista && normalizar($(a).text()).includes(normalizar(nome))) ids.add(idLista);
      }
      const fichas = await Promise.all([...ids].slice(0, limite).map(async idLista => {
        const ficha = await carregar(`/flows/${idLista}`);
        return ficha === undefined ? undefined : lerFluxo(load(ficha), idLista);
      }));
      return { itens: fichas.filter(Boolean), ...(ids.size > limite && { mais: true }) };
    },

    async passo({ id, codigo, nome, fluxo_id }) {
      if (nome) {
        if (!fluxo_id) return buscarGlobal({ nome });
        const idNome = normalizar(nome);
        return buscarNoFluxo(fluxo_id, passo => normalizar(passo.nome).includes(idNome));
      }
      const passoId = id ?? codigo.slice(3).replace(/^0+/, '');
      const passo = await consultarPasso(passoId);
      if (passo && (!codigo || codigo === passo.codigo) && (!fluxo_id || fluxo_id === passo.fluxo_id)) {
        return { itens: [passo] };
      }
      if (!codigo) return { itens: [] };
      if (!fluxo_id) return buscarGlobal({ codigo });
      const candidatos = await buscarNoFluxo(fluxo_id, item => item.codigo === codigo);
      const confirmados = await Promise.all(candidatos.itens.map(item => consultarPasso(item.id)));
      return { ...candidatos, itens: confirmados.filter(item => item?.codigo === codigo && item.fluxo_id === fluxo_id) };
    },
  };
}
