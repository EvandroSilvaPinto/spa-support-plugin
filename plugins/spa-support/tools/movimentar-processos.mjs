import { readFile, stat } from 'node:fs/promises';
import { chamarApiSpa, ErroConsulta, responderCli } from './consultar-processo.mjs';

if (import.meta.main) {
  await responderCli(async () => {
    const [opcao, valor, ...resto] = process.argv.slice(2);
    if (!valor || resto.length) throw new ErroConsulta('pedido_invalido');
    if (opcao === '--previa') {
      let pedido;
      try {
        if ((await stat(valor)).size > 8192) throw new Error('arquivo grande');
        pedido = JSON.parse((await readFile(valor, 'utf8')).replace(/^\uFEFF/, ''));
      } catch {
        throw new ErroConsulta('arquivo_de_movimentacao_invalido');
      }
      return chamarApiSpa('/v1/movimentacoes/previa', {}, process.env, 70_000, pedido);
    }
    if (opcao === '--confirmado' && /^[0-9a-f-]{36}$/i.test(valor)) {
      return chamarApiSpa('/v1/movimentacoes/executar', {}, process.env, 90_000,
        { confirmacao: valor, autorizado: true });
    }
    throw new ErroConsulta('confirmacao_explicita_necessaria');
  });
}
