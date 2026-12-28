import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { once } from 'node:events';
import { chromium } from 'playwright-core';
import { criarApi } from '../src/api.mjs';
import { criarMovimentacoes } from '../src/movimentacoes.mjs';
import { criarAdaptadorMovimento } from '../src/movimentacao-ui.mjs';

const conta = '<button class="app-sidebar__user-trigger"><span class="user__name">Conta de teste</span></button>';
const codigoPassoTeste = 'STP9000095';
const registros = new Map([['45', { passo: 'Receber', responsavel: 'Conta de teste', definitivo: 'Não' }],
  ['46', { passo: 'Receber', responsavel: 'Conta de teste', definitivo: 'Não' }]]);
let envios = 0;
let falhaDepoisDeGravar = false;
const simulador = createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost');
  res.setHeader('Content-Type', 'text/html; charset=utf-8');
  if (url.pathname === '/workspace') return res.end(conta);
  if (url.pathname === '/move_procedures/search') {
    const termo = url.searchParams.get('q[sql_query]');
    if (!/^id in \([1-9]\d*(?:, [1-9]\d*)*\)$/.test(termo ?? '')) return res.writeHead(400).end();
    const ids = termo.match(/\d+/g);
    return res.end(ids.filter(id => registros.has(id)).map(id => {
      const item = registros.get(id);
      return `<tr data-url="/procedures/${id}"><td><input id="procedure-${id}" name="procedure_ids[]" type="checkbox" value="${id}"></td><td>${item.responsavel}</td><td>${item.passo}</td><td>${item.definitivo}</td></tr>`;
    }).join(''));
  }
  if (url.pathname === '/mover' && req.method === 'POST') {
    envios++;
    const partes = [];
    for await (const parte of req) partes.push(parte);
    const body = JSON.parse(Buffer.concat(partes).toString());
    assert.ok(body.ids.length);
    for (const id of body.ids) {
      const registro = registros.get(id);
      if (body.passo === '95') registro.passo = `${codigoPassoTeste} - Analisar`;
      if (body.responsavel === '23') registro.responsavel = 'Destino de teste';
      registro.definitivo = body.definitivo ? 'Sim' : 'Não';
    }
    return res.writeHead(falhaDepoisDeGravar ? 500 : 200).end('salvo');
  }
  if (url.pathname !== '/move_procedures') return res.writeHead(404).end();
  return res.end(conta + `
    <form action="/move_procedures/search" method="get"><label for="q_sql_query">Consulta SQL</label><input type="search" name="q[sql_query]" id="q_sql_query"><input type="submit" value="Pesquisar"></form>
    <table><thead><tr><th>Marcar</th><th>Responsável</th><th>Passo</th><th>Definitivo</th></tr></thead><tbody></tbody></table>
    <label>Mover para o Responsável:</label><select id="responsible_responsible_id"><option value=""></option><option value="23">Destino de teste</option></select>
    <label>Mover para o Passo:</label><select id="responsible_step_id"><option value=""></option><option value="95">Analisar</option></select>
    <label for="def">Definitivo</label><input type="checkbox" id="def"><button id="submit-move">Mover processos</button>
    <script>
      document.querySelector('form').onsubmit = async event => {
        event.preventDefault();
        document.querySelector('tbody').innerHTML = await (await fetch(event.target.action + '?' + new URLSearchParams(new FormData(event.target)))).text();
      };
      document.querySelector('#submit-move').onclick = () => fetch('/mover',{method:'POST',body:JSON.stringify({
        ids:[...document.querySelectorAll('tbody input:checked')].map(e=>e.value),
        passo:responsible_step_id.value,responsavel:responsible_responsible_id.value,definitivo:def.checked
      })});
    </script>`);
});
simulador.listen(0, '127.0.0.1');
await once(simulador, 'listening');
const origem = `http://127.0.0.1:${simulador.address().port}`;
const navegador = await chromium.launch({ channel: 'chrome', headless: true });
const sessao = await navegador.newContext();
const adapter = criarAdaptadorMovimento(sessao, async pedido => ({
  passo: pedido.passo_id && { id: '95', nome: 'Analisar', codigo: codigoPassoTeste },
  responsavel: pedido.responsavel_id && { id: '23', nome: 'Destino de teste' },
}), { origem, caminho: '' });
const token = 'token-ficticio-para-testar-movimentacao';
const api = criarApi({ movimentacoes: criarMovimentacoes(adapter) }, 'spa', token);
api.listen(0, '127.0.0.1');
await once(api, 'listening');
const base = `http://127.0.0.1:${api.address().port}/v1/movimentacoes/`;
async function chamar(acao, corpo, status = 200, autenticado = true) {
  const resposta = await fetch(base + acao, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...(autenticado && { Authorization: `Bearer ${token}` }) },
    body: JSON.stringify(corpo),
  });
  const json = await resposta.json();
  assert.equal(resposta.status, status, JSON.stringify(json));
  return json;
}

try {
  const pedido = { procedure_ids: ['46', '45', '46'], passo_id: '95', definitivo: true };
  await chamar('previa', pedido, 401, false);
  await chamar('previa', { ...pedido, procedure_ids: ['45) OR 1=1'] }, 400);
  await chamar('previa', { ...pedido, procedure_ids: ['45', '99'] }, 422);
  const previa = await chamar('previa', pedido);
  assert.equal(previa.status, 'aguardando_confirmacao');
  assert.deepEqual(previa.origem.map(item => item.id), ['45','46']);
  assert.equal(envios, 0);
  await chamar('executar', { confirmacao: previa.confirmacao }, 400);
  await chamar('executar', { confirmacao: previa.confirmacao, autorizado: true, passo_id: '99' }, 400);
  assert.equal(envios, 0);
  const movido = await chamar('executar', { confirmacao: previa.confirmacao, autorizado: true });
  assert.equal(movido.status, 'verificado');
  assert.deepEqual(movido.verificados, ['45','46']);
  await chamar('executar', { confirmacao: previa.confirmacao, autorizado: true }, 409);
  assert.equal(envios, 1);
  const repetida = await chamar('previa', pedido);
  assert.equal((await chamar('executar', { confirmacao: repetida.confirmacao, autorizado: true })).status, 'ja_no_destino');
  assert.equal(envios, 1);
  const antigo = await chamar('previa', { procedure_ids: ['45'], responsavel_id: '23' });
  registros.get('45').responsavel = 'Origem alterada';
  await chamar('executar', { confirmacao: antigo.confirmacao, autorizado: true }, 409);
  assert.equal(envios, 1);
  const atual = await chamar('previa', { procedure_ids: ['45'], responsavel_id: '23' });
  falhaDepoisDeGravar = true;
  const incerto = await chamar('executar', { confirmacao: atual.confirmacao, autorizado: true });
  assert.equal(incerto.status, 'resultado_incerto');
  assert.deepEqual(incerto.pendentes, ['45']);
  await chamar('executar', { confirmacao: atual.confirmacao, autorizado: true }, 409);
  assert.equal(envios, 2);
  console.log('Verificados: autenticação, validação do lote, prévia sem envio, confirmação explícita, envio único, releitura, divergência e falha incerta.');
} finally {
  await navegador.close();
  api.closeAllConnections();
  simulador.closeAllConnections();
  api.close();
  simulador.close();
}
