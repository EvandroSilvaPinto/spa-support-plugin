"""Locate workflows and steps through the SPA's configuration screens."""

import re
from urllib.parse import urlsplit, urlunsplit

from playwright.sync_api import Error, TimeoutError, expect

from .errors import RoboError
from .queries_ui import (
    can_read, catalog, empty, field, filter_limits, matches, normalize, number,
    open_page, paginated, readable_url, results, value, visible,
)


FLOW_PATH = re.compile(r"/flows/([0-9]+)$")
STEP_PATH = re.compile(r"/steps/([0-9]+)(?:/edit)?/?$")
FLOW_NAME = re.compile(r"^Nome(?: do fluxo)?\s*:?\s*$", re.I)
STEP_NAME = re.compile(r"^Nome(?: do passo)?\s*:?\s*$", re.I)
PANEL = "dialog:visible, [role=dialog]:visible, .modal.show:visible, .modal.in:visible"


def flow_catalog(page):
    if urlsplit(page.url).path.rstrip("/").endswith("/flows"):
        return page.url
    return catalog(page, "Fluxos de Trabalho")


def flow_links(page):
    links = page.locator("a[href*='/flows/'], a[href^='flows/']")
    records = {}
    for link in visible(links):
        url = readable_url(page, link)
        name = link.inner_text().strip()
        match = FLOW_PATH.search(urlsplit(url).path) if url else None
        if match and name:
            records[int(match[1])] = {"id": int(match[1]), "nome": name, "url": url}
    return records


def code_in(scope, prefix, identity):
    code = re.compile(rf"\b{prefix}0*{identity}(?![0-9A-Za-z])", re.I)
    return scope.get_by_text(code).filter(visible=True)


def flow_detail(page, identity, url):
    open_page(page, url)
    path = FLOW_PATH.search(urlsplit(page.url).path)
    if not path or int(path[1]) != identity:
        raise RoboError("O endereço da ficha não corresponde ao fluxo esperado.", code="interface")
    form_name = field(page, FLOW_NAME)
    code = code_in(page, "FLU", identity)
    if not code.count() or not form_name:
        raise RoboError(f"Não foi possível confirmar o código e o campo Nome do fluxo {identity}.", code="interface")
    observed = re.search(rf"\bFLU0*{identity}\b", code.first.inner_text(), flags=re.I)[0]
    return {"id": identity, "codigo": observed.upper(), "nome": form_name, "url": page.url}


def flows(page, criterion, *, by_id):
    address = flow_catalog(page)
    if not address:
        return results([], ["O menu Fluxos de Trabalho não está disponível na interface observada."])
    if page.url != address:
        open_page(page, address)
    body = page.locator("body")
    limits = filter_limits(body)
    candidates = {}
    model = None
    for _ in paginated(page, body, limits):
        items = flow_links(page)
        model = next(iter(items.values()), model)
        if by_id:
            if criterion in items:
                candidates[criterion] = items[criterion]
                break
        else:
            candidates.update((key, item) for key, item in items.items() if matches(criterion, item["nome"]))
    if not model and not empty(body):
        limits.append("A listagem não exibiu fichas de fluxo reconhecíveis.")
    if by_id and not candidates and model:
        parts = urlsplit(model["url"])
        path = FLOW_PATH.sub(f"/flows/{criterion}", parts.path)
        candidates[criterion] = {"id": criterion, "url": urlunsplit(parts._replace(path=path, query="", fragment=""))}
    confirmed = []
    for identity, item in candidates.items():
        try:
            detail = flow_detail(page, identity, item["url"])
        except RoboError as exc:
            limits.append(str(exc))
            continue
        if by_id or matches(criterion, detail["nome"]):
            confirmed.append(detail)
    return results(confirmed, limits)


def step_table(page):
    name = re.compile(r"^\s*Nome(?: do passo)?\s*$", re.I)
    code = re.compile(r"^\s*(?:Código|STP)\s*$", re.I)
    tables = page.get_by_role("table").filter(
        has=page.get_by_role("columnheader", name=code)
    ).filter(has=page.get_by_role("columnheader", name=name))
    candidates = visible(tables)
    if len(candidates) != 1:
        raise RoboError("A tabela de passos com as colunas Código e Nome não pôde ser identificada.", code="interface")
    table = candidates[0]
    headers = table.get_by_role("columnheader").all_inner_texts()
    headers = [normalize(header.strip()) for header in headers]
    names = [index for index, header in enumerate(headers) if header in ("nome", "nome do passo")]
    codes = [index for index, header in enumerate(headers) if header in ("codigo", "stp")]
    if len(names) != 1 or len(codes) != 1:
        raise RoboError("As colunas Código e Nome não são inequívocas.", code="interface")
    return table, codes[0], names[0]


def step_rows(page, table, code_column, name_column):
    for row in visible(table.locator("tbody tr")):
        cells = row.get_by_role("cell")
        if cells.count() <= max(code_column, name_column):
            continue
        code = re.fullmatch(r"STP([0-9]+)", cells.nth(code_column).inner_text().strip(), flags=re.I)
        if not code:
            continue
        name_cell = cells.nth(name_column)
        identity = int(code[1])
        links = []
        for link in visible(name_cell.get_by_role("link")):
            url = readable_url(page, link)
            if url or (can_read(link) and (link.get_attribute("href") or "").startswith("#")):
                target = STEP_PATH.search(urlsplit(url).path) if url else None
                if not target or int(target[1]) == identity:
                    links.append((link, url))
        yield identity, name_cell.inner_text().strip(), row, links


def step_detail(page, identity, url, *, scope=None, flow=None):
    scope = page if scope is None else scope
    code = code_in(scope, "STP", identity)
    try:
        expect(code.first).to_be_visible(timeout=5000)
        name = field(scope, STEP_NAME)
    except (Error, AssertionError):
        name = None
    if not name:
        raise RoboError(f"Não foi possível confirmar o código e o campo Nome do passo {identity}.", code="interface")
    observed = re.search(rf"\bSTP0*{identity}\b", code.first.inner_text(), flags=re.I)[0]
    detail = {"id": identity, "codigo": observed.upper(), "nome": name, "url": url}
    if flow:
        detail["fluxo"] = flow
    return detail


def view_step(page, identity, links, flow):
    if len(links) != 1:
        raise RoboError(f"O passo {identity} não exibiu um link de ficha inequívoco na coluna Nome.", code="interface")
    link, url = links[0]
    original = page.url
    # The step editor is normally a modal loaded asynchronously from the row link.
    link.click(timeout=5000)
    panel = page.locator(PANEL)
    if page.url == original:
        try:
            expect(panel).to_have_count(1, timeout=5000)
        except AssertionError as exc:
            raise RoboError(f"O painel do passo {identity} não ficou disponível.", code="interface") from exc
        try:
            return step_detail(page, identity, url, scope=panel, flow=flow)
        finally:
            close = panel.get_by_role("button", name=re.compile(r"^(?:Fechar configuração|Fechar|Cancelar)$", re.I))
            controls = visible(close)
            if controls:
                controls[0].click(timeout=5000)
                expect(panel).to_have_count(0, timeout=5000)
    return step_detail(page, identity, page.url, flow=flow)


def steps_in_list(page, criterion, by_id, flow=None):
    try:
        table, code_column, name_column = step_table(page)
    except RoboError as exc:
        return results([], [str(exc)])
    wrapper = table.locator("xpath=ancestor::*[contains(concat(' ', normalize-space(@class), ' '), ' dataTables_wrapper ') or contains(concat(' ', normalize-space(@class), ' '), ' dt-container ')][1]")
    pagination = wrapper if wrapper.count() else page
    limits = filter_limits(pagination)
    confirmed = {}
    attempted = set()
    for _ in paginated(page, table, limits, pagination=pagination):
        listing_url = page.url
        for identity, name, _, links in step_rows(page, table, code_column, name_column):
            matched = identity == criterion if by_id else matches(criterion, name)
            if not matched or identity in attempted:
                continue
            attempted.add(identity)
            try:
                detail = view_step(page, identity, links, flow)
            except (RoboError, Error, AssertionError) as exc:
                limits.append(f"Ficha do passo {identity}: {exc}" if isinstance(exc, RoboError) else
                              f"A conferência da ficha do passo {identity} foi interrompida.")
            else:
                if by_id or matches(criterion, detail["nome"]):
                    confirmed[identity] = detail
            if by_id and identity in confirmed:
                return results(list(confirmed.values()), limits)
            if page.url != listing_url:
                # Browser navigation can reset client-side pagination.
                limits.append("A ficha abriu em outra página antes do fim da conferência da lista.")
                return results(list(confirmed.values()), limits)
            if page.locator(PANEL).count():
                limits.append("O painel de configuração permaneceu aberto.")
                return results(list(confirmed.values()), limits)
    if not attempted and not empty(table) and not list(step_rows(page, table, code_column, name_column)):
        limits.append("A tabela não exibiu linhas de passo reconhecíveis na última página.")
    return results(list(confirmed.values()), limits)


def step_url_model(page):
    """Find a read-only step link whose route is independent of a workflow ID."""
    try:
        table, code_column, name_column = step_table(page)
    except RoboError:
        return None
    for _, _, _, links in step_rows(page, table, code_column, name_column):
        for _, url in links:
            if url and re.fullmatch(r"/steps/[0-9]+(?:/edit)?/?", urlsplit(url).path):
                return url
    return None


def step_without_flow(page, criterion, by_id):
    model = step_url_model(page) if by_id else None
    if not model:
        global_catalog = catalog(page, "Passos(?: de Fluxo| de Fluxos| de Trabalho)?")
        if global_catalog:
            open_page(page, global_catalog)
            return steps_in_list(page, criterion, by_id)
    if by_id and not model:
        address = flow_catalog(page)
        if address:
            open_page(page, address)
            first_flow = next(iter(flow_links(page).values()), None)
            if first_flow:
                open_page(page, first_flow["url"])
                model = step_url_model(page)
    if not model:
        return results([], ["Informe o nome ou o ID do fluxo. A interface não mostrou uma busca global ou um link de ficha de passo utilizável."])
    parts = urlsplit(model)
    path = re.sub(r"(?<=/steps/)[0-9]+", str(criterion), parts.path)
    url = urlunsplit(parts._replace(path=path, query="", fragment=""))
    try:
        open_page(page, url)
        return results([step_detail(page, criterion, page.url)])
    except RoboError as exc:
        return results([], [str(exc)])


def query_flow_id(page, params):
    return flows(page, number(value(params), "FLU"), by_id=True)


def query_flow_name(page, params):
    return flows(page, value(params), by_id=False)


def query_step(page, params, *, by_id):
    raw = value(params)
    criterion = number(raw, "STP") if by_id else raw
    flow = str(params.get("fluxo") or "").strip()
    if not flow:
        return step_without_flow(page, criterion, by_id)
    by_flow_id = bool(re.fullmatch(r"(?:FLU)?[0-9]+", flow, flags=re.I))
    scope = flows(page, number(flow, "FLU") if by_flow_id else flow, by_id=by_flow_id)
    if len(scope["resultados"]) != 1:
        return {**results([], scope["limites"] + ["Identifique um único fluxo para consultar os passos."]),
                "fluxos_candidatos": scope["resultados"]}
    selected = scope["resultados"][0]
    if page.url != selected["url"]:
        open_page(page, selected["url"])
    steps = steps_in_list(page, criterion, by_id, selected)
    return results(steps["resultados"], steps["limites"] + scope["limites"])
