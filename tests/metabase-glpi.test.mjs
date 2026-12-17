import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import test from 'node:test';

const file = (path) => readFile(new URL('../plugins/spa-support/skills/' + path, import.meta.url), 'utf8');

test('consulta e dashboard partem de base comum e registram as versões no Metabase', async () => {
  const [bank,dashboard,workflow] = await Promise.all([
    file('spa-banco-dados/SKILL.md'),
    file('spa-dashboard/SKILL.md'),
    file('spa-banco-dados/references/metabase.md'),
  ]);
  assert.match(bank,/somente leitura/i);
  assert.match(dashboard,/BASE v01/);
  assert.match(workflow,/mesmo recorte/i);
  assert.match(workflow,/filtros.*JOINs/i);
  assert.match(workflow,/decisão.*publicação/i);
});

test('GLPI oferece preparação sem envio e exige confirmação da gravação', async () => {
  const skill = await file('spa-chamado-glpi/SKILL.md');
  assert.match(skill,/chamado original/i);
  assert.match(skill,/confirmação explícita/i);
  assert.match(skill,/sem enviar/i);
  assert.match(skill,/não duplique/i);
});
