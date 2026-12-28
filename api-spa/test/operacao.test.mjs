import test from 'node:test';
import assert from 'node:assert/strict';
import { once } from 'node:events';
import { criarApi } from '../src/api.mjs';
import { criarConsultasOperacao, lerAtributosPasso, lerSessao } from '../src/consultas-operacao.mjs';
import { listarPassos } from '../src/fluxos-passos.mjs';
import { lerDocumento } from '../src/html.mjs';
import { criarConsultaPessoa } from '../src/pessoas.mjs';
import { lerFicha, lerResultado } from '../src/spa.mjs';

const fluxo = '<a href="/flows/61/edit">Editar</a><dl class="dl-horizontal"><dt>Nome</dt><dd>Fluxo teste</dd><dt>Atributos</dt><dd><a href="/flows/edit_variable/526">Variável teste</a></dd></dl>';
const ficha = '<div class="workspace-preview__field"><small>Número judicial</small><span>TESTE-01</span></div><div class="workspace-preview__field"><small>Procurador(a) definitivo</small><span>Outra pessoa</span></div>';

test('coleta mantém o original sem confirmação e preenche apenas campos pedidos da grade', async () => {
  const carregar = async caminho => caminho === '/procedures/8' ? ficha : undefined;
  const grade = async ids => {
    assert.deepEqual(ids, ['8']);
    return [{ id: '8', responsavel: 'Exemplo', passo: 'Passo de teste' }];
  };
  const operacao = criarConsultasOperacao(carregar, lerFicha, grade);
  const resposta = await operacao.coleta({ ids: ['8', '9'], campos: ['responsavel_atual', 'responsavel_original'] });
  assert.deepEqual(resposta.registros, [{ id: '8', responsavel_atual: 'Exemplo', responsavel_original: null }]);
  assert.deepEqual(resposta.pendentes, [{ id: '9', motivo: 'nao_encontrado' }]);
});

test('Origens exige variável do fluxo e pagina somente referências confirmadas', async () => {
  const origens = Array.from({ length: 21 }, (_, i) => ({ id: String(i + 1), nome: `Referência ${i + 1}` }));
  const operacao = criarConsultasOperacao(async () => fluxo, lerFicha, undefined, async (id, variavel) => {
    assert.equal(id, '61');
    assert.equal(variavel, '526');
    return origens;
  });
  const filtros = { id: '61', secao: 'origens', pagina: 1 };
  assert.equal((await operacao.inventario(filtros)).referencias_confirmadas, false);
  await assert.rejects(operacao.inventario({ ...filtros, variavel_id: '1' }), /variavel_nao_conferida/);
  const primeira = await operacao.inventario({ ...filtros, variavel_id: '526' });
  assert.equal(primeira.proxima, 2);
  assert.equal(primeira.itens.length, 20);
  assert.equal(primeira.referencias_confirmadas, true);
  const segunda = await operacao.inventario({ ...filtros, pagina: 2, variavel_id: '526' });
  assert.deepEqual(segunda.itens, [origens[20]]);
});

test('busca do seletor conserva homônimos e exclui opções desabilitadas', () => {
  const html = '<button class="app-sidebar__user-trigger"><span class="user__name">Conta</span></button>'
    + '<select id="the_way_id"><option value="100">João Pessoa</option><option value="101">João Pessoa</option>'
    + '<option value="102" disabled>João Pessoa</option></select>';
  assert.deepEqual(lerSessao(html, { tipo: 'usuario', nome: 'joao' }).itens.map(item => item.id), ['100', '101']);
  assert.deepEqual(lerSessao(html, { tipo: 'usuario', id: '101' }).itens.map(item => item.id), ['101']);
});

test('leitura de fichas mantém o contexto e os seletores da interface', async () => {
  const resultado = '<header class="content__title"><h1>Resultado da pesquisa</h1></header>'
    + '<div class="listview__content"><h2 class="listview__heading"><a href="/procedures/8">Abrir</a></h2>'
    + '<p>TESTE-01</p></div>';
  assert.equal(lerResultado(resultado, 'TESTE-01').id, '8');
  assert.equal(lerResultado(resultado, 'TESTE-0'), undefined);

  const tabela = '<table id="data-table-steps"><tr id="step-9-row"><td>STP9</td>'
    + '<td>Analisar<button>Editar</button><span hidden>Oculto</span></td></tr></table>';
  assert.equal(listarPassos(fluxo + tabela, '61').itens[0].nome, 'Analisar');
  const atributos = '<header class="content__title"><small>STP9</small></header>'
    + '<a href="/flows/61">Fluxo</a><input name="step[name]" value="Analisar">'
    + '<div id="form-step-attributes"><table><thead><tr><th>Nome</th><th>Tipo</th><th>Variável</th><th>Código</th></tr></thead>'
    + '<tbody><tr><td>Referência</td><td>Texto</td><td>ref</td><td>ATR9</td></tr></tbody></table></div>';
  assert.deepEqual(lerAtributosPasso(atributos, { id: '61', passo_id: '9', pagina: 1 }).itens,
    [{ nome: 'Referência', tipo: 'Texto', variavel: 'ref', codigo: 'ATR9' }]);

  const pessoa = criarConsultaPessoa(async () => '<form action="/people/9"><input id="person_name" value="Pessoa de teste">'
    + '<input id="person_user_attributes_id" value="10"></form>');
  assert.equal((await pessoa({ people: '9', usuario_id: '10' })).itens[0].people, '9');
  assert.deepEqual(await pessoa({ people: '9', usuario_id: '11' }), { itens: [] });
});

test('documentos do SPA são consultados com scripts desativados', () => {
  const documento = lerDocumento('<p id="estado">original</p>'
    + '<script>document.querySelector("#estado").textContent = "alterado";</script>');
  assert.equal(documento.querySelector('#estado').textContent, 'original');
});

test('coleta exige token e rejeita JSON nulo, IDs repetidos e campos fora da lista', async t => {
  const token = 'token-teste-de-consultas-operacionais';
  let chamadas = 0;
  const api = criarApi({ operacao: { coleta: async () => { chamadas += 1; return {}; } } }, 'spa', token);
  t.after(() => new Promise(resolve => api.close(resolve)));
  api.listen(0, '127.0.0.1');
  await once(api, 'listening');
  const url = `http://127.0.0.1:${api.address().port}/v1/processos/coleta`;
  const headers = { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' };
  assert.equal((await fetch(url, { method: 'POST' })).status, 401);
  for (const pedido of [null, { ids: ['8', '8'], campos: ['numero'] }, { ids: ['8'], campos: ['segredo'] }]) {
    const resposta = await fetch(url, { method: 'POST', headers, body: JSON.stringify(pedido) });
    assert.equal(resposta.status, 400);
    assert.equal((await resposta.json()).erro, 'consulta_invalida');
  }
  const resposta = await fetch(url, { method: 'POST', headers, body: '{"ids":["8"],"campos":["numero"]}' });
  assert.equal(resposta.status, 200);
  assert.equal(chamadas, 1);
});
