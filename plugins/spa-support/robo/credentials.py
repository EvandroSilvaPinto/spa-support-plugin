import json
import sys

from .approval import confirm_action
from .errors import RoboError
from .session import origin


DEFAULT_KEY = 'credencial-padrao'


def windows_store():
    if sys.platform != 'win32':
        raise RoboError('O armazenamento de credenciais requer Windows.', 'windows_necessario')
    from win32ctypes.pywin32 import pywintypes, win32cred

    return win32cred, pywintypes.error


def service_name(site):
    return f'SPA Support · {site}'


def read_credentials(site):
    store, win_error = windows_store()
    try:
        item = store.CredRead(service_name(site), store.CRED_TYPE_GENERIC)
    except win_error as error:
        if error.winerror == 1168:
            return None
        raise RoboError('O Windows não conseguiu ler a credencial.', 'credencial_indisponivel') from None
    return item['UserName'], item['CredentialBlob'].decode('utf-16-le')


def delete_credentials(site):
    store, win_error = windows_store()
    try:
        store.CredDelete(service_name(site), store.CRED_TYPE_GENERIC)
    except win_error as error:
        if error.winerror == 1168:
            return False
        raise RoboError('O Windows não conseguiu remover a credencial.', 'credencial_indisponivel') from None
    return True


def write_credentials(site, username, password):
    store, win_error = windows_store()
    try:
        store.CredWrite({
            'Type': store.CRED_TYPE_GENERIC,
            'TargetName': service_name(site),
            'UserName': username,
            'CredentialBlob': password,
            'Persist': store.CRED_PERSIST_LOCAL_MACHINE,
        }, 0)
    except win_error:
        raise RoboError('O Windows não conseguiu gravar a credencial.', 'credencial_indisponivel') from None


def read_default():
    saved = read_credentials(DEFAULT_KEY)
    if saved is None:
        return None
    username, payload = saved
    try:
        data = json.loads(payload)
        if not isinstance(data['senha'], str) or not isinstance(data['ambientes'], list):
            raise ValueError
        sites = {origin(address) for address in data['ambientes']}
    except (ValueError, KeyError, TypeError):
        raise RoboError('A credencial padrão precisa ser cadastrada novamente.', 'credencial_indisponivel') from None
    return username, data['senha'], sites


def save_default(username, password, sites):
    payload = json.dumps({'senha': password, 'ambientes': sorted(sites)}, ensure_ascii=False)
    write_credentials(DEFAULT_KEY, username, payload)


def login_credentials(site):
    default = read_default()
    if default and site in default[2]:
        return default[:2]
    # Credenciais específicas da versão anterior continuam vinculadas ao endereço original.
    return read_credentials(site)


def google_credential_key(account):
    return 'https://accounts.google.com · ' + account.strip().casefold()


def google_password(account):
    saved = read_credentials(google_credential_key(account))
    if saved and saved[0].casefold() == account.casefold():
        return saved[1]
    return None


def authorize_site(site):
    default = read_default()
    if default is None:
        raise RoboError('Cadastre a credencial padrão antes de autorizar um ambiente.', 'credencial_ausente')
    username, password, sites = default
    if site not in sites:
        if not confirm_action('Autorizar endereço', {'ambiente': site}, 'Usar a credencial padrão neste SPA.'):
            return False
        save_default(username, password, sites | {site})
    return True


def remove_login(site):
    if site is None:
        return delete_credentials(DEFAULT_KEY)
    default = read_default()
    removed = bool(default and site in default[2])
    if removed:
        save_default(default[0], default[1], default[2] - {site})
    return delete_credentials(site) or removed


def register_credentials(site=None, google_account=None):
    import tkinter as tk
    from tkinter import messagebox, ttk

    windows_store()
    saved = False
    window = tk.Tk()
    window.title('SPA Support — credenciais')
    window.resizable(False, False)
    pane = ttk.Frame(window, padding=18)
    pane.grid()
    window.attributes('-topmost', True)
    if google_account:
        ttk.Label(pane, text='Google · accounts.google.com').grid(sticky='w')
        ttk.Label(pane, text=google_account).grid(sticky='w', pady=(0, 12))
    else:
        ttk.Label(pane, text='Credencial padrão para os endereços do SPA autorizados').grid(sticky='w', pady=(0, 12))
        ttk.Label(pane, text='Endereços HTTPS do SPA, um por linha').grid(sticky='w')
        addresses = tk.Text(pane, width=50, height=4)
        addresses.grid(sticky='ew', pady=(0, 8))
        if site:
            addresses.insert('1.0', site)
        ttk.Label(pane, text='Usuário').grid(sticky='w')
        username = ttk.Entry(pane, width=42)
        username.grid(sticky='ew', pady=(0, 8))
    ttk.Label(pane, text='Senha').grid(sticky='w')
    password = ttk.Entry(pane, show='•', width=42)
    password.grid(sticky='ew', pady=(0, 12))

    def save(_event=None):
        nonlocal saved
        user = google_account or username.get().strip()
        secret = password.get()
        if not user or not secret:
            messagebox.showerror('SPA Support', 'Informe o usuário e a senha.', parent=window)
            return
        try:
            if google_account:
                write_credentials(google_credential_key(user), user, secret)
            else:
                sites = {origin(line.strip()) for line in addresses.get('1.0', 'end').splitlines() if line.strip()}
                if not sites:
                    raise ValueError('Informe pelo menos um endereço HTTPS autorizado do SPA.')
                save_default(user, secret, sites)
        except (RoboError, ValueError) as error:
            messagebox.showerror('SPA Support', str(error), parent=window)
            return
        saved = True
        window.destroy()

    ttk.Button(pane, text='Salvar no Windows', command=save).grid(sticky='e')
    window.bind('<Escape>', lambda _event: window.destroy())
    window.after(300_000, window.destroy)
    (password if google_account else username).focus_set()
    window.mainloop()
    return saved
