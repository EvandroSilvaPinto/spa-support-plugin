import { createServer } from 'node:http';
import { timingSafeEqual } from 'node:crypto';
import { numeroValido } from './catalogo.mjs';
import { lerConsultaCadastro, rotasCadastro } from './rotas-cadastro.mjs';
import { lerJsonMovimento, rotasMovimento } from './movimentacoes.mjs';
import { lerOperacao, rotasOperacao } from './rotas-operacao.mjs';

function enviar(resposta, status, dados) {
  resposta.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
  });
  resposta.end(JSON.stringify(dados));
}

export function criarApi(processos, fonte, token) {
  const autorizacao = token && Buffer.from(`Bearer ${token}`);
  const servidor = createServer(async (requisicao, resposta) => {
    const porta = servidor.address().port;
    if (requisicao.headers.host !== `127.0.0.1:${porta}`) {
      return enviar(resposta, 400, { erro: 'host_invalido' });
    }

    const destino = requisicao.url;
    if (!destino.startsWith('/') || destino.startsWith('//')) {
      return enviar(resposta, 400, { erro: 'url_invalida' });
    }

    const [caminho] = destino.split('?', 1);
    const tipoCadastro = rotasCadastro.get(caminho);
    const temCadastro = autorizacao && fonte === 'spa' && typeof processos[tipoCadastro] === 'function';
    const operacao = rotasMovimento.get(caminho);
    const temMovimento = autorizacao && fonte === 'spa' && typeof processos.movimentacoes?.[operacao] === 'function';
    const consultaOperacional = rotasOperacao.get(caminho);
    const temOperacao = autorizacao && fonte === 'spa' && typeof processos.operacao?.[consultaOperacional?.tipo] === 'function';
    if (caminho !== '/health' && caminho !== '/v1/processos' && !temCadastro && !temMovimento && !temOperacao) {
      return enviar(resposta, 404, { erro: 'rota_nao_encontrada' });
    }
    const metodo = (temOperacao && consultaOperacional.metodo) || (temMovimento ? 'POST' : 'GET');
    if (requisicao.method !== metodo) {
      resposta.setHeader('Allow', metodo);
      return enviar(resposta, 405, { erro: 'metodo_nao_permitido' });
    }
    if (caminho === '/health') {
      return enviar(resposta, 200, { status: 'ok', fonte });
    }
    if (autorizacao) {
      const recebida = Buffer.from(requisicao.headers.authorization ?? '');
      if (recebida.length !== autorizacao.length || !timingSafeEqual(recebida, autorizacao)) {
        resposta.setHeader('WWW-Authenticate', 'Bearer');
        return enviar(resposta, 401, { erro: 'autenticacao_necessaria' });
      }
    }

    const consulta = new URLSearchParams(destino.slice(caminho.length));
    if (temOperacao) {
      const { tipo } = consultaOperacional;
      try {
        const filtros = await lerOperacao(tipo, consulta, requisicao);
        const resultado = await processos.operacao[tipo](filtros);
        return enviar(resposta, 200, { ...resultado, fonte });
      } catch (erro) {
        return enviar(resposta, erro.status ?? 502, { erro: erro.status ? erro.message : 'falha_na_consulta' });
      }
    }
    if (temMovimento) {
      if (consulta.size) return enviar(resposta, 400, { erro: 'use_corpo_json' });
      try {
        const resultado = await processos.movimentacoes[operacao](await lerJsonMovimento(requisicao));
        return enviar(resposta, 200, { ...resultado, fonte });
      } catch (erro) {
        return enviar(resposta, erro.status ?? 502, { erro: erro.status ? erro.message : 'falha_na_movimentacao' });
      }
    }
    if (temCadastro) {
      try {
        const filtros = lerConsultaCadastro(tipoCadastro, consulta);
        const cadastro = await processos[tipoCadastro](filtros);
        return enviar(resposta, 200, { ...cadastro, fonte });
      } catch (erro) {
        return enviar(resposta, erro.status ?? 502, { erro: erro.status ? erro.message : 'falha_na_consulta' });
      }
    }

    const numero = consulta.get('numero');
    const id = consulta.get('id');
    const porId = id !== null && typeof processos.getPorId === 'function';
    if (consulta.size !== 1 || !(porId ? /^[1-9]\d{0,19}$/.test(id) : numeroValido(numero))) {
      if (porId) return enviar(resposta, 400, { erro: 'id_invalido' });
      return enviar(resposta, 400, { erro: 'numero_invalido' });
    }

    let processo;
    try {
      processo = porId ? await processos.getPorId(id) : await processos.get(numero);
    } catch (erro) {
      return enviar(resposta, erro.status ?? 502, { erro: erro.status ? erro.message : 'falha_na_consulta' });
    }
    if (!processo) return enviar(resposta, 404, { erro: 'processo_nao_encontrado' });
    return enviar(resposta, 200, { processo, fonte });
  });

  return servidor;
}
