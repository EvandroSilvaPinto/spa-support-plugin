import sys
import unittest
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins" / "spa-support"))

from robo.queries import COMMANDS


FLOW = f"FLU{42:06}"
STEP = f"STP{43:06}"
OTHER_STEP = f"STP{11:06}"


class QueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        cls.browser = cls.playwright.chromium.launch(channel="msedge")
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        context = self.browser.new_context()
        self.addCleanup(context.close)
        self.page = context.new_page()
        self.routes = {
            "/": """
                <nav>
                  <a href="/flows">Fluxos de Trabalho</a>
                  <a href="/cadastro/pessoas">Pessoas</a>
                  <a href="/cadastro/usuarios">Usuários</a>
                </nav>
            """,
        }
        self.requests = []
        self.page.route("https://spa.example/**", self.handle_route)
        self.page.goto("https://spa.example/")

    def handle_route(self, route):
        url = urlsplit(route.request.url)
        key = url.path + ("?" + url.query if url.query else "")
        self.requests.append((route.request.method, key))
        html = self.routes.get(key)
        route.fulfill(status=200 if html else 404, content_type="text/html; charset=utf-8", body=html or "Inexistente")

    def query(self, suffix, valor, **kwargs):
        return COMMANDS["spa-" + suffix](self.page, {"valor": valor, **kwargs})

    def add_flow(self, steps=""):
        self.routes["/flows"] = '<a href="/flows/42">Análise de Recursos</a>'
        self.routes["/flows/42"] = (
            f'<h1>Dados do fluxo</h1><p>{FLOW}</p><label>Nome <input value="Análise de Recursos"></label>'
            + steps
        )

    def test_confirms_flow_code_and_official_form_name_for_id(self):
        self.add_flow()
        result = self.query("fluxo-por-id", FLOW)
        self.assertEqual(result["status"], "encontrado")
        self.assertEqual(result["resultados"][0]["nome"], "Análise de Recursos")
        self.assertEqual(result["resultados"][0]["id"], 42)

    def test_name_scan_reaches_later_pages_and_tolerates_accents_and_omissions(self):
        self.add_flow()
        self.routes["/flows?page=2"] = self.routes["/flows"]
        self.routes["/flows"] = (
            '<a href="/flows/12">Outra configuração</a>'
            '<nav aria-label="Paginação"><a rel="next" href="?page=2">Próxima</a></nav>'
        )
        result = self.query("fluxo-por-nome", "analise recursos")
        self.assertEqual(result["status"], "encontrado")
        self.assertEqual(result["resultados"][0]["id"], 42)

    def test_step_name_ignores_references_and_destructive_link_and_reads_dialog(self):
        self.add_flow(f"""
            <h2>Passos do fluxo</h2>
            <table>
              <thead><tr><th>Código</th><th>Nome</th><th>Próximos passos</th><th>Ações</th></tr></thead>
              <tbody>
                <tr><td>{OTHER_STEP}</td><td><a href="/steps/11/edit">Distribuir</a></td>
                    <td><a href="/steps/43/edit">Revisar</a></td><td></td></tr>
                <tr><td>{STEP}</td><td><a href="/steps/43/edit" onclick="document.querySelector('dialog').showModal(); return false;">Revisar</a></td>
                    <td></td><td><a href="/steps/43" data-method="delete">Deletar</a></td></tr>
              </tbody>
            </table>
            <dialog><h2>Revisar</h2><p>{STEP}</p><label>Nome <input value="Revisar"></label>
            <button onclick="this.closest('dialog').close()">Fechar configuração</button></dialog>
        """)
        result = self.query("passo-por-nome", "revisar", fluxo=FLOW)
        self.assertEqual(result["status"], "encontrado")
        self.assertEqual(result["resultados"][0]["id"], 43)
        self.assertEqual(result["resultados"][0]["fluxo"]["id"], 42)
        self.assertFalse(any(key.startswith("/steps/") for _, key in self.requests))

    def test_step_id_without_flow_uses_the_confirmed_read_only_link_as_template(self):
        self.add_flow(f"""
            <table><thead><tr><th>Código</th><th>Nome</th><th>Ações</th></tr></thead>
            <tbody><tr><td>{OTHER_STEP}</td><td><a href="/steps/11/edit">Distribuir</a></td>
            <td><a href="/steps/11" data-method="delete">Deletar</a></td></tr></tbody></table>
        """)
        self.routes["/steps/43/edit"] = (
            f'<h1>Dados do passo</h1><p>{STEP}</p><label>Nome <input value="Revisar"></label>'
        )
        result = self.query("passo-por-id", STEP.lower())
        self.assertEqual(result["status"], "encontrado", result)
        self.assertEqual(result["resultados"][0]["nome"], "Revisar")
        self.assertNotIn("fluxo", result["resultados"][0])
        self.assertNotIn(("GET", "/steps/43"), self.requests)

    def add_people(self):
        self.routes["/cadastro/pessoas"] = """
          <table><thead><tr><th>Nome</th></tr></thead><tbody>
            <tr><td><a href="/cadastro/pessoas/42/edit">Maria Oliveira</a></td></tr>
            <tr><td><a href="/cadastro/pessoas/53/edit">Maria Oliveira</a></td></tr>
          </tbody></table>
        """
        self.routes["/cadastro/usuarios"] = """
          <table><thead><tr><th>Usuário</th></tr></thead><tbody>
            <tr><td><a href="/cadastro/usuarios/258/edit">maria.o</a></td></tr>
          </tbody></table>
        """
        self.routes["/cadastro/pessoas/42/edit"] = """
          <label>Nome completo <input value="Maria Oliveira"></label>
          <a href="/cadastro/usuarios/258/edit">Usuário vinculado</a>
        """
        self.routes["/cadastro/pessoas/53/edit"] = """
          <label>Nome completo <input value="Maria Oliveira"></label>
          <p>Sem usuário vinculado</p>
        """
        self.routes["/cadastro/usuarios/258/edit"] = """
          <h1>Dados do usuário</h1><label>ID do usuário <input value="258"></label>
          <a href="/cadastro/pessoas/42/edit">Pessoa vinculada</a>
        """

    def test_exact_user_id_follows_person_link_without_treating_it_as_people(self):
        self.add_people()
        result = self.query("pessoa-por-id", "258")["resultados"][0]
        self.assertEqual((result["nome"], result["people"], result["id_usuario"]), ("Maria Oliveira", 42, 258))

    def test_people_keeps_explicitly_unlinked_user_distinct_from_unknown(self):
        self.add_people()
        result = self.query("pessoa-por-people", "53")["resultados"][0]
        self.assertEqual(result["people"], 53)
        self.assertIsNone(result["id_usuario"])
        self.assertEqual(result["vinculo"], "sem usuário vinculado")

    def test_account_menu_user_is_not_a_persons_linked_user(self):
        self.add_people()
        self.routes["/cadastro/pessoas/53/edit"] = """
            <nav><a href="/cadastro/usuarios/258/edit">Minha conta</a></nav>
            <label>Nome completo <input value="Maria Oliveira"></label>
        """
        result = self.query("pessoa-por-people", "53")
        self.assertEqual(result["status"], "parcial", result)
        self.assertEqual(result["resultados"][0]["people"], 53)
        self.assertIsNone(result["resultados"][0]["id_usuario"])

    def test_homonyms_have_people_and_user_results_for_each(self):
        self.add_people()
        result = self.query("pessoa-por-nome", "maria oliveira")
        self.assertEqual(result["status"], "ambiguo")
        self.assertEqual(
            [(item["people"], item["id_usuario"]) for item in result["resultados"]],
            [(42, 258), (53, None)],
        )


if __name__ == "__main__":
    unittest.main()
