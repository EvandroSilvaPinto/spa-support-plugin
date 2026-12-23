import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir,access} from 'node:fs/promises';
import {resolverLote} from '../plugins/spa-support/tools/lote.mjs';
import {gerarArquivos} from '../plugins/spa-support/tools/relatorio.mjs';
const plugin=new URL('../plugins/spa-support/',import.meta.url);
test('a distribuição não inclui código, hooks ou dependências do robô',async()=>{
  for(const path of ['hooks.json','spa_robo.py','requirements-robo.txt','robo']){
    await assert.rejects(access(new URL(path,plugin)),{code:'ENOENT'});
  }
  for(const path of await readdir(new URL('skills/',plugin))){
    const doc=await readFile(new URL(`skills/${path}/SKILL.md`,plugin),'utf8');
    assert.doesNotMatch(doc,/spa_robo\.py|orientacao --rotina|robo\.installation/);
  }
});
test('lote projeta campos, separa pendentes e bloqueia resultado incerto',()=>{
  const itens=[{id:7,antes:{passo:1},depois:{passo:2}},{id:8,antes:{passo:1},depois:{passo:2}}];
  const dados={operacao:'mover_processos',ambiente:'https://spa.example.test',itens};
  const {plano_id,pendentes}=resolverLote(dados);
  assert.equal(pendentes.length,2);
  assert.equal(resolverLote({...dados,plano_id,historico:[{id:7,status:'verificado'}]}).pendentes.length,1);
  assert.throws(()=>resolverLote({...dados,plano_id,historico:[{id:7,status:'incerto'}]}),/reconcile/i);
  assert.throws(()=>resolverLote({...dados,itens:[itens[0],itens[0]]}),/duplicado/i);
  assert.throws(()=>resolverLote({...dados,operacao:'script_livre'}),/operação/i);
  assert.throws(()=>resolverLote({...dados,ambiente:'https://outro.example.test',plano_id,historico:[{id:7,status:'verificado'}]}),/histórico/i);
});
test('relatório preserva campos, escapa dados e gera pacote Apps Script privado',async()=>{
  const config={titulo:'Teste',ambiente:'https://spa.example.test',fonte:'Amostra',referencia:'2026-12-17',colunas:['Nome'],registros:[['</script><b>x</b>']]};
  const html=(await gerarArquivos(config,'html'))['Relatorio.html'];
  assert.match(html,/\\u003c\/script/);
  const gas=await gerarArquivos(config,'apps_script');
  assert.deepEqual(Object.keys(gas).sort(),['BI.html','Code.gs','appsscript.json']);
  assert.equal(JSON.parse(gas['appsscript.json']).webapp.access,'MYSELF');
  await assert.rejects(gerarArquivos({...config,registros:[[]]},'html'),/colunas/i);
});
