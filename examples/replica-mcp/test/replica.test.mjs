import test from 'node:test';
import assert from 'node:assert/strict';
import { PGlite } from '@electric-sql/pglite';
import { criarConsultorReplica, consultaFixa } from '../replica.mjs';

test('SQL real respeita fluxo permitido, busca literal e projeta só o solicitado',async()=>{
  const db=new PGlite();
  try {
    await db.exec(`create table flows(id bigint, code text, name text);
    create table steps(id bigint, code text, name text, flow_id bigint);
    insert into flows values (11,'${'FLU'+String(11).padStart(6,'0')}','Orientação'),(12,'${'FLU'+String(12).padStart(6,'0')}','Privado');
    insert into steps values (7,'${'STP'+String(7).padStart(6,'0')}','Análise',11),(8,'${'STP'+String(8).padStart(6,'0')}','Análise',12),
      (9,'${'STP'+String(9).padStart(6,'0')}','Análise 10%',11);`);
    const query=async a=>{ const {sql,params}=consultaFixa(a,[11]); return (await db.query(sql,params)).rows; };
    assert.deepEqual(await query({tipo:'fluxo',por:'codigo',valor:'FLU11'}),[{id:11,codigo:('FLU'+String(11).padStart(6,'0')),nome:'Orientação'}]);
    assert.deepEqual(await query({tipo:'passo',por:'nome',valor:'analise',campos:['id','fluxo_id']}),[{id:7,fluxo_id:11},{id:9,fluxo_id:11}]);
    assert.deepEqual(await query({tipo:'passo',por:'nome',valor:'10%',campos:['id']}),[{id:9}]);
    assert.deepEqual(await query({tipo:'passo',por:'nome',valor:'analise',fluxo_id:12}),[]);
    assert.throws(()=>consultaFixa({tipo:'pessoa',por:'nome',valor:'Maria'},[11]),/escopo/);
    assert.throws(()=>consultaFixa({tipo:'passo',por:'id',valor:'7',campos:['secreto']},[11]),/Campo/);
  } finally {await db.close();}
});
test('não consulta tabelas se o servidor real declara que não é réplica',async()=>{
  const db=new PGlite();
  try {
    const run=criarConsultorReplica({connect:async()=>({query:(...a)=>db.query(...a),release(){}})},[11]);
    await assert.rejects(run({tipo:'fluxo',por:'id',valor:'11'}),/réplica/);
  } finally { await db.close(); }
});
