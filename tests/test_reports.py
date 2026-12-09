import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins" / "spa-support"))
from robo.reports import COMMANDS


def dataset(path):
    html = path.read_text(encoding="utf-8")
    return json.loads(re.search(r'<script id="dados" type="application/json">(.*?)</script>',
                                html, re.S).group(1))


class Control:
    def __init__(self, page, key):
        self.page = page
        self.key = key

    def count(self):
        return int(self.key in self.page.screens[self.page.index])

    def is_visible(self):
        return True

    def wait_for(self, **kwargs):
        pass

    def evaluate(self, code):
        return self.page.screens[self.page.index][self.key]

    def inner_text(self, **kwargs):
        return self.page.screens[self.page.index][self.key]

    def click(self, **kwargs):
        self.page.index += 1

    def screenshot(self, *, path, **kwargs):
        Path(path).write_bytes(b"fixture screenshot")


class Screen:
    url = "https://spa.example.test/search"

    def __init__(self, *screens):
        self.screens = screens
        self.index = 0
        self.context = None

    def locator(self, key):
        return Control(self, key)


class BrowserTabs:
    def __init__(self, *tabs):
        self.pages = list(tabs)


def item(text, *links):
    return {"text": text, "links": list(links)}


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "sample.html"
        self.report = COMMANDS["spa-relatorio"]
        self.inventory = COMMANDS["spa-redundancia-atributo"]
        self.evidence = COMMANDS["spa-levantamento-evidencia"]

    def test_reports_escape_html_and_preserve_data_on_update(self):
        screen = Screen({})
        settings = {"output": str(self.path), "title": "Processos", "headers": ["Procedure", "Situação"],
                    "rows": [["0001", "</script><script>alert(1)</script>"]],
                    "report_links": [[["https://spa.example.test/procedures/0001"], ["javascript:alert(1)"]]]}
        self.report(screen, settings)
        first = dataset(self.path)
        self.assertEqual(first["registros"][0], ["0001", "</script><script>alert(1)</script>"])
        self.assertEqual(first["links"], [[["https://spa.example.test/procedures/0001"], []]])
        self.assertNotIn("</script><script>alert(1)</script>", self.path.read_text(encoding="utf-8"))
        self.report(screen, {**settings, "rows": [["0002", "Ativo"]], "report_links": None})
        self.assertEqual(dataset(self.path)["registros"], [["0002", "Ativo"]])

    def test_collects_visible_pages_and_compares_distinct_processes(self):
        headers = ["Procedure", "Situação", "Ações"]
        active = {"label": "Próxima", "rel": "next", "tag": "A", "type": "", "method": "",
                  "href": "https://spa.example.test/search?page=2", "disabled": False}
        screen = Screen(
            {"#result": {"headers": headers, "rows": [[item("001", "https://spa.example.test/procedures/1"),
                                                        item("Ativo"), item("Editar")]]},
             "#next": active, "#total": "Exibindo 1 a 1 de 2 resultados"},
            {"#result": {"headers": headers, "rows": [[item("002"), item("Pendente"), item("Editar")]]},
             "#next": {**active, "disabled": True}},
        )
        result = self.report(screen, {
            "output": str(self.path), "title": "Processos", "table_selector": "#result",
            "next_selector": "#next", "total_selector": "#total", "id_column": "Procedure",
            "columns": ["Procedure", "Situação"], "filter_columns": ["Situação"],
        })
        self.assertEqual(result["coverage"]["pages"], 2)
        self.assertEqual(result["coverage"]["distinct"], 2)
        self.assertFalse(result["coverage"]["partial"])
        self.assertEqual(dataset(self.path)["registros"], [["001", "Ativo"], ["002", "Pendente"]])

    def test_rejects_next_control_that_uses_an_action_method(self):
        screen = Screen({"table": {"headers": ["Nome"], "rows": [[item("Ana")]]}, ".next": {
            "label": "Próxima", "rel": "next", "tag": "A", "type": "", "method": "delete",
            "href": "https://spa.example.test/search?page=2", "disabled": False}})
        result = self.report(screen, {"output": str(self.path), "title": "Nome", "next_selector": ".next"})
        self.assertEqual(screen.index, 0)
        self.assertTrue(result["coverage"]["partial"])

    def test_duplicate_ids_cannot_satisfy_displayed_total(self):
        screen = Screen({"table": {"headers": ["Procedure"], "rows": [[item("001")], [item("001")]]}})
        result = self.report(screen, {"output": str(self.path), "title": "Processos",
                                     "id_column": "Procedure", "expected_total": 2})
        self.assertEqual(result["coverage"]["distinct"], 1)
        self.assertTrue(result["coverage"]["partial"])

    def test_does_not_replace_an_unrelated_file(self):
        self.path.write_text("<p>Outro relatório</p>", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.report(Screen({}), {"output": str(self.path), "title": "A", "headers": ["Nome"], "rows": []})
        self.assertEqual(self.path.read_text(encoding="utf-8"), "<p>Outro relatório</p>")

    def test_descriptive_report_keeps_sections_as_text(self):
        sections = [{"title": "Fluxo", "text": "Resultado por fluxo\n</script>"}]
        result = self.report(Screen({}), {"output": str(self.path), "title": "Diagnóstico", "sections": sections})
        self.assertEqual(result["section_count"], 1)
        self.assertEqual(dataset(self.path)["secoes"], sections)
        self.assertNotIn("Resultado por fluxo\\n</script>", self.path.read_text(encoding="utf-8"))

    def test_renders_decisions_with_the_skill_template(self):
        records = [["Fluxo FLU1", "Número (20)", "Referência", "Nome · Descrição · 12",
                    "Equivalente", "12", "Manter variável"]]
        result = self.inventory(Screen({}), {"output": str(self.path), "records": records})
        self.assertEqual(dataset(self.path)["registros"], records)
        self.assertEqual(dataset(self.path)["ambiente"], "https://spa.example.test")
        self.assertEqual(result["record_count"], 1)

    def test_redundancy_inventory_distinguishes_absence_and_judgment(self):
        screen = Screen({"#origins": {"text": "Origem A", "links": [], "selected": ["Variável B"]}})
        data = self.inventory(screen, {"targets": [
            {"label": "Origens", "selector": "#origins"},
            {"label": "Variável de negócio", "selector": "#variable"},
        ]})
        self.assertEqual(data["status"], "needs_assessment")
        self.assertEqual(data["observations"][0]["selected"], ["Variável B"])
        self.assertEqual(data["observations"][1]["status"], "not_found")

    def test_evidence_preserves_expected_and_observed_and_marks_unchecked(self):
        screen = Screen({"#cards": {"text": "2 de 3", "links": [], "selected": []}})
        screenshot = self.path.with_suffix(".png")
        draft = self.path.with_suffix(".json")
        result = self.evidence(screen, {
            "title": "Contagem", "symptom": "A lista falha", "expected": "3 cartões",
            "targets": [{"label": "Contagem", "selector": "#cards"}],
            "screenshot": str(screenshot), "screenshot_selector": "#cards", "screenshot_role": "expected",
            "output": str(draft),
        })
        self.assertTrue(screenshot.exists())
        self.assertEqual(json.loads(draft.read_text(encoding="utf-8")), result)
        self.assertEqual(result["draft"]["problem"]["expected"], "3 cartões")
        self.assertEqual(result["draft"]["project"]["image"]["role"], "expected")
        self.assertEqual(result["observations"][0]["text"], "2 de 3")
        self.assertEqual(result["draft"]["errbit"]["status"], "not_checked")
        self.assertEqual(result["status"], "draft_requires_review")

    def test_errbit_reads_only_observed_same_app_links_and_keeps_review_pending(self):
        screen = Screen({})
        errbit = Screen({"#summary": "Connection timeout", "#errors": [
            "https://tracker.example.test/apps/1/problems/2?redact=private",
            "https://tracker.example.test/apps/3/problems/4",
            "https://outside.example.test/apps/1/problems/2",
        ]})
        errbit.url = "https://tracker.example.test/apps/1"
        screen.context = BrowserTabs(screen, errbit)
        result = self.evidence(screen, {"title": "Falha", "symptom": "A página não abriu",
            "expected": "Página aberta", "errbit_url": errbit.url,
            "errbit_targets": {"message": "#summary", "links": "#errors"}})
        errbit_result = result["draft"]["errbit"]
        self.assertEqual(errbit_result["status"], "observed_requires_review")
        self.assertEqual(errbit_result["observations"]["message"], "Connection timeout")
        self.assertEqual(errbit_result["observations"]["links"], ["https://tracker.example.test/apps/1/problems/2"])

    def test_errbit_preserves_supplied_verification_when_no_tab_is_open(self):
        result = self.evidence(Screen({}), {"title": "Falha", "symptom": "Erro",
            "expected": "Tela carregada", "errbit_url": "https://tracker.example.test/apps/1",
            "errbit": {"status": "not_found", "summary": "App A, hoje, sem erro correspondente"}})
        self.assertEqual(result["draft"]["errbit"]["status"], "not_found")

    def test_document_inspection_reuses_only_the_known_model_tab(self):
        screen = Screen({})
        other = Screen({})
        other.url = "https://docs.google.com/document/d/not-the-model/edit"
        screen.context = BrowserTabs(screen, other)
        result = self.evidence(screen, {"title": "Falha", "symptom": "Erro",
            "expected": "Tela carregada", "inspect_document_model": True})
        self.assertEqual(result["document_inspection"]["status"], "model_not_open")


if __name__ == "__main__":
    unittest.main()
