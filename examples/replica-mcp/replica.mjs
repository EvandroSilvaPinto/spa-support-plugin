import pg from 'pg';

const config = {
  fluxo:{table:'public.flows',keys:['id','codigo','nome'],scope:'id'},
  passo:{table:'public.steps',keys:['id','codigo','nome','fluxo_id'],scope:'flow_id'},
};
const cols={id:'id',codigo:'code',nome:'name',fluxo_id:'flow_id'};
const normalizeSql = "translate(lower(name),'áàâãäéèêëíìîïóòôõöúùûüç','aaaaaeeeeiiiiooooouuuuc')";
const fold=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().trim();

function escopo(flows){
  if(!Array.isArray(flows)||flows.length===0||flows.length>1000||
     flows.some(x=>!Number.isSafeInteger(x)||x<1))
    throw new Error('Configure o escopo de fluxos previamente autorizado.');
  return [...new Set(flows)];
}

export function consultaFixa({tipo,por,valor,campos,fluxo_id,limite=5},flows) {
  const cfg=Object.hasOwn(config,tipo)?config[tipo]:null;
  if (!cfg) throw new Error('Consulta fora do escopo da réplica.');
  if (!['id','codigo','nome'].includes(por)) throw new Error('Filtro inválido.');
  if (typeof valor!=='string'||!valor.trim()||valor.length>100) throw new Error('Valor inválido.');
  if (!Number.isInteger(limite)||limite<1||limite>10) throw new Error('Limite inválido.');
  if (fluxo_id!==undefined&&(tipo!=='passo'||!Number.isSafeInteger(fluxo_id)||fluxo_id<1))
    throw new Error('Filtro de fluxo inválido.');
  const fields=campos??cfg.keys;
  if(!Array.isArray(fields)||!fields.length||new Set(fields).size!==fields.length||fields.some(f=>!cfg.keys.includes(f)))
    throw new Error('Campo fora do contrato.');
  const params=[escopo(flows)];
  const where=[cfg.scope+" = ANY($1::bigint[])"];
  let rank='';
  if(por==='id'){
    if(!/^\d{1,12}$/.test(valor.trim())||Number(valor)<1) throw new Error('Informe ID válido.');
    params.push(Number(valor));where.push('id = $2::bigint');
  } else if (por==='codigo') {
    const prefix=tipo==='passo'?'STP':'FLU';
    const m=/^(FLU|STP)?(\d{1,12})$/i.exec(valor.trim());
    if(!m||(m[1]&&m[1].toUpperCase()!==prefix)||Number(m[2])<1) throw new Error('Código fora do tipo.');
    const n=String(Number(m[2]));
    params.push([...new Set([prefix+n.padStart(6,'0'),prefix+n,valor.trim().toUpperCase()])]);
    where.push('upper(code) = ANY($2::text[])');
  } else {
    const name=fold(valor);
    if(name.length<2) throw new Error('Informe pelo menos dois caracteres do nome.');
    params.push(name);where.push('strpos('+normalizeSql+', $2::text) > 0');
    rank='CASE WHEN '+normalizeSql+' = $2::text THEN 0 ELSE 1 END, ';
  }
  if(fluxo_id!==undefined){params.push(fluxo_id);where.push('flow_id = $'+params.length+'::bigint');}
  params.push(limite+1);
  const sql='SELECT '+fields.map(f=>cols[f]+' AS '+f).join(', ')+' FROM '+cfg.table+
    ' WHERE '+where.join(' AND ')+' ORDER BY '+rank+'id LIMIT $'+params.length+'::integer';
  return {sql,params};
}

export function criarConsultorReplica(pool,flows){
  const permitidos=escopo(flows);
  return async function executar(args){
    const {sql,params}=consultaFixa(args,permitidos);
    const conn=await pool.connect();
    let destroy=false;
    try {
      await conn.query('BEGIN READ ONLY');
      const state=await conn.query("SELECT pg_is_in_recovery() AS replica, current_setting('transaction_read_only') AS ro, NOT (rolsuper OR rolbypassrls OR rolreplication OR rolcreaterole OR rolcreatedb) AS role_limitada FROM pg_catalog.pg_roles WHERE rolname=current_user");
      const s=state.rows[0];
      if(s?.replica!==true||s?.ro!=='on'||s?.role_limitada!==true) throw new Error('Fonte rejeitada: use uma réplica com papel de leitura restrito.');
      await conn.query("SET LOCAL statement_timeout = '3000ms'");
      const {rows}=await conn.query(sql,params);
      const limite=args.limite??5;
      const itens=rows.slice(0,limite).map(row=>{
        for(const k of ['id','fluxo_id']) {
          if(Object.hasOwn(row,k)){
            const n=Number(row[k]);if(!Number.isSafeInteger(n)||n<=0) throw new Error('Identificador incompatível com o contrato.');
            row[k]=n;
          }
        }
        return row;
      });
      return {fonte:'replica_producao',status:itens.length?'ok':'nao_encontrado',itens,mais:rows.length>limite};
    } finally {
      try {await conn.query('ROLLBACK');} catch {destroy=true;}
      conn.release(destroy);
    }
  };
}

export function prepararReplica(env=process.env){
  const flowText=env.SPA_MCP_FLOW_IDS??'';
  if(!/^\d+(,\d+)*$/.test(flowText)) throw new Error('Configure SPA_MCP_FLOW_IDS com IDs autorizados.');
  const flows=escopo(flowText.split(',').map(Number));
  let target;
  try {target=new URL(env.SPA_REPLICA_DSN);} catch {throw new Error('Configure a conexão autorizada da réplica localmente.');}
  if(!['postgres:','postgresql:'].includes(target.protocol)||!target.hostname||target.search||target.hash||!target.username||target.pathname.length<2)
    throw new Error('DSN da réplica inválida. Não use parâmetros na URI.');
  const pool=new pg.Pool({connectionString:target.toString(),ssl:{rejectUnauthorized:true},max:2,
    connectionTimeoutMillis:3000,query_timeout:5000,idleTimeoutMillis:10000});
  pool.on('error',()=>{});
  return criarConsultorReplica(pool,flows);
}
