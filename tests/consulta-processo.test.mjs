import assert from 'node:assert/strict';
import { once } from 'node:events';
import { createServer } from 'node:http';
import { test } from 'node:test';
import { consultarProcesso } from '../plugins/spa-support/tools/consultar-processo.mjs';

test('consulta local preserva o identificador e recusa resultados fora do contrato do SPA', async t => {
  const token = 'token-ficticio-de-consulta-local-0001';
  const id = '12345';
  const numero = '000001/2000';
  const urlFicha = `https://spa.pge.mt.gov.br/procedures/${id}`;
  let modo = 'spa';
  let recebida;
  const servidor = createServer((req, res) => {
    recebida = { url: req.url, metodo: req.method, credencial: req.headers.authorization };
    if (modo === 'redirect') {
      res.writeHead(302, { Location: '/outra-rota' }).end();
      return;
    }
    if (modo === 'sessao') {
      res.writeHead(503).end();
      return;
    }
    const processo = { id, numero, url: urlFicha, campoExtra: 'omitido' };
    res.end(JSON.stringify({ fonte: modo, processo }));
  }).listen(0, '127.0.0.1');
  t.after(() => {
    servidor.closeAllConnections();
    return new Promise(resolve => servidor.close(resolve));
  });
  await once(servidor, 'listening');
  const env = { SPA_API_TOKEN: token, SPA_PORTA: String(servidor.address().port) };

  assert.deepEqual(await consultarProcesso('numero', numero, env), {
    fonte: 'spa',
    processo: { id, numero, url: urlFicha },
  });
  assert.deepEqual(recebida, {
    url: '/v1/processos?numero=000001%2F2000', metodo: 'GET', credencial: `Bearer ${token}`,
  });
  assert.equal((await consultarProcesso('id', id, env)).processo.id, id);
  await assert.rejects(consultarProcesso('id', '99999', env), { message: 'resposta_invalida' });
  await assert.rejects(consultarProcesso('id', '../12345', env), { message: 'consulta_invalida' });

  modo = 'demonstracao';
  await assert.rejects(consultarProcesso('id', id, env), { message: 'resposta_invalida' });
  modo = 'sessao';
  await assert.rejects(consultarProcesso('id', id, env), { message: 'sessao_spa_necessaria', status: 503 });
  modo = 'redirect';
  await assert.rejects(consultarProcesso('id', id, env), { message: 'api_local_indisponivel' });
  assert.equal(recebida.url, '/v1/processos?id=12345');
});
