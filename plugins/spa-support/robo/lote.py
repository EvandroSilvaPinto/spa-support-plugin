"""Execução em lote: a IA descreve a tarefa repetitiva uma vez e o robô repete o trabalho.

Uma chamada `spa-lote` recebe a rotina, um modelo com marcadores `{{campo}}` e as linhas de
dados (lista JSON, arquivo .csv ou .json). O robô gera os itens, confere todos na mesma sessão
do navegador e devolve um resumo curto. Para alterações, a autorização é única: uma janela
mostra todos os itens, e cada item só é executado se o escopo observado continuar igual ao
conferido. O resultado completo fica gravado em arquivo; a saída padrão traz só o resumo.
"""

import csv
from datetime import datetime
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
from secrets import token_hex

from . import changes_ui
from .approval import confirm_action
from .changes import COMMANDS as CHANGES
from .changes_ui import new_receipt, receipt
from .errors import RoboError
from .queries import COMMANDS as QUERIES
from .session import session_context

# Trocar de usuário ou mesa muda o contexto da sessão no meio do lote.
BLOCKED = {'spa-mesa-de'}
# Campos que descrevem o estado da tela, não o que será gravado; mudam entre itens.
VOLATILE = {'atual', 'origem', 'opcoes_conclusao'}
SUCCESS = {'mensagem_recebida', 'verificado', 'consultado', 'ok'}
ALWAYS_STOP = {'resultado_incerto', 'falha_execucao', 'confirmacao_usada', 'confirmacao_desatualizada',
               'escopo_divergente', 'confirmacao_recusada'}
ERROR_TEXT = re.compile(r'\b(erro|error|falh|inv[aá]lid|n[aã]o foi poss[ií]vel|exception)', re.I)
PLACEHOLDER = re.compile(r'\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*(?:\|\s*(lista|int)\s*)?\}\}')
MAX_ITEMS = 500


def state_dir():
    appdata = os.environ.get('LOCALAPPDATA')
    base = Path(appdata) if appdata else Path(os.environ.get('XDG_STATE_HOME', Path.home() / '.local' / 'state'))
    folder = base / 'SPA Support' / 'lotes'
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def convert(value, kind, name):
    if kind == 'lista':
        if isinstance(value, list):
            return value
        return [part for part in re.split(r'[\s,;]+', str(value).strip()) if part]
    if kind == 'int':
        if not re.fullmatch(r'-?[0-9]+', str(value).strip()):
            raise ValueError(f'O campo {name} precisa ser um número inteiro.')
        return int(str(value).strip())
    return value


def render(value, row, line):
    """Substitui {{campo}} pelos valores da linha; um marcador sozinho preserva o tipo do valor."""
    if isinstance(value, dict):
        return {key: render(item, row, line) for key, item in value.items()}
    if isinstance(value, list):
        return [render(item, row, line) for item in value]
    if not isinstance(value, str):
        return value

    def lookup(match):
        name = match.group(1)
        if name not in row:
            raise ValueError(f'Linha {line}: falta a coluna {name} usada no modelo.')
        return convert(row[name], match.group(2), name)

    whole = PLACEHOLDER.fullmatch(value.strip())
    if whole:
        return lookup(whole)
    return PLACEHOLDER.sub(lambda match: str(lookup(match)), value)


def read_rows(params):
    rows = params.get('dados', [])
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError('Informe dados como uma lista de objetos.')
    filename = params.get('dados_arquivo')
    if filename:
        path = Path(filename)
        text = path.read_text(encoding='utf-8-sig')
        if path.suffix.lower() == '.json':
            loaded = json.loads(text)
            if not isinstance(loaded, list) or any(not isinstance(row, dict) for row in loaded):
                raise ValueError('O arquivo JSON de dados precisa conter uma lista de objetos.')
        elif path.suffix.lower() in ('.csv', '.txt'):
            dialect = csv.Sniffer().sniff(text.splitlines()[0] if text else ',', delimiters=',;\t')
            loaded = [{key.strip(): (value or '').strip() for key, value in row.items() if key}
                      for row in csv.DictReader(text.splitlines(), dialect=dialect)]
        else:
            raise ValueError('Use dados_arquivo com extensão .csv ou .json.')
        rows = [*rows, *loaded]
    return rows


def build_items(params):
    """Devolve [(params_do_item, linha_de_dados)]."""
    if params.get('retomar_de'):
        previous = json.loads(Path(params['retomar_de']).read_text(encoding='utf-8'))
        items = [(entry['params'], entry.get('dados')) for entry in previous.get('itens', [])
                 if entry.get('status') == 'nao_executado']
        return previous.get('rotina'), items
    explicit = params.get('itens', [])
    if not isinstance(explicit, list) or any(not isinstance(item, dict) for item in explicit):
        raise ValueError('Informe itens como uma lista de objetos de parâmetros.')
    items = [(item, None) for item in explicit]
    model = params.get('modelo')
    rows = read_rows(params)
    if rows and not isinstance(model, dict):
        raise ValueError('Informe modelo (objeto de parâmetros com marcadores {{campo}}) para usar dados.')
    if isinstance(model, dict):
        if not rows:
            raise ValueError('O modelo precisa de dados ou dados_arquivo.')
        items.extend((render(model, row, line), row) for line, row in enumerate(rows, 1))
    return params.get('rotina'), items


def without_url(context):
    return {key: value for key, value in context.items() if key != 'url'}


def scope(details):
    if isinstance(details, dict):
        return {key: scope(value) for key, value in details.items() if key not in VOLATILE}
    if isinstance(details, list):
        return [scope(value) for value in details]
    return details


def digest(salt, record):
    material = json.dumps([salt, record], ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(material.encode()).hexdigest()


def failure(error):
    if isinstance(error, RoboError):
        return {'status': error.code, 'mensagem': str(error)}
    if isinstance(error, ValueError):
        return {'status': 'entrada_invalida', 'mensagem': str(error)}
    # Mensagens do navegador podem conter texto digitado; não são repassadas.
    return {'status': 'falha_execucao', 'mensagem': 'Resultado indeterminado. Confira a tela antes de repetir.'}


def pick(result, fields):
    if not fields:
        return result
    return {key: result[key] for key in fields if key in result}


def save_result(rotina, entries, extra):
    path = state_dir() / f'resultado-{datetime.now():%Y%m%d-%H%M%S}-{token_hex(3)}.json'
    path.write_text(json.dumps({'rotina': rotina, **extra, 'itens': entries}, ensure_ascii=False, indent=1),
                    encoding='utf-8')
    return str(path)


def run_queries(page, rotina, items, params):
    handler = QUERIES[rotina]
    fields = params.get('campos')
    entries, compact = [], []
    for number, (item, row) in enumerate(items, 1):
        try:
            result = handler(page, item)
        except Exception as error:  # noqa: BLE001 - uma consulta com falha não interrompe as demais
            result = failure(error)
        entries.append({'n': number, 'dados': row, 'params': item, **result})
        compact.append({'n': number, **({'dados': row} if row else {'params': item}), **pick(result, fields)})
    statuses = [entry.get('status') for entry in entries]
    return {'status': 'lote_consultado', 'total': len(items), 'ambiguos': statuses.count('ambiguo'),
            'falhas': sum(1 for status in statuses if status not in SUCCESS and status != 'ambiguo'),
            'arquivo': save_result(rotina, entries, {}), 'itens': compact}


def collect_preview(page, params, action, details):
    return {'status': 'aguardando_confirmacao', 'acao': action, 'conferencia': details}


def lote_conferir(page, rotina, items, params):
    handler = CHANGES[rotina]
    context = without_url(session_context(page))
    planned, problems = [], []
    changes_ui.BATCH_REVIEW = collect_preview
    try:
        for number, (item, row) in enumerate(items, 1):
            if 'confirmacao' in item:
                problems.append({'n': number, 'status': 'entrada_invalida', 'mensagem': 'Não informe confirmacao nos itens.'})
                continue
            try:
                result = handler(page, item)
            except Exception as error:  # noqa: BLE001 - a conferência lista todos os itens com pendência
                result = failure(error)
            if result.get('status') != 'aguardando_confirmacao':
                problems.append({'n': number, 'dados': row, **{key: value for key, value in result.items()
                                                                if key in ('status', 'mensagem', 'motivo', 'canais')}})
                continue
            item_scope = scope(result['conferencia'])
            if rotina == 'spa-script' and item_scope.get('conclusao') != 'Salvar':
                problems.append({'n': number, 'dados': row, 'status': 'conclusao_necessaria',
                                 'mensagem': 'No lote, informe conclusao "Salvar" para cada script.'})
                continue
            planned.append({'n': number, 'dados': row, 'params': item, 'acao': result['acao'], 'escopo': item_scope})
    finally:
        changes_ui.BATCH_REVIEW = None
    if problems:
        return {'status': 'lote_com_pendencias', 'total': len(items), 'prontos': len(planned), 'pendencias': problems}
    record = {'rotina': rotina, 'contexto': context, 'itens': planned,
              'parar_em_erro': params.get('parar_em_erro', True) is not False}
    salt = token_hex(16)
    token = f'{salt}.{digest(salt, record)}'
    new_receipt(token, 'previa')
    (state_dir() / f'{hashlib.sha256(token.encode()).hexdigest()}.lote.json').write_text(
        json.dumps(record, ensure_ascii=False), encoding='utf-8')
    rows = [entry['dados'] for entry in planned]
    summary = ({'exemplo_item_1': planned[0]['escopo'], 'dados_por_item': rows} if all(rows)
               else {'itens': [entry['escopo'] for entry in planned]})
    return {'status': 'aguardando_confirmacao', 'confirmacao': token, 'contexto': context,
            'rotina': rotina, 'total': len(planned), **summary}


def load_record(token):
    if not isinstance(token, str) or not re.fullmatch(r'[0-9a-f]{32}\.[0-9a-f]{64}', token):
        raise RoboError('Use a confirmação do lote emitida pelo robô.', code='confirmacao_invalida')
    path = state_dir() / f'{hashlib.sha256(token.encode()).hexdigest()}.lote.json'
    if not path.is_file() or not receipt(token, 'previa').is_file():
        raise RoboError('O lote não consta nos registros locais. Gere uma nova conferência.', code='confirmacao_invalida')
    record = json.loads(path.read_text(encoding='utf-8'))
    salt = token.split('.', 1)[0]
    if not hmac.compare_digest(token, f'{salt}.{digest(salt, record)}'):
        raise RoboError('O registro do lote foi alterado. Gere uma nova conferência.', code='confirmacao_invalida')
    return record


def lote_executar(page, token):
    record = load_record(token)
    rotina, context = record['rotina'], record['contexto']
    handler = CHANGES[rotina]
    if without_url(session_context(page)) != context:
        raise RoboError('A sessão mudou desde a conferência do lote. Gere nova conferência.', code='confirmacao_desatualizada')
    if receipt(token, 'tentativa').is_file():
        raise RoboError('Este lote já foi executado. Confira o resultado gravado e o estado no SPA.', code='confirmacao_usada')
    details = {'acao': 'lote', 'rotina': rotina, 'quantidade': len(record['itens']),
               'itens': [entry['escopo'] for entry in record['itens']]}
    if not confirm_action('Autorizar lote', context, details, page=page):
        raise RoboError('O lote foi cancelado na janela de confirmação.', code='confirmacao_recusada')
    new_receipt(token, 'tentativa')

    expected = {}

    def verify(page, params, action, item_details):
        if without_url(session_context(page)) != context:
            raise RoboError('A sessão mudou durante o lote.', code='confirmacao_desatualizada')
        if action != expected['acao'] or scope(item_details) != expected['escopo']:
            raise RoboError('O item na tela difere do que foi autorizado.', code='escopo_divergente')
        return None

    entries, stopped = [], False
    changes_ui.BATCH_REVIEW = verify
    try:
        for index, entry in enumerate(record['itens']):
            base = {'n': entry['n'], 'dados': entry['dados'], 'params': entry['params']}
            if stopped:
                entries.append({**base, 'status': 'nao_executado'})
                continue
            expected.update(entry)
            try:
                result = handler(page, {**entry['params'], 'confirmacao': f'{token}#{index}'})
            except Exception as error:  # noqa: BLE001 - o lote registra a falha e para com segurança
                result = failure(error)
            messages = result.get('mensagens') or []
            status = result.get('status')
            if status == 'mensagem_recebida' and any(ERROR_TEXT.search(text) for text in messages):
                status = 'mensagem_de_erro'
            entries.append({**base, 'status': status, 'mensagens': messages,
                            **({'mensagem': result['mensagem']} if 'mensagem' in result else {})})
            if status not in SUCCESS and (record['parar_em_erro'] or status in ALWAYS_STOP):
                stopped = True
    finally:
        changes_ui.BATCH_REVIEW = None
    done = [entry for entry in entries if entry['status'] != 'nao_executado']
    ok = sum(1 for entry in done if entry['status'] in SUCCESS)
    path = save_result(rotina, entries, {'contexto': context})
    return {
        'status': 'lote_interrompido' if stopped else 'lote_concluido',
        'total': len(entries), 'executados': len(done), 'sucesso': ok, 'falhas': len(done) - ok,
        'nao_executados': len(entries) - len(done), 'arquivo': path,
        'itens': [{key: entry[key] for key in ('n', 'status', 'mensagens', 'mensagem', 'dados') if entry.get(key)}
                  for entry in done if entry['status'] not in SUCCESS] or 'todos com sucesso',
        **({'retomar': {'retomar_de': path}} if stopped else {}),
    }


def lote(page, params):
    if 'confirmacao' in params:
        return lote_executar(page, params['confirmacao'])
    rotina, items = build_items(params)
    if rotina in BLOCKED:
        raise ValueError(f'{rotina} troca a sessão e não pode ser usada em lote.')
    if rotina not in QUERIES and rotina not in CHANGES:
        raise ValueError('Informe em rotina uma consulta ou alteração do SPA (veja capacidades).')
    if not items:
        raise ValueError('O lote não tem itens. Informe itens, ou modelo com dados/dados_arquivo.')
    if len(items) > MAX_ITEMS:
        raise ValueError(f'Divida o trabalho em lotes de até {MAX_ITEMS} itens.')
    if rotina in QUERIES:
        return run_queries(page, rotina, items, params)
    return lote_conferir(page, rotina, items, params)


COMMANDS = {'spa-lote': lote}
