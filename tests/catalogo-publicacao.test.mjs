import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
const root=new URL('../',import.meta.url);
test('README apresenta em uma lista única todas as skills instaláveis',async()=>{
  const readme=await readFile(new URL('README.md',root),'utf8');
  const section=readme.match(/^## Catálogo de skills\s*\n([\s\S]*?)(?=^## |^Para achar fluxos)/m)?.[1];
  assert.ok(section);
  const entries=section.trim().split('\n');
  for(const line of entries) assert.match(line,/^- \[`spa-[a-z-]+`\]\(plugins\/spa-support\/skills\/spa-[a-z-]+\/SKILL.md\)\s+—\s+\S/);
  const folders=(await readdir(new URL('plugins/spa-support/skills/',root),{withFileTypes:true})).filter(e=>e.isDirectory()).map(e=>e.name).sort();
  const names=[];
  for(const line of entries){
    const [,label,path]=line.match(/\[`([^\x60]+)`\]\(([^)]+)\)/);
    await readFile(new URL(path,root),'utf8');
    assert.equal(path,`plugins/spa-support/skills/${label}/SKILL.md`);
    names.push(label);
  }
  assert.deepEqual(names.sort(),folders);
});
