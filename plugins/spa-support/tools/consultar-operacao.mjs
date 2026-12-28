import { writeFile } from 'node:fs/promises';
import { chamarApiSpa, ErroConsulta, responderCli } from './consultar-processo.mjs';

const origem = 'https://spa.pge.mt.gov.br';
const etiquetas = {
  numero: 'Número judicial',
  numero_spa: 'Número SPA',
  status: 'Situação',
  fase: 'Fase',
  data_distribuicao: 'Data da distribuição',
  passo: 'Passo atual',
  responsavel_atual: 'Responsável atual',
  responsavel_original: 'Responsável original',
};

function invalida() {
  throw new ErroConsulta('consulta_invalida');
}

async function consulta(caminho, filtros, corpo) {
  const resposta = await chamarApiSpa(caminho, filtros, process.env, 90_000, corpo);
  if (resposta?.fonte !== 'spa') throw new ErroConsulta('resposta_invalida');
  return resposta;
}

async function coletar(listaIds, listaCampos, arquivo, titulo = 'Processos do SPA') {
  const ids = listaIds.split(',');
  const campos = listaCampos.split(',');
  if (ids.length > 500 || new Set(ids).size !== ids.length || ids.some(id => !/^[1-9]\d{0,19}$/.test(id))
    || new Set(campos).size !== campos.length || campos.some(campo => !Object.hasOwn(etiquetas, campo))) invalida();
  if (!arquivo && ids.length > 6) invalida();
  const inicio = new Date().toISOString();
  const registros = [];
  const pendentes = [];
  const camposApi = arquivo ? [...campos, 'url'] : campos;
  for (let indice = 0; indice < ids.length; indice += 20) {
    const lote = ids.slice(indice, indice + 20);
    const retorno = await consulta('/v1/processos/coleta', {}, { ids: lote, campos: camposApi });
    if (!Array.isArray(retorno.registros) || !Array.isArray(retorno.pendentes)) throw new ErroConsulta('resposta_invalida');
    const recebidos = [...retorno.registros, ...retorno.pendentes].map(item => item?.id);
    if (recebidos.length !== lote.length || new Set(recebidos).size !== lote.length
      || recebidos.some(id => !lote.includes(id))
      || retorno.registros.some(item => campos.some(campo => item[campo] !== null && typeof item[campo] !== 'string')
        || (arquivo && item.url !== `${origem}/procedures/${item.id}`))) throw new ErroConsulta('resposta_invalida');
    registros.push(...retorno.registros);
    pendentes.push(...retorno.pendentes);
  }
  if (!arquivo) return { fonte: 'spa', registros, pendentes };

  const faltantes = registros.filter(item => campos.some(campo => item[campo] === null)).length;
  const cobertura = `${registros.length} de ${ids.length} IDs consultados. ${pendentes.length} sem ficha conferida. ${faltantes} fichas com campo não confirmado.`;
  const dados = {
    titulo, referencia: inicio, fonte: 'API local do SPA', ambiente: origem, cobertura,
    criterios: { procedures: ids },
    colunas: ['Procedure', ...campos.map(campo => etiquetas[campo])],
    id_coluna: 'Procedure', total_esperado: ids.length,
    registros: registros.map(item => [item.id, ...campos.map(campo => item[campo])]),
    links: registros.map(item => [[item.url]]),
  };
  await writeFile(arquivo, JSON.stringify(dados), { flag: 'wx' });
  return { arquivo, total: registros.length, pendentes: pendentes.length, campos_nao_confirmados: faltantes };
}

async function executar(argumentos) {
  const [operacao, primeiro, segundo, terceiro, quarto, quinto, ...resto] = argumentos;
  if (resto.length || !primeiro) invalida();
  if (operacao === 'inventario' && !quinto) {
    const [id, secao = 'passos', pagina = '1', itemId] = [primeiro, segundo, terceiro, quarto];
    const filtro = secao === 'origens' ? 'variavel_id' : 'passo_id';
    return consulta('/v1/fluxos/inventario', { id, secao, pagina, ...(itemId && { [filtro]: itemId }) });
  }
  if (operacao === 'sessao' && !quarto && (!segundo || (terceiro && ['id', 'nome'].includes(segundo)))) {
    return consulta('/v1/sessao', { tipo: primeiro, ...(segundo && { [segundo]: terceiro }) });
  }
  if (operacao === 'coleta' && segundo && !quinto && (!terceiro || terceiro.toLowerCase().endsWith('.json'))) {
    return coletar(primeiro, segundo, terceiro, quarto);
  }
  invalida();
}

if (import.meta.main) await responderCli(() => executar(process.argv.slice(2)));
