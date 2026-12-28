import { readFile } from 'node:fs/promises';

const camposOpcionais = ['situacao', 'fluxo', 'passo'];

export function numeroValido(numero) {
  return typeof numero === 'string'
    && /^[\p{L}\p{N}][\p{L}\p{N}./_-]{0,99}$/u.test(numero);
}

export async function carregarCatalogo(arquivo) {
  const registros = JSON.parse(await readFile(arquivo, 'utf8'));
  if (!Array.isArray(registros)) {
    throw new Error('A fonte deve conter uma lista JSON de processos.');
  }

  const processos = new Map();
  for (const [indice, registro] of registros.entries()) {
    if (!numeroValido(registro?.numero) || processos.has(registro.numero)) {
      throw new Error(`Número inválido ou duplicado no registro ${indice + 1}.`);
    }

    const processo = { numero: registro.numero };
    for (const campo of camposOpcionais) {
      const valor = registro[campo];
      if (valor === undefined || valor === null) continue;
      if (typeof valor !== 'string') {
        throw new Error(`Campo ${campo} inválido no registro ${indice + 1}.`);
      }
      processo[campo] = valor;
    }
    processos.set(processo.numero, processo);
  }
  return processos;
}
