import { lerJsonMovimento } from './movimentacoes.mjs';
import { ErroSpa } from './spa-http.mjs';

const idValido = valor => typeof valor === 'string' && /^[1-9]\d{0,19}$/.test(valor);
const secoes = ['passos', 'atores', 'variaveis', 'origens', 'atributos'];
const camposColeta = ['numero', 'numero_spa', 'url', 'status', 'fase', 'data_distribuicao', 'passo', 'responsavel_atual', 'responsavel_original'];
export const rotasOperacao = new Map([
  ['/v1/fluxos/inventario', { tipo: 'inventario', metodo: 'GET' }],
  ['/v1/processos/coleta', { tipo: 'coleta', metodo: 'POST' }],
  ['/v1/sessao', { tipo: 'sessao', metodo: 'GET' }],
]);

function invalida() {
  throw new ErroSpa(400, 'consulta_invalida');
}

export async function lerOperacao(tipo, consulta, requisicao) {
  if (tipo === 'coleta') {
    if (consulta.size) invalida();
    const corpo = await lerJsonMovimento(requisicao);
    if (!corpo || typeof corpo !== 'object' || Array.isArray(corpo)) invalida();
    const { ids, campos } = corpo;
    if (Object.keys(corpo).length !== 2 || !Array.isArray(ids) || !ids.length || ids.length > 20
      || !ids.every(idValido) || new Set(ids).size !== ids.length
      || !Array.isArray(campos) || !campos.length || new Set(campos).size !== campos.length
      || !campos.every(campo => camposColeta.includes(campo))) invalida();
    return { ids, campos };
  }
  const chaves = [...consulta.keys()];
  if (new Set(chaves).size !== chaves.length) invalida();
  const id = consulta.get('id');
  if (tipo === 'inventario') {
    const secao = consulta.get('secao') ?? 'passos';
    const pagina = consulta.get('pagina') ?? '1';
    const passo_id = consulta.get('passo_id');
    const variavel_id = consulta.get('variavel_id');
    if (chaves.some(chave => !['id', 'secao', 'pagina', 'passo_id', 'variavel_id'].includes(chave))
      || !idValido(id) || !secoes.includes(secao) || !/^[1-9]\d{0,2}$/.test(pagina)
      || (secao === 'atributos' ? !idValido(passo_id) : passo_id !== null)
      || (variavel_id !== null && (secao !== 'origens' || !idValido(variavel_id)))) invalida();
    return { id, secao, pagina: Number(pagina), passo_id, variavel_id };
  }
  const modo = consulta.get('tipo');
  const nome = consulta.get('nome')?.trim();
  if (chaves.some(chave => !['tipo', 'id', 'nome'].includes(chave)) || !['mesa', 'usuario'].includes(modo)
    || (id !== null && !idValido(id)) || (nome !== undefined && (!nome || nome.length > 120))
    || (id && nome) || (modo === 'usuario' && !id && !nome)) invalida();
  return { tipo: modo, id, nome };
}
