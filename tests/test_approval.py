import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'plugins' / 'spa-support'))

from robo.approval import present_confirmation


class ApprovalPresentationTests(unittest.TestCase):
    def test_profile_switch_shows_named_action_and_destination(self):
        title, sections = present_confirmation('Autorizar alteração',
            {'ambiente': 'https://spa.example.test', 'usuario': 'Evandro', 'mesa': None},
            {'acao': 'trocar_usuario', 'destino': {'nome': 'Vinicius', 'valor': '650', 'habilitada': True},
             'somente_preencher': False})
        self.assertEqual(title, 'Trocar usuário conectado')
        self.assertIn((0, 'Usuário conectado', 'Evandro'), sections[0][1])
        self.assertIn((0, 'Usuário de destino', 'Vinicius (ID 650)'), sections[1][1])
        self.assertIn((0, 'Ação ao autorizar', 'Entrar como Vinicius'), sections[1][1])

    def test_changes_keep_current_proposed_and_script_body(self):
        title, sections = present_confirmation('Autorizar alteração', {},
            {'acao': 'editar_passo', 'atual': {'Passo ativo': False, 'Script': 'linha 1\nlinha 2'},
             'proposto': {'Passo ativo': True, 'Script': 'linha 3\nlinha 4'}})
        rows = sections[-1][1]
        self.assertEqual(title, 'Editar passo do fluxo')
        self.assertIn((1, 'Atual', 'Não'), rows)
        self.assertIn((1, 'Proposto', 'Sim'), rows)
        self.assertIn((1, 'Proposto', 'linha 3\nlinha 4'), rows)

    def test_text_only_confirmation_uses_existing_explanation(self):
        title, sections = present_confirmation('Autorizar endereço', {'ambiente': 'https://spa.example.test'},
                                               'Usar a credencial padrão neste SPA.')
        self.assertEqual(title, 'Autorizar endereço')
        self.assertIn((0, '', 'Usar a credencial padrão neste SPA.'), sections[-1][1])
