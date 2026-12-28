import { celulasDaLinha, lerDocumento, texto } from './html.mjs';
import { ErroSpa, origemSpa } from './spa-http.mjs';
import { criarIndicePassos } from './indice-passos.mjs';

const limite = 6;
const limpar = valor => valor.replace(/\s+/gu, ' ').trim();
const normalizar = valor => limpar(valor).normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
const link = caminho => new URL(caminho, origemSpa).href;

function erroFormato() {
  return new ErroSpa(502, 'resposta_spa_inesperada');
}

export function lerFluxo(documento, id) {
  const rotulo = Array.from(documento.querySelectorAll('dl.dl-horizontal > dt'))
    .find(dt => limpar(dt.textContent) === 'Nome');
  const valor = rotulo?.nextElementSibling;
  const nome = valor?.matches('dd') ? limpar(valor.textContent) : '';
  const ficha = documento.querySelector(`a[href="/flows/${id}/edit"], a[href="/flows/${id}?version=full"]`);
  if (!ficha || !nome) throw erroFormato();
  // A ficha clássica carrega o título depois de renderizar. O código FLU
  // usa o ID confirmado na ficha, com preenchimento de seis dígitos.
  const codigo = `FLU${id.padStart(6, '0')}`;
  return { id, codigo, nome, url: link(`/flows/${id}`) };
}

export function lerPasso(html, id) {
  const documento = lerDocumento(html);
  const codigo = texto(documento.querySelectorAll('header.content__title small')).match(/\bSTP\d+\b/)?.[0];
  const nome = limpar(documento.querySelector('input[name="step[name]"]')?.getAttribute('value') ?? '');
  const fluxo_id = Array.from(documento.querySelectorAll('a[href^="/flows/"]'))
    .map(a => /^\/flows\/([1-9]\d*)$/.exec(a.getAttribute('href'))?.[1]).find(Boolean);
  if (!codigo || !nome || !fluxo_id) throw erroFormato();
  return { id, codigo, nome, fluxo_id, url: link(`/steps/${id}/edit`) };
}

export function listarPassos(html, fluxoId) {
  const documento = lerDocumento(html);
  const tabela = documento.querySelector('#data-table-steps');
  lerFluxo(documento, fluxoId);
  if (!tabela) throw erroFormato();
  const encontrados = [];
  let parcial = false;
  for (const linha of tabela.querySelectorAll('tbody tr')) {
    const celulas = celulasDaLinha(linha);
    if (celulas.length < 2 && !linha.id.startsWith('step-')) continue;
    const nomeCelula = celulas[1];
    const idLinha = /^step-([1-9]\d*)-row$/.exec(linha.id)?.[1];
    const links = Array.from(nomeCelula?.querySelectorAll('a[href^="/steps/"]') ?? []);
    const idLink = /^\/steps\/([1-9]\d*)(?:\/edit)?$/.exec(links[0]?.getAttribute('href') ?? '')?.[1];
    const id = idLinha ?? idLink;
    const codigo = limpar(celulas[0]?.textContent ?? '');
    const linkPasso = links.find(a => [`/steps/${id}`, `/steps/${id}/edit`].includes(a.getAttribute('href')));
    const textoCelula = nomeCelula?.cloneNode(true);
    textoCelula?.querySelectorAll('a,button,input,select,textarea,svg,[hidden],[aria-hidden="true"]')
      .forEach(elemento => elemento.remove());
    const nomePasso = limpar(linkPasso?.textContent || textoCelula?.textContent || '');
    if (id && /^STP\d+$/.test(codigo) && nomePasso) {
      encontrados.push({ id, codigo, nome: nomePasso, fluxo_id: fluxoId, url: link(`/steps/${id}/edit`) });
    } else if (codigo || linha.id.startsWith('step-')) {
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
      const documento = lerDocumento(html);
      if (!/^Fluxos de Trabalho$/i.test(limpar(texto(documento.querySelectorAll('header.content__title h1'))))) throw erroFormato();
      for (const a of documento.querySelectorAll('.listview__heading a[href^="/flows/"]')) {
        const id = /^\/flows\/([1-9]\d*)$/.exec(a.getAttribute('href'))?.[1];
        if (id) ids.add(id);
      }
      for (const a of documento.querySelectorAll('.pagination a[href], a[rel="next"][href]')) {
        const proxima = /^(?:\/flows)?\?page=([1-9]\d{0,3})$/.exec(a.getAttribute('href'))?.[1];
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
        const fluxo = lerFluxo(lerDocumento(ficha), fluxoId);
        return { itens: !codigo || fluxo.codigo === codigo ? [fluxo] : [] };
      }

      const lista = await carregar('/flows');
      if (lista === undefined) throw erroFormato();
      const documento = lerDocumento(lista);
      if (!/^Fluxos de Trabalho$/i.test(limpar(texto(documento.querySelectorAll('header.content__title h1'))))) throw erroFormato();
      const ids = new Set();
      for (const a of documento.querySelectorAll('.listview__heading a[href^="/flows/"]')) {
        const idLista = /^\/flows\/([1-9]\d*)$/.exec(a.getAttribute('href'))?.[1];
        if (idLista && normalizar(a.textContent).includes(normalizar(nome))) ids.add(idLista);
      }
      const fichas = await Promise.all([...ids].slice(0, limite).map(async idLista => {
        const ficha = await carregar(`/flows/${idLista}`);
        return ficha === undefined ? undefined : lerFluxo(lerDocumento(ficha), idLista);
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
