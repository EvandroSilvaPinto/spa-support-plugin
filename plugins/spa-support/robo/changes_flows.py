import re
from urllib.parse import urlsplit

from .changes_ui import (
    alerts, assisted, control, element_type, ensure_scope, field, outcome, positive, required_text,
    review, submit_once, unique, visible,
)
from .errors import RoboError


STEP_FIELDS = ('Nome', 'Descrição', 'Retorno do passo', 'Retorno da edição do passo', 'Passo Ativo')


def code_id(value, prefix):
    parsed = re.fullmatch(rf'{prefix}([0-9]+)', value.strip(), re.I)
    if not parsed:
        raise ValueError(f'Informe o código {prefix} do objeto.')
    return positive(parsed[1], prefix)


def identity(page, workflow):
    from .queries_flow import FLOW_PATH, code_in, flows

    current = FLOW_PATH.search(urlsplit(page.url).path)
    if current and int(current[1]) == workflow and code_in(page, 'FLU', workflow).count():
        name = field(page, 'Nome do fluxo', required=False)
        if name is None:
            names = [candidate for candidate in visible(page.get_by_label(re.compile(r'^Nome\s*[:*]?$', re.I)))
                     if not candidate.locator('xpath=ancestor::dialog | ancestor::*[@role="dialog"]').count()]
            if len(names) != 1:
                raise RoboError('A ficha não exibiu um único Nome do fluxo.', code='controle_indisponivel')
            name = names[0]
        code = re.search(rf'\bFLU0*{workflow}\b', code_in(page, 'FLU', workflow).first.inner_text(), re.I)[0]
        return {'id': workflow, 'codigo': code.upper(), 'nome': name.input_value(), 'url': page.url}
    options = flows(page, workflow, by_id=True)
    if len(options['resultados']) != 1:
        raise RoboError('O código do fluxo não foi confirmado na interface.', code='fluxo_nao_confirmado')
    return options['resultados'][0]


def steps(page, step_id=None):
    from .queries_flow import step_rows, step_table

    table, code_column, name_column = step_table(page)
    return [row for row in step_rows(page, table, code_column, name_column) if step_id is None or row[0] == step_id]


def step_panel(page, step_id):
    from .queries_flow import PANEL, code_in, step_detail

    panels = page.locator(PANEL)
    existing = panels.filter(has=code_in(page, 'STP', step_id))
    if existing.count() == 1:
        return existing, step_detail(page, step_id, page.url, scope=existing)
    if panels.count():
        raise RoboError('Feche a configuração aberta para identificar o passo solicitado.', code='controle_indisponivel')
    current_url = page.url
    items = steps(page, step_id)
    if len(items) != 1 or len(items[0][3]) != 1:
        raise RoboError('Abra a página da tabela que mostre o STP exato e seu link na coluna Nome.', code='passo_nao_confirmado')
    link, _ = items[0][3][0]
    link.click()
    ensure_scope(page, current_url)
    if page.url == current_url:
        existing.wait_for(state='visible')
        return existing, step_detail(page, step_id, page.url, scope=existing)
    return page, step_detail(page, step_id, page.url)


def editable(scope, requested):
    fields = {}
    for name in STEP_FIELDS:
        control_ = field(scope, name, required=False)
        if control_ is None and name == 'Nome':
            control_ = field(scope, 'Nome do passo', required=False)
        if control_ is None or not control_.is_visible():
            if name in requested:
                raise RoboError(f'O campo {name} não está disponível para alteração direta.', code='controle_indisponivel')
            continue
        input_type = control_.get_attribute('type')
        text = element_type(control_) == 'textarea' or input_type in ('text', 'search')
        if element_type(control_) == 'input' and input_type is None:
            text = True
        if input_type == 'checkbox' and name == 'Passo Ativo':
            value = control_.is_checked()
        elif text and name != 'Passo Ativo':
            value = control_.input_value()
        elif name in requested:
            raise RoboError(f'O campo {name} usa um controle que exige interação assistida.', code='controle_indisponivel')
        else:
            continue
        if name in requested and not control_.is_editable():
            raise RoboError(f'O campo {name} está desabilitado.', code='controle_indisponivel')
        fields[name] = (control_, value)
    return fields


def attributes(scope):
    tab = control(scope, 'Atributos do formulário', roles=('tab', 'button', 'link'), required=False)
    if not tab:
        return assisted('A aba Atributos do formulário não foi identificada na configuração do passo.')
    tab.click()
    rows = scope.get_by_role('table').filter(has=scope.get_by_role('columnheader', name=re.compile(r'^(?:Código )?ATR$', re.I)))
    rows.wait_for(state='visible')
    table = unique(rows, 'atributos do formulário')
    headers = table.get_by_role('columnheader').all_inner_texts()
    return {'status': 'consultado', 'atributos_visiveis': [dict(zip(headers, row.get_by_role('cell').all_inner_texts()))
            for row in visible(table.locator('tbody tr'))]}


def flows_action(page, params):
    operation = params.get('operacao', 'consultar')
    if operation not in ('consultar', 'editar-passo'):
        return assisted('A operação exige inspeção e conferência pelos editores da skill spa-fluxos.', operacao=operation)
    flow = identity(page, code_id(required_text(params, 'codigo'), 'FLU'))
    if not params.get('passo'):
        if operation != 'consultar':
            raise ValueError('Informe o código STP em passo.')
        return {'status': 'consultado', 'fluxo': flow, 'passos_visiveis': [
            {'codigo': f'STP{step_id:06d}', 'nome': name} for step_id, name, _, _ in steps(page)
        ]}
    step_id = code_id(required_text(params, 'passo'), 'STP')
    scope, step = step_panel(page, step_id)
    if operation == 'consultar':
        section = params.get('secao', 'dados')
        if section not in ('dados', 'atributos'):
            return assisted('Use a seção dados ou atributos. Outras seções exigem leitura assistida no editor.', fluxo=flow, passo=step)
        record = attributes(scope) if section == 'atributos' else {'status': 'consultado', 'campos': {
            name: value for name, (_, value) in editable(scope, {}).items()
        }}
        return {'fluxo': flow, 'passo': step, **record}
    requested = params.get('campos')
    if not isinstance(requested, dict) or not requested or set(requested) - set(STEP_FIELDS):
        raise ValueError(f'Informe campos usando somente {", ".join(STEP_FIELDS)}.')
    fields = editable(scope, requested)
    actual = {name: current for name, (_, current) in fields.items()}
    for name, value in requested.items():
        if type(value) is not type(actual[name]) or (name == 'Nome' and not value.strip()):
            raise ValueError(f'O valor para {name} não é compatível com o campo apresentado.')
    button = control(scope, 'Atualizar passo', roles=('button',))
    details = {'acao': 'editar_passo', 'fluxo': flow, 'passo': step, 'atual': actual,
               'proposto': {**actual, **requested}, 'conclusao': 'Atualizar passo'}
    preview = review(page, params, 'editar_passo', details)
    if preview is not None:
        return preview
    for name, value in requested.items():
        editor, _ = fields[name]
        if isinstance(value, bool):
            editor.set_checked(value)
            observed = editor.is_checked()
        else:
            editor.fill(value)
            observed = editor.input_value()
        if observed != value:
            raise RoboError(f'O campo {name} diverge da conferência.', code='preenchimento_divergente')
    before = alerts(page)
    submit_once(params['confirmacao'], button)
    result = {**outcome(page, before), 'conferencia': details}
    try:
        ensure_scope(page, flow['url'])
        page.goto(flow['url'])
        ensure_scope(page, flow['url'])
        scope, step = step_panel(page, step_id)
        after = {name: value for name, (_, value) in editable(scope, requested).items() if name in requested}
    except Exception:
        return {**result, 'verificacao': 'Não foi possível reabrir e conferir os campos do passo.'}
    return {**result, 'status': 'verificado' if after == requested else 'resultado_incerto', 'campos_observados': after}
