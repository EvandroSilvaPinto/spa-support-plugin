import sys
import unittest
from uuid import uuid4
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'plugins' / 'spa-support'))

from robo.errors import RoboError
from robo.credentials import authorize_site, delete_credentials, login_credentials, read_credentials, save_default, write_credentials
from robo.cli import cdp_endpoint
from robo.browser_profile import profile_endpoint
from robo.session import authenticate, open_spa_page, origin, select_page


class OriginTests(unittest.TestCase):
    def test_canonical_https_origin(self):
        self.assertEqual(origin('https://SPA.example.test:443/users/sign_in'), 'https://spa.example.test')

    def test_rejects_insecure_or_embedded_creds(self):
        for address in ['http://spa.example.test', 'https://u:p@spa.example.test', 'https://spa.example.test:bad']:
            with self.subTest(address=address), self.assertRaises(ValueError):
                origin(address)

    def test_chrome_default_and_local_only_explicit_endpoint(self):
        self.assertEqual(cdp_endpoint(None), 'chrome')
        self.assertEqual(cdp_endpoint(None, 'msedge'), 'msedge')
        self.assertEqual(cdp_endpoint('http://127.0.0.1:9222'), 'http://127.0.0.1:9222')
        with self.assertRaises(ValueError):
            cdp_endpoint('http://browser.example.test:9222')

    def test_reads_only_the_managed_profile_local_endpoint(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            profile = Path(folder)
            self.assertIsNone(profile_endpoint(profile))
            port_file = profile / 'DevToolsActivePort'
            port_file.write_text('9211\n/devtools/browser/abc-123\n', encoding='utf-8')
            self.assertEqual(profile_endpoint(profile), 'ws://127.0.0.1:9211/devtools/browser/abc-123')
            port_file.write_text('9211\n//outro.example/devtools/browser/abc-123\n', encoding='utf-8')
            self.assertIsNone(profile_endpoint(profile))


@unittest.skipUnless(sys.platform == 'win32', 'O cofre deste teste é do Windows.')
class CredentialTests(unittest.TestCase):
    def test_add_replace_delete_windows_record(self):
        site = f'https://{uuid4().hex}.example.test'
        self.addCleanup(delete_credentials, site)
        self.assertIsNone(read_credentials(site))
        write_credentials(site, 'teste1@example.test', 'senha de teste com acento é')
        self.assertEqual(read_credentials(site), ('teste1@example.test', 'senha de teste com acento é'))
        write_credentials(site, 'teste2@example.test', 'outra senha de teste')
        self.assertEqual(read_credentials(site), ('teste2@example.test', 'outra senha de teste'))
        self.assertTrue(delete_credentials(site))
        self.assertIsNone(read_credentials(site))

    def test_same_credential_reused_only_in_user_approved_origins(self):
        key = uuid4().hex
        first = f'https://{uuid4().hex}.example.test'
        second = f'https://{uuid4().hex}.example.test'
        login = ('operador', 'senha fictícia de teste')
        self.addCleanup(delete_credentials, key)
        with patch('robo.credentials.DEFAULT_KEY', key), patch('robo.credentials.confirm_action') as confirm:
            save_default(*login, {first})
            self.assertEqual(login_credentials(first), login)
            self.assertIsNone(login_credentials(second))
            confirm.return_value = False
            self.assertFalse(authorize_site(second))
            self.assertIsNone(login_credentials(second))
            confirm.return_value = True
            self.assertTrue(authorize_site(second))
            self.assertEqual(login_credentials(second), login)


class SessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright

        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        cls.browser = cls.playwright.chromium.launch(channel='msedge', headless=True)
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.context = self.browser.new_context()
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.site = 'https://spa.example.test'

    def serve(self, html):
        def reply(route):
            if route.request.method == 'POST':
                self.submitted = route.request.post_data
                route.fulfill(content_type='text/html', body='<title>SPA</title><script>history.replaceState({}, "", "/workspace")</script>')
            else:
                route.fulfill(content_type='text/html', body=html if route.request.url.endswith('/sign_in') else '<title>SPA</title>')

        self.page.route(self.site + '/**', reply)
        self.page.goto(self.site + '/users/sign_in')

    def test_forms_use_credentials_for_confirmed_origin(self):
        self.serve('''<title>SPA</title><form action='/users/sign_in' method='post'>
          <input name='user[email]' type='email'><input name='user[password]' type='password'>
          <button>Entrar</button></form>''')
        lookup = Mock(return_value=('teste@example.test', 'senha fictícia'))
        self.assertEqual(authenticate(self.page, self.site, lookup), 'formulario')
        lookup.assert_called_once_with(self.site)
        self.assertIn('user%5Bemail%5D=teste%40example.test', self.submitted)
        self.assertTrue(self.page.url.endswith('/workspace'))

    def test_cross_origin_form_never_receives_password(self):
        self.serve('''<title>SPA</title><form action='https://other.example.test' method='post'>
          <input name='email' type='email'><input name='password' type='password'>
          <button>Entrar</button></form>''')
        lookup = Mock()
        with self.assertRaises(RoboError):
            authenticate(self.page, self.site, lookup)
        lookup.assert_not_called()
        self.assertEqual(self.page.locator('input[type=password]').input_value(), '')

    def test_external_base_changes_destination(self):
        self.serve('''<title>SPA</title><base href="https://other.example.test/">
          <form action="sessions" method="post"><input name="email" type="email">
          <input name="password" type="password"><button>Entrar</button></form>''')
        lookup = Mock()
        with self.assertRaises(RoboError):
            authenticate(self.page, self.site, lookup)
        lookup.assert_not_called()

    def test_submitter_cannot_target_other_form(self):
        self.serve('''<title>SPA</title><form id="other" action="https://other.example.test" method="post"></form>
          <form action="/users/sign_in" method="post"><input name="email" type="email">
          <input name="password" type="password"><button form="other">Entrar</button></form>''')
        lookup = Mock()
        with self.assertRaises(RoboError):
            authenticate(self.page, self.site, lookup)
        lookup.assert_not_called()

    def serve_google(self, prefix='', control=''):
        self.serve('<title>SPA</title>' + prefix + (control or
                   '<a href="/users/auth/google_oauth2">Entrar com Google</a>'))
        self.page.route('**/users/auth/google_oauth2', lambda route: route.fulfill(
            content_type='text/html', body='<header data-current-user-name="Operador teste">Operador teste</header>'
            '<script>history.replaceState({}, "", "/workspace")</script>'))

    def test_google_only_starts_login_without_reading_vault(self):
        self.serve_google()
        lookup = Mock()
        self.assertEqual(authenticate(self.page, self.site, lookup), 'google')
        self.assertTrue(self.page.url.endswith('/workspace'))
        lookup.assert_not_called()

    def test_google_auto_selects_only_the_saved_account(self):
        picker = 'https://accounts.google.com/v3/signin/accountchooser'
        self.serve_google(control=f'<a href="{picker}">Entrar com Google</a>')
        self.context.route(picker, lambda route: route.fulfill(
            content_type='text/html', body=f'''
            <a data-identifier="outra@example.test" href="/wrong">Outra conta</a>
            <a data-identifier="TESTE@example.test" href="{self.site}/workspace">
              <span data-email="TESTE@example.test">Conta cadastrada</span>
            </a>
            '''))
        self.page.route(self.site + '/workspace', lambda route: route.fulfill(
            content_type='text/html',
            body='<header data-current-user-name="Operador teste">Operador teste</header>'))
        lookup = Mock(return_value=('teste@example.test', 'senha fictícia'))
        self.assertEqual(authenticate(self.page, self.site, lookup, 'google_auto'), 'google')
        self.assertEqual(self.page.url, self.site + '/workspace')
        lookup.assert_called_once_with(self.site)

    def test_google_password_step_uses_only_the_google_credential(self):
        identifier = 'https://accounts.google.com/v3/signin/identifier'
        challenge = 'https://accounts.google.com/v3/signin/challenge/pwd'
        email = 'conta@example.test'
        self.serve_google(control=f'<a href="{identifier}">Entrar com Google</a>')
        self.context.route(identifier, lambda route: route.fulfill(content_type='text/html',
            body=f'<input type="text" id="identifierId">'
                 f'<button id="identifierNext" onclick="if(document.querySelector(\'input\').value'
                 f'===\'{email}\')location.href=\'{challenge}\'">Avançar</button>'))
        self.context.route(challenge, lambda route: route.fulfill(content_type='text/html',
            body=f'<div data-email="{email}">{email}</div><input type="password">'
                 f'<button id="passwordNext" onclick="if(document.querySelector(\'input\').value'
                 f'===\'segredo-google\')location.href=\'{self.site}/workspace\'">Avançar</button>'))
        self.page.route(self.site + '/workspace', lambda route: route.fulfill(
            content_type='text/html',
            body='<header data-current-user-name="Operador teste">Operador teste</header>'))
        spa_lookup = Mock(return_value=('spa@example.test', 'segredo-spa'))
        google_lookup = Mock(return_value='segredo-google')
        self.assertEqual(authenticate(self.page, self.site, spa_lookup, 'google_auto', email, google_lookup), 'google')
        spa_lookup.assert_not_called()
        google_lookup.assert_called_once_with(email)

    def test_google_button_in_identity_frame(self):
        self.page.route('https://accounts.google.com/gsi/button*', lambda route: route.fulfill(
            content_type='text/html', body='<button onclick=\'top.location = "' + self.site +
            '/users/auth/google_oauth2"\'>Sign in with Google</button>'))
        self.serve_google(control='<iframe src="https://accounts.google.com/gsi/button?test=1"></iframe>')
        lookup = Mock()
        self.assertEqual(authenticate(self.page, self.site, lookup), 'google')
        lookup.assert_not_called()

    def test_google_account_link_label_used_by_spa_pge_mt(self):
        self.serve_google(control=(
            '<a href="/users/auth/google_oauth2">Entrar com a conta Google</a>'))
        lookup = Mock()
        self.assertEqual(authenticate(self.page, self.site, lookup), 'google')
        lookup.assert_not_called()

    def test_google_with_missing_spa_credentials_falls_back(self):
        self.serve_google('''<form action='/users/sign_in' method='post'>
          <input name='email' type='email'><input name='password' type='password'>
          <button>Entrar</button></form>''')
        lookup = Mock(return_value=None)
        self.assertEqual(authenticate(self.page, self.site, lookup), 'google')
        lookup.assert_called_once_with(self.site)

    def test_google_does_not_follow_unrecognized_external_link(self):
        self.serve_google(control='<a href="https://other.example.test/">Entrar com Google</a>')
        lookup = Mock()
        with self.assertRaises(RoboError) as error:
            authenticate(self.page, self.site, lookup)
        self.assertEqual(error.exception.code, 'login_google')
        self.assertTrue(self.page.url.endswith('/users/sign_in'))
        lookup.assert_not_called()

    def test_password_is_default_in_mato_grosso_when_both_methods_exist(self):
        self.site = 'https://spa.pge.mt.gov.br'
        form = '''<form action='/users/sign_in' method='post'>
          <input name='user[email]' type='email'><input name='user[password]' type='password'>
          <button>Entrar</button></form>'''
        self.serve_google(form)
        lookup = Mock(return_value=('teste@example.test', 'senha fictícia'))
        self.assertEqual(authenticate(self.page, self.site, lookup, 'google'), 'google')
        lookup.assert_not_called()
        self.page.goto(self.site + '/users/sign_in')
        self.assertEqual(authenticate(self.page, self.site, lookup), 'formulario')
        lookup.assert_called_once_with(self.site)

    def test_selects_confirmed_spa_tab_and_refuses_ambiguity(self):
        self.serve('<title>SPA</title>')
        self.assertIs(select_page(self.browser, None, None), self.page)
        other = self.context.new_page()
        other.route(self.site + '/**', lambda route: route.fulfill(body='<title>SPA</title>'))
        other.goto(self.site + '/workspace')
        with self.assertRaises(RoboError) as error:
            select_page(self.browser, self.site, None)
        self.assertEqual(error.exception.code, 'abas_ambiguas')
        self.assertIs(select_page(self.browser, self.site, other.url), other)

    def test_opens_requested_spa_in_current_browser_context(self):
        self.context.route(self.site + '/**', lambda route: route.fulfill(
            content_type='text/html', body='<title>SPA</title>'))
        page = open_spa_page(self.browser, self.site)
        self.assertEqual(page.url, self.site + '/')
        self.assertIs(page.context, self.context)
        self.assertIs(select_page(self.browser, None, None, [self.site]), page)
