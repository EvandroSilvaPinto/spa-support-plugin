import { ErroSpa } from './spa-http.mjs';

export const rotasCadastro = new Map([
  ['/v1/fluxos', 'fluxo'],
  ['/v1/passos', 'passo'],
  ['/v1/pessoas', 'pessoa'],
]);

const identificador = /^[1-9]\d{0,19}$/;
const nomeValido = /^[^\p{Cc}]{1,120}$/u;

export function lerConsultaCadastro(tipo, consulta) {
  const campos = Object.fromEntries(consulta);
  if (consulta.size !== Object.keys(campos).length) {
    throw new ErroSpa(400, 'consulta_invalida');
  }
  for (const [campo, valor] of Object.entries(campos)) {
    if (campo === 'nome' && nomeValido.test(valor.trim())) {
      campos.nome = valor.trim();
    } else if (['id', 'fluxo_id', 'people', 'usuario_id'].includes(campo) && identificador.test(valor)) {
      continue;
    } else if (campo === 'codigo' && tipo !== 'pessoa') {
      const prefixo = tipo === 'fluxo' ? 'FLU' : 'STP';
      const codigo = valor.toUpperCase();
      const numero = codigo.slice(3).replace(/^0+/, '');
      if (codigo.startsWith(prefixo) && identificador.test(numero) && codigo.length <= 23) {
        campos.codigo = prefixo + numero.padStart(6, '0');
        continue;
      }
      throw new ErroSpa(400, 'consulta_invalida');
    } else {
      throw new ErroSpa(400, 'consulta_invalida');
    }
  }

  const chaves = Object.keys(campos);
  const permitidas = tipo === 'pessoa'
    ? ['nome', 'people', 'usuario_id']
    : ['id', 'codigo', 'nome', ...(tipo === 'passo' ? ['fluxo_id'] : [])];
  const combinacoesValidas = tipo === 'pessoa'
    ? chaves.length === 1 || (chaves.length === 2 && !!campos.usuario_id)
    : chaves.filter(chave => chave !== 'fluxo_id').length === 1;
  if (combinacoesValidas && chaves.every(chave => permitidas.includes(chave))) return campos;
  throw new ErroSpa(400, 'consulta_invalida');
}
