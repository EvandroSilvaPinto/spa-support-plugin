import re

from . import changes_ui
from .changes_ui import (
    alerts, assisted, element_type, field, native_options, normalized, open_form, outcome,
    positive, procedure_ids, required_text, review, select2_options, selected_options, set_option, submit_once, unique, visible,
)
from .errors import RoboError


SQL_ARCHIVE = '''WITH entrada AS (
    SELECT ARRAY[{ids}]::bigint[] AS ids
),
lote AS MATERIALIZED (
    SELECT p.id, p.status
    FROM public.procedures p
    CROSS JOIN entrada e
    WHERE p.id = ANY(e.ids)
    ORDER BY p.id
    FOR UPDATE OF p
),
alterados AS (
    UPDATE public.procedures p
    SET status = 2
    FROM lote l
    CROSS JOIN entrada e
    WHERE p.id = l.id
      AND p.status = 0
      AND (
          SELECT count(*) = cardinality(e.ids) AND bool_and(status = 0)
          FROM lote
      )
    RETURNING p.id, p.status
)
SELECT id, status
FROM alterados
ORDER BY id;'''

RUBY_ARCHIVE = '''ids = [{ids}].uniq

raise "Informe pelo menos um ID de processo." if ids.empty?

Procedure.transaction do
  em_andamento = Procedure.where(id: ids).where("procedures.status = 0")
  ids_encontrados = em_andamento.order(:id).lock.pluck(:id)
  ids_invalidos = ids - ids_encontrados

  if ids_invalidos.any?
    raise "Processos ausentes ou fora de Em andamento: #{{ids_invalidos.join(', ')}}"
  end

  total = em_andamento.update_all("status = 2")
  raise "Esperado: #{{ids.length}}. Atualizados: #{{total}}." unless total == ids.length

  "Processos armazenados: #{{ids_encontrados.join(', ')}}"
end'''

RUBY_ORIGINAL = '''user = Person.find({people}).user
procedures = [{ids}]

procedures.each do |p|
  Procedure.find(p).update!(original_responsible: user)
end'''

OPTIONAL_FIELDS = {'script_de': ('Script de',), 'data': ('Data', 'Data do script'), 'hora': ('Hora', 'Hora do script')}
CONCLUSION_NAME = re.compile(r'^(?:salvar|agendar|executar|concluir|programar|enviar|tramit(ar|e))\b', re.I)


def find_optional(form, aliases):
    fields = [control for name in aliases if (control := field(form, name, required=False)) is not None]
    if len(fields) > 1:
        raise RoboError('Foram encontrados campos opcionais com rótulos equivalentes.', code='controle_indisponivel')
    return fields[0] if fields else None


def option_value(page, control, name, proposed):
    if element_type(control) != 'select':
        return control.input_value(), proposed
    current = selected_options(control)
    if proposed is None:
        return current, None
    if control.is_visible():
        options = native_options(control)
    elif len(current) == 1 and normalized(current[0]['nome']) == normalized(proposed):
        options = [{**current[0], 'habilitada': True}]
    else:
        search, choices = select2_options(page, control, proposed)
        options = [option for option, _ in choices]
        search.press('Escape')
    candidates = [option for option in options if normalized(option['nome']) == normalized(proposed)]
    if len(candidates) != 1 or not candidates[0]['habilitada']:
        raise RoboError(f'Identifique uma opção única e habilitada para {name}.', code='opcao_indisponivel')
    if candidates[0]['valor'] is None:
        raise RoboError(f'O campo {name} exige seleção assistida.', code='seletor_indisponivel')
    return current, candidates[0]


def options_and_controls(form):
    options = []
    selectors = ('button:not([aria-haspopup]):not([data-toggle="dropdown"]):not([data-bs-toggle="dropdown"]), '
                 'input[type="submit"], [role="menuitem"], .dropdown-menu a')

    def read(items, expander=None):
        for button in visible(items):
            if expander is None and button.locator('xpath=ancestor::*[@role="menu" or contains(concat(" ", normalize-space(@class), " "), " dropdown-menu ")]').count():
                continue
            name = ((button.get_attribute('value') if element_type(button) == 'input' else button.inner_text()) or '').strip()
            if not name or (expander is None and not CONCLUSION_NAME.search(name)):
                continue
            enabled = button.is_enabled() and button.get_attribute('aria-disabled') != 'true'
            enabled = enabled and 'disabled' not in (button.get_attribute('class') or '').split()
            options.append(({'nome': name, 'habilitada': enabled}, button, expander))

    read(form.locator(selectors))
    expanders = form.locator('button[aria-haspopup="menu"], button[data-toggle="dropdown"], button[data-bs-toggle="dropdown"]')
    for expander in visible(expanders):
        menu = expander.locator('xpath=..').locator('[role="menu"], .dropdown-menu')
        if menu.count() != 1 or not expander.is_enabled():
            continue
        was_open = menu.is_visible()
        if not was_open:
            expander.click()
        read(menu.locator('button, a, [role="menuitem"]'), expander)
        if not was_open:
            expander.click()
    return options


def form_script(page, params, script, kind, metadata):
    editor = open_form(page, 'Script', ('Novo processo', 'Ações'))
    if not editor.is_visible() or element_type(editor) != 'textarea':
        return assisted('O editor Script não está disponível como campo editável identificado.', script=script)
    form = unique(editor.locator('xpath=ancestor::form[1]'), 'formulário Script')
    actual = {'Script': editor.input_value()}
    proposed = {'Script': script}
    updates = []
    for key, aliases in OPTIONAL_FIELDS.items():
        desired = required_text(params, key) if key in params else None
        optional = find_optional(form, aliases)
        if optional is None:
            if desired is not None:
                raise RoboError(f'O campo {aliases[0]} não está disponível.', code='controle_indisponivel')
            continue
        before, after = option_value(page, optional, aliases[0], desired)
        actual[aliases[0]] = before
        proposed[aliases[0]] = before if desired is None else after
        if desired is not None and before != after:
            updates.append((optional, after))

    options = options_and_controls(form)
    conclusion = required_text(params, 'conclusao') if 'conclusao' in params else None
    requested = [(entry, button, expander) for entry, button, expander in options if entry['nome'] == conclusion]
    if conclusion and (len(requested) != 1 or not requested[0][0]['habilitada']):
        raise RoboError('A conclusão solicitada não está disponível ou é ambígua.', code='opcao_indisponivel')
    details = {
        'acao': kind, 'atual': actual, 'proposto': proposed, **metadata,
        'conclusao': conclusion, 'opcoes_conclusao': [entry for entry, _, _ in options],
    }
    if kind == 'armazenar_procedures' and conclusion is None:
        return {'status': 'escolher_conclusao', 'conferencia': details}
    preview = review(page, params, kind, details)
    if preview is not None:
        return preview
    editor.fill(script)
    if editor.input_value() != script:
        raise RoboError('O editor não preservou o texto do script.', code='preenchimento_divergente')
    for optional, value in updates:
        if isinstance(value, dict):
            set_option(optional, value, page=page)
        else:
            optional.fill(value)
            if optional.input_value() != value:
                raise RoboError('O valor apresentado difere da conferência.', code='preenchimento_divergente')
    # Fora de um lote autorizado, um script livre só é preenchido; o envio fica na interface.
    batch_save = changes_ui.BATCH_REVIEW is not None and conclusion == 'Salvar'
    if (kind == 'preparar_script' and not batch_save) or conclusion != 'Salvar':
        return {'status': 'preenchido', 'conferencia': details,
                'mensagem': 'O formulário foi preenchido. A conclusão escolhida deve ser acionada na interface.'}
    _, button, expander = requested[0]
    if expander is not None and not button.is_visible():
        expander.click()
    if not button.is_visible() or not button.is_enabled():
        return assisted('A conclusão está em um menu ou indisponível após o preenchimento.', conferencia=details)
    before = alerts(page)
    submit_once(params['confirmacao'], button)
    return {**outcome(page, before), 'conferencia': details,
            'verificacao': 'Confira os efeitos nas procedures antes de repetir.'}


def script_action(page, params):
    operation = params.get('operacao', 'preparar')
    if operation == 'preparar':
        return form_script(page, params, required_text(params, 'script'), 'preparar_script', {})
    if operation != 'armazenar':
        raise ValueError('Informe operacao preparar ou armazenar.')
    ids = procedure_ids(params)
    id_text = ', '.join(str(value) for value in ids)
    metadata = {'procedure_ids': ids, 'quantidade': len(ids), 'mudanca': 'Em andamento (0) → Armazenado (2)',
                'efeito': 'A gravação de status não cria movimentação no histórico.'}
    channel = params.get('canal')
    if channel is None:
        return {'status': 'escolher_canal', 'canais': ['ruby', 'sql'], 'conferencia': metadata}
    if channel == 'sql':
        return assisted('Modelo para revisão por quem tem conexão autorizada ao banco.',
                        script=SQL_ARCHIVE.format(ids=id_text), conferencia=metadata)
    if channel != 'ruby':
        raise ValueError('Informe canal ruby ou sql.')
    return form_script(page, params, RUBY_ARCHIVE.format(ids=id_text), 'armazenar_procedures', metadata)


def original_responsible(page, params):
    people = positive(params.get('people'), 'people')
    ids = procedure_ids(params)
    id_text = ', '.join(str(value) for value in ids)
    fixed = {**params, 'script_de': 'Responsável Original', 'conclusao': 'Salvar'}
    metadata = {'people': people, 'procedure_ids': ids, 'quantidade': len(ids),
                'efeito': 'Salvar executa o script imediatamente e altera o responsável original das procedures.'}
    return form_script(page, fixed, RUBY_ORIGINAL.format(people=people, ids=id_text), 'responsavel_original', metadata)
