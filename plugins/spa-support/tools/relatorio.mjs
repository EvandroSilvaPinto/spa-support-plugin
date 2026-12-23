import {readFile,writeFile,rename,rm} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
import {extname} from 'node:path';
import {crc32} from 'node:zlib';
import {randomUUID} from 'node:crypto';

const dataBlock=/(<script id="dados" type="application\/json">)[\s\S]*?(<\/script>)/g;
const templates={principal:'./relatorio.html',redundancia:'../skills/spa-redundancia-atributo/assets/referencias-por-fluxo.html'};
const template= async variant=>readFile(new URL(templates[variant],import.meta.url),'utf8');
const clean=(text)=>text.replace(dataBlock,'$1{}$2');
const manifest={timeZone:'America/Cuiaba',runtimeVersion:'V8',webapp:{access:'MYSELF',executeAs:'USER_DEPLOYING'}};
const code=`function doGet() {
  const page = HtmlService.createHtmlOutputFromFile('BI');
  const url = ScriptApp.getService().getUrl();
  if (url) page.setContent(page.getContent().replace('href="#relatorio-publicado"', () =>
    'href="' + url.replace(/&/g,'&amp;').replace(/"/g,'&quot;') + '"'));
  return page.setTitle('BI de relatórios do SPA').addMetaTag('viewport','width=device-width, initial-scale=1');
}
`;
function dados(raw,variant,hosted){
  const {titulo,fonte,referencia,ambiente,orgao='',cobertura='',criterios={},colunas=[],filtros=[],tipos={},registros=[],links=[],secoes,id_coluna,total_esperado}=raw;
  if(![fonte,referencia,ambiente].every(x=>typeof x==='string'&&x.trim()))
    throw new Error('Informe fonte, referência e ambiente.');
  const url=new URL(ambiente);
  if(!['https:','http:'].includes(url.protocol)||url.username||url.password) throw new Error('Origem inválida.');
  if(variant==='redundancia'){
    if(!Array.isArray(registros)||registros.some(r=>!Array.isArray(r)||r.length!==7||r.some(c=>typeof c!=='string')||
        (r[5]&&!/^\d+$/.test(r[5])))) throw new Error('Cada origem precisa de sete campos de texto.');
    return {fonte,referencia,ambiente:url.origin,orgao,cobertura,registros};
  }
  if(typeof titulo!=='string'||!titulo.trim()) throw new Error('Informe o título.');
  if(!Array.isArray(colunas)||colunas.some(c=>typeof c!=='string'||!c.trim())||new Set(colunas).size!==colunas.length||
     !Array.isArray(registros)||registros.some(r=>!Array.isArray(r)||r.length!==colunas.length||
       r.some(v=>v!==null&&typeof v!=='string'&&typeof v!=='boolean'&&!Number.isFinite(v)))) {
    throw new Error('Registros incompatíveis com as colunas.');
  }
  if(secoes!==undefined && (!Array.isArray(secoes)||registros.length||secoes.some(s=>!s||typeof s.title!=='string'||typeof s.text!=='string')))
    throw new Error('Use seções de texto ou registros tabulares, não ambos.');
  if(!Array.isArray(filtros)||filtros.some(c=>!colunas.includes(c))||
     (id_coluna!==undefined&&!colunas.includes(id_coluna))) throw new Error('Filtro ou identificador fora das colunas.');
  const rows=registros.map(r=>r.map(v=>v===null?'':String(v)));
  const distinct=id_coluna?new Set(rows.map(r=>r[colunas.indexOf(id_coluna)].trim()).filter(Boolean)).size:rows.length;
  const notes=[];
  if(id_coluna&&distinct!==rows.length) notes.push('Há identificadores vazios ou repetidos; confira a cobertura.');
  if(total_esperado!==undefined&&total_esperado!==distinct) notes.push('A contagem difere do total esperado.');
  if(total_esperado===undefined&&secoes===undefined) notes.push('Total da fonte não conferido.');
  const safeLinks=rows.map((r,i)=>r.map((_,j)=>{
    const href=links?.[i]?.[j]?.[0]; if(typeof href!=='string')return [];
    try {const target=new URL(href,url.origin);return target.origin===url.origin?[target.href]:[];}catch{return [];}
  }));
  return {titulo,fonte,referencia,ambiente:url.origin,orgao,cobertura,criterios,colunas,filtros,tipos,
    registros:rows,links:safeLinks,secoes,conferencia:{distinct,notes,partial:notes.length>0},appsScript:hosted};
}
export async function gerarArquivos(raw,mode='html'){
  if(!['html','apps_script','redundancia'].includes(mode)) throw new Error('Formato desconhecido.');
  const variant=mode==='redundancia'?'redundancia':'principal';
  const skeleton=await template(variant);
  const matches=[...skeleton.matchAll(dataBlock)];
  if(matches.length!==1) throw new Error('Modelo de relatório inválido.');
  const payload=JSON.stringify(dados(raw,variant,mode==='apps_script')).replaceAll('<','\\u003c');
  const html=skeleton.replace(dataBlock,(_,a,b)=>a+payload+b);
  if(mode==='apps_script') return {'BI.html':html,'Code.gs':code,'appsscript.json':JSON.stringify(manifest,null,2)+'\n'};
  return {'Relatorio.html':html};
}
export function zipStore(files){
  const bodies=[],directory=[];let start=0;
  for(const [name,text] of Object.entries(files)){
    const n=Buffer.from(name), b=Buffer.from(text);
    const crc=crc32(b), local=Buffer.alloc(30), entry=Buffer.alloc(46);
    local.writeUInt32LE(0x04034b50);local.writeUInt16LE(20,4);local.writeUInt16LE(33,12);local.writeUInt32LE(crc,14);
    local.writeUInt32LE(b.length,18);local.writeUInt32LE(b.length,22);local.writeUInt16LE(n.length,26);
    entry.writeUInt32LE(0x02014b50);entry.writeUInt16LE(20,4);entry.writeUInt16LE(20,6);entry.writeUInt16LE(33,14);
    entry.writeUInt32LE(crc,16);entry.writeUInt32LE(b.length,20);entry.writeUInt32LE(b.length,24);
    entry.writeUInt16LE(n.length,28);entry.writeUInt32LE(start,42);
    bodies.push(local,n,b);directory.push(entry,n);start+=local.length+n.length+b.length;
  }
  const dir=Buffer.concat(directory),end=Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50);end.writeUInt16LE(directory.length/2,8);end.writeUInt16LE(directory.length/2,10);
  end.writeUInt32LE(dir.length,12);end.writeUInt32LE(start,16);
  return Buffer.concat([...bodies,dir,end]);
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
  try{
    const [input,output,flag]=process.argv.slice(2);
    if(!input||!output) throw new Error('Uso: node relatorio.mjs dados.json relatório.html|.zip [--atualizar|--redundancia]');
    const ext=extname(output).toLowerCase();
    if(!['.zip','.html'].includes(ext)||![undefined,'--atualizar','--redundancia'].includes(flag)||(ext==='.zip'&&flag))
      throw new Error('Use .html para atualização ou redundância e .zip para publicar após revisão.');
    const mode=ext==='.zip'?'apps_script':flag==='--redundancia'?'redundancia':'html';
    const files=await gerarArquivos(JSON.parse(await readFile(input,'utf8')),mode);
    const content=mode==='apps_script'?zipStore(files):files['Relatorio.html'];
    if(flag==='--atualizar'){
      if(clean(await readFile(output,'utf8'))!==clean(await template('principal'))) throw new Error('Arquivo existente usa outro modelo.');
      const temp=output+'.'+randomUUID()+'.tmp';
      try {await writeFile(temp,content,{flag:'wx'});await rename(temp,output);}
      finally {await rm(temp,{force:true});}
    }else await writeFile(output,content,{flag:'wx'});
  }catch(e){console.error(e.message);process.exitCode=1;}
}
