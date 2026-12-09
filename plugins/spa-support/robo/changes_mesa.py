from urllib.parse import urljoin, urlsplit

from .changes_ui import claim_confirmation, control, ensure_scope, field, native_options, normalized, required_text, review, select2_options, selected_options, set_option, submit_once, visible
from .errors import RoboError
from .session import session_context


def matching_choices(choices, name, exact):
    matching = [(option, item) for option, item in choices if normalized(name) in normalized(option['nome'])]
    target = normalized(exact or name)
    exact_matches = [(option, item) for option, item in matching if normalized(option['nome']) == target]
    return exact_matches if exact else exact_matches or matching


def workspace_desk(page, select, params, name, exact, before):
    from playwright.sync_api import expect

    choices = [(option, None) for option in native_options(select) if option['habilitada']]
    matching = matching_choices(choices, name, exact)
    if len(matching) != 1:
        return {'status': 'ambiguo' if matching else 'nenhum_resultado', 'nome': name,
                'opcoes': [option for option, _ in matching], 'contexto_origem': before}
    option, _ = matching[0]
    if params.get('somente_preencher'):
        return {'status': 'selecao_imediata', 'nome': option['nome'], 'contexto_origem': before,
                'mensagem': 'O seletor da área de trabalho abre a mesa no momento da escolha.'}
    original_url = page.url
    expected = [{'nome': option['nome'], 'valor': option['valor']}]
    if selected_options(select) != expected:
        select.select_option(value=option['valor'], force=True)
        try:
            expect(page.locator('.workspace-hero #select2-user_id-container')).to_have_text(
                option['nome'].strip(), ignore_case=True, timeout=5000)
        except AssertionError:
            pass
    ensure_scope(page, original_url)
    after = session_context(page)
    if (urlsplit(page.url).path.rstrip('/') in ('', '/workspace') and after['usuario'] == before['usuario']
            and normalized(after['mesa'] or '') == normalized(option['nome'])
            and selected_options(select) == expected):
        return {'status': 'mesa_aberta', 'nome': option['nome'],
                'contexto_origem': before, 'contexto_destino': after}
    return {'status': 'resultado_incerto', 'nome': option['nome'], 'contexto_destino': after}


def mesa_de(page, params):
    name = required_text(params, 'nome').strip()
    exact = required_text(params, 'nome_exato') if 'nome_exato' in params else None
    fill_only = params.get('somente_preencher', False)
    enter_as_user = params.get('entrar_como', False)
    if not isinstance(fill_only, bool):
        raise ValueError('somente_preencher deve ser verdadeiro ou falso.')
    if not isinstance(enter_as_user, bool):
        raise ValueError('entrar_como deve ser verdadeiro ou falso.')
    before = session_context(page)
    if not before.get('usuario'):
        raise RoboError('Identifique o usuário conectado antes de trocar de mesa.', code='sessao_nao_identificada')
    original_url = page.url
    if not enter_as_user and urlsplit(original_url).path.rstrip('/') in ('', '/workspace'):
        workspace_select = page.locator('.workspace-hero select#user_id')
        if workspace_select.count() == 1:
            return workspace_desk(page, workspace_select, params, name, exact, before)
    if urlsplit(page.url).path.rstrip('/') != '/do_you_know_the_way':
        page.goto(urljoin(original_url, '/do_you_know_the_way'))
    ensure_scope(page, original_url)
    select = field(page, 'The way')
    native = select.is_visible()
    if native:
        choices = [(option, None) for option in native_options(select) if option['habilitada']]
    else:
        _, choices = select2_options(page, select, name)
    matching = matching_choices(choices, name, exact)
    if len(matching) != 1:
        return {'status': 'ambiguo' if matching else 'nenhum_resultado', 'nome': name,
                'opcoes': [option for option, _ in matching], 'contexto_origem': before}
    option, item = matching[0]
    action = 'trocar_usuario' if enter_as_user else 'trocar_mesa'
    preview = review(page, params, action, {'destino': option, 'somente_preencher': fill_only})
    if preview is not None:
        return preview
    if fill_only:
        claim_confirmation(params['confirmacao'])
    if native:
        set_option(select, option)
    else:
        item.click()
    current = selected_options(select)
    if len(current) != 1 or normalized(current[0]['nome']) != normalized(option['nome']):
        raise RoboError('A pessoa selecionada difere da opção encontrada.', code='preenchimento_divergente')
    result = {'nome': current[0]['nome'], 'contexto_origem': before}
    if fill_only:
        return {'status': 'preenchido', **result}
    button = control(page, 'Gimme the way', roles=('button',))
    submit_once(params['confirmacao'], button)
    ensure_scope(page, original_url)
    after = session_context(page)
    path = urlsplit(page.url).path.rstrip('/')
    connected_as_target = normalized(after.get('usuario') or '') == normalized(result['nome'])
    if enter_as_user and path in ('', '/workspace') and connected_as_target:
        return {'status': 'usuario_trocado', 'contexto_destino': after, **result}
    if path == '/workspace' and connected_as_target:
        mesa = after.get('mesa') or ''
        if normalized(mesa) == normalized(result['nome']):
            return {'status': 'mesa_aberta', 'contexto_destino': after, **result}
        welcome = visible(page.get_by_text('You know the way!', exact=True))
        if not mesa and welcome:
            return {'status': 'mesa_aberta', 'contexto_destino': {**after, 'mesa': result['nome']}, **result}
    return {'status': 'resultado_incerto', 'contexto_destino': after, **result}
