import json
import os
import re
from pathlib import Path

from .session import origin

LOGIN_DEFAULT = 'senha'
LOGIN_METHODS = ('senha', 'google', 'google_auto', 'manual')


def config_path():
    base = os.environ.get('LOCALAPPDATA') or os.environ.get('XDG_CONFIG_HOME')
    directory = Path(base) if base else Path.home() / '.config'
    return directory / 'SPA Support' / 'ambientes.json'


def site_settings():
    try:
        sites = json.loads(config_path().read_text(encoding='utf-8'))
    except FileNotFoundError:
        return {}
    if isinstance(sites, list):
        return {origin(site): {'login': LOGIN_DEFAULT} for site in sites}
    if not isinstance(sites, dict):
        raise ValueError('O cadastro de ambientes do SPA contém um formato inválido.')
    settings = {}
    for site, preference in sites.items():
        entry = {'login': preference} if isinstance(preference, str) else preference
        if not isinstance(entry, dict) or entry.get('login') not in LOGIN_METHODS:
            raise ValueError('O cadastro de ambientes do SPA contém um método de login inválido.')
        settings[origin(site)] = entry
    return settings


def save_site(site, method=None, google_account=None):
    path = config_path()
    sites = site_settings()
    entry = sites.setdefault(site, {'login': LOGIN_DEFAULT})
    if method is not None:
        entry['login'] = method
    if google_account is not None:
        email = google_account.strip()
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
            raise ValueError('Informe um e-mail válido para a conta Google.')
        entry['conta_google'] = email
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(sites, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    temporary.replace(path)
