import { celulasDaLinha, lerDocumento, texto } from './html.mjs';
import { listarPassos, lerFluxo, lerPasso } from './fluxos-passos.mjs';
import { ErroSpa, origemSpa } from './spa-http.mjs';

const limpar = valor => valor.replace(/\s+/gu, ' ').trim();
const chave = valor => limpar(valor).normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
const limitePagina = 20;
const limiteBusca = 6;
const formatoId = /^[1-9]\d{0,19}$/;
const camposFicha = {
  numero_spa: ['número spa'],
  fase: ['fase processual'],
  data_distribuicao: ['data da distribuição'],
  status: ['situação', 'status'],
  passo: ['passo atual', 'passo'],
  responsavel_atual: ['responsável atual', 'responsável'],
  responsavel_original: ['responsável original', 'procurador(a) original'],
};

function campoPorRotulo(elementos, rotulos) {
  const esperados = rotulos.map(chave);
  const valores = elementos.filter(el => esperados.includes(chave(el.textContent.replace(/:\s*$/, ''))))
    .map(el => limpar(texto(el.parentElement.querySelectorAll(':scope > span'))))
    .filter(Boolean);
  const unicos = [...new Set(valores)];
  return unicos.length === 1 ? unicos[0] : undefined;
}

function itensComLink(documento, tipo, rotulo) {
  const lista = Array.from(documento.querySelectorAll('dl.dl-horizontal > dt'))
    .filter(el => limpar(el.textContent) === rotulo)
    .map(el => el.nextElementSibling)
    .filter(el => el?.matches('dd'));
  const rota = new RegExp(`^/flows/edit_${tipo}/([1-9]\\d*)$`);
  const itens = new Map();
  const links = lista.flatMap(el => Array.from(el.querySelectorAll(`a[href^="/flows/edit_${tipo}/"]`)));
  for (const link of links) {
    const caminho = link.getAttribute('href');
    const id = rota.exec(caminho)?.[1];
    if (!id || link.matches('[data-method], [data-turbo-method]')) continue;
    const titulo = link.cloneNode(true);
    titulo.querySelectorAll('svg,i,[hidden],[aria-hidden="true"]').forEach(el => el.remove());
    const nome = limpar(titulo.textContent);
    itens.set(id, { id, ...(nome && { nome }), url: new URL(caminho, origemSpa).href });
  }
  return { itens: [...itens.values()], parcial: lista.length !== 1 || (itens.size === 0 && Boolean(limpar(texto(lista)))) };
}

export function lerInventario(html, { id, secao, pagina }) {
  const documento = lerDocumento(html);
  const fluxo = lerFluxo(documento, id);
  let itens;
  let parcial = false;
  if (secao === 'passos') {
    ({ itens, parcial } = listarPassos(html, id, documento));
    itens = itens.map(({ id, codigo, nome }) => ({ id, codigo, nome }));
  } else {
    const tipo = secao === 'atores' ? 'actor' : 'variable';
    ({ itens, parcial } = itensComLink(documento, tipo, secao === 'atores' ? 'Atores' : 'Atributos'));
    parcial ||= itens.some(item => !item.nome);
  }
  const inicio = (pagina - 1) * limitePagina;
  return {
    fluxo, secao, pagina, total: itens.length,
    itens: itens.slice(inicio, inicio + limitePagina),
    ...(inicio + limitePagina < itens.length && { proxima: pagina + 1 }),
    ...(parcial && { parcial }),
    ...(secao === 'origens' && { referencias_confirmadas: false }),
  };
}

export function lerAtributosPasso(html, { id, passo_id, pagina }) {
  const documento = lerDocumento(html);
  const passo = lerPasso(html, passo_id, documento);
  if (passo.fluxo_id !== id) throw new ErroSpa(422, 'passo_fora_do_fluxo');
  const campos = ['nome', 'tipo', 'variavel', 'codigo'];
  const alternativas = Array.from(documento.querySelectorAll('#form-step-attributes table')).map(el => ({
    tabela: el, rotulos: Array.from(el.querySelectorAll('thead th'), th => chave(th.textContent)),
  })).filter(({ rotulos }) => campos.every(campo => rotulos.includes(campo)));
  if (alternativas.length !== 1) throw new ErroSpa(502, 'atributos_nao_conferidos');
  const { tabela, rotulos } = alternativas[0];
  const indices = campos.map(campo => rotulos.indexOf(campo));
  const linhas = Array.from(tabela.querySelectorAll('tbody > tr'), celulasDaLinha)
    .filter(celulas => celulas.length >= rotulos.length);
  const itens = linhas.map(celulas => Object.fromEntries(campos.map((campo, indice) => [
    campo, limpar(celulas[indices[indice]].textContent) || null,
  ]))).filter(item => /^ATR\d+$/i.test(item.codigo ?? '') && item.nome);
  const inicio = (pagina - 1) * limitePagina;
  return {
    passo, secao: 'atributos', pagina, total: itens.length,
    itens: itens.slice(inicio, inicio + limitePagina),
    ...(inicio + limitePagina < itens.length && { proxima: pagina + 1 }),
    ...(linhas.length !== itens.length && { parcial: true }),
  };
}

export function lerContexto(html, id, campos, lerFicha) {
  const documento = lerDocumento(html);
  const ficha = lerFicha(html, id, documento);
  const elementos = Array.from(documento.querySelectorAll('.workspace-preview__field > small'));
  const registro = { id };
  for (const campo of campos) {
    registro[campo] = Object.hasOwn(camposFicha, campo)
      ? campoPorRotulo(elementos, camposFicha[campo]) ?? null
      : ficha[campo] ?? null;
  }
  return registro;
}

function lerOpcoes(seletor) {
  return Array.from(seletor.options).flatMap(opcao => {
    const id = opcao.getAttribute('value') ?? '';
    const nome = limpar(opcao.textContent);
    return (formatoId.test(id) || (id === '' && chave(nome) === 'minha mesa'))
      && nome && !opcao.matches(':disabled') ? [{ id: id || null, nome }] : [];
  });
}

export function lerSessao(html, { tipo, id, nome }) {
  const documento = lerDocumento(html);
  const conta = limpar(documento.querySelector('button.app-sidebar__user-trigger .user__name')?.textContent ?? '');
  if (!conta) throw new ErroSpa(503, 'sessao_spa_necessaria');
  const seletores = documento.querySelectorAll(tipo === 'mesa' ? '.workspace-hero select#user_id' : 'select#the_way_id');
  if (seletores.length !== 1) return { tipo, conta, seletor_disponivel: false, itens: [] };
  const opcoes = lerOpcoes(seletores[0]);
  const selecionada = seletores[0].querySelector('option[selected]');
  const mesa = tipo === 'mesa' ? opcoes.find(opcao => opcao.id === (selecionada?.getAttribute('value') || null)) : undefined;
  const matches = nome
    ? opcoes.filter(opcao => chave(opcao.nome).includes(chave(nome)))
    : opcoes.filter(opcao => !id || opcao.id === id);
  return { tipo, conta, ...(mesa && { mesa, escopo_mesa: 'workspace_padrao' }), itens: matches.slice(0, limiteBusca), ...(matches.length > limiteBusca && { mais: true }) };
}

export function criarConsultasOperacao(carregar, lerFicha, lerEstado, lerOrigens) {
  return {
    async inventario(filtros) {
      if (filtros.secao === 'atributos') {
        const passo = await carregar(`/steps/${filtros.passo_id}/edit`);
        if (passo === undefined) throw new ErroSpa(404, 'passo_nao_encontrado');
        return lerAtributosPasso(passo, filtros);
      }
      const html = await carregar(`/flows/${filtros.id}`);
      if (html === undefined) throw new ErroSpa(404, 'fluxo_nao_encontrado');
      if (filtros.secao === 'origens' && filtros.variavel_id) {
        const documento = lerDocumento(html);
        const fluxo = lerFluxo(documento, filtros.id);
        const { itens } = itensComLink(documento, 'variable', 'Atributos');
        const variavel = itens.find(item => item.id === filtros.variavel_id);
        if (!variavel || !lerOrigens) throw new ErroSpa(422, 'variavel_nao_conferida');
        const origens = await lerOrigens(filtros.id, variavel.id);
        const inicio = (filtros.pagina - 1) * limitePagina;
        return {
          fluxo, variavel, secao: 'origens', pagina: filtros.pagina, total: origens.length,
          itens: origens.slice(inicio, inicio + limitePagina), referencias_confirmadas: true,
          ...(inicio + limitePagina < origens.length && { proxima: filtros.pagina + 1 }),
        };
      }
      return lerInventario(html, filtros);
    },
    async coleta({ ids, campos }) {
      const registros = [];
      const pendentes = [];
      for (let indice = 0; indice < ids.length; indice += 2) {
        const resultados = await Promise.all(ids.slice(indice, indice + 2).map(async id => {
          try {
            const html = await carregar(`/procedures/${id}`);
            if (html !== undefined) return lerContexto(html, id, campos, lerFicha);
            return { id, motivo: 'nao_encontrado' };
          } catch (erro) {
            if ([429, 503].includes(erro.status)) throw erro;
            if (erro.status === 403) return { id, motivo: 'sem_acesso' };
            return { id, motivo: 'ficha_nao_conferida' };
          }
        }));
        for (const item of resultados) (item.motivo ? pendentes : registros).push(item);
      }
      const camposGrade = { responsavel_atual: 'responsavel', passo: 'passo' };
      const desejados = Object.keys(camposGrade).filter(campo => campos.includes(campo));
      const faltantes = registros.filter(registro => desejados.some(campo => registro[campo] === null));
      if (faltantes.length && lerEstado) {
        try {
          const grade = await lerEstado(faltantes.map(registro => registro.id));
          const porId = new Map(grade.map(linha => [linha.id, linha]));
          for (const registro of faltantes) {
            for (const campo of desejados) registro[campo] ??= porId.get(registro.id)?.[camposGrade[campo]] ?? null;
          }
        } catch (erro) {
          if (erro.status === 503) throw erro;
        }
      }
      return { campos, registros, pendentes };
    },
    async sessao(filtros) {
      const caminho = filtros.tipo === 'mesa' ? '/workspace' : '/do_you_know_the_way';
      const html = await carregar(caminho);
      if (html === undefined) throw new ErroSpa(404, 'seletor_nao_encontrado');
      return lerSessao(html, filtros);
    },
  };
}
