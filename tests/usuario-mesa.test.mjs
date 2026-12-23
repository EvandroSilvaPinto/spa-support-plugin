import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const skill=name=>readFile(new URL(`../plugins/spa-support/skills/${name}/SKILL.md`,import.meta.url),'utf8');
const descricao=doc=>doc.match(/^description: (.+)$/m)[1];

test('entrar com um usuário usa a página The way',async()=>{
  const doc=await skill('spa-entrar-como');
  assert.match(descricao(doc),/entrar com|entrar como/i);
  assert.match(doc,/\/do_you_know_the_way/);
  assert.match(doc,/Gimme the way/);
  assert.match(doc,/confirmação explícita/i);
  assert.match(doc,/\.\.\/spa-mesa-de\/SKILL\.md/);
});
test('mesa ou caixa usa o seletor do usuário conectado, sem The way como alternativa',async()=>{
  const doc=await skill('spa-mesa-de');
  assert.match(descricao(doc),/mesa/i);
  assert.match(descricao(doc),/caixa/i);
  assert.match(doc,/Minha mesa/);
  assert.match(doc,/\/workspace/);
  assert.match(doc,/Não abra `\/do_you_know_the_way`/);
  assert.match(doc,/\.\.\/spa-entrar-como\/SKILL\.md/);
});
