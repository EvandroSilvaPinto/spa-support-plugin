import { chamarApiSpa, ErroConsulta, responderCli } from './consultar-processo.mjs';

const recursos = {
  fluxo: { rota: 'fluxos', opcoes: ['id', 'codigo', 'nome'], url: id => `/flows/${id}` },
  passo: { rota: 'passos', opcoes: ['id', 'codigo', 'nome', 'fluxo-id'], url: id => `/steps/${id}/edit` },
  pessoa: { rota: 'pessoas', opcoes: ['people', 'usuario-id', 'nome'], url: id => `/people/${id}/edit` },
};
const idValido = valor => typeof valor === 'string' && /^[1-9]\d{0,19}$/.test(valor);

function projetar(tipo, item, recurso) {
  const id = tipo === 'pessoa' ? item?.people : item?.id;
  const nome = item?.nome;
  const url = item?.url;
  if (!idValido(id) || typeof nome !== 'string' || !nome.trim() || nome.length > 500
      || url !== `https://spa.pge.mt.gov.br${recurso.url(id)}`) {
    throw new ErroConsulta('resposta_invalida');
  }
  if (tipo === 'pessoa') {
    if (item.usuario_id !== undefined && !idValido(item.usuario_id)) throw new ErroConsulta('resposta_invalida');
    return { people: id, nome, url, usuario_id: item.usuario_id };
  }
  const prefixo = tipo === 'fluxo' ? /^FLU\d+$/ : /^STP\d+$/;
  if (typeof item.codigo !== 'string' || !prefixo.test(item.codigo)
      || (tipo === 'passo' && !idValido(item.fluxo_id))) throw new ErroConsulta('resposta_invalida');
  return { id, codigo: item.codigo, nome, url, fluxo_id: item.fluxo_id };
}

async function consultarCadastro([tipo, ...pares]) {
  if (!Object.hasOwn(recursos, tipo) || !pares.length || pares.length % 2) {
    throw new ErroConsulta('consulta_invalida');
  }
  const recurso = recursos[tipo];
  const filtros = {};
  for (let i = 0; i < pares.length; i += 2) {
    const opcao = pares[i].startsWith('--') ? pares[i].slice(2) : '';
    const campo = opcao.replace('-', '_');
    if (!recurso.opcoes.includes(opcao) || Object.hasOwn(filtros, campo) || !pares[i + 1].trim()) {
      throw new ErroConsulta('consulta_invalida');
    }
    filtros[campo] = pares[i + 1];
  }
  const prazo = tipo === 'passo' && (filtros.nome || filtros.codigo) && !filtros.fluxo_id ? 110_000 : undefined;
  const resultado = await chamarApiSpa(`/v1/${recurso.rota}`, filtros, process.env, prazo);
  if (resultado?.fonte !== 'spa' || !Array.isArray(resultado.itens) || resultado.itens.length > 6) {
    throw new ErroConsulta('resposta_invalida');
  }
  const itens = resultado.itens.map(item => projetar(tipo, item, recurso));
  return {
    fonte: 'spa', itens,
    ...(resultado.mais === true && { mais: true }),
    ...(resultado.parcial === true && { parcial: true }),
  };
}

if (import.meta.main) await responderCli(() => consultarCadastro(process.argv.slice(2)));
