import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import test from 'node:test';
import {PGlite} from '@electric-sql/pglite';

test('SQL-base não tem recorte implícito; cópia conta só o fluxo e intervalo selecionados', async () => {
  const base = await readFile(new URL('../../../plugins/spa-support/skills/spa-banco-dados/references/base-processos.sql', import.meta.url), 'utf8');
  const db = new PGlite();
  try {
    await db.exec(`CREATE TABLE public.procedures(id bigint PRIMARY KEY, flow_id bigint, created_at timestamp);
      INSERT INTO public.procedures VALUES
        (1, 71, '2026-01-01 00:00:00'), (2, 71, '2026-01-01 11:00:00'),
        (3, 71, '2026-01-02 00:00:00'), (4, 72, '2026-01-01 00:00:00'),
        (5, 71, '2025-12-31 23:59:59');`);
    assert.equal((await db.query(base)).rows.length, 0);
    const scoped = base.replace('NULL::bigint AS fluxo_id','71::bigint AS fluxo_id')
      .replace('NULL::timestamp AS inicio', "TIMESTAMP '2026-01-01' AS inicio")
      .replace('NULL::timestamp AS fim_exclusivo', "TIMESTAMP '2026-01-02' AS fim_exclusivo");
    const {rows} = await db.query(scoped);
    assert.deepEqual(rows.map(r=>[Number(r.fluxo_id),Number(r.processos_criados)]), [[71,2]]);
    assert.equal((await db.query(scoped.replace("TIMESTAMP '2026-01-02'", "TIMESTAMP '2026-01-01'"))).rows.length, 0);
  } finally {
    await db.close();
  }
});
