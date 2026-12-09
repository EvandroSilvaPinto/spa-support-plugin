import re

from .changes_ui import (
    alerts, assisted, control, element_type, ensure_scope, field, native_options, normalized, open_form, outcome,
    procedure_ids, review, select2_options, selected_options, set_option, submit_once, unique, visible,
)
from .errors import RoboError


ID_HEADERS = {'id', 'procedure id', 'procedure_id', 'id da procedure', 'id interno'}
RESULT_HEADERS = {'responsavel', 'responsavel atual', 'passo', 'passo atual', 'definitivo', 'provisorio'}
DESTINATIONS = {'responsavel': 'Mover para o Responsável', 'passo': 'Mover para o Passo'}


def result_rows(page):
    candidates = []
    for table in visible(page.get_by_role('table')):
        headings = [normalized(item.inner_text()) for item in table.get_by_role('columnheader').all()]
        id_columns = [index for index, heading in enumerate(headings) if heading in ID_HEADERS]
        if len(id_columns) == 1:
            candidates.append((table, headings, id_columns[0]))
    if len(candidates) != 1:
        raise RoboError('Não foi possível identificar a tabela pelo cabeçalho de ID interno.', code='lote_nao_conferido')
    table, headings, id_column = candidates[0]
    rows = {}
    for row in visible(table.locator('tbody tr')):
        cells = row.get_by_role('cell').all()
        if len(cells) != len(headings):
            raise RoboError('A tabela de resultados não permite conferir o lote por ID.', code='lote_nao_conferido')
        text = cells[id_column].inner_text().strip()
        if not re.fullmatch(r'[0-9]+', text) or int(text) in rows:
            raise RoboError('Os resultados têm IDs ausentes, ambíguos ou repetidos.', code='lote_nao_conferido')
        checkbox = unique(row.get_by_role('checkbox'), 'seleção de procedure')
        rows[int(text)] = ({'selecionada': checkbox.is_checked(), **{
            heading: cell.inner_text().strip()
            for heading, cell in zip(headings, cells) if heading in RESULT_HEADERS
        }}, checkbox)
    return rows


def pagination_control(page, direction):
    paginator = unique(page.locator('ul.pagination, nav.pagination, nav[aria-label="Paginação"]'), 'paginação', required=False)
    if paginator is None:
        return None
    labels = {'next': {'proxima', 'proximo', 'next', '›'}, 'prev': {'anterior', 'previous', 'prev', '‹'}}[direction]
    matches = []
    for item in visible(paginator.locator('a, button')):
        name = item.get_attribute('aria-label') or item.inner_text()
        rel = (item.get_attribute('rel') or '').split()
        if normalized(name) not in labels and direction not in rel:
            continue
        if item.is_enabled() and item.get_attribute('aria-disabled') != 'true':
            ancestor = item.locator('xpath=ancestor::li[1]')
            if not ancestor.count() or 'disabled' not in (ancestor.get_attribute('class') or '').split():
                matches.append(item)
    if len(matches) > 1:
        raise RoboError('A paginação do lote está ambígua.', code='lote_nao_conferido')
    if not matches and not paginator.locator('a, button').count():
        raise RoboError('A paginação não permite verificar os controles.', code='lote_nao_conferido')
    if not matches:
        visible_numbers = [item.inner_text().strip() for item in visible(paginator.locator('a, button'))]
        active = [item.inner_text().strip() for item in visible(paginator.locator('[aria-current="page"], li.active'))]
        if len(set(active)) == 1 and active[0].isdigit():
            current = int(active[0])
            moves = [int(number) for number in visible_numbers if number.isdigit()]
            if any(number > current if direction == 'next' else number < current for number in moves):
                raise RoboError('A paginação exige navegação assistida entre páginas numeradas.', code='lote_nao_conferido')
        elif any(number.isdigit() for number in visible_numbers):
            raise RoboError('A página atual não pôde ser identificada.', code='lote_nao_conferido')
    return matches[0] if matches else None


def turn_page(page, button, previous_ids):
    initial_url = page.url
    button.click()
    ensure_scope(page, initial_url)
    for _ in range(10):
        try:
            rows = result_rows(page)
            if rows and list(rows) != previous_ids:
                return rows
        except RoboError:
            pass
        page.wait_for_timeout(150)
    raise RoboError('A paginação não exibiu outros IDs conferíveis.', code='lote_nao_conferido')


def walk_pages(page, requested, select=False):
    rows = result_rows(page)
    seen = {}
    pages = []
    while True:
        if set(rows) - requested or set(rows) & set(seen):
            raise RoboError('A pesquisa retornou IDs a mais ou repetidos entre páginas.', code='lote_nao_conferido')
        pages.append(list(rows))
        for id_, (state, checkbox) in rows.items():
            if select:
                checkbox.check()
                state = {**state, 'selecionada': checkbox.is_checked()}
            seen[id_] = state
        next_page = pagination_control(page, 'next')
        if next_page is None:
            break
        if len(seen) >= len(requested):
            raise RoboError('Há mais páginas que as esperadas para o lote.', code='lote_nao_conferido')
        rows = turn_page(page, next_page, list(rows))
    if set(seen) != requested:
        missing = ', '.join(map(str, sorted(requested - set(seen))))
        raise RoboError(f'IDs ausentes na pesquisa: {missing}.', code='lote_nao_conferido')
    for previous_ids in reversed(pages[:-1]):
        previous = pagination_control(page, 'prev')
        if previous is None:
            raise RoboError('Não foi possível retornar às páginas para verificar o lote.', code='lote_nao_conferido')
        rows = turn_page(page, previous, list(rows))
        if list(rows) != previous_ids or any(state != seen[id_] for id_, (state, _) in rows.items()):
            raise RoboError('A seleção ou a composição do lote mudou durante a paginação.', code='lote_nao_conferido')
    if select:
        if not all(state['selecionada'] for state in seen.values()):
            raise RoboError('Nem todas as procedures permanecem selecionadas.', code='lote_nao_conferido')
        for page_ids in pages[1:]:
            next_page = pagination_control(page, 'next')
            if next_page is None:
                raise RoboError('Não foi possível revalidar a seleção das páginas do lote.', code='lote_nao_conferido')
            rows = turn_page(page, next_page, list(rows))
            if list(rows) != page_ids or any(state != seen[id_] for id_, (state, _) in rows.items()):
                raise RoboError('A seleção ou a composição do lote mudou durante a paginação.', code='lote_nao_conferido')
    return seen


def destination(page, params, key, name):
    field_control = field(page, name, required=False)
    value = params.get(key)
    if field_control is None or element_type(field_control) != 'select':
        raise RoboError(f'O campo {name} exige verificação assistida.', code='seletor_indisponivel')
    before = selected_options(field_control)
    native = field_control.is_visible()
    if value is None:
        if before and (not native or not field_control.locator('option[value=""]').count()):
            raise RoboError(f'O campo {name} já tem destino e não oferece opção vazia.', code='opcao_indisponivel')
        return field_control, before, None
    expected_id = None
    if isinstance(value, str) and value.strip():
        expected_name = value
    elif isinstance(value, dict) and isinstance(value.get('nome'), str) and isinstance(value.get('valor'), (str, int)):
        expected_name = value['nome']
        expected_id = str(value['valor'])
    else:
        raise ValueError(f'Informe {key} pelo nome exato ou pelo objeto nome e valor observado.')
    if native:
        options = native_options(field_control)
    else:
        try:
            search, pairs = select2_options(page, field_control, expected_name)
            options = [option for option, _ in pairs]
            search.press('Escape')
        except RoboError as error:
            raise RoboError(f'O campo {name} exige verificação assistida.', code='seletor_indisponivel') from error
    options = [item for item in options if item['habilitada'] and normalized(item['nome']) == normalized(expected_name)
               and (expected_id is None or item['valor'] == expected_id)]
    if len(options) != 1:
        raise RoboError(f'O destino {name} não tem uma opção única habilitada.', code='opcao_indisponivel')
    if options[0]['valor'] is None:
        raise RoboError(f'O campo {name} não expôs um identificador verificável.', code='seletor_indisponivel')
    return field_control, before, options[0]


def move_procedures(page, params):
    ids = procedure_ids(params)
    if all(params.get(key) is None for key in DESTINATIONS):
        raise ValueError('Informe ao menos um destino, responsavel ou passo.')
    query_field = open_form(page, 'Consulta SQL', ('Mover processos',))
    query = 'id in (' + ', '.join(map(str, ids)) + ')'
    form_url = page.url

    def search():
        query_field.fill(query)
        control(page, 'Pesquisar', roles=('button',)).click()
        ensure_scope(page, form_url)
        page.get_by_role('table').first.wait_for(state='visible')

    search()
    rows = walk_pages(page, set(ids))
    try:
        targets = {key: destination(page, params, key, name) for key, name in DESTINATIONS.items()}
    except RoboError as error:
        if error.code != 'seletor_indisponivel':
            raise
        return assisted(str(error), procedure_ids=ids, procedimentos=rows)
    flags = {}
    for name in ('Definitivo', 'Provisório'):
        key = normalized(name)
        checkbox = field(page, name, required=False)
        if key in params and not isinstance(params[key], bool):
            raise ValueError(f'{key} deve ser verdadeiro ou falso.')
        if checkbox is None and key in params:
            raise RoboError(f'O campo {name} não está disponível.', code='controle_indisponivel')
        before = checkbox.is_checked() if checkbox is not None else None
        flags[name] = (checkbox, before, params.get(key, before))
    candidates = [button for name in ('Mover', 'Mover Processos')
                  if (button := control(page, name, roles=('button',), required=False)) is not None]
    if len(candidates) != 1:
        raise RoboError('O botão de movimentação está ausente ou ambíguo.', code='controle_indisponivel')
    button = candidates[0]
    conclusion = button.inner_text().strip() or button.get_attribute('value')
    details = {'acao': 'mover_procedures', 'procedure_ids': ids, 'quantidade': len(ids), 'origem': rows,
               'destinos': {key: {'atual': before, 'proposto': after} for key, (_, before, after) in targets.items()},
               'opcoes': {key: {'atual': before, 'proposto': after} for key, (_, before, after) in flags.items()},
               'conclusao': conclusion}
    preview = review(page, params, 'mover_procedures', details)
    if preview is not None:
        return preview
    for target, before, after in targets.values():
        if after is not None:
            set_option(target, after, page=page)
        elif before:
            target.select_option(value='')
            if selected_options(target):
                raise RoboError('Um destino omitido permaneceu selecionado.', code='preenchimento_divergente')
    for checkbox, before, after in flags.values():
        if checkbox is not None:
            if before != after:
                checkbox.set_checked(after)
            if checkbox.is_checked() != after:
                raise RoboError('Um estado opcional diverge da conferência.', code='preenchimento_divergente')
    walk_pages(page, set(ids), select=True)
    for target, _, after in targets.values():
        expected = [{'nome': after['nome'], 'valor': after['valor']}] if after else []
        if selected_options(target) != expected:
            raise RoboError('Um destino mudou após a seleção do lote.', code='preenchimento_divergente')
    for checkbox, _, value in flags.values():
        if checkbox is not None and checkbox.is_checked() != value:
            raise RoboError('Uma opção mudou após a seleção do lote.', code='preenchimento_divergente')
    before = alerts(page)
    submit_once(params['confirmacao'], button)
    try:
        ensure_scope(page, form_url)
    except RoboError:
        return {'status': 'resultado_incerto', 'conferencia': details,
                'verificacao': 'A aba saiu do formulário. Confira o estado das procedures no SPA.'}
    result = {**outcome(page, before), 'conferencia': details}
    if not result['mensagens']:
        return result
    try:
        search()
        observed = walk_pages(page, set(ids))
    except Exception:
        return {**result, 'verificacao': 'Não foi possível reler os IDs. Confira o estado das procedures no SPA.'}
    for key, (_, _, target) in targets.items():
        if target and not all(normalized(row.get(key) or row.get(f'{key} atual') or '') == normalized(target['nome'])
                              for row in observed.values()):
            return {**result, 'estado_observado': observed, 'verificacao': 'O destino não foi confirmado para o lote.'}
    for name, (_, _, value) in flags.items():
        key = normalized(name)
        if key in params and not all(normalized(row.get(key, '')) in ({'sim', 'true'} if value else {'nao', 'false'})
                                     for row in observed.values()):
            return {**result, 'estado_observado': observed, 'verificacao': f'O estado de {name} não foi confirmado para o lote.'}
    return {**result, 'status': 'verificado', 'estado_observado': observed}
