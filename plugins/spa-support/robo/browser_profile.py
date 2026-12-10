import json
import os
import re
import subprocess
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from time import monotonic, sleep

from .errors import RoboError


EXECUTABLES = {
    'chrome': Path('Google/Chrome/Application/chrome.exe'),
    'msedge': Path('Microsoft/Edge/Application/msedge.exe'),
}
SHORTCUT_PORT = 9222


def shortcut_browser_is_chrome(host):
    connection = HTTPConnection(host, SHORTCUT_PORT, timeout=0.8)
    try:
        connection.request('GET', '/json/version')
        response = connection.getresponse()
        if response.status != 200:
            return False
        version = json.loads(response.read(16384))
        agent = version.get('User-Agent', '') if isinstance(version, dict) else ''
        return (isinstance(agent, str) and ' Chrome/' in agent
                and not re.search(r' (?:Edg|OPR)/', agent))
    except (OSError, ValueError, HTTPException):
        return False
    finally:
        connection.close()


def shortcut_endpoints():
    for host, address in (('127.0.0.1', '127.0.0.1'), ('::1', '[::1]')):
        if shortcut_browser_is_chrome(host):
            yield f'http://{address}:{SHORTCUT_PORT}'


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


def ensure_desktop_shortcut(site=None, channel='chrome', port=SHORTCUT_PORT, overwrite=False):
    """Garante o atalho do Chrome dedicado do SPA na Área de Trabalho do Windows."""
    if os.name != 'nt':
        return None
    shortcut_name = 'SPA Chrome (Robô).lnk'
    quick_path = Path.home() / 'Desktop' / shortcut_name
    if quick_path.is_file() and not overwrite:
        return str(quick_path)
    executable = installed_executable(channel)
    base = os.environ.get('LOCALAPPDATA')
    if not base:
        return None
    profile = Path(base) / 'SPA Support' / 'Perfis' / channel
    profile.mkdir(parents=True, exist_ok=True)
    url_arg = f' {site.rstrip("/")}/' if site else ''
    arguments = f'--remote-debugging-port={port} --user-data-dir="{profile}"{url_arg}'
    ps_script = (
        '$wsh = New-Object -ComObject WScript.Shell; '
        f'$lnk = Join-Path $wsh.SpecialFolders("Desktop") "{shortcut_name}"; '
        f'if ((Test-Path $lnk) -and -not ${str(overwrite).lower()}) {{ Write-Output $lnk; exit 0 }}; '
        '$sc = $wsh.CreateShortcut($lnk); '
        f'$sc.TargetPath = "{executable}"; '
        f'$sc.Arguments = \'{arguments.replace("\'", "\'\'")}\'; '
        f'$sc.IconLocation = "{executable}, 0"; '
        '$sc.Description = "Google Chrome dedicado para o robô SPA Support"; '
        '$sc.Save(); '
        'Write-Output $lnk'
    )
    try:
        completed = subprocess.run(
            ['powershell', '-NoProfile', '-Command', ps_script],
            capture_output=True, text=True, timeout=10, check=False,
        )
    except OSError:
        return None
    if completed.returncode == 0 and completed.stdout.strip():
        return completed.stdout.strip().splitlines()[-1]
    return None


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
