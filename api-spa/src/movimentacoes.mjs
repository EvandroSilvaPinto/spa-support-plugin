import { randomUUID } from 'node:crypto';
import { isDeepStrictEqual } from 'node:util';
import { ErroSpa } from './spa-http.mjs';

const idValido = /^[1-9]\d{0,18}$/;
const maxIds = 100;
const prazo = 10 * 60_000;
const campos = ['procedure_ids', 'responsavel_id', 'passo_id', 'definitivo', 'provisorio'];

function pedidoValido(body) {
  if (!body || typeof body !== 'object' || Object.keys(body).some(campo => !campos.includes(campo))) {
    throw new ErroSpa(400, 'pedido_invalido');
  }
  const { procedure_ids: ids, responsavel_id, passo_id, definitivo, provisorio } = body;
  if (!Array.isArray(ids) || !ids.length || ids.length > maxIds
      || ids.some(id => typeof id !== 'string' || !idValido.test(id))
      || (!responsavel_id && !passo_id)
      || [responsavel_id, passo_id].some(id => id !== undefined && (typeof id !== 'string' || !idValido.test(id)))
      || [definitivo, provisorio].some(flag => flag !== undefined && typeof flag !== 'boolean')) {
    throw new ErroSpa(400, 'pedido_invalido');
  }
  return { ...body, procedure_ids: [...new Set(ids)].sort((a, b) => a.length - b.length || a.localeCompare(b)) };
}

export function criarMovimentacoes(inspecionar) {
  const previas = new Map();
  let executando = false;

  async function previa(body) {
    const pedido = pedidoValido(body);
    for (const [id, item] of previas) if (item.vence <= Date.now()) previas.delete(id);
    if (previas.size >= 64) throw new ErroSpa(429, 'limite_de_previas');
    const revisao = await inspecionar(pedido);
    try {
      if (previas.size >= 64) throw new ErroSpa(429, 'limite_de_previas');
      const confirmacao = randomUUID();
      const vence = Date.now() + prazo;
      previas.set(confirmacao, { pedido, conferencia: revisao.conferencia, vence });
      return { status: 'aguardando_confirmacao', confirmacao, expira_em: new Date(vence).toISOString(), ...revisao.conferencia };
    } finally {
      await revisao.fechar();
    }
  }

  async function executar(body) {
    const id = body?.confirmacao;
    if (body?.autorizado !== true || typeof id !== 'string' || Object.keys(body).length !== 2) {
      throw new ErroSpa(400, 'confirmacao_explicita_necessaria');
    }
    const recibo = previas.get(id);
    if (!recibo || recibo.vence <= Date.now()) throw new ErroSpa(409, 'confirmacao_invalida_ou_expirada');
    if (executando) throw new ErroSpa(409, 'movimentacao_em_andamento');
    // Consumo síncrono antes de qualquer await. Uma tentativa nunca repete a gravação.
    previas.delete(id);
    executando = true;
    let revisao;
    try {
      revisao = await inspecionar(recibo.pedido);
      if (!isDeepStrictEqual(revisao.conferencia, recibo.conferencia) || recibo.vence <= Date.now()) {
        throw new ErroSpa(409, 'conferencia_desatualizada');
      }
      return await revisao.executar();
    } finally {
      executando = false;
      await revisao?.fechar();
    }
  }
  return { previa, executar };
}

export const rotasMovimento = new Map([
  ['/v1/movimentacoes/previa', 'previa'],
  ['/v1/movimentacoes/executar', 'executar'],
]);

export async function lerJsonMovimento(requisicao) {
  if (!/^application\/json(?:\s*;|$)/i.test(requisicao.headers['content-type'] ?? '')) {
    requisicao.resume();
    throw new ErroSpa(415, 'use_application_json');
  }
  const blocos = [];
  let tamanho = 0;
  for await (const bloco of requisicao.iterator({ destroyOnReturn: false })) {
    tamanho += bloco.length;
    if (tamanho > 8192) {
      requisicao.resume();
      throw new ErroSpa(413, 'pedido_grande_demais');
    }
    blocos.push(bloco);
  }
  try { return JSON.parse(Buffer.concat(blocos).toString('utf8')); }
  catch { throw new ErroSpa(400, 'json_invalido'); }
}
