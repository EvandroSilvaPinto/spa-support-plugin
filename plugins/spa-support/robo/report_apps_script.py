import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile

from .report_artifact import render_html


PACKAGE_MARKER = b"SPA Support: relatorio Apps Script"
FILES = {"BI.html", "Code.gs", "appsscript.json"}
CODE = """function doGet() {
  const page = HtmlService.createHtmlOutputFromFile('BI');
  const url = ScriptApp.getService().getUrl();
  if (url) {
    const href = url.replace(/&/g, '&amp;').replace(/"/g, '&quot;');
    page.setContent(page.getContent().replace('href="#relatorio-publicado"', () => 'href="' + href + '"'));
  }
  return page.setTitle('BI de relatórios do SPA')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}
"""
MANIFEST = {
    "timeZone": "America/Cuiaba",
    "runtimeVersion": "V8",
    "webapp": {"access": "MYSELF", "executeAs": "USER_DEPLOYING"},
}


def write_apps_script(template, output, data):
    if output.exists():
        try:
            with ZipFile(output) as package:
                compatible = package.comment == PACKAGE_MARKER and set(package.namelist()) == FILES
        except BadZipFile:
            compatible = False
        if not compatible:
            raise ValueError("O ZIP existente não foi gerado pelo BI do SPA. Informe outro caminho.")

    html = render_html(template.read_text(encoding="utf-8"), {**data, "appsScript": True})
    with NamedTemporaryFile(dir=output.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        with ZipFile(temp, "w", ZIP_DEFLATED) as package:
            package.comment = PACKAGE_MARKER
            package.writestr("BI.html", html)
            package.writestr("Code.gs", CODE)
            package.writestr("appsscript.json", json.dumps(MANIFEST, indent=2) + "\n")
        temp.replace(output)
    finally:
        temp.unlink(missing_ok=True)
