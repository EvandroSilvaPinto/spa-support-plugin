"""Look up people and their linked users without conflating their identifiers."""

import re
from urllib.parse import urlsplit

from .errors import RoboError
from .queries_ui import catalog, empty, field, filter_limits, matches, number, open_page, paginated, readable_url, results, value, visible


PERSON_NAME = re.compile(r"^Nome(?: completo| da pessoa)?\s*:?\s*$", re.I)
PEOPLE = re.compile(r"^(?:People(?: \(ID da pessoa\))?|ID da pessoa)\s*:?\s*$", re.I)
USER_ID = re.compile(r"^(?:ID do usuário|Usuário vinculado \(ID\))\s*:?\s*$", re.I)
PERSON_LINK = re.compile(r"^(?:Pessoa(?: vinculada)?|Ficha da pessoa|Ver pessoa)\s*:?\s*$", re.I)
USER_LINK = re.compile(r"^(?:Usuário(?: vinculado)?|Ficha do usuário|Ver usuário)\s*:?\s*$", re.I)
UNLINKED = re.compile(r"^\s*(?:sem|nenhum) usuário vinculado\.?\s*$", re.I)
ID_END = re.compile(r"/([0-9]+)(?:/(?:edit|show))?/?$")
CONTENT_LINKS = "a[href]:not(nav a, header a, [role=navigation] a, [role=menu] a, .sidebar a)"


def route_id(base, address):
    if not address:
        return None
    path = urlsplit(address).path
    found = ID_END.search(path)
    if found and (not base or path[:found.start()] == urlsplit(base).path.rstrip("/")):
        return int(found[1]) or None
    return None


def field_id(scope, label):
    observed = field(scope, label)
    if observed and re.fullmatch(r"[0-9]+", observed):
        return int(observed) or None
    return None


def linked_record(page, base, label):
    """Use a link in the detail's relationship field, never an unrelated account link."""
    linked = {}
    for link in visible(page.locator(CONTENT_LINKS)):
        url = readable_url(page, link)
        identity = route_id(base, url)
        if not identity:
            continue
        context = link.evaluate("""link => [
          link.innerText,
          link.getAttribute("aria-label"),
          link.getAttribute("title"),
          link.closest("tr")?.querySelector("th")?.innerText,
          link.closest("dd")?.previousElementSibling?.innerText,
          link.parentElement?.previousElementSibling?.matches("label")
            ? link.parentElement.previousElementSibling.innerText : null
        ].filter(Boolean)""")
        if any(label.fullmatch(text.strip()) for text in context):
            linked[identity] = url
    return next(iter(linked.items())) if len(linked) == 1 else (None, None)


def list_items(page, directory, *, search_id=None, search_name=None):
    open_page(page, directory)
    body = page.locator("body")
    limits = filter_limits(body)
    candidates = {}
    seen_records = False
    for _ in paginated(page, body, limits):
        # Keep only links in the catalog content, outside account/navigation menus.
        for link in visible(page.locator(CONTENT_LINKS)):
            url = readable_url(page, link)
            identity = route_id(directory, url)
            if not identity:
                continue
            seen_records = True
            if search_id == identity:
                return {identity: url}, limits
            if search_name is not None:
                row = link.locator("xpath=ancestor::tr[1]")
                name = link.inner_text().strip()
                if not name and row.count():
                    name = field(row, PERSON_NAME) or ""
                if matches(search_name, name):
                    candidates[identity] = url
    if not seen_records and not empty(body):
        limits.append("A listagem não exibiu fichas de cadastro reconhecíveis.")
    return candidates, limits


def person_detail(page, people, url, people_catalog, user_catalog, expected_user=None):
    open_page(page, url)
    displayed = field_id(page, PEOPLE)
    actual = route_id(people_catalog, page.url)
    if not actual or actual != people or (displayed and displayed != people):
        raise RoboError("O People da ficha não corresponde ao cadastro pesquisado.", code="interface")
    name = field(page, PERSON_NAME)
    if not name:
        raise RoboError(f"O nome completo de People {people} não pôde ser confirmado.", code="interface")
    shown_user = field_id(page, USER_ID)
    linked_user, _ = linked_record(page, user_catalog, USER_LINK)
    evidence = {item for item in (shown_user, linked_user, expected_user) if item}
    unlinked = bool(visible(page.get_by_text(UNLINKED)))
    identity = next(iter(evidence)) if len(evidence) == 1 and not unlinked else None
    status = "confirmado" if identity else "não confirmado"
    if unlinked and not evidence:
        status = "sem usuário vinculado"
    detail = {"nome": name, "people": people, "id_usuario": identity, "vinculo": status, "url": page.url}
    for key, text in (("unidade", r"Unidade"), ("situacao", r"Situação")):
        observed = field(page, re.compile(rf"^{text}\s*:?\s*$", re.I))
        if observed:
            detail[key] = observed
    return detail


def handle_user(page, identity, url, people_catalog, user_catalog, limits):
    open_page(page, url)
    user = route_id(user_catalog, page.url)
    displayed = field_id(page, USER_ID)
    if user != identity or (displayed and displayed != identity):
        limits.append("O ID do usuário na ficha não corresponde ao cadastro pesquisado.")
        return []
    people, address = linked_record(page, people_catalog, PERSON_LINK)
    if people:
        try:
            return [person_detail(page, people, address, people_catalog, user_catalog, expected_user=identity)]
        except RoboError as exc:
            limits.append(str(exc))
    else:
        limits.append("A ficha do usuário não exibiu um vínculo inequívoco com o cadastro da pessoa.")
    return [{"nome": None, "people": None, "id_usuario": identity, "vinculo": "não confirmado", "url": url}]


def query_person(page, params, *, mode):
    raw = value(params)
    as_user = mode == "usuario"
    identity = None if mode == "nome" else number(raw)
    people_catalog = catalog(page, "Pessoas")
    user_catalog = catalog(page, "Usuários")
    directory = user_catalog if as_user else people_catalog
    if not directory:
        source = "Usuários" if as_user else "Pessoas"
        return results([], [f"O menu {source} não está disponível na interface observada."])
    candidates, limits = list_items(page, directory, search_id=identity, search_name=raw if mode == "nome" else None)
    confirmed = []
    for candidate, address in candidates.items():
        try:
            if as_user:
                confirmed.extend(handle_user(page, candidate, address, people_catalog, user_catalog, limits))
            else:
                detail = person_detail(page, candidate, address, people_catalog, user_catalog)
                if mode != "nome" or matches(raw, detail["nome"]):
                    confirmed.append(detail)
        except RoboError as exc:
            limits.append(str(exc))
    for item in confirmed:
        if item["people"] and item["vinculo"] == "não confirmado":
            limits.append(f"O usuário vinculado a People {item['people']} não pôde ser confirmado.")
    return results(confirmed, limits)
