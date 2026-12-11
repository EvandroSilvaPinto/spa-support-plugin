import argparse
import json
import os
import sys
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from .approval import confirm_action
from .ambientes import LOGIN_DEFAULT, LOGIN_METHODS, save_site, site_settings
from .browser_profile import ensure_desktop_shortcut, managed_browser, shortcut_endpoints
from .credentials import authorize_site, google_password, login_credentials, register_credentials, remove_login
from .errors import RoboError
from .installation import install_shortcut
from .session import authenticate, open_spa_page, origin, select_page, session_context

DEFAULT_BROWSER = 'chrome'
BROWSERS = {
    'chrome': ('Google Chrome', 'chrome://inspect/#remote-debugging'),
    'msedge': ('Microsoft Edge', 'edge://inspect/#remote-debugging'),
}


def commands():
    from .changes import COMMANDS as changes
    from .queries import COMMANDS as queries
    from .lote import COMMANDS as lote
    from .reports import COMMANDS as reports

    return {**queries, **changes, **reports, **lote}


def read_params(filename):
    if filename is None:
        return {}
    raw = sys.stdin.read() if filename == '-' else Path(filename).read_text(encoding='utf-8-sig')
    try:
        params = json.loads(raw)
    except (json.JSONDecodeError, UnicodeError):
        raise ValueError('O arquivo de entrada precisa conter JSON em UTF-8.') from None
    if not isinstance(params, dict):
        raise ValueError('Os parâmetros precisam estar em um objeto JSON.')
    return params


def cdp_endpoint(value, browser=DEFAULT_BROWSER):
    if value is None:
        return browser
    uri = urlsplit(value)
    if (uri.scheme not in ('http', 'ws') or uri.hostname not in ('localhost', '127.0.0.1', '::1')
            or uri.username is not None or uri.password is not None or uri.query or uri.fragment or not uri.port):
        raise ValueError('Use um endereço de depuração local em --cdp.')
    return value


@contextmanager
def browser_lock():
    if sys.platform != 'win32':
        yield
        return
    import msvcrt

    folder = Path(os.environ['LOCALAPPDATA']) / 'SPA Support'
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / 'edge.lock').open('a+b') as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise RoboError('Outra chamada do robô está usando o navegador. Aguarde a conclusão.', 'robo_ocupado') from None
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def run_browser(args, handler, params, site):
    from playwright.sync_api import Error as BrowserError, sync_playwright

    with browser_lock(), sync_playwright() as playwright:
        if args.cdp or args.sessao_atual or args.aba:
            try:
                browser = playwright.chromium.connect_over_cdp(
                    cdp_endpoint(args.cdp, args.navegador), timeout=15000, no_defaults=True)
            except BrowserError:
                name, settings_url = BROWSERS[args.navegador]
                raise RoboError(f'Abra o {name}, permita a depuração em {settings_url} e autorize a conexão.',
                                'navegador_indisponivel') from None
        else:
            if args.navegador == 'chrome':
                install_shortcut(site)
            override = os.environ.get('SPA_ROBO_CDP')
            endpoints = [cdp_endpoint(override)] if override else (
                shortcut_endpoints() if args.navegador == 'chrome' else ())
            browser = None
            for endpoint in endpoints:
                try:
                    browser = playwright.chromium.connect_over_cdp(endpoint, timeout=1500, no_defaults=True)
                except BrowserError:
                    continue
                os.environ.setdefault('SPA_ROBO_CONFIRMACAO', 'navegador')
                break
            if browser is None:
                browser = managed_browser(playwright.chromium, args.navegador)
        settings = site_settings()
        sites = sorted(settings)
        try:
            page = select_page(browser, site, args.aba, sites)
        except RoboError as error:
            if error.code != 'aba_ausente' or args.aba or args.comando != 'sessao':
                raise
            if not site and len(sites) != 1:
                raise RoboError(
                    'Peça ao usuário a URL HTTPS do SPA ou qual dos ambientes cadastrados deseja usar.',
                    'url_spa_necessaria',
                ) from None
            page = open_spa_page(browser, site or sites[0])
        page.set_default_timeout(6500)
        current_site = origin(page.url)
        preference = settings.get(current_site, {})
        login_method = args.login or preference.get('login', LOGIN_DEFAULT)
        login = authenticate(page, current_site, login_credentials, login_method,
                             google_account=preference.get('conta_google'), google_lookup=google_password)
        context = session_context(page)
        if args.comando == 'sessao':
            state = 'ok' if context['usuario'] else 'usuario_nao_confirmado'
            return {'status': state, 'login': login, 'sessao': context}
        if not context['usuario']:
            raise RoboError('O usuário conectado não foi identificado no cabeçalho do SPA. Confira o menu do perfil no navegador.', 'usuario_nao_confirmado')
        # Clients issue `sessao` first to report context before starting an action.
        if context['usuario'] != args.usuario:
            raise RoboError('Confira o usuário da sessão com o comando sessao e informe-o em --usuario.', 'usuario_divergente')
        result = handler(page, params)
        try:
            after = session_context(page)
        except BrowserError:
            after = None
        return {**result, 'sessao': context, 'sessao_final': after}


def manage_login(command, site):
    with browser_lock():
        if command == 'credencial-salvar':
            status = 'credencial_salva' if register_credentials(site) else 'cancelado'
        elif command == 'credencial-autorizar':
            if site is None:
                raise ValueError('Informe o endereço HTTPS em --ambiente.')
            status = 'ambiente_autorizado' if authorize_site(site) else 'cancelado'
        else:
            scope = site or 'Todos os ambientes da credencial padrão'
            if not confirm_action('Remover credencial', {'ambiente': scope}, 'Remover a autorização de login automático.'):
                return {'status': 'cancelado', 'ambiente': site}
            status = 'credencial_removida' if remove_login(site) else 'credencial_ausente'
    return {'status': status, 'ambiente': site}


# Seções do USO.md entregues em toda orientação; as demais vêm sob demanda com --topico,
# para não gastar contexto da IA com instalação e login quando a sessão já funciona.
CORE_SECTIONS = ('chamadas-da-ia', 'identificacao-da-sessao-e-da-mesa',
                 'consultas-e-confirmacao-de-alteracoes', 'lotes-e-tarefas-repetitivas')
ROUTINE_SECTIONS = {'spa-relatorio': ('apresentar-um-relatorio-no-google-apps-script',)}


def slug(title):
    import unicodedata

    text = unicodedata.normalize('NFKD', title.casefold())
    text = ''.join(char for char in text if not unicodedata.combining(char))
    return '-'.join(''.join(char if char.isalnum() else ' ' for char in text).split())


def usage_sections():
    sections, current = {}, None
    for line in Path(__file__).with_name('USO.md').read_text(encoding='utf-8').splitlines():
        if line.startswith('## '):
            current = slug(line[3:])
            sections[current] = [line]
        elif current:
            sections[current].append(line)
    return {key: '\n'.join(lines).strip() for key, lines in sections.items()}


def guidance(rotina, topico=None, completo=False):
    sections = usage_sections()
    if topico:
        if topico not in sections:
            raise ValueError('Tópico desconhecido. Opções: ' + ', '.join(sections))
        return {'status': 'ok', 'topico': topico, 'texto': sections[topico]}
    if rotina not in commands():
        raise ValueError('Informe um comando SPA válido em --rotina.')
    folder = Path(__file__).with_name('orientacoes') / rotina
    chosen = [*CORE_SECTIONS, *ROUTINE_SECTIONS.get(rotina, ())]
    if completo:
        uso = Path(__file__).with_name('USO.md').read_text(encoding='utf-8')
    else:
        table = sections.get('parametros-por-rotina', '').splitlines()
        params = [line for line in table if line.startswith('| `') and f'`{rotina}`' in line]
        uso = '\n\n'.join([*(sections[key] for key in chosen if key in sections),
                             '## Parâmetros desta rotina\n\n' + ('\n'.join(params) or 'Veja o procedimento.')])
    return {
        'status': 'ok', 'rotina': rotina, 'uso': uso,
        'procedimento': (folder / 'procedimento.md').read_text(encoding='utf-8'),
        'referencias': {ref.name: ref.read_text(encoding='utf-8')
                        for ref in sorted((folder / 'references').glob('*.md'))},
        **({} if completo else {'outros_topicos': (
            'Para instalação, endereços, login ou cobertura, use orientacao --topico '
            + ' | '.join(key for key in sections if key not in chosen and key != 'parametros-por-rotina'))}),
    }


def execute(args):
    site = origin(args.ambiente) if args.ambiente else None
    if args.comando == 'instalar':
        return install_shortcut(site)
    if args.comando == 'credencial-google-salvar':
        account = site_settings().get(site, {}).get('conta_google')
        if not account:
            raise ValueError('Informe em --ambiente um SPA com conta Google configurada.')
        with browser_lock():
            status = 'credencial_google_salva' if register_credentials(google_account=account) else 'cancelado'
        return {'status': status, 'ambiente': site}
    if args.comando == 'ambientes':
        return {'status': 'ok', 'ambientes': sorted(site_settings())}
    if args.comando == 'login-padrao':
        if not site:
            raise ValueError('Informe o endereço HTTPS do SPA em --ambiente.')
        status = 'ok'
        if args.login is not None or args.conta_google is not None:
            with browser_lock():
                save_site(site, args.login, args.conta_google)
            status = 'login_padrao_salvo'
        preference = site_settings().get(site, {'login': LOGIN_DEFAULT})
        return {'status': status, 'ambiente': site, **preference}
    if args.comando == 'ambiente-salvar':
        if not site:
            raise ValueError('Informe a URL HTTPS fornecida pelo usuário em --ambiente.')
        with browser_lock():
            save_site(site)
        atalho = ensure_desktop_shortcut(site, args.navegador, overwrite=True)
        return {'status': 'ambiente_salvo', 'ambiente': site, 'atalho': atalho}
    if args.comando == 'criar-atalho':
        sites = sorted(site_settings())
        target_site = site or (sites[0] if len(sites) == 1 else None)
        atalho = ensure_desktop_shortcut(target_site, args.navegador, overwrite=True)
        return {'status': 'atalho_criado' if atalho else 'atalho_indisponivel', 'atalho': atalho, 'ambiente': target_site}
    if args.comando == 'orientacao':
        return guidance(args.rotina, args.topico, args.completo)
    if args.comando in ('credencial-salvar', 'credencial-autorizar', 'credencial-apagar'):
        return manage_login(args.comando, site)
    if args.comando == 'capacidades':
        sites = sorted(site_settings())
        atalho = ensure_desktop_shortcut(sites[0] if len(sites) == 1 else None, args.navegador)
        return {'status': 'ok', 'navegador_padrao': DEFAULT_BROWSER, 'login_padrao': LOGIN_DEFAULT, 'atalho': atalho, 'comandos': sorted(commands())}
    handler = None if args.comando == 'sessao' else commands().get(args.comando)
    if args.comando != 'sessao' and handler is None:
        raise ValueError('Comando desconhecido. Use capacidades para listar as rotinas.')
    return run_browser(args, handler, read_params(args.params), site)


def main(argv=None):
    # O processo filho do Playwright herda o ambiente e pode imprimir valores de fill em depuração.
    for option in ('DEBUG', 'DEBUGP', 'PWDEBUG'):
        os.environ.pop(option, None)
    parser = argparse.ArgumentParser(description='Executa rotinas do SPA Support no Google Chrome.')
    parser.add_argument('comando', metavar='COMANDO')
    parser.add_argument('--ambiente', help='Endereço HTTPS do SPA')
    parser.add_argument('--rotina', help='Comando SPA para consultar em orientacao')
    parser.add_argument('--topico', help='Seção do guia de uso para consultar em orientacao')
    parser.add_argument('--completo', action='store_true', help='Em orientacao, devolve o guia de uso inteiro')
    parser.add_argument('--aba', help='URL exata de uma aba já aberta')
    parser.add_argument('--usuario', help='Usuário confirmado pelo comando sessao')
    parser.add_argument('--navegador', choices=BROWSERS, default=DEFAULT_BROWSER,
                        help='Navegador em uso (padrão: chrome)')
    parser.add_argument('--sessao-atual', action='store_true', help='Conecta ao perfil já aberto pelo usuário')
    parser.add_argument('--cdp', help='Endpoint de depuração local, quando configurado separadamente')
    parser.add_argument('--login', choices=LOGIN_METHODS, help='Forma de entrada quando a aba pedir login')
    parser.add_argument('--conta-google', help='E-mail para salvar com o comando login-padrao')
    parser.add_argument('--params', help='Caminho do JSON de entrada ou - para stdin')
    args = parser.parse_args(argv)
    code = 0
    try:
        result = execute(args)
    except RoboError as error:
        code, result = 2, {'status': error.code, 'mensagem': str(error)}
    except ImportError:
        code, result = 2, {'status': 'dependencias_ausentes', 'mensagem': 'Confira a instalação do robô e das dependências do plugin.'}
    except (ValueError, OSError) as error:
        code, result = 2, {'status': 'entrada_invalida', 'mensagem': str(error)}
    except Exception:
        # Browser error traces may include text entered into fields, including credentials.
        code, result = 2, {'status': 'falha_execucao', 'mensagem': 'O resultado da chamada ficou indeterminado. Confira a tela do navegador antes de repetir.'}
    print(json.dumps({'comando': args.comando, **result}, ensure_ascii=False, allow_nan=False))
    return code
