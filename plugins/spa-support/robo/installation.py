from subprocess import SubprocessError

from .ambientes import site_settings
from .browser_profile import ensure_desktop_shortcut
from .errors import RoboError
from .session import MT_ORIGIN


def install_shortcut(site=None):
    environments = sorted(site_settings())
    if site is None:
        if len(environments) == 1:
            site = environments[0]
        elif not environments:
            site = MT_ORIGIN
    shortcut = ensure_desktop_shortcut(site, 'chrome')
    return {
        'status': 'atalho_criado' if shortcut else 'atalho_indisponivel',
        'atalho': shortcut,
        'ambiente': site,
    }


def run_hook():
    try:
        install_shortcut()
    except (OSError, RoboError, SubprocessError, ValueError):
        # A preparação do desktop pode ser executada localmente pela CLI.
        pass
    print('{}')


if __name__ == '__main__':
    run_hook()
