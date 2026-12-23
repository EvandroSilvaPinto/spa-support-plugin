// Dados de teste. Nenhum registro real do SPA.
const rows = {
  fluxo: [{id:11,codigo:('FLU'+String(11).padStart(6,'0')),nome:'Fluxo de teste'}],
  passo: [
    {id:7,codigo:('STP'+String(7).padStart(6,'0')),nome:'Inicial de teste',fluxo_id:11},
    {id:8,codigo:('STP'+String(8).padStart(6,'0')),nome:'Inicial alternativo',fluxo_id:12},
  ],
  pessoa: [{people:31,usuario_id:41,nome:'Pessoa Fictícia'}],
};
const fields = {
  fluxo: ['id','codigo','nome'],
  passo: ['id','codigo','nome','fluxo_id'],
  pessoa: ['people','usuario_id','nome'],
};
const fold = (s) => s.normalize('NFD').replace(/\p{M}/gu,'').trim().toLowerCase();

export function consultar({tipo,por,valor,fluxo_id,campos,limite=5}) {
  if (!fields[tipo].includes(por) || (fluxo_id!==undefined && tipo!=='passo') ||
      (campos && (new Set(campos).size!==campos.length || campos.some(k=>!fields[tipo].includes(k))))) {
    throw new Error('Filtro ou campo incompatível com o tipo de consulta.');
  }
  const needle = fold(valor);
  if (!needle) throw new Error('Informe um valor.');
  const normCode = (v) => {
    const m = /^(flu|stp)?([0-9]{1,12})$/.exec(v);
    if (!m) return null;
    return (m[1] ?? (tipo==='passo'?'stp':'flu'))+String(Number(m[2]));
  };
  if (por==='codigo' && !normCode(needle)) throw new Error('Informe código FLU ou STP válido.');
  if (['id','people','usuario_id'].includes(por) && !/^\d{1,12}$/.test(needle))
    throw new Error('Informe um ID numérico.');
  const hits=rows[tipo].filter(r=>{
    if (fluxo_id!==undefined && r.fluxo_id!==fluxo_id) return false;
    if (por==='nome') return fold(r.nome).includes(needle);
    if (por==='codigo') return normCode(fold(r.codigo))===normCode(needle);
    return r[por]===Number(needle);
  });
  if (por==='nome') hits.sort((a,b)=>Number(fold(b.nome)===needle)-Number(fold(a.nome)===needle));
  return {
    fonte:'ficticia',
    status:hits.length?'ok':'nao_encontrado',
    itens:hits.slice(0,limite).map(r=>Object.fromEntries((campos??fields[tipo]).map(k=>[k,r[k]]))),
    mais:hits.length>limite,
  };
}
