import { criarApi } from './api.mjs';
import { carregarCatalogo } from './catalogo.mjs';

async function iniciar() {
  const modo = process.argv[2];
  if (![undefined, '--demo', '--spa'].includes(modo) || process.argv.length > 3) {
    throw new Error('Uso: node src/servidor.mjs [--demo | --spa]');
  }

  const porta = Number(process.env.SPA_PORTA ?? 8787);
  if (!Number.isInteger(porta) || porta < 1 || porta > 65535) {
    throw new Error('SPA_PORTA deve ser um inteiro entre 1 e 65535.');
  }

  const fonte = { '--demo': 'demonstracao', '--spa': 'spa' }[modo] ?? 'arquivo_local';
  const token = fonte === 'spa' ? process.env.SPA_API_TOKEN : undefined;
  let processos;
  if (fonte === 'spa') {
    if (!token || !/^[A-Za-z0-9._~+/=-]{32,}$/.test(token)) {
      throw new Error('Defina SPA_API_TOKEN com pelo menos 32 caracteres válidos para um token HTTP.');
    }
    const { abrirFonteSpa } = await import('./spa.mjs');
    processos = await abrirFonteSpa();
  } else {
    const arquivo = fonte === 'demonstracao'
      ? new URL('../processos.demo.json', import.meta.url)
      : process.env.SPA_PROCESSOS_JSON;
    if (!arquivo) throw new Error('Informe SPA_PROCESSOS_JSON ou inicie com --demo ou --spa.');
    processos = await carregarCatalogo(arquivo);
  }

  const servidor = criarApi(processos, fonte, token);
  processos.aoFechar?.(() => servidor.close());
  const interromper = () => {
    servidor.close();
    processos.fechar?.().catch(() => {});
  };
  process.once('SIGINT', interromper);
  process.once('SIGTERM', interromper);
  servidor.on('error', async (erro) => {
    console.error(`Falha no servidor: ${erro.code ?? erro.message}`);
    process.exitCode = 1;
    await processos.fechar?.().catch(() => {});
  });
  servidor.listen(porta, '127.0.0.1', () => {
    console.log(`API do SPA em http://127.0.0.1:${porta}`);
  });
}

iniciar().catch((erro) => {
  console.error(`Falha ao iniciar a API: ${erro.code ?? erro.message}`);
  process.exitCode = 1;
});
