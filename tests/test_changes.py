import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'plugins' / 'spa-support'))

from robo.changes import COMMANDS
from robo.changes_ui import claim_confirmation, review, submit_once
from robo.errors import RoboError


CONTEXT = {'usuario': 'Operadora de Teste', 'mesa': None, 'orgao': 'SPA fictício'}


class ReviewTests(unittest.TestCase):
    def test_review_refuses_changed_fields_environment_and_operator(self):
        page = Mock(url='https://spa.test/flows/15')
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'LOCALAPPDATA': directory}), \
                patch('robo.changes_ui.session_context', return_value=CONTEXT), \
                patch('robo.changes_ui.confirm_action', return_value=True):
            preview = review(page, {}, 'editar', {'Nome': 'Exemplo'})
            token = preview['confirmacao']
            self.assertIsNone(review(page, {'confirmacao': token}, 'editar', {'Nome': 'Exemplo'}))
            with self.assertRaises(RoboError):
                review(page, {'confirmacao': token}, 'editar', {'Nome': 'Mudou'})
            page.url = 'https://outro.test/flows/15'
            with self.assertRaises(RoboError):
                review(page, {'confirmacao': token}, 'editar', {'Nome': 'Exemplo'})
        page.url = 'https://spa.test/flows/15'
        with patch('robo.changes_ui.session_context', return_value={**CONTEXT, 'usuario': 'Outra'}):
            with self.assertRaises(RoboError):
                review(page, {'confirmacao': token}, 'editar', {'Nome': 'Exemplo'})

    def test_click_timeout_consumes_the_review(self):
        token = 'a' * 64
        button = Mock()
        button.click.side_effect = TimeoutError()
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'LOCALAPPDATA': directory}):
            with self.assertRaises(RoboError):
                submit_once(token, button)
            with self.assertRaises(RoboError):
                claim_confirmation(token)
            button.click.assert_called_once()

    def test_unissued_confirmation_is_rejected_before_input(self):
        page = Mock(url='https://spa.test/flows/15')
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'LOCALAPPDATA': directory}), \
                patch('robo.changes_ui.session_context', return_value=CONTEXT), patch('robo.changes_ui.new_receipt'):
            preview = review(page, {}, 'editar', {'Nome': 'Exemplo'})
            with self.assertRaisesRegex(RoboError, 'não consta'):
                review(page, {'confirmacao': preview['confirmacao']}, 'editar', {'Nome': 'Exemplo'})

    def test_sql_archive_prepares_static_template_without_touching_page(self):
        self.assertEqual(set(COMMANDS), {
            'spa-mesa-de', 'spa-mover-processos', 'spa-script', 'spa-responsavel-original', 'spa-fluxos',
        })
        prepare = COMMANDS['spa-script']
        result = prepare(None, {'operacao': 'armazenar', 'canal': 'sql', 'procedure_ids': [20, 20, '31']})
        self.assertIn('ARRAY[20, 31]::bigint[]', result['script'])
        self.assertIn('FOR UPDATE OF p', result['script'])
        self.assertEqual(result['status'], 'roteiro_assistido')
        with self.assertRaises((ValueError, RoboError)):
            prepare(None, {'operacao': 'armazenar', 'canal': 'sql', 'procedure_ids': ['1 OR 1=1']})


class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as error:
            raise unittest.SkipTest('Playwright indisponível') from error
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        try:
            cls.browser = cls.playwright.chromium.launch(channel='msedge')
        except Exception as error:
            raise unittest.SkipTest('Edge indisponível para testes locais') from error
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.page = self.browser.new_page()
        self.addCleanup(self.page.close)
        self.page.set_default_timeout(1400)
        context = patch('robo.changes_ui.session_context', return_value=CONTEXT)
        context.start()
        self.addCleanup(context.stop)
        approval = patch('robo.changes_ui.confirm_action', return_value=True)
        self.approval = approval.start()
        self.addCleanup(approval.stop)
        receipts = tempfile.TemporaryDirectory()
        self.addCleanup(receipts.cleanup)
        env = patch.dict(os.environ, {'LOCALAPPDATA': receipts.name})
        env.start()
        self.addCleanup(env.stop)

    def open_fixture(self, path, html):
        fixture = '<header data-current-user-name="Operadora de Teste">Operadora de Teste</header>' + html
        self.page.route('https://spa.test/**', lambda route: route.fulfill(body=fixture, content_type='text/html; charset=utf-8'))
        self.page.goto('https://spa.test' + path)

    def test_mesa_uses_workspace_selector_with_same_connected_user(self):
        self.open_fixture('/', '''<header class="workspace-hero">
          <select id="user_id" onchange="setTimeout(() => document.querySelector('#select2-user_id-container').textContent=this.selectedOptions[0].label, 100)">
            <option value="">Minha mesa</option><option value="2">VINICIUS EXEMPLO</option>
          </select>
          <span id="select2-user_id-container">Minha mesa</span>
        </header>''')
        result = COMMANDS['spa-mesa-de'](self.page, {'nome': 'vinicius'})
        self.assertEqual(result['status'], 'mesa_aberta')
        self.assertEqual(result['contexto_origem']['usuario'], result['contexto_destino']['usuario'])
        self.assertEqual(result['contexto_destino']['mesa'], 'VINICIUS EXEMPLO')

    def test_mesa_returns_ambiguity_and_only_fills_for_exact_name(self):
        self.open_fixture('/do_you_know_the_way', '''<form>
          <label for="person">The way *</label>
          <select id="person"><option value=""></option><option value="1">JOÃO EXEMPLO</option>
          <option value="2">JOÃO MODELO</option></select>
          <button type="button" onclick="this.textContent='clicado'">Gimme the way</button>
        </form>''')
        command = COMMANDS['spa-mesa-de']
        result = command(self.page, {'nome': 'joao'})
        self.assertEqual(result['status'], 'ambiguo')
        self.assertEqual(self.page.locator('#person').input_value(), '')
        params = {'nome': 'joao', 'nome_exato': 'JOÃO MODELO', 'somente_preencher': True}
        preview = command(self.page, params)
        self.assertEqual(self.page.locator('#person').input_value(), '')
        self.approval.assert_not_called()
        result = command(self.page, {**params, 'confirmacao': preview['confirmacao']})
        self.assertEqual(result['status'], 'preenchido')
        self.assertEqual(self.page.locator('#person').input_value(), '2')
        self.assertTrue(self.page.get_by_role('button', name='Gimme the way').is_visible())

    def test_enter_as_confirms_connected_user_on_spa_home(self):
        self.open_fixture('/do_you_know_the_way', '''<form>
          <label for="person">The way *</label>
          <select id="person"><option value=""></option><option value="2">VINICIUS EXEMPLO</option></select>
          <button type="button" onclick="location.href='/'">Gimme the way</button>
        </form>''')
        self.page.route('https://spa.test/', lambda route: route.fulfill(
            content_type='text/html; charset=utf-8',
            body='<header data-current-user-name="VINICIUS EXEMPLO">VINICIUS EXEMPLO</header>'
                 '<span data-current-desk-name="Minha mesa">Minha mesa</span>'))
        command = COMMANDS['spa-mesa-de']
        params = {'nome': 'vinicius', 'entrar_como': True}
        preview = command(self.page, params)
        result = command(self.page, {**params, 'confirmacao': preview['confirmacao']})
        self.assertEqual(result['status'], 'usuario_trocado')
        self.assertEqual(result['contexto_destino']['usuario'], 'VINICIUS EXEMPLO')
        self.assertEqual(result['contexto_destino']['mesa'], 'Minha mesa')

    def test_declined_local_approval_does_not_fill_or_submit(self):
        self.open_fixture('/actions/new', '''<form>
          <label for="script">Script</label><textarea id="script"></textarea>
          <label for="ref">Script de</label><select id="ref"><option></option>
          <option>Responsável Original</option></select>
          <button type="button" onclick="this.textContent='executado'">Salvar</button>
        </form>''')
        command = COMMANDS['spa-responsavel-original']
        params = {'people': 10, 'procedure_ids': [20]}
        preview = command(self.page, params)
        self.approval.return_value = False
        with self.assertRaises(RoboError) as error:
            command(self.page, {**params, 'confirmacao': preview['confirmacao']})
        self.assertEqual(error.exception.code, 'confirmacao_recusada')
        self.approval.assert_called_once()
        self.assertEqual(self.page.locator('#script').input_value(), '')
        self.assertTrue(self.page.get_by_role('button', name='Salvar', exact=True).is_visible())

    def test_arbitrary_script_only_prepares_the_exact_editor_text(self):
        self.open_fixture('/actions/new', '''<form>
          <label for="script">Script</label><textarea id="script"></textarea>
          <label for="ref">Script de</label><input id="ref" value="Atual">
          <button type="button" onclick="this.textContent='executado'">Salvar</button>
          <button type="button" disabled>Agendar</button>
        </form>''')
        command = COMMANDS['spa-script']
        params = {'script': '  puts "Exemplo"\n', 'conclusao': 'Salvar'}
        preview = command(self.page, params)
        self.assertEqual(self.page.locator('#script').input_value(), '')
        self.assertEqual(preview['conferencia']['opcoes_conclusao'], [
            {'nome': 'Salvar', 'habilitada': True}, {'nome': 'Agendar', 'habilitada': False},
        ])
        prepared = command(self.page, {**params, 'confirmacao': preview['confirmacao']})
        self.assertEqual(prepared['status'], 'preenchido')
        self.assertEqual(self.page.locator('#script').input_value(), params['script'])
        self.assertTrue(self.page.get_by_role('button', name='Salvar', exact=True).is_visible())

    def test_archive_waits_for_completion_selection_and_reads_menu(self):
        self.open_fixture('/actions/new', '''<form>
          <label for="script">Script</label><textarea id="script"></textarea>
          <div><button type="button" aria-haspopup="menu" onclick="this.nextElementSibling.hidden=!this.nextElementSibling.hidden">Mais opções</button>
          <div role="menu" hidden><button type="button" role="menuitem">Salvar</button></div></div>
        </form>''')
        command = COMMANDS['spa-script']
        params = {'operacao': 'armazenar', 'canal': 'ruby', 'procedure_ids': [45]}
        preview = command(self.page, params)
        self.assertEqual(preview['status'], 'escolher_conclusao')
        self.assertEqual(preview['conferencia']['opcoes_conclusao'], [{'nome': 'Salvar', 'habilitada': True}])
        self.assertEqual(self.page.locator('#script').input_value(), '')

    def test_move_reviews_select2_destination_identity_before_click(self):
        self.open_fixture('/move', '''<label for="query">Consulta SQL</label><input id="query">
          <button>Pesquisar</button>
          <table><thead><tr><th>Marcar</th><th>ID</th><th>Responsável</th></tr></thead><tbody>
          <tr><td><input type="checkbox"></td><td>45</td><td id="actual">OPERADORA</td></tr>
          </tbody></table>
          <label for="assign">Mover para o Responsável:</label><select id="assign" hidden><option></option></select>
          <span class="select2"><span role="combobox" aria-expanded="false" onclick="toggleCombo(true)">Pesquisar responsável</span></span>
          <div class="select2-container--open"><div class="select2-dropdown" hidden>
            <input class="select2-search__field" aria-label="Digite para buscar" onkeydown="if(event.key==='Escape')toggleCombo(false)">
            <ul class="select2-results"><li role="option" id="select2-assign-result-x7t9-95" tabindex="0" onclick="choose()">NOVO RESPONSÁVEL</li></ul>
          </div></div>
          <label for="step">Mover para o Passo:</label><select id="step"><option></option></select>
          <button onclick="document.querySelector('#actual').textContent=document.querySelector('#assign').selectedOptions[0].label;
            document.querySelector('[role=alert]').textContent='Movido com sucesso'">Mover</button>
          <p role="alert"></p><script>
            function toggleCombo(open) {
              document.querySelector('[role=combobox]').setAttribute('aria-expanded', String(open));
              document.querySelector('.select2-dropdown').hidden=!open;
            }
            function choose() {
              document.querySelector('#assign').add(new Option('NOVO RESPONSÁVEL', '95', true, true));
              toggleCombo(false);
            }
          </script>''')
        command = COMMANDS['spa-mover-processos']
        params = {'procedure_ids': [45], 'responsavel': 'NOVO RESPONSÁVEL'}
        preview = command(self.page, params)
        self.assertEqual(preview['conferencia']['destinos']['responsavel']['proposto']['valor'], '95')
        self.assertEqual(self.page.locator('#assign').input_value(), '')
        result = command(self.page, {**params, 'confirmacao': preview['confirmacao']})
        self.assertEqual(result['status'], 'verificado')

    def test_responsavel_original_checks_scoped_review_and_clicks_once(self):
        self.open_fixture('/actions/new', '''<form>
          <label for="script">Script</label><textarea id="script"></textarea>
          <label for="ref">Script de</label><input id="ref">
          <button type="button" onclick="document.querySelector('[role=alert]').textContent='Script executado com sucesso'">Salvar</button>
          <p role="alert"></p>
        </form>''')
        command = COMMANDS['spa-responsavel-original']
        params = {'people': '27', 'procedure_ids': [34, 35]}
        preview = command(self.page, params)
        self.assertIn('Person.find(27).user', preview['conferencia']['proposto']['Script'])
        with self.assertRaises(RoboError):
            command(self.page, {**params, 'people': '28', 'confirmacao': preview['confirmacao']})
        result = command(self.page, {**params, 'confirmacao': preview['confirmacao']})
        self.assertEqual(result['status'], 'mensagem_recebida')
        self.assertEqual(self.page.locator('#ref').input_value(), 'Responsável Original')

    def test_move_stops_before_changes_when_search_returns_extra_rows(self):
        self.open_fixture('/move', '''<label for="query">Consulta SQL</label><input id="query">
          <button onclick="document.querySelector('table').hidden=false">Pesquisar</button>
          <table hidden><thead><tr><th>Marcar</th><th>ID</th></tr></thead><tbody>
          <tr><td><input type="checkbox"></td><td>45</td></tr>
          <tr><td><input type="checkbox"></td><td>46</td></tr></tbody></table>''')
        with self.assertRaises(RoboError):
            COMMANDS['spa-mover-processos'](self.page, {'procedure_ids': [45], 'passo': 'Analisar'})
        self.assertEqual(self.page.locator('#query').input_value(), 'id in (45)')
        self.assertFalse(self.page.get_by_role('checkbox').first.is_checked())

    def test_move_verifies_exact_batch_options_and_reported_destination(self):
        self.open_fixture('/move', '''<label for="query">Consulta SQL</label><input id="query">
          <button onclick="document.querySelector('table').hidden=false">Pesquisar</button>
          <table hidden><thead><tr><th>Marcar</th><th>ID</th><th>Passo</th><th>Definitivo</th></tr></thead><tbody>
          <tr><td><input type="checkbox"></td><td>45</td><td id="actual">Receber</td><td id="flag">Sim</td></tr>
          </tbody></table>
          <label for="assign">Mover para o Responsável:</label><select id="assign"><option></option></select>
          <label for="step">Mover para o Passo:</label><select id="step"><option></option><option value="95">Analisar</option></select>
          <label for="final">Definitivo</label><input type="checkbox" id="final" checked>
          <button onclick="document.querySelector('#actual').textContent='Analisar';
            document.querySelector('#flag').textContent=document.querySelector('#final').checked?'Sim':'Não';
            document.querySelector('[role=alert]').textContent='Movido com sucesso'">Mover Processos</button>
          <p role="alert"></p>''')
        command = COMMANDS['spa-mover-processos']
        params = {'procedure_ids': [45], 'passo': 'Analisar', 'definitivo': False}
        preview = command(self.page, params)
        self.assertEqual(preview['conferencia']['origem'][45]['passo'], 'Receber')
        self.assertFalse(self.page.locator('tbody input').is_checked())
        self.assertEqual(self.page.locator('#step').input_value(), '')
        self.assertTrue(self.page.locator('#final').is_checked())
        result = command(self.page, {**params, 'confirmacao': preview['confirmacao']})
        self.assertEqual(result['status'], 'verificado')
        self.assertEqual(result['estado_observado'][45]['passo'], 'Analisar')

    def test_move_refuses_if_selection_is_lost_when_returning_to_a_page(self):
        self.open_fixture('/move', '''<label for="query">Consulta SQL</label><input id="query">
          <button onclick="showPage(0)">Pesquisar</button>
          <table><thead><tr><th>Marcar</th><th>ID</th></tr></thead><tbody>
          <tr><td><input type="checkbox" id="selected"></td><td id="id"></td></tr>
          </tbody></table>
          <ul class="pagination"><li><button onclick="showPage(0)">Anterior</button></li>
          <li><button onclick="showPage(1)">Próxima</button></li></ul>
          <label for="assign">Mover para o Responsável:</label><select id="assign"><option></option></select>
          <label for="step">Mover para o Passo:</label><select id="step"><option></option><option value="95">Analisar</option></select>
          <button onclick="this.textContent='Enviado'">Mover Processos</button>
          <script>
            let page = 0; const selected = [false, false];
            const checkbox = document.querySelector('#selected');
            checkbox.onchange = () => selected[page] = checkbox.checked;
            function showPage(number) {
              if (number !== page && page === 1) selected[1] = false;
              page = number;
              document.querySelector('#id').textContent = page === 0 ? 45 : 46;
              checkbox.checked = selected[page];
              document.querySelector('li:first-child button').disabled = page === 0;
              document.querySelector('li:last-child button').disabled = page === 1;
            }
            showPage(0);
          </script>''')
        command = COMMANDS['spa-mover-processos']
        params = {'procedure_ids': [45, 46], 'passo': 'Analisar'}
        preview = command(self.page, params)
        self.assertEqual(len(preview['conferencia']['origem']), 2)
        with self.assertRaisesRegex(RoboError, 'seleção ou a composição'):
            command(self.page, {**params, 'confirmacao': preview['confirmacao']})
        self.assertTrue(self.page.get_by_role('button', name='Mover Processos').is_visible())

    def test_flow_edits_only_confirmed_step_fields_and_reopens(self):
        self.open_fixture('/flows/15', '''<p>FLU15</p>
          <label for="flow">Nome do fluxo</label><input id="flow" value="Fluxo fictício">
          <table><thead><tr><th>Código</th><th>Nome</th><th>Próximos passos</th></tr></thead><tbody>
            <tr><td>STP10</td><td>Revisar</td><td>STP11</td></tr>
            <tr><td>STP11</td><td><a href="#" onclick="document.querySelector('dialog').showModal(); return false">Analisar</a></td><td></td></tr>
          </tbody></table>
          <dialog><p>STP11</p>
            <label for="name">Nome</label><input id="name" value="Analisar">
            <label for="desc">Descrição</label><textarea id="desc">Antes</textarea>
            <button onclick="sessionStorage.desc=document.querySelector('#desc').value;
              document.querySelector('dialog').close();
              document.querySelector('[role=alert]').textContent='Passo atualizado'">Atualizar passo</button>
          </dialog><p role="alert"></p>
          <script>if(sessionStorage.desc)document.querySelector('#desc').value=sessionStorage.desc</script>''')
        command = COMMANDS['spa-fluxos']
        params = {'operacao': 'editar-passo', 'codigo': 'FLU15', 'passo': 'STP11', 'campos': {'Descrição': 'Depois'}}
        preview = command(self.page, params)
        self.assertEqual(preview['conferencia']['passo']['codigo'], 'STP11')
        self.assertEqual(self.page.locator('#desc').input_value(), 'Antes')
        result = command(self.page, {**params, 'confirmacao': preview['confirmacao']})
        self.assertEqual(result['status'], 'verificado')
        self.assertEqual(result['campos_observados'], {'Descrição': 'Depois'})


if __name__ == '__main__':
    unittest.main()
