import json
import subprocess
import sys
import os
import tempfile
import unittest
from pathlib import Path


PLUGIN = Path(__file__).resolve().parents[1] / 'plugins' / 'spa-support'


class RobotContractTests(unittest.TestCase):
    def robot(self, *args, env=None):
        response = subprocess.run(
            [sys.executable, '-B', str(PLUGIN / 'spa_robo.py'), *args],
            capture_output=True, text=True, encoding='utf-8', env=env,
        )
        return json.loads(response.stdout)

    def test_all_skills_have_a_registered_python_command(self):
        response = subprocess.run(
            [sys.executable, '-B', str(PLUGIN / 'spa_robo.py'), 'capacidades'],
            capture_output=True, text=True, encoding='utf-8', check=True,
        )
        capabilities = json.loads(response.stdout)
        self.assertEqual(capabilities['navegador_padrao'], 'chrome')
        self.assertEqual(capabilities['login_padrao'], 'senha')
        names = {skill.parent.name for skill in (PLUGIN / 'skills').glob('*/SKILL.md')}
        self.assertEqual(set(capabilities['comandos']), names)
        for name in names:
            skill = (PLUGIN / 'skills' / name / 'SKILL.md').read_text(encoding='utf-8')
            self.assertIn(f'orientacao --rotina {name}', skill)
            self.assertLess(len(skill.splitlines()), 13)
            guide = self.robot('orientacao', '--rotina', name)
            self.assertEqual(guide['status'], 'ok')
            self.assertEqual(guide['rotina'], name)
            self.assertIn('sessao', guide['uso'])
            self.assertTrue(guide['procedimento'])

    def test_saved_addresses_persist_without_opening_browser(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {**os.environ, 'LOCALAPPDATA': folder}
            first = self.robot('ambiente-salvar', '--ambiente', 'https://spa.pge.mt.gov.br/', env=env)
            self.assertEqual(first['status'], 'ambiente_salvo')
            second = self.robot('ambiente-salvar', '--ambiente', 'https://spa.example.test/', env=env)
            self.assertEqual(second['status'], 'ambiente_salvo')
            saved = self.robot('ambientes', env=env)
            self.assertEqual(saved['ambientes'], ['https://spa.example.test', 'https://spa.pge.mt.gov.br'])
            invalid = self.robot('ambiente-salvar', '--ambiente', 'http://spa.example.test', env=env)
            self.assertEqual(invalid['status'], 'entrada_invalida')

    def test_spa_login_default_is_saved_per_site(self):
        with tempfile.TemporaryDirectory() as folder:
            env = {**os.environ, 'LOCALAPPDATA': folder}
            config = Path(folder) / 'SPA Support' / 'ambientes.json'
            config.parent.mkdir()
            config.write_text('["https://spa.pge.mt.gov.br", "https://spa.example.test"]', encoding='utf-8')
            site = 'https://spa.pge.mt.gov.br'
            result = self.robot('login-padrao', '--ambiente', site, '--login', 'google_auto',
                                '--conta-google', 'conta@example.test', env=env)
            self.assertEqual(result['status'], 'login_padrao_salvo')
            self.robot('ambiente-salvar', '--ambiente', site, env=env)
            preference = self.robot('login-padrao', '--ambiente', site, env=env)
            self.assertEqual(preference['login'], 'google_auto')
            self.assertEqual(preference['conta_google'], 'conta@example.test')
            other = self.robot('login-padrao', '--ambiente', 'https://spa.example.test', env=env)
            self.assertEqual(other['login'], 'senha')
