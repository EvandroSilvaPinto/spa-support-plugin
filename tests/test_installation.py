import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parents[1] / 'plugins' / 'spa-support'
sys.path.insert(0, str(PLUGIN))

from robo import browser_profile, installation


class ShortcutTests(unittest.TestCase):
    def test_native_hook_invokes_idempotent_windows_setup(self):
        hook = json.loads((PLUGIN / 'hooks.json').read_text(encoding='utf-8'))
        self.assertEqual(hook['spa-support-install']['SessionStart'][0]['command'],
                         'python -B -m robo.installation')
        output = io.StringIO()
        with patch.object(installation, 'site_settings', return_value={'https://spa.example.test': {}}), \
                patch.object(installation, 'ensure_desktop_shortcut', return_value='SPA.lnk') as shortcut, \
                redirect_stdout(output):
            installation.run_hook()
        shortcut.assert_called_once_with('https://spa.example.test', 'chrome')
        self.assertEqual(json.loads(output.getvalue()), {})

    def test_local_setup_points_at_pge_mt_on_new_install(self):
        with patch.object(installation, 'site_settings', return_value={}), \
                patch.object(installation, 'ensure_desktop_shortcut', return_value='SPA.lnk') as shortcut:
            result = installation.install_shortcut()
        shortcut.assert_called_once_with('https://spa.pge.mt.gov.br', 'chrome')
        self.assertEqual(result['status'], 'atalho_criado')

    def test_default_browser_probe_skips_edge_and_reuses_ipv6_chrome(self):
        with patch.object(browser_profile, 'shortcut_browser_is_chrome', side_effect=[False, True]):
            self.assertEqual(list(browser_profile.shortcut_endpoints()), ['http://[::1]:9222'])
