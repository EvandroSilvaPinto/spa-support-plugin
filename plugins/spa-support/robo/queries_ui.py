"""Shared, read-only DOM operations for SPA catalog queries."""

import re
import unicodedata
from urllib.parse import urljoin, urlsplit

from playwright.sync_api import Error, expect

from .errors import RoboError


EMPTY = re.compile(r"^(?:Nenhum(?:a)? (?:registro|resultado|dado|fluxo|passo|pessoa|usuário)[^.]*|Sem resultados\.?)$", re.I)
ACTION = re.compile(r"\b(?:deletar|excluir|remover|inativar|desativar|duplicar|salvar|atualizar)\b", re.I)
PAGER = ".pagination, .paginate, .dt-paging, .dataTables_paginate, nav[aria-label*='pagin' i]"
NEXT = re.compile(r"^(?:(?:página )?(?:próxim[oa]|seguinte)(?: página)?|next|›|»|>)$", re.I)


def value(params, key="valor"):
    text = str(params.get(key) or "").strip()
    if not text:
        raise ValueError(f"Informe {key}.")
    return text


def number(text, prefix=""):
    pattern = rf"(?:{prefix})?([0-9]+)" if prefix else r"([0-9]+)"
    match = re.fullmatch(pattern, text.strip(), flags=re.I)
    if not match or int(match[1]) <= 0:
        raise ValueError(f"Informe um ID válido{f' ou código {prefix}' if prefix else ''}.")
    return int(match[1])


def normalize(text):
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(letter for letter in decomposed if not unicodedata.combining(letter))


def matches(term, name):
    tokens = re.findall(r"\w+", normalize(term))
    return bool(tokens) and all(token in normalize(name) for token in tokens)


def results(items, limits=()):
    limits = list(dict.fromkeys(limits))
    if len(items) > 1:
        status = "ambiguo"
    elif limits:
        status = "parcial"
    elif items:
        status = "encontrado"
    else:
        status = "nao_encontrado"
    return {"status": status, "resultados": items, "limites": limits}


def visible(locator):
    return [element for element in locator.all() if element.is_visible()]


def same_origin(current, target):
    source, destination = urlsplit(current), urlsplit(target)
    return destination.scheme in ("http", "https") and (
        source.scheme, source.netloc
    ) == (destination.scheme, destination.netloc)


def can_read(link):
    details = link.evaluate("""a => ({
      method: a.getAttribute("data-method") || a.getAttribute("data-turbo-method") || "",
      hints: [a.getAttribute("title"), a.getAttribute("aria-label")].filter(Boolean).join(" "),
      confirms: a.hasAttribute("data-confirm") || a.hasAttribute("data-turbo-confirm"),
      download: a.hasAttribute("download")
    })""")
    return (
        details["method"].lower() in ("", "get")
        and not details["confirms"] and not details["download"]
        and not ACTION.search(details["hints"])
    )


def readable_url(page, link):
    href = (link.get_attribute("href") or "").strip()
    if not href or href.startswith("#") or not can_read(link):
        return None
    url = urljoin(page.url, href)
    return url if same_origin(page.url, url) else None


def open_page(page, url):
    origin = page.url
    if not same_origin(origin, url):
        raise RoboError("O link aponta para fora da instância do SPA.", code="interface")
    response = page.goto(url, wait_until="domcontentloaded")
    if not same_origin(origin, page.url) or re.search(r"/(?:sign_in|login)/?$", urlsplit(page.url).path):
        raise RoboError("A navegação saiu da sessão autenticada do SPA.", code="sessao")
    if response and response.status >= 400:
        raise RoboError(f"A página respondeu com HTTP {response.status}.", code="interface")


def catalog(page, label):
    exact = re.compile(rf"^{label}$", re.I)
    menu = page.locator("nav, [role=navigation], [role=menu], .sidebar, header")

    def links():
        return visible(menu.get_by_role("link", name=exact))

    def choose():
        options = {url for link in links() if (url := readable_url(page, link))}
        if len(options) > 1:
            raise RoboError(f"O menu oferece mais de um acesso para {label}.", code="interface")
        return next(iter(options), None)

    url = choose()
    if url:
        return url
    for title in ("Administração", "Cadastros", "Configurações", "Processos"):
        name = re.compile(rf"^{title}$", re.I)
        toggles = menu.get_by_role("button", name=name).or_(
            menu.get_by_role("link", name=name).and_(
                page.locator("[aria-expanded], [data-toggle='dropdown'], [data-bs-toggle='dropdown'], a[href='#']")
            )
        )
        choices = [element for element in visible(toggles) if element.get_attribute("aria-expanded") != "true"]
        if len(choices) == 1:
            choices[0].click(timeout=3000)
            url = choose()
            if url:
                return url
    return None


def field(scope, name):
    values = []
    labels = scope.get_by_label(name)
    controls = scope.locator("input:not([type='hidden']), textarea, select")
    for item in visible(labels.and_(controls)):
        observed = item.input_value().strip()
        if observed:
            values.append(observed)
    # Read-only details may use a definition list or a table.
    for label in visible(scope.get_by_text(name)):
        observed = label.evaluate("""label => {
          const sibling = label.nextElementSibling;
          if (label.matches("dt") && sibling?.matches("dd")) return sibling.innerText;
          if (label.matches("th") && sibling?.matches("td")) return sibling.innerText;
          if (label.matches("label:not([for])") && !label.querySelector("input, select, textarea")
              && sibling?.matches("output")) return sibling.innerText;
          return "";
        }""").strip()
        if observed:
            values.append(observed)
    distinct = list(dict.fromkeys(values))
    return distinct[0] if len(distinct) == 1 else None


def empty(scope):
    return bool(visible(scope.get_by_text(EMPTY)))


def filter_limits(scope):
    status = scope.get_by_label(re.compile(r"^(?:situação|status|ativos|publicação)$", re.I))
    if any(
        item.evaluate("""el => el.matches('select')
          && !!el.value && !/^(todos?|todas?|qualquer)$/i.test(el.selectedOptions[0]?.textContent.trim() || '')""")
        for item in visible(status)
    ):
        return ["A listagem tem um filtro de situação ativo."]
    search = scope.locator("input[type=search]")
    if any(item.input_value().strip() for item in visible(search)):
        return ["A listagem tem um filtro de pesquisa ativo."]
    return []


def paginated(page, scope, limits, *, pagination=None):
    """Yield each confirmed page and report interrupted or ambiguous traversal."""
    seen = set()
    pager = page if pagination is None else pagination
    while True:
        body = scope.inner_text(timeout=5000).strip()
        current = (page.url, body)
        if current in seen:
            limits.append("A paginação voltou a uma página já consultada.")
            return
        seen.add(current)
        start_url = page.url
        yield
        if page.url != start_url:
            limits.append("A consulta saiu da listagem antes do fim da paginação.")
            return
        controls = pager.locator("a[rel='next']").or_(pager.locator(PAGER).get_by_role("link", name=NEXT))
        controls = controls.or_(pager.locator(PAGER).get_by_role("button", name=NEXT))
        candidates = [
            item for item in visible(controls)
            if item.is_enabled() and not item.evaluate("el => !!el.closest('.disabled, [aria-disabled=true]')")
            and can_read(item)
        ]
        if not candidates:
            # Some layouts show only numbered page links.
            numbered = pager.locator(PAGER).get_by_role("link", name=re.compile(r"^[0-9]+$"))
            if len(visible(numbered)) > 1 and not visible(controls):
                limits.append("A paginação numérica não exibiu um controle Próxima reconhecível.")
            return
        if len(candidates) != 1:
            limits.append("Há mais de um controle Próxima na listagem.")
            return
        try:
            next_page = candidates[0]
            if next_page.evaluate("el => el.matches('a')"):
                href = next_page.get_attribute("href")
                if href and not href.startswith("#") and not readable_url(page, next_page):
                    limits.append("O próximo endereço da listagem não pôde ser confirmado.")
                    return
            next_page.click(timeout=5000)
            if not same_origin(start_url, page.url):
                limits.append("A paginação saiu da instância do SPA.")
                return
            if page.url == start_url:
                expect(scope).not_to_have_text(body, timeout=5000, use_inner_text=True)
        except (Error, AssertionError):
            limits.append("A próxima página da listagem não pôde ser confirmada.")
            return
