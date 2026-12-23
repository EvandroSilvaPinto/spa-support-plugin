import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import assert from 'node:assert/strict';
for(const entity of ['fluxo','passo']){
  for(const mode of ['id','nome']){
    const name=`spa-${entity}-por-${mode}`;
    test(name+' preserva fonte e não invoca o robô', async()=>{
      const text=await readFile(new URL(`../plugins/spa-support/skills/${name}/SKILL.md`,import.meta.url),'utf8');
      assert.match(text,/spa_consultar/);
      assert.doesNotMatch(text,/spa_robo\.py|orientacao --rotina/);
      assert.match(text,/sessão autenticada/);
      assert.match(text,/fictíci/);
      assert.ok(text.length<1500);
    });
  }
}
