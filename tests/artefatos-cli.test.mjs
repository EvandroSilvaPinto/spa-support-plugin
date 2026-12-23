import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { promisify } from 'node:util';

const cli=fileURLToPath(new URL('../plugins/spa-support/tools/relatorio.mjs',import.meta.url));
const run=(...args)=>promisify(execFile)(process.execPath,[cli,...args]);
const fixture={titulo:'Relatório de teste',fonte:'Dados fictícios',ambiente:'https://spa.example.test',referencia:'2026-01-01'};
const data=async p=>JSON.parse((await readFile(p,'utf8')).match(/<script id="dados" type="application\/json">([\s\S]*?)<\/script>/)[1]);

test('CLI gera Origens sem gravar no SPA e preserva a ordem dos sete campos',async t=>{
  const work=await mkdtemp(join(tmpdir(),'spa-rel-'));
  t.after(()=>rm(work,{recursive:true,force:true}));
  const input=join(work,'dados.json'), output=join(work,'origens.html');
  const registros=[['Fluxo fictício','Observação','Variável Exemplo','Descrição','Sem redundância','7','Manter origem']];
  await writeFile(input,JSON.stringify({...fixture,registros}));
  await run(input,output,'--redundancia');
  assert.deepEqual((await data(output)).registros,registros);
  await assert.rejects(run(input,output),/colunas/i);
  assert.deepEqual((await data(output)).registros,registros);
});

test('CLI atualiza somente o relatório compatível, preservando o arquivo em caso de erro',async t=>{
  const work=await mkdtemp(join(tmpdir(),'spa-rel-'));
  t.after(()=>rm(work,{recursive:true,force:true}));
  const input=join(work,'dados.json'), output=join(work,'relatorio.html'), foreign=join(work,'outro.html');
  const saveInput=registros=>writeFile(input,JSON.stringify({...fixture,colunas:['ID'],registros,id_coluna:'ID',total_esperado:1}));
  await saveInput([['001']]);
  await run(input,output);
  await saveInput([['002']]);
  await assert.rejects(run(input,output),/EEXIST/);
  await run(input,output,'--atualizar');
  assert.deepEqual((await data(output)).registros,[['002']]);
  await saveInput([['inválido','coluna a mais']]);
  await assert.rejects(run(input,output,'--atualizar'),/colunas/i);
  assert.deepEqual((await data(output)).registros,[['002']]);
  await saveInput([['003']]);
  await writeFile(foreign,'<p>Outro documento</p>');
  await assert.rejects(run(input,foreign,'--atualizar'),/outro modelo/i);
  assert.equal(await readFile(foreign,'utf8'),'<p>Outro documento</p>');
});
