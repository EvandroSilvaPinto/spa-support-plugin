import test from 'node:test';
import assert from 'node:assert/strict';
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
import { fileURLToPath } from 'node:url';

const script = fileURLToPath(new URL('../server.mjs', import.meta.url));
async function run(fn) {
  const client = new Client({name:'test',version:'1.0.0'});
  await client.connect(new StdioClientTransport({command:process.execPath,args:[script]}));
  try { return await fn(client); } finally { await client.close(); }
}
test('MCP anuncia só a ferramenta de leitura e preserva os campos do resultado', () => run(async client => {
  const {tools}=await client.listTools();
  assert.deepEqual(tools.map(x=>x.name), ['spa_consultar']);
  assert.equal(tools[0].annotations.readOnlyHint,true);
  const lookup=async (args)=> JSON.parse((await client.callTool({name:'spa_consultar',arguments:args})).content[0].text);
  assert.deepEqual((await lookup({tipo:'fluxo',por:'codigo',valor:'FLU11'})).itens,[{id:11,codigo:('FLU'+String(11).padStart(6,'0')),nome:'Fluxo de teste'}]);
  assert.deepEqual((await lookup({tipo:'passo',por:'nome',valor:'inicial',fluxo_id:11,campos:['codigo','fluxo_id']})).itens,[{codigo:('STP'+String(7).padStart(6,'0')),fluxo_id:11}]);
  const person = {people:31,usuario_id:41,nome:'Pessoa Fictícia'};
  assert.deepEqual((await lookup({tipo:'pessoa',por:'usuario_id',valor:'41'})).itens,[person]);
  assert.deepEqual((await lookup({tipo:'pessoa',por:'people',valor:'31'})).itens,[person]);
  assert.equal((await lookup({tipo:'pessoa',por:'nome',valor:'ficticia',limite:1})).itens[0].people,31);
  assert.equal((await lookup({tipo:'fluxo',por:'id',valor:'99'})).status,'nao_encontrado');
  assert.equal((await lookup({tipo:'passo',por:'nome',valor:'inicial',limite:1})).mais,true);
  const invalid=await client.callTool({name:'spa_consultar',arguments:{tipo:'pessoa',por:'people',valor:'31',acao:'editar'}});
  assert.equal(invalid.isError,true);
  const wrongField=await client.callTool({name:'spa_consultar',arguments:{tipo:'pessoa',por:'id',valor:'31'}});
  assert.equal(wrongField.isError,true);
}));
