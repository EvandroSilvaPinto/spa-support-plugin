import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { z } from 'zod';
import { consultar } from './catalogo.mjs';
import { prepararReplica } from './replica.mjs';
const modo=process.env.SPA_MCP_MODE??'ficticio';
if(!['replica','ficticio'].includes(modo)) throw new Error('Modo de consulta inválido.');
const buscar=modo==='replica'?prepararReplica():consultar;
const mcp = new McpServer({name:'spa-mcp-piloto',version:'0.1.0'});
mcp.registerTool('spa_consultar',{
  description:modo==='replica'?'Lê fluxo ou passo no escopo autorizado.':'Busca fluxo, passo ou pessoa em dados fictícios.',
  annotations:{readOnlyHint:true,destructiveHint:false,idempotentHint:true,openWorldHint:false},
  inputSchema:z.strictObject({
    tipo:z.enum(['fluxo','passo','pessoa']), por:z.enum(['id','codigo','nome','people','usuario_id']),
    valor:z.string().trim().min(1).max(100),
    fluxo_id:z.number().int().positive().optional(),
    campos:z.array(z.enum(['id','codigo','nome','fluxo_id','people','usuario_id'])).min(1).max(4).optional(),
    limite:z.number().int().min(1).max(10).optional(),
  }),
},async args=>{
  try { return {content:[{type:'text',text:JSON.stringify(await buscar(args))}]}; }
  catch(err) { const message=err.code?'Consulta indisponível na fonte configurada.':err.message; return {isError:true,content:[{type:'text',text:message}]}; }
});
await mcp.connect(new StdioServerTransport());
