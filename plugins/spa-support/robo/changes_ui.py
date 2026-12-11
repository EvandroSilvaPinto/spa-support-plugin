import hashlib
import hmac
import json
import os
from pathlib import Path
import re
from secrets import token_hex
import unicodedata
from urllib.parse import urljoin, urlsplit

from .approval import confirm_action
from .errors import RoboError
from .session import session_context


def normalized(value):
    text = unicodedata.normalize('NFKD', value.casefold())
    return ' '.join(''.join(char for char in text if not unicodedata.combining(char)).split())


def required_text(params, key):
    value = params.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f'Informe {key}.')
    return value


def positive(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int)) or not re.fullmatch('[0-9]+', str(value)):
        raise ValueError(f'{field} deve conter inteiros positivos.')
    number = int(value)
    if not 0 < number <= 2**63 - 1:
        raise ValueError(f'{field} deve conter inteiros positivos válidos no SPA.')
    return number


def procedure_ids(params):
    ids = params.get('procedure_ids')
    if not isinstance(ids, list) or not ids:
        raise ValueError('Informe procedure_ids como uma lista de IDs internos.')
    return list(dict.fromkeys(positive(value, 'procedure_ids') for value in ids))


# Quando o robô executa um lote (robo/lote.py), a conferência é feita uma única vez para
# todos os itens; este gancho substitui a prévia e a janela individuais de cada item.
BATCH_REVIEW = None


def review(page, params, action, details):
    if BATCH_REVIEW is not None:
        return BATCH_REVIEW(page, params, action, details)
    reviewed_url = page.url
    context = session_context(page)
    if not context.get('usuario'):
        raise RoboError('Identifique o usuário conectado antes de conferir a alteração.', code='sessao_nao_identificada')
    confirmed = params.get('confirmacao')
    salt = confirmed.split('.', 1)[0] if isinstance(confirmed, str) else token_hex(16)
    material = json.dumps([salt, reviewed_url, context, action, details], ensure_ascii=False, sort_keys=True)
    current = f'{salt}.{hashlib.sha256(material.encode()).hexdigest()}'
    if confirmed is None:
        new_receipt(current, 'previa')
        return {'status': 'aguardando_confirmacao', 'confirmacao': current, 'contexto': context, 'conferencia': details}
    if not isinstance(confirmed, str) or not re.fullmatch(r'[0-9a-f]{32}\.[0-9a-f]{64}', confirmed):
        raise RoboError('Use a confirmação da conferência emitida pelo robô.', code='confirmacao_invalida')
    if not hmac.compare_digest(confirmed, current):
        raise RoboError('A sessão, a página ou o escopo mudou. Gere nova conferência.', code='confirmacao_desatualizada')
    if not receipt(current, 'previa').is_file():
        raise RoboError('A conferência não consta nos registros locais. Gere uma nova conferência.', code='confirmacao_invalida')
    if receipt(current, 'tentativa').is_file():
        raise RoboError('Já houve uma tentativa com esta confirmação. Confira o estado no SPA.', code='confirmacao_usada')
    if not confirm_action('Autorizar alteração', context, {'acao': action, **details}, page=page):
        raise RoboError('A alteração foi cancelada na janela de confirmação.', code='confirmacao_recusada')
    if page.url != reviewed_url or session_context(page) != context:
        raise RoboError('A aba ou a sessão mudou durante a autorização. Gere nova conferência.', code='confirmacao_desatualizada')
    return None


def receipt(token, kind):
    appdata = os.environ.get('LOCALAPPDATA')
    base = Path(appdata) if appdata else Path(os.environ.get('XDG_STATE_HOME', Path.home() / '.local' / 'state'))
    return base / 'SPA Support' / 'acoes' / f'{hashlib.sha256(token.encode()).hexdigest()}.{kind}'


def new_receipt(token, kind):
    marker = receipt(token, kind)
    try:
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.touch(mode=0o600, exist_ok=False)
    except FileExistsError as error:
        raise RoboError('Já houve uma tentativa com esta confirmação. Confira o estado no SPA.', code='confirmacao_usada') from error
    except OSError as error:
        raise RoboError('O robô não conseguiu registrar a tentativa localmente.', code='registro_indisponivel') from error


def claim_confirmation(token):
    new_receipt(token, 'tentativa')


def submit_once(token, button):
    claim_confirmation(token)
    try:
        button.click()
    except Exception as error:
        raise RoboError('A tentativa de envio teve resultado incerto. Confira a gravação no SPA.', code='resultado_incerto') from error


def visible(locator):
    return [item for item in locator.all() if item.is_visible()]


def unique(locator, name, required=True, include_hidden=False):
    items = locator.all() if include_hidden else visible(locator)
    if len(items) == 1:
        return items[0]
    if items or required:
        raise RoboError(f'Não foi possível identificar um único controle {name} na tela.', code='controle_indisponivel')
    return None


def field(area, name, required=True):
    pattern = re.compile(rf'^\s*{re.escape(name)}\s*[:*]?\s*\*?\s*$', re.IGNORECASE)
    return unique(area.get_by_label(pattern), name, required, include_hidden=True)


def control(area, name, roles=('button', 'link'), required=True):
    available = [item for role in roles for item in visible(area.get_by_role(role, name=name, exact=True))]
    if len(available) == 1:
        return available[0]
    if available or required:
        raise RoboError(f'Não foi possível identificar um único controle {name} na tela.', code='controle_indisponivel')
    return None


def ensure_scope_url(current_url, original_url):
    previous, current = urlsplit(original_url), urlsplit(current_url)
    if (previous.scheme, previous.netloc) != (current.scheme, current.netloc):
        raise RoboError('A navegação saiu da instalação observada.', code='ambiente_alterado')
    if current.path.rstrip('/') in ('/users/sign_in', '/login', '/entrar'):
        raise RoboError('O SPA exige autenticação no navegador.', code='login_necessario')


def ensure_scope(page, original_url):
    ensure_scope_url(page.url, original_url)


def open_form(page, label, shortcuts):
    form_field = field(page, label, required=False)
    if form_field is not None:
        return form_field
    from .queries_ui import can_read, catalog, open_page

    original_url = page.url
    address = catalog(page, re.escape(shortcuts[0])) if len(shortcuts) == 1 else None
    if address:
        open_page(page, address)
    else:
        navigation = page.locator('nav, header, [role="navigation"], [role="menu"], .sidebar, .dropdown-menu')
        for shortcut in shortcuts:
            entry = control(navigation, shortcut)
            if element_type(entry) == 'a':
                href = entry.get_attribute('href') or ''
                if not can_read(entry):
                    raise RoboError('O acesso encontrado não está identificado como navegação.', code='controle_indisponivel')
                if href and not href.startswith('#'):
                    target = urljoin(page.url, href)
                    ensure_scope_url(target, original_url)
            entry.click()
            ensure_scope(page, original_url)
    page.get_by_label(re.compile(rf'^\s*{re.escape(label)}\s*[:*]?\s*\*?\s*$', re.I)).wait_for(state='attached')
    return field(page, label)


def element_type(locator):
    return locator.evaluate('(element) => element.tagName.toLowerCase()')


def native_options(locator):
    return locator.locator('option').evaluate_all('options => options.filter(o => o.value).map(o => ({nome: o.label, valor: o.value, habilitada: !o.matches(":disabled")}))')


def selected_options(locator):
    return locator.locator('option:checked').evaluate_all('options => options.filter(o => o.value).map(o => ({nome: o.label, valor: o.value}))')


def select2_options(page, select, name):
    wrapper = select.locator('xpath=following-sibling::*[contains(concat(" ", normalize-space(@class), " "), " select2 ")]')
    combo = unique(wrapper.get_by_role('combobox'), 'seletor de pesquisa')
    if combo.get_attribute('aria-expanded') != 'true':
        combo.click()
    dropdown = page.locator('.select2-container--open .select2-dropdown')
    search = unique(dropdown.locator('input.select2-search__field'), 'campo de pesquisa do seletor')
    search.fill(name)
    results = dropdown.locator('.select2-results')
    results.locator('.loading-results').wait_for(state='hidden')
    results.locator('[role="option"], .select2-results__message').first.wait_for(state='visible')
    entries = visible(results.locator('[role="option"]:not([aria-disabled="true"]):not(.loading-results):not(.select2-results__message)'))
    options = []
    for entry in entries:
        label = entry.inner_text().strip()
        if not label:
            continue
        value = entry.get_attribute('data-value') or entry.get_attribute('data-id')
        if not value:
            parsed = re.search(r'-result-[A-Za-z0-9]+-([0-9]+)$', entry.get_attribute('id') or '')
            value = parsed[1] if parsed else None
        options.append(({'nome': label, 'valor': value, 'habilitada': True}, entry))
    return search, options


def set_option(locator, option, page=None):
    expected = [{'nome': option['nome'], 'valor': option['valor']}]
    if selected_options(locator) == expected:
        return
    if locator.is_visible():
        locator.select_option(value=option['valor'])
    elif page is not None:
        _, choices = select2_options(page, locator, option['nome'])
        entries = [entry for current, entry in choices if current == option]
        if len(entries) != 1:
            raise RoboError('A opção de destino mudou depois da conferência.', code='preenchimento_divergente')
        entries[0].click()
    else:
        raise RoboError('O seletor exige interação assistida para esta opção.', code='seletor_indisponivel')
    if selected_options(locator) != expected:
        raise RoboError('O campo selecionado diverge da conferência.', code='preenchimento_divergente')


def alerts(page):
    boxes = page.locator('[role="alert"], .alert-success, .alert-danger, .alert-warning')
    return list(dict.fromkeys(item.inner_text().strip() for item in visible(boxes) if item.inner_text().strip()))


def outcome(page, before):
    last = []
    for _ in range(5):
        last = [message for message in alerts(page) if message not in before]
        if last:
            break
        page.wait_for_timeout(200)
    return {'status': 'mensagem_recebida' if last else 'resultado_incerto', 'mensagens': last}


def assisted(reason, **details):
    return {'status': 'roteiro_assistido', 'motivo': reason, **details}
