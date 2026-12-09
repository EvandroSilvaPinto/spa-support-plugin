import re
from time import monotonic, sleep
import unicodedata
from urllib.parse import urlsplit

from playwright.sync_api import TimeoutError as PlaywrightTimeout


TABLE = """table => {
    const visible = el => el.getClientRects().length && getComputedStyle(el).visibility === 'visible';
    const head = [...(table.tHead?.rows || [])].filter(visible).at(-1)
        || [...table.rows].find(row => visible(row) && [...row.cells].some(cell => cell.tagName === 'TH'));
    const headers = head ? [...head.cells].filter(visible).map(cell => cell.innerText.trim()) : [];
    const rows = [...table.tBodies].flatMap(body => [...body.rows]).filter(row => row !== head && visible(row))
        .filter(row => !([...row.cells].length === 1 && row.cells[0].colSpan > 1 &&
            /nenhum|sem resultados|sem registros/i.test(row.innerText)))
        .map(row => [...row.cells].filter(visible).map(cell => ({
            text: cell.innerText.trim(),
            links: [...cell.querySelectorAll('a[href]')].filter(visible).map(link => link.href)
        })));
    return {headers, rows};
}"""

PAGINATION = """el => ({
    tag: el.tagName, type: el.type, label: el.getAttribute('aria-label') || el.title || el.innerText || '',
    rel: el.rel || '', href: el.href || '', method: el.dataset.method || el.dataset.turboMethod || '',
    disabled: !!el.closest('[aria-disabled="true"], .disabled, [disabled]'),
    hasSideEffect: el.matches('[download], [data-confirm], [data-turbo-confirm], [data-remote="true"]') ||
        Boolean(el.target && el.target !== '_self')
})"""


def origin(url):
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("O endereço precisa ser HTTP ou HTTPS sem credenciais.")
    return f"{parsed.scheme}://{parsed.netloc.lower()}"


def visible_link(url, site):
    try:
        return isinstance(url, str) and url == url.strip() and origin(url) == site
    except ValueError:
        return False


def single(page, selector, wait=False):
    locator = page.locator(selector)
    if wait:
        locator.wait_for(state="visible", timeout=3500)
    count = locator.count()
    if count and count != 1:
        raise ValueError(f"Use um seletor que identifique somente um elemento: {selector}")
    return locator if count and locator.is_visible() else None


def next_control(page, selector):
    locator = single(page, selector)
    if locator is None:
        return None
    control = locator.evaluate(PAGINATION)
    if control["disabled"]:
        return None
    label = unicodedata.normalize("NFKD", control["label"].casefold())
    label = "".join(ch for ch in label if not unicodedata.combining(ch)).strip()
    is_next = "next" in control["rel"].lower().split() or label in {
        "proxima", "proximo", "proxima pagina", "pagina seguinte", "seguinte", "next", "next page",
    }
    anchor = (control["tag"] == "A" and visible_link(control["href"], origin(page.url))
              and urlsplit(control["href"]).path == urlsplit(page.url).path)
    button = control["tag"] == "BUTTON" and control["type"] == "button"
    if not (is_next and (anchor or button) and control["method"].lower() in {"", "get"}
            and not control.get("hasSideEffect")):
        raise ValueError("O controle informado não é uma paginação de leitura verificável.")
    return locator


def displayed_total(page, params):
    if "expected_total" in params:
        total = params["expected_total"]
        if type(total) is not int or total < 0:
            raise ValueError("expected_total deve ser um número inteiro não negativo.")
        return total
    selector = params.get("total_selector")
    if selector:
        total_text = single(page, selector, wait=True).inner_text()
        last = re.search(r"\bde\s+(\d[\d.\u00a0]*)\s*(?:registros?|resultados?|itens)?\s*$",
                         total_text, re.I)
        standalone = re.fullmatch(r"\s*(?:total\s*:?\s*)?(\d[\d.\u00a0]*)\s*(?:registros?|resultados?|itens)?\s*",
                                  total_text, re.I)
        match = last or standalone
        if not match:
            raise ValueError("O total observado é ambíguo. Informe o número como expected_total.")
        return int(match[1].replace(".", "").replace("\u00a0", ""))
    return None


def inspect_table(page, selector, wait=False):
    table = single(page, selector, wait)
    if table is None:
        raise ValueError(f"Tabela visível ausente: {selector}")
    return table.evaluate(TABLE)


def collect_table(page, params):
    selector = params.get("table_selector", "table")
    next_selector = params.get("next_selector", 'a[rel~="next"]')
    limit = params.get("max_pages", 100)
    if type(limit) is not int or not 1 <= limit <= 1000:
        raise ValueError("max_pages deve estar entre 1 e 1000.")
    total = displayed_total(page, params)
    initial_url = page.url
    current = inspect_table(page, selector, wait=True)
    headers = current["headers"]
    if not headers or len(set(headers)) != len(headers):
        raise ValueError("A tabela precisa exibir cabeçalhos únicos.")
    records, notes, seen = [], [], []
    for _ in range(limit):
        seen.append(current)
        records.extend(row for row in current["rows"] if len(row) == len(headers))
        if any(len(row) != len(headers) for row in current["rows"]):
            notes.append("Há linhas com estrutura diferente do cabeçalho, omitidas da coleta.")
        try:
            forward = next_control(page, next_selector)
        except ValueError as error:
            notes.append(str(error))
            break
        if forward is None:
            break
        if len(seen) == limit:
            notes.append(f"Limite de {limit} páginas atingido.")
            break
        try:
            forward.click(timeout=3500)
        except PlaywrightTimeout:
            notes.append("O controle de próxima página não respondeu.")
            break
        deadline = monotonic() + 4
        new_table = current
        while monotonic() < deadline and (new_table == current or not new_table["headers"]):
            if origin(page.url) != origin(initial_url):
                notes.append("A origem da página mudou durante a paginação.")
                break
            table = single(page, selector)
            if table is not None:
                new_table = table.evaluate(TABLE)
            if new_table == current or not new_table["headers"]:
                sleep(0.08)
        if new_table["headers"] != headers or new_table in seen:
            notes.append("A próxima página não apresentou uma tabela nova com os mesmos cabeçalhos.")
            break
        current = new_table
    return headers, records, {
        "source": initial_url, "pages": len(seen), "displayed_total": total, "notes": list(dict.fromkeys(notes)),
    }
