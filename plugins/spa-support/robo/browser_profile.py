import os
import re
import subprocess
from pathlib import Path
from time import monotonic, sleep

from .errors import RoboError


EXECUTABLES = {
    'chrome': Path('Google/Chrome/Application/chrome.exe'),
    'msedge': Path('Microsoft/Edge/Application/msedge.exe'),
}


def profile_endpoint(profile):
    try:
        parts = (profile / 'DevToolsActivePort').read_text(encoding='ascii').splitlines()
    except (OSError, UnicodeError):
        return None
    if len(parts) < 2 or not re.fullmatch(r'[0-9]{1,5}', parts[0]):
        return None
    port = int(parts[0])
    if not 0 < port < 65536 or not re.fullmatch(r'/devtools/browser/[a-fA-F0-9-]+', parts[1]):
        return None
    return f'ws://127.0.0.1:{port}{parts[1]}'


def installed_executable(channel):
    for variable in ('ProgramFiles', 'ProgramFiles(x86)', 'LOCALAPPDATA'):
        base = os.environ.get(variable)
        if base:
            executable = Path(base) / EXECUTABLES[channel]
            if executable.is_file():
                return executable
    raise RoboError('O navegador selecionado não foi encontrado nos caminhos de instalação do Windows.',
                    'navegador_ausente')


def managed_browser(chromium, channel):
    from playwright.sync_api import Error as BrowserError

    base = os.environ.get('LOCALAPPDATA')
    if not base:
        raise RoboError('Use --sessao-atual ou --cdp para conectar o navegador neste sistema.',
                        'perfil_indisponivel')
    profile = Path(base) / 'SPA Support' / 'Perfis' / channel
    profile.mkdir(parents=True, exist_ok=True)
    old_endpoint = profile_endpoint(profile)
    if old_endpoint:
        try:
            return chromium.connect_over_cdp(old_endpoint, timeout=2000, no_defaults=True)
        except BrowserError:
            pass

    arguments = [
        str(installed_executable(channel)), f'--user-data-dir={profile}',
        '--remote-debugging-address=127.0.0.1', '--remote-debugging-port=0',
        '--no-first-run', '--no-default-browser-check', 'about:blank',
    ]
    try:
        subprocess.Popen(arguments, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    except OSError:
        raise RoboError('O Windows não conseguiu abrir o navegador do robô.', 'perfil_indisponivel') from None
    deadline = monotonic() + 10
    while monotonic() < deadline:
        endpoint = profile_endpoint(profile)
        if endpoint and endpoint != old_endpoint:
            try:
                return chromium.connect_over_cdp(endpoint, timeout=2000, no_defaults=True)
            except BrowserError:
                pass
        sleep(0.2)
    raise RoboError('O perfil próprio do robô não disponibilizou a conexão local do navegador.',
                    'perfil_indisponivel')
