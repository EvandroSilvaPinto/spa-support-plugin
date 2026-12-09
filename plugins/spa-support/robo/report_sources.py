import re
from urllib.parse import urlsplit

from playwright.sync_api import Error as PlaywrightError

from .report_capture import origin, single, visible_link


MODEL_URL = "https://docs.google.com/document/d/1Bw3QjyIPRp5XUbr2m89v8DrcO6iEfIZnv9xREAyxTiU"
ERRBIT_FIELDS = {"app", "period", "message", "location", "occurrences", "links"}
APP_PATH = re.compile(r"/apps/[\w-]+")
ERRBIT_TEXT = """el => {
    const privateArea = 'html, body, head, form, script, input, textarea, [hidden], ' +
        '[id*="session" i], [id*="cookie" i], [id*="params" i], [id*="request" i], ' +
        '[class*="session" i], [class*="cookie" i], [class*="params" i], [class*="request" i]';
    if (el.matches(privateArea)) return '';
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const parts = [];
    while (walker.nextNode() && parts.join(' ').length < 320) {
        const parent = walker.currentNode.parentElement;
        const inPrivateArea = parent.closest(privateArea);
        if (parent.getClientRects().length && getComputedStyle(parent).visibility === 'visible' &&
            (!inPrivateArea || !el.contains(inPrivateArea))) parts.push(walker.currentNode.nodeValue.trim());
    }
    return parts.filter(Boolean).join(' ').slice(0, 320);
}"""
ERRBIT_LINKS = """el => [el, ...el.querySelectorAll('a[href]')]
    .filter(link => link.matches('a[href]') && link.getClientRects().length && getComputedStyle(link).visibility === 'visible')
    .map(link => link.href).slice(0, 30)"""


def open_tabs(page):
    return getattr(getattr(page, "context", None), "pages", [])


def errbit_named(tab):
    if urlsplit(tab.url).scheme not in {"http", "https"}:
        return False
    try:
        return bool(re.search(r"\bErrbit\b", tab.title(), re.I))
    except PlaywrightError:
        return False


def error_links(links, site, app_path):
    if not app_path:
        return []
    problem = re.compile(re.escape(app_path) + r"/problems/[\w-]+/?")
    return list(dict.fromkeys(site + urlsplit(url).path for url in links
                             if visible_link(url, site) and problem.fullmatch(urlsplit(url).path)))


def observed_errbit(page, params):
    requested_url = params.get("errbit_url")
    targets = params.get("errbit_targets", {})
    if not isinstance(targets, dict) or not set(targets).issubset(ERRBIT_FIELDS):
        raise ValueError("errbit_targets aceita app, period, message, location, occurrences e links.")
    if requested_url:
        origin(requested_url)
    matches = [tab for tab in open_tabs(page) if tab is not page and
               (tab.url == requested_url if requested_url else errbit_named(tab))]
    if len(matches) != 1:
        message = ("Abra a aba autenticada do Errbit ou informe a URL exata de uma aba aberta."
                   if not matches else "Informe a URL exata da aba do Errbit a consultar.")
        return {"status": "blocked", "summary": message}
    tab = matches[0]
    site = origin(tab.url)
    path = urlsplit(tab.url).path
    inferred = APP_PATH.match(path)
    app_path = params.get("errbit_app_path") or (inferred[0] if inferred else "")
    if app_path and not APP_PATH.fullmatch(app_path):
        raise ValueError("O escopo errbit_app_path deve ter o formato /apps/<id>.")
    found = {}
    missing = []
    for field, selector in targets.items():
        if not isinstance(selector, str) or not selector.strip():
            raise ValueError(f"Informe um seletor CSS para Errbit {field}.")
        locator = single(tab, selector)
        if not locator:
            missing.append(field)
            continue
        if field == "links":
            value = error_links(locator.evaluate(ERRBIT_LINKS), site, app_path)
        else:
            raw = locator.evaluate(ERRBIT_TEXT)
            value = re.sub(r"\b(?:Bearer|Basic)\s+[\w+/=.-]+", "[credencial omitida]", raw, flags=re.I)
        if value:
            found[field] = value
        else:
            missing.append(field)
    return {"status": "observed_requires_review", "source": site + path, "observations": found,
            "not_observed": missing, "app_path": app_path,
            "summary": "Leitura limitada aos elementos informados da aba aberta. Confira app, período e relação com a ocorrência."}


def document_inspection(page):
    target = urlsplit(MODEL_URL)
    for tab in open_tabs(page):
        url = urlsplit(tab.url)
        if (url.scheme, url.netloc) == (target.scheme, target.netloc) and (
                url.path.rstrip("/") in {target.path, target.path + "/edit", target.path + "/view"}):
            return {"status": "model_open", "url": MODEL_URL,
                    "next_step": "Revise o rascunho antes de confirmar a cópia do modelo no Google Docs."}
    return {"status": "model_not_open", "url": MODEL_URL,
            "next_step": "Abra o modelo para conferir a estrutura. Confirme o rascunho antes de criar a cópia."}
