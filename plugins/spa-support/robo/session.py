import os
import re
from urllib.parse import urlsplit

from .errors import RoboError


MT_ORIGIN = 'https://spa.pge.mt.gov.br'
LOGIN_PATH = re.compile(r'/(?:sign[_-]?in|login|entrar)/?$', re.I)
PASSWORD = 'input[type="password"]:visible'
GOOGLE = re.compile(
    r'^(?:(?:Entrar com (?:o |a conta )?|Continuar com (?:o )?|Fazer login com (?:o )?|'
    r'Sign in with |Continue with ))?Google$', re.I,
)
GOOGLE_PROVIDER = 'https://accounts.google.com'
GOOGLE_PATH = re.compile(r'/(?:auth|oauth2?|sso)/google(?:[_-]oauth2)?/?$', re.I)
LOGIN_HEADING = re.compile(r'^(?:Login|Entrar|Fazer login|Acessar (?:o )?SPA)$', re.I)
FIELD_SELECTORS = {
    'usuario': '[data-spa-usuario-atual], [data-current-user-name], [aria-label="Usuário conectado"]',
    'mesa': '[data-spa-mesa-atual], [data-current-desk-name], [aria-label="Mesa em uso"]',
    'orgao': '[data-spa-orgao], [aria-label="Órgão"]',
}
LABELS = {'usuario': 'Usuário conectado', 'mesa': 'Mesa em uso', 'orgao': 'Órgão'}
WORKSPACE_SELECTORS = {
    'usuario': 'button.app-sidebar__user-trigger .user__name',
    'mesa': '.workspace-hero #select2-user_id-container',
}


def origin(value):
    try:
        parts = urlsplit(value)
        host = parts.hostname
        port = parts.port
    except (TypeError, ValueError, AttributeError):
        raise ValueError('Informe um endereço HTTPS válido do SPA.') from None
    if (parts.scheme != 'https' or not host or not re.fullmatch(r'[a-z0-9.-]+', host)
            or parts.username is not None or parts.password is not None):
        raise ValueError('Informe um endereço HTTPS válido do SPA, sem credenciais.')
    return f'https://{host}' + (f':{port}' if port not in (None, 443) else '')


def page_origin(page):
    try:
        return origin(page.url)
    except ValueError:
        return None


def is_spa(page):
    site = page_origin(page)
    if not site:
        return False
    if site == MT_ORIGIN:
        return True
    title = page.title()
    return bool(re.search(r'\bSPA\b', title, re.I) and (
        urlsplit(site).hostname.startswith('spa.')
        or LOGIN_PATH.search(urlsplit(page.url).path)
        or page.locator('a[href$="/workspace"], a[href$="/flows"], a[href$="/do_you_know_the_way"]').count()
    ))


def select_page(browser, site, tab_url, known_sites=()):
    pages = [page for ctx in browser.contexts for page in ctx.pages if not page.is_closed()]
    if tab_url:
        requested_site = origin(tab_url)
        if site and requested_site != site:
            raise ValueError('O endereço da aba não corresponde ao ambiente informado.')
        matches = [page for page in pages if page.url == tab_url]
    elif site:
        matches = [page for page in pages if page_origin(page) == site]
    else:
        matches = [page for page in pages if page_origin(page) in known_sites or is_spa(page)]
    if not matches:
        raise RoboError('Abra a aba do SPA no navegador e tente novamente.', 'aba_ausente')
    if len(matches) != 1:
        raise RoboError('Há mais de uma aba compatível. Use --ambiente e --aba para indicar a tela.', 'abas_ambiguas')
    return matches[0]


def open_spa_page(browser, site):
    from playwright.sync_api import Error as BrowserError

    if len(browser.contexts) != 1:
        raise RoboError('Abra a URL do SPA no perfil correto do navegador e tente novamente.', 'aba_ausente')
    page = browser.contexts[0].new_page()
    try:
        page.goto(site + '/', wait_until='domcontentloaded', timeout=15000)
    except BrowserError:
        raise RoboError('Confira no navegador se a URL fornecida está acessível.', 'spa_indisponivel') from None
    if page_origin(page) != site:
        raise RoboError('A URL abriu outro domínio. Confira o endereço no navegador.', 'ambiente_alterado')
    return page


def login_screen(page):
    if LOGIN_PATH.search(urlsplit(page.url).path):
        return True
    heading = page.get_by_role('heading', name=LOGIN_HEADING).filter(visible=True)
    return heading.count() == 1 and (page.locator(PASSWORD).count() == 1 or google_control(page).count() == 1)


def google_control(page):
    direct = page.get_by_role('link', name=GOOGLE).or_(page.get_by_role('button', name=GOOGLE)).filter(visible=True)
    if direct.count():
        return direct
    widget = page.locator('iframe[src^="https://accounts.google.com/gsi/"]:visible')
    if widget.count() == 1:
        return widget.content_frame.get_by_role('button', name=GOOGLE).filter(visible=True)
    return direct


def select_google_account(page, username):
    if (page_origin(page) != GOOGLE_PROVIDER or '@' not in username
            or urlsplit(page.url).path.rstrip('/').lower().split('/')[-1] != 'accountchooser'):
        return False
    email = page.evaluate('email => CSS.escape(email)', username.strip())
    option = page.locator(
        f':is(a[href], button, [role="link"], [role="button"])'
        f':is([data-identifier="{email}" i], [data-email="{email}" i]):visible'
    )
    if option.count() != 1:
        return False
    option.click(timeout=3500)
    return True


def begin_google_account(page, account):
    if (page_origin(page) != GOOGLE_PROVIDER
            or not urlsplit(page.url).path.rstrip('/').endswith('/signin/identifier')):
        return False
    identifier = page.locator('input#identifierId:visible')
    next_button = page.locator('#identifierNext:visible')
    if identifier.count() != 1 or next_button.count() != 1:
        return False
    identifier.fill(account)
    next_button.click(timeout=3500)
    return True


def google_password_page(url):
    try:
        return origin(url) == GOOGLE_PROVIDER and urlsplit(url).path.rstrip('/').endswith('/challenge/pwd')
    except ValueError:
        return False


def submit_google_password(page, account, lookup):
    if page.is_closed() or not google_password_page(page.url):
        return False
    email = page.evaluate('email => CSS.escape(email)', account)
    account_marker = page.locator(f':is([data-email="{email}" i], [data-identifier="{email}" i]):visible')
    if not account_marker.count() and not page.get_by_text(account, exact=True).filter(visible=True).count():
        raise RoboError('O Google não confirmou a conta configurada para o preenchimento da senha.', 'login_google')
    password = page.locator(PASSWORD)
    next_button = page.locator('#passwordNext:visible')
    if password.count() != 1 or next_button.count() != 1:
        return False
    if not password.evaluate('input => input.value.length > 0'):
        secret = lookup(account)
        if not secret:
            raise RoboError('Cadastre a senha da conta Google no cofre com credencial-google-salvar.', 'credencial_google_ausente')
        password.fill(secret)
    next_button.click(timeout=3500)
    return True


def authenticate_google(page, site, control, account_lookup=None, google_account=None, google_lookup=None):
    from playwright.sync_api import Error as BrowserError

    if control.count() != 1:
        raise RoboError('Confira a opção de entrada pelo Google no navegador.', 'login_google')
    existing = [other for other in page.context.pages
                if other != page and other.opener() == page and page_origin(other) == GOOGLE_PROVIDER]
    if existing and (not account_lookup or len(existing) != 1):
        raise RoboError('Conclua a entrada pelo Google que já está aberta no navegador.', 'login_google')
    destination = control.evaluate('''node => {
        const link = node.closest('a[href]');
        if (link) return link.href;
        if (node.form && node.type === 'submit') {
            return node.hasAttribute('formaction') ? node.formAction : node.form.action;
        }
        return null;
    }''')
    if destination:
        try:
            target = origin(destination)
        except ValueError:
            target = None
        if target != GOOGLE_PROVIDER and not (target == site and GOOGLE_PATH.search(urlsplit(destination).path)):
            raise RoboError('Confira manualmente o destino da entrada pelo Google no navegador.', 'login_google')

    start_url = page.url

    def spa_return(url):
        parts = urlsplit(url)
        return (url != start_url and (parts.scheme, parts.netloc) == (urlsplit(site).scheme, urlsplit(site).netloc)
                and not LOGIN_PATH.search(parts.path) and not GOOGLE_PATH.search(parts.path))

    before = set(page.context.pages)
    if not existing:
        try:
            control.click()
            page.wait_for_url(spa_return, timeout=5000)
        except BrowserError:
            pass
    if not page.is_closed() and page_origin(page) == site and not login_screen(page) and session_context(page)['usuario']:
        return 'google'
    if account_lookup:
        candidates = existing or [other for other in page.context.pages
                                  if (other == page or other not in before)
                                  and page_origin(other) == GOOGLE_PROVIDER]
        if len(candidates) == 1:
            credential = account_lookup(site) if google_account is None else None
            username = google_account or (credential[0] if credential else None)
            candidate = candidates[0]
            try:
                selected = username and select_google_account(candidate, username)
                if not selected and google_account:
                    selected = begin_google_account(candidate, google_account)
                if selected:
                    if google_account and google_lookup:
                        candidate.wait_for_url(lambda url: spa_return(url) or google_password_page(url), timeout=7000)
                    else:
                        page.wait_for_url(spa_return, timeout=7000)
            except BrowserError:
                pass
            if google_account and google_lookup:
                try:
                    if submit_google_password(candidate, google_account, google_lookup):
                        page.wait_for_url(spa_return, timeout=9000)
                except BrowserError:
                    pass
            if not page.is_closed() and page_origin(page) == site and not login_screen(page) and session_context(page)['usuario']:
                return 'google'
    raise RoboError('Conclua a escolha da conta ou a verificação do Google no navegador e tente novamente.', 'login_google')


def authenticate(page, site, lookup, method='senha', google_account=None, google_lookup=None):
    from playwright.sync_api import Error as BrowserError

    if page_origin(page) != site:
        raise RoboError('A aba saiu do ambiente selecionado. Confira o login no navegador.', 'ambiente_alterado')
    if not login_screen(page):
        return 'sessao_existente'

    fields = page.locator(PASSWORD)
    google = google_control(page)
    if method == 'manual':
        raise RoboError('Conclua a autenticação no navegador e repita a consulta.', 'login_manual')
    if method == 'google_auto':
        return authenticate_google(page, site, google, lookup, google_account, google_lookup)
    if method == 'google' or (fields.count() != 1 and google.count()):
        return authenticate_google(page, site, google)
    if fields.count() != 1:
        raise RoboError('Conclua a autenticação apresentada pelo SPA no navegador.', 'login_manual')

    password = fields.first
    form = password.locator('xpath=ancestor::form[1]')
    user = form.locator(
        'input[autocomplete="username"]:visible, input[type="email"]:visible, '
        'input[name="login"]:visible, input[name="username"]:visible, '
        'input[name="user[login]"]:visible, input[name="user[username]"]:visible, '
        'input[name="email"]:visible, input[name="user[email]"]:visible, '
        'input[name="usuario"]:visible, input[name="user[usuario]"]:visible'
    )
    submit = form.locator('button[type="submit"]:visible, input[type="submit"]:visible, button:not([type]):visible')
    if form.count() != 1 or user.count() != 1 or submit.count() != 1:
        if google.count():
            return authenticate_google(page, site, google)
        raise RoboError('O formulário de login exige conferência no navegador.', 'login_manual')
    same_form = 'control => control.form === control.closest("form")'
    if not all(control.evaluate(same_form) for control in (user, password, submit)):
        raise RoboError('Os controles do login não pertencem ao mesmo formulário.', 'login_manual')
    submission = submit.evaluate('''control => ({
        action: control.hasAttribute('formaction') ? control.formAction : control.form.action,
        method: control.hasAttribute('formmethod') ? control.formMethod : control.form.method,
        target: control.formTarget || control.form.target || document.querySelector('base[target]')?.target
    })''')
    try:
        allowed = origin(submission['action']) == site
    except ValueError:
        allowed = False
    if not allowed or submission['method'].lower() != 'post' or (submission.get('target') or '').lower() not in ('', '_self'):
        raise RoboError('O formulário não envia por POST na própria aba do ambiente.', 'login_manual')

    credential = lookup(site)
    if not credential:
        if google.count():
            return authenticate_google(page, site, google)
        raise RoboError('Cadastre a credencial padrão ou autorize seu uso neste ambiente.', 'credencial_ausente')
    standard_route = LOGIN_PATH.search(urlsplit(page.url).path)
    try:
        user.fill(credential[0])
        password.fill(credential[1])
        submit.click()
        if standard_route:
            page.wait_for_url(lambda url: not LOGIN_PATH.search(urlsplit(url).path), timeout=4500)
        else:
            password.wait_for(state='hidden', timeout=4500)
    except BrowserError:
        raise RoboError('O login não foi confirmado. Confira a tela do navegador antes de tentar novamente.', 'login_nao_confirmado') from None
    if page_origin(page) != site or login_screen(page):
        raise RoboError('Conclua a autenticação no navegador antes de tentar novamente.', 'login_manual')
    return 'formulario'


def session_context(page):
    site = page_origin(page)
    values = {'ambiente': site, 'url': site + urlsplit(page.url).path if site else None}
    for field, selector in FIELD_SELECTORS.items():
        values[field] = None
        configured = os.environ.get(f'SPA_ROBO_{field.upper()}_SELETOR')
        nodes = page.locator(configured or selector).filter(visible=True)
        label = LABELS[field]
        if nodes.count() == 1:
            node = nodes.first
            text = node.inner_text().strip()
            attr = {'usuario': 'data-current-user-name', 'mesa': 'data-current-desk-name', 'orgao': 'data-spa-orgao'}[field]
            values[field] = (node.get_attribute(f'data-spa-{field}-atual') or node.get_attribute(attr)
                             or (text if text.casefold().rstrip(':') != label.casefold() else None))
        if not values[field]:
            pattern = re.compile(rf'^\s*{label}:\s*(\S.*)\s*$', re.I)
            node = page.get_by_text(pattern).filter(visible=True)
            if node.count() == 1:
                match = pattern.fullmatch(node.inner_text())
                values[field] = match.group(1).strip() if match else None
        if not values[field] and not configured and field in WORKSPACE_SELECTORS:
            workspace_node = page.locator(WORKSPACE_SELECTORS[field]).filter(visible=True)
            if workspace_node.count() == 1:
                values[field] = workspace_node.inner_text().strip() or None
    return values
