import { readFile } from 'node:fs/promises';
import { join } from 'node:path';

const formatos = {
  id: /^[1-9]\d{0,19}$/,
  numero: /^[\p{L}\p{N}][\p{L}\p{N}./_-]{0,99}$/u,
};
const falhasHttp = {
  400: 'consulta_invalida',
  401: 'token_recusado',
  403: 'consulta_nao_autorizada',
  404: 'processo_nao_encontrado',
  409: 'multiplos_processos',
  503: 'sessao_spa_necessaria',
};
const origemSpa = 'https://spa.pge.mt.gov.br';

class ErroConsulta extends Error {
  constructor(codigo, status) {
    super(codigo);
    this.status = status;
  }
}

async function lerToken(env) {
  const padrao = env.LOCALAPPDATA && join(env.LOCALAPPDATA, 'ApiSpa', 'token.local');
  let token = env.SPA_API_TOKEN;
  if (!token) {
    const arquivo = env.SPA_API_TOKEN_FILE || padrao;
    if (!arquivo) throw new ErroConsulta('token_nao_configurado');
    try {
      token = await readFile(arquivo, 'utf8');
    } catch (erro) {
      throw new ErroConsulta(erro.code === 'ENOENT' ? 'token_nao_configurado' : 'arquivo_de_token_inacessivel');
    }
  }
  token = token.trim();
  if (!/^[A-Za-z0-9._~+/=-]{32,}$/.test(token)) throw new ErroConsulta('token_invalido');
  return token;
}

export async function chamarApiSpa(caminho, filtros, env = process.env, prazo = 20_000, corpo) {
  const porta = Number(env.SPA_PORTA ?? 8787);
  if (!Number.isInteger(porta) || porta < 1 || porta > 65535) {
    throw new ErroConsulta('porta_invalida');
  }

  const token = await lerToken(env);
  const url = new URL(`http://127.0.0.1:${porta}`);
  url.pathname = caminho;
  url.search = new URLSearchParams(filtros);
  let resposta;
  try {
    resposta = await fetch(url, {
      headers: { Authorization: `Bearer ${token}`, ...(corpo && { 'Content-Type': 'application/json' }) },
      ...(corpo && { method: 'POST', body: JSON.stringify(corpo) }),
      redirect: 'error',
      signal: AbortSignal.timeout(prazo),
    });
  } catch {
    throw new ErroConsulta('api_local_indisponivel');
  }
  if (resposta.status !== 200) {
    if (corpo) {
      const retorno = await resposta.json().catch(() => null);
      const codigo = retorno?.erro;
      throw new ErroConsulta(typeof codigo === 'string' && /^[a-z_]{3,72}$/.test(codigo) ? codigo : 'falha_na_movimentacao', resposta.status);
    }
    if (resposta.status === 422) {
      const corpo = await resposta.json().catch(() => null);
      if (['fluxo_necessario', 'usuario_nao_confirmado', 'catalogo_acima_do_limite'].includes(corpo?.erro)) {
        throw new ErroConsulta(corpo.erro, 422);
      }
      throw new ErroConsulta('consulta_inconclusiva', 422);
    }
    await resposta.body?.cancel();
    throw new ErroConsulta(falhasHttp[resposta.status] ?? 'falha_na_api_local', resposta.status);
  }

  try {
    return await resposta.json();
  } catch {
    throw new ErroConsulta('resposta_invalida');
  }
}

export async function consultarProcesso(campo, valor, env = process.env) {
  if (!Object.hasOwn(formatos, campo) || typeof valor !== 'string' || !formatos[campo].test(valor)) {
    throw new ErroConsulta('consulta_invalida');
  }
  const resultado = await chamarApiSpa('/v1/processos', { [campo]: valor }, env);
  const processo = resultado?.processo;
  if (resultado?.fonte !== 'spa'
    || typeof processo?.id !== 'string'
    || !formatos.id.test(processo.id)
    || processo.url !== `${origemSpa}/procedures/${processo.id}`
    || processo[campo] !== valor) {
    throw new ErroConsulta('resposta_invalida');
  }
  const { id, numero } = processo;
  if (numero !== undefined && (typeof numero !== 'string' || !formatos.numero.test(numero))) {
    throw new ErroConsulta('resposta_invalida');
  }
  return { fonte: 'spa', processo: { id, numero, url: processo.url } };
}

export async function responderCli(consultar) {
  try {
    console.log(JSON.stringify(await consultar()));
  } catch (erro) {
    const esperado = erro instanceof ErroConsulta;
    console.error(JSON.stringify({ erro: esperado ? erro.message : 'falha_na_consulta', status: esperado ? erro.status : undefined }));
    process.exitCode = 1;
  }
}

if (import.meta.main) {
  await responderCli(() => {
    const [opcao, valor, ...resto] = process.argv.slice(2);
    if (resto.length || !['--id', '--numero'].includes(opcao)) throw new ErroConsulta('consulta_invalida');
    return consultarProcesso(opcao.slice(2), valor);
  });
}

export { ErroConsulta };
