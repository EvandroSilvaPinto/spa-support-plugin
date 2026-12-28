import { load } from 'cheerio';
import { ErroSpa, origemSpa } from './spa-http.mjs';

const limite = 6;
const limpar = valor => valor.replace(/\s+/gu, ' ').trim();
const normalizar = valor => limpar(valor).normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
const fichaPessoa = people => `/people/${people}/edit`;

function lerPessoa(html, people) {
  const $ = load(html);
  const formulario = $(`form[action="/people/${people}"]`);
  const nome = limpar(formulario.find('#person_name').attr('value') ?? '');
  const usuario = formulario.find('#person_user_attributes_id').attr('value');
  if (!nome) throw new ErroSpa(502, 'resposta_spa_inesperada');
  return {
    people, nome, url: new URL(fichaPessoa(people), origemSpa).href,
    ...(/^[1-9]\d*$/.test(usuario ?? '') && { usuario_id: usuario }),
  };
}

function candidatos(html, nome) {
  const $ = load(html);
  if (!$('form[action="/people"] #query_person').length) {
    throw new ErroSpa(502, 'resposta_spa_inesperada');
  }
  const ids = new Set();
  for (const item of $('.contacts__item').toArray()) {
    const card = $(item);
    const people = /^\/people\/([1-9]\d*)\/edit$/.exec(card.find('a.contacts__img').attr('href') ?? '')?.[1];
    const titulo = normalizar(card.find('.contacts__info strong').text());
    if (people && (!nome || titulo.includes(normalizar(nome)))) ids.add(people);
  }
  const mais = ids.size > limite || !!$('a[rel="next"], .pagination .next:not(.disabled) a').length;
  return { ids: [...ids].slice(0, limite), mais };
}

export function criarConsultaPessoa(carregar) {
  async function consultarFicha(people) {
    const ficha = await carregar(fichaPessoa(people));
    if (ficha !== undefined) return lerPessoa(ficha, people);
  }

  async function nomeDoUsuario(usuarioId) {
    // Use apenas as opções do seletor. A ação de troca de conta nunca é enviada.
    try {
      const html = await carregar('/do_you_know_the_way');
      if (html !== undefined) {
        const $ = load(html);
        const nome = limpar($(`select#the_way_id option[value="${usuarioId}"]`).text());
        if (nome) return nome;
      }
    } catch (erro) {
      if (erro.status !== 403) throw erro;
    }
  }

  return async function pessoa({ people, usuario_id, nome }) {
    if (people) {
      const pessoa = await consultarFicha(people);
      return { itens: pessoa && (!usuario_id || pessoa.usuario_id === usuario_id) ? [pessoa] : [] };
    }

    const nomeBuscado = nome ?? (usuario_id && await nomeDoUsuario(usuario_id));
    const parametros = { utf8: '✓', kind: usuario_id ? 'user' : '', query_person: nomeBuscado || usuario_id };
    const html = await carregar('/people', parametros);
    if (html === undefined) throw new ErroSpa(502, 'resposta_spa_inesperada');
    const { ids, mais } = candidatos(html, nomeBuscado);
    const fichas = (await Promise.all(ids.map(consultarFicha))).filter(Boolean);
    const itens = usuario_id ? fichas.filter(pessoa => pessoa.usuario_id === usuario_id) : fichas;
    if (usuario_id && !itens.length) throw new ErroSpa(422, 'usuario_nao_confirmado');
    return { itens, ...(mais && { mais: true }) };
  };
}
