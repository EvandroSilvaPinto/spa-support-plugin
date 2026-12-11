from pathlib import Path
import re

from .report_artifact import output_path, reference_time, write_html
from .report_apps_script import write_apps_script
from .report_capture import collect_table, origin, visible_link
from .report_evidence import evidence, observations


HERE = Path(__file__).resolve().parent
REDUNDANCY_TEMPLATE = HERE / "orientacoes/spa-redundancia-atributo/assets/referencias-por-fluxo.html"
REPORT_TEMPLATE = HERE / "report_template.html"
PREVIOUS_REPORT_TEMPLATES = (
    "a67ed853efd03bdf6795f438c27075d58011a58bdbcc8c9455351219bf48d0db",
    "3b42f49847520e0adea143ae31ba57ac8d4a241ce74cafbce128dd8123c2a091",
    "32131c0539fac7db5690b2646a23d55e732e515e9137b1723f9fe99794166f13",
    "4e5c015f20bbddfe0c841ffe094cc39f555607693578907340d2b2ecbfbca8dc",
)


def project_rows(headers, cells, params, site):
    columns = params.get("columns", headers)
    filters = params.get("filter_columns", [])
    id_column = params.get("id_column")
    requested = [*columns, *filters] + ([id_column] if id_column else [])
    if not columns or len(set(columns)) != len(columns) or set(requested).difference(headers):
        raise ValueError("As colunas do relatório e dos filtros devem corresponder aos cabeçalhos da tabela.")
    if set(filters).difference(columns):
        raise ValueError("Exiba no relatório as colunas usadas como filtro.")
    indexes = [headers.index(column) for column in columns]
    rows = [[row[index]["text"] for index in indexes] for row in cells]
    links = [[[link for link in row[index]["links"] if visible_link(link, site)] for index in indexes]
             for row in cells]
    ids = [row[headers.index(id_column)]["text"].strip() for row in cells] if id_column else []
    return columns, filters, rows, links, ids


def supplied_table(params):
    headers = params.get("headers")
    rows = params.get("rows")
    if (not isinstance(headers, list) or not headers or not all(isinstance(name, str) for name in headers)
            or len(set(headers)) != len(headers) or not isinstance(rows, list)
            or any(not isinstance(row, list) or len(row) != len(headers) for row in rows)):
        raise ValueError("Informe headers com nomes únicos e rows com o mesmo número de colunas.")
    links = params.get("report_links")
    if links is None:
        links = [[[] for _ in headers] for _ in rows]
    if (not isinstance(links, list) or len(links) != len(rows)
            or any(not isinstance(row, list) or len(row) != len(headers) for row in links)
            or any(not isinstance(cell, list) for row in links for cell in row)):
        raise ValueError("report_links deve conter uma lista de endereços por célula.")
    if any(value is not None and type(value) not in {str, int, float, bool} for row in rows for value in row):
        raise ValueError("As células devem conter números, texto ou valores vazios.")
    return headers, [[{"text": "" if text is None else str(text), "links": addresses}
                      for text, addresses in zip(row, link_row)] for row, link_row in zip(rows, links)]


def report(page, params):
    title = params.get("title")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Informe title com o título do relatório.")
    destination = params.get("output")
    apps_script = isinstance(destination, str) and destination.lower().endswith(".zip")
    output = output_path(destination, ".zip" if apps_script else ".html")
    site = origin(page.url)
    sections = params.get("sections")
    if "rows" in params or sections is not None:
        if sections is None:
            headers, cells = supplied_table(params)
        else:
            headers, cells = [], []
            if ("rows" in params or not isinstance(sections, list)
                    or any(not isinstance(item, dict) or set(item) != {"title", "text"}
                           or not all(isinstance(value, str) for value in item.values()) for item in sections)
                    or len({item["title"] for item in sections}) != len(sections)):
                raise ValueError("Use sections sem rows e com título único e texto em cada seção.")
        coverage = {"source": params.get("source", page.url), "pages": None,
                    "displayed_total": params.get("expected_total"), "notes": []}
        if not params.get("reference"):
            coverage["notes"].append("Momento da coleta fornecida não informado. A data exibida é a da geração.")
    else:
        headers, cells, coverage = collect_table(page, params)
    columns, filters, rows, links, ids = (
        project_rows(headers, cells, params, site) if sections is None else ([], [], [], [], [])
    )
    distinct = len(set(ids).difference({""})) if params.get("id_column") else len(rows)
    total = coverage["displayed_total"]
    if total is not None and distinct != total:
        coverage["notes"].append(f"Total exibido ({total}) difere da contagem coletada ({distinct}).")
    if total is None and sections is None:
        coverage["notes"].append("Total exibido não informado ou conferido.")
    if params.get("id_column") and distinct != len(rows):
        coverage["notes"].append("A coleta contém identificadores repetidos ou vazios.")
    coverage.update({"distinct": distinct, "partial": bool(coverage["notes"])})
    data = {"titulo": title, "orgao": params.get("organization", ""), "ambiente": site,
            "fonte": params.get("source") or coverage["source"], "referencia": reference_time(params),
            "cobertura": params.get("coverage", ""), "conferencia": coverage,
            "criterios": params.get("filters", {}), "colunas": columns, "filtros": filters,
            "tipos": params.get("column_types", {}), "registros": rows, "links": links}
    if sections is not None:
        data["secoes"] = sections
    if apps_script:
        write_apps_script(REPORT_TEMPLATE, output, data)
    else:
        write_html(REPORT_TEMPLATE, output, data, previous_templates=PREVIOUS_REPORT_TEMPLATES)
    result = {"output": str(output), "record_count": len(rows), "coverage": coverage,
              "format": "apps_script" if apps_script else "html"}
    if sections is not None:
        result["section_count"] = len(sections)
    return result


def redundancy(page, params):
    if "records" not in params:
        return {"status": "needs_assessment", "source": page.url,
                "observations": observations(page, params.get("targets", [])),
                "next_step": "Verifique a equivalência de cada origem e variável antes de formular a proposta."}
    records = params["records"]
    if (not isinstance(records, list) or any(not isinstance(row, list) or len(row) != 7
            or any(not isinstance(text, str) for text in row)
            or (row[5] and not re.fullmatch(r"[0-9]+", row[5])) for row in records)):
        raise ValueError("Cada referência exige sete campos de texto e ID numérico ou vazio na sexta coluna.")
    output = output_path(params.get("output"), ".html")
    data = {"fonte": params.get("source", page.url), "orgao": params.get("organization", ""),
            "ambiente": origin(page.url), "referencia": reference_time(params),
            "cobertura": params.get("coverage", ""), "registros": records}
    write_html(REDUNDANCY_TEMPLATE, output, data)
    return {"output": str(output), "record_count": len(records)}


COMMANDS = {"spa-relatorio": report, "spa-redundancia-atributo": redundancy,
            "spa-levantamento-evidencia": evidence}
