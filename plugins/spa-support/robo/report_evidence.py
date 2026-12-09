import json

from .report_artifact import output_path, reference_time, write_text
from .report_capture import inspect_table, origin, single, visible_link
from .report_sources import MODEL_URL, document_inspection, observed_errbit


OBSERVE_ELEMENT = """el => {
    const visible = item => item.getClientRects().length && getComputedStyle(item).visibility === 'visible';
    const controls = [...el.querySelectorAll('select, input:checked')];
    if (el.matches('select, input:checked')) controls.unshift(el);
    const selected = controls.filter(visible).flatMap(control =>
        control.tagName === 'SELECT' ? [...control.selectedOptions].map(option => option.textContent.trim())
            : [...control.labels].map(label => label.innerText.trim()));
    return {
        text: el.innerText.trim(), selected,
        links: [...el.querySelectorAll('a[href]')].filter(visible).map(link => link.href)
    };
}"""

def observations(page, targets):
    if not isinstance(targets, list):
        raise ValueError("targets deve listar nomes e seletores observados na interface.")
    site = origin(page.url)
    measured = []
    for target in targets:
        label, selector = (target.get(key) for key in ("label", "selector"))
        if not all(isinstance(text, str) and text.strip() for text in (label, selector)):
            raise ValueError("Cada componente exige label e selector.")
        locator = page.locator(selector)
        count = locator.count()
        if target.get("count_only"):
            visible = sum(1 for item in locator.all() if item.is_visible())
            measured.append({"label": label, "status": "measured", "visible_count": visible})
        elif count == 1 and locator.is_visible():
            data = locator.evaluate(OBSERVE_ELEMENT)
            data["links"] = [url for url in data["links"] if visible_link(url, site)]
            measured.append({"label": label, "status": "observed", **data})
        else:
            status = "ambiguous" if count > 1 else "not_visible" if count else "not_found"
            measured.append({"label": label, "status": status, "matches": count})
    return measured


def evidence_image(page, params):
    if not params.get("screenshot"):
        return None
    role = params.get("screenshot_role", "context")
    if role not in {"context", "expected", "observed_fault"}:
        raise ValueError("screenshot_role aceita context, expected ou observed_fault.")
    path = output_path(params["screenshot"], ".png")
    selector = params.get("screenshot_selector")
    target = single(page, selector, wait=True) if selector else page
    if target is None:
        raise ValueError("Elemento para captura não está visível.")
    target.screenshot(path=str(path), timeout=5000, animations="disabled")
    return {"path": str(path), "role": role, "label": params.get("screenshot_label", "")}


def errbit_result(value):
    if value is None:
        return {"status": "not_checked", "summary": "Consulta ao Errbit pendente de avaliação."}
    if not isinstance(value, dict) or value.get("status") not in {
        "matched", "possible_match", "not_found", "not_applicable", "blocked",
    } or not value.get("summary"):
        raise ValueError("Informe situação e resumo da conferência no Errbit.")
    result = {"status": value["status"], "summary": value["summary"], "source": "conferência fornecida"}
    if value.get("url"):
        origin(value["url"])
        result["url"] = value["url"]
    return result


def evidence(page, params):
    if not all(isinstance(params.get(key), str) and params[key].strip() for key in ("title", "symptom", "expected")):
        raise ValueError("Informe title, symptom e expected para preparar a especificação.")
    if params.get("classification") == "improvement":
        return {"status": "classification_requires_review", "classification": "improvement"}
    draft_path = output_path(params["output"], ".json") if params.get("output") else None
    source = page.url
    observed = observations(page, params.get("targets", []))
    table = None
    if params.get("table_selector"):
        table = inspect_table(page, params["table_selector"], wait=True)
        table["visible_count"] = len(table["rows"])
        for row in table["rows"]:
            for cell in row:
                cell["links"] = [link for link in cell["links"] if visible_link(link, origin(source))]
    links = [{"label": "Tela observada", "url": source, "opened": True}]
    for link in params.get("screen_links", []):
        if not visible_link(link.get("url"), origin(source)) or not link.get("label"):
            raise ValueError("Informe rótulos e endereços de telas do mesmo SPA.")
        links.append({"label": link["label"], "url": link["url"], "opened": link["url"] == source})
    errbit = errbit_result(params.get("errbit"))
    if params.get("errbit") is None and any(params.get(key) for key in ("check_errbit", "errbit_url", "errbit_targets")):
        errbit = observed_errbit(page, params)
    image = evidence_image(page, params)
    result = {"status": "draft_requires_review", "classification": params.get("classification", "pending"),
              "reference": reference_time(params), "observations": observed, "table": table, "model": MODEL_URL,
              "draft": {
                  "title": params["title"],
                  "project": {"client": params.get("organization", ""), "image": image,
                              "requester": params.get("requester", "")},
                  "problem": {"symptom": params["symptom"], "expected": params["expected"],
                              "reported_obtained": params.get("reported_obtained", ""),
                              "context": params.get("context", {}), "patterns": params.get("patterns", ""),
                              "hypothesis": params.get("hypothesis", ""),
                              "not_verified": params.get("not_verified", [])},
                  "functional_requirements": params.get("functional_requirements", []),
                  "business_rules": params.get("business_rules", []), "screen_links": links, "errbit": errbit,
              }}
    if params.get("inspect_document_model"):
        result["document_inspection"] = document_inspection(page)
    if draft_path:
        result["output"] = str(draft_path)
        write_text(draft_path, json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return result
