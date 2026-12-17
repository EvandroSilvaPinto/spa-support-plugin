import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';

const aceitas=new Set(['consultar','mover_processos','responsavel_original','editar_fluxo','armazenar']);
const scalar = x => x===null||typeof x==='string'||typeof x==='boolean'||Number.isFinite(x);
function projection(value){
  if(!value||Object.getPrototypeOf(value)!==Object.prototype)
    throw new Error('Informe valores atuais e propostos como objetos.');
  const fields=Object.entries(value);
  if(fields.length>20||fields.some(([k,v])=>!k.length||k.length>60||!scalar(v)||String(v).length>300))
    throw new Error('Campos fora do formato de conferência.');
  return Object.fromEntries(fields.sort(([a],[b])=>a.localeCompare(b)));
}
export function resolverLote({operacao,ambiente,itens,historico=[],plano_id}) {
  if(!aceitas.has(operacao)) throw new Error('Operação fora do escopo.');
  const url=new URL(ambiente);
  if(url.protocol!=='https:'||url.username||url.password||url.pathname!=='/'||url.search||url.hash)
    throw new Error('O ambiente exige a origem HTTPS confirmada.');
  if(!Array.isArray(itens)||!itens.length||itens.length>200)
    throw new Error('Informe de 1 a 200 itens.');
  const ids=new Set();
  const lista=itens.map(({id,antes,depois})=>{
    if(!Number.isSafeInteger(id)||id<1||ids.has(id)) throw new Error('ID inválido ou duplicado.');
    ids.add(id);
    return {id,antes:projection(antes),depois:projection(depois)};
  });
  const digest=createHash('sha256').update(JSON.stringify({operacao,ambiente:url.origin,lista})).digest('hex');
  if(historico.length && plano_id!==digest) throw new Error('Reconcile: o histórico não pertence a este plano.');
  const verificados=new Set();
  for(const {id,status} of historico){
    if(!ids.has(id)||verificados.has(id)) throw new Error('Histórico não corresponde ao lote.');
    if(status!=='verificado') throw new Error('Reconcile no SPA o resultado antes de retomar.');
    verificados.add(id);
  }
  return {modo:'preflight',plano_id:digest,operacao,ambiente:url.origin,total:lista.length,
    verificados:verificados.size,pendentes:lista.filter(x=>!verificados.has(x.id))};
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
  try{console.log(JSON.stringify(resolverLote(JSON.parse(await readFile(process.argv[2],'utf8')))));}
  catch(e){console.error(e.message);process.exitCode=1;}
}
