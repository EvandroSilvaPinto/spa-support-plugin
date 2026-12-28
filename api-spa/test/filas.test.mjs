import test from 'node:test';
import assert from 'node:assert/strict';
import { criarFilaSpa } from '../src/fila-spa.mjs';
import { criarIndicePassos } from '../src/indice-passos.mjs';

test('fila limita o paralelismo, preserva a ordem e libera slots após falhas', async () => {
  const fila = criarFilaSpa({ concorrencia: 2, limiteEspera: 2, esperaMs: 1_000 });
  const primeira = Promise.withResolvers();
  const segunda = Promise.withResolvers();
  const iniciouTerceira = Promise.withResolvers();
  const iniciadas = [];
  const executar = (id, espera) => fila.executar(async () => {
    iniciadas.push(id);
    if (id === 3) iniciouTerceira.resolve();
    return espera;
  });
  const um = executar(1, primeira.promise);
  const dois = executar(2, segunda.promise);
  const tres = executar(3, 'terceira');
  const quatro = executar(4, 'quarta');
  const falha = assert.rejects(um, /leitura recusada/);
  await assert.rejects(executar(5, null), { status: 429, message: 'fila_spa_ocupada' });
  assert.deepEqual(iniciadas, [1, 2]);
  primeira.reject(new Error('leitura recusada'));
  await iniciouTerceira.promise;
  assert.deepEqual(iniciadas, [1, 2, 3]);
  segunda.resolve('segunda');
  await falha;
  assert.deepEqual(await Promise.all([dois, tres, quatro]), ['segunda', 'terceira', 'quarta']);
  assert.deepEqual(iniciadas, [1, 2, 3, 4]);
});

test('fila descarta espera vencida e rejeita pendências ao fechar', async () => {
  const fila = criarFilaSpa({ concorrencia: 1, limiteEspera: 1, esperaMs: 15 });
  const ativada = Promise.withResolvers();
  const atual = fila.executar(() => ativada.promise);
  let executou = false;
  const tarefa = () => { executou = true; };
  await assert.rejects(fila.executar(tarefa), { status: 429, message: 'fila_spa_expirada' });
  const pendente = assert.rejects(fila.executar(tarefa), { status: 503, message: 'sessao_spa_necessaria' });
  fila.fechar();
  ativada.resolve();
  await Promise.all([pendente, atual]);
  await assert.rejects(fila.executar(tarefa), { status: 503, message: 'sessao_spa_necessaria' });
  assert.equal(executou, false);
});

test('buscas globais simultâneas compartilham catálogo e leitura dos fluxos', async () => {
  const liberarCatalogo = Promise.withResolvers();
  const passos = new Map([
    ['11', { id: '11', nome: 'Revisar', fluxo_id: '1' }],
    ['22', { id: '22', nome: 'Encaminhar', fluxo_id: '2' }],
  ]);
  const fluxosLidos = [];
  let catalogos = 0;
  const buscar = criarIndicePassos({
    listarFluxos: async () => {
      catalogos++;
      await liberarCatalogo.promise;
      return { ids: ['1', '2'], parcial: false };
    },
    carregarPassos: async id => {
      fluxosLidos.push(id);
      return { itens: [passos.get(id.repeat(2))], parcial: false };
    },
    consultarPasso: async id => passos.get(id),
    normalizar: nome => nome.toLowerCase(),
  });
  const resultados = [buscar({ nome: 'Revisar' }), buscar({ nome: 'Encaminhar' })];
  liberarCatalogo.resolve();
  assert.deepEqual(await Promise.all(resultados), [{ itens: [passos.get('11')] }, { itens: [passos.get('22')] }]);
  assert.equal(catalogos, 1);
  assert.deepEqual(fluxosLidos, ['1', '2']);
  await buscar({ nome: 'Revisar' });
  assert.equal(catalogos, 2);
  assert.deepEqual(fluxosLidos, ['1', '2']);
});
