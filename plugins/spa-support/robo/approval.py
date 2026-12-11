import ctypes
import html
import os

from .errors import RoboError


ACTION_TITLES = {
    'trocar_usuario': 'Trocar usuário conectado',
    'trocar_mesa': 'Abrir mesa de trabalho',
    'mover_procedures': 'Mover processos',
    'editar_passo': 'Editar passo do fluxo',
    'preparar_script': 'Preencher formulário de script',
    'responsavel_original': 'Restaurar responsável original',
    'armazenar_procedures': 'Armazenar processos',
    'lote': 'Executar lote de alterações',
}
LABELS = {
    'usuario': 'Usuário conectado',
    'mesa': 'Mesa em uso',
    'ambiente': 'Ambiente',
    'orgao': 'Órgão',
    'url': 'Página',
    'people': 'ID da pessoa',
    'procedure_ids': 'IDs internos dos processos',
    'movimentacao': 'Movimentação',
    'opcoes_conclusao': 'Opções de conclusão',
    'opcoes': 'Opções',
    'conclusao': 'Conclusão',
    'mudanca': 'Mudança',
    'selecionada': 'Selecionada',
    'rotina': 'Rotina',
    'itens': 'Itens autorizados',
}
SESSION_FIELDS = ('usuario', 'mesa', 'orgao', 'ambiente', 'url')
SPA_PAPER = '#f4f7fb'
SPA_INK = '#30425e'
SPA_BLUE = '#1769e0'
SPA_HEADER_COLORS = ('#0e3263', '#1456a0', '#1776d2')


def display_value(value):
    if isinstance(value, bool):
        return 'Sim' if value else 'Não'
    if value is None:
        return 'Não informado'
    if value == '':
        return 'Vazio'
    return str(value)


def field_label(key):
    label = str(key).replace('_', ' ')
    return LABELS.get(key, label[:1].upper() + label[1:])


def detail_rows(label, value, depth=0):
    if isinstance(value, dict) and value:
        yield depth, label, None
        for key, item in value.items():
            yield from detail_rows(field_label(key), item, depth + 1)
    elif isinstance(value, list) and any(isinstance(item, (dict, list)) for item in value):
        yield depth, label, None
        for index, item in enumerate(value, 1):
            yield from detail_rows(f'Item {index}', item, depth + 1)
    elif isinstance(value, list):
        yield depth, label, ', '.join(map(display_value, value)) or 'Nenhum'
    elif isinstance(value, dict):
        yield depth, label, 'Nenhum'
    else:
        yield depth, label, display_value(value)


def present_confirmation(title, context, details):
    keys = [key for key in SESSION_FIELDS if key in context]
    keys.extend(key for key in context if key not in SESSION_FIELDS)
    session_rows = [(0, field_label(key), 'Não exibida nesta página' if key == 'mesa' and not context[key]
                     else display_value(context[key])) for key in keys]
    sections = [('Sessão atual', session_rows)] if session_rows else []
    if isinstance(details, str):
        return title, [*sections, ('O que será feito', [(0, '', details)])]

    action = details.get('acao')
    heading = ACTION_TITLES.get(action, title)
    items = {key: value for key, value in details.items() if key != 'acao'}
    rows = []
    if action in ('trocar_usuario', 'trocar_mesa') and isinstance(items.get('destino'), dict):
        destination = items.pop('destino')
        fill_only = items.pop('somente_preencher', False)
        name = display_value(destination.get('nome'))
        identifier = destination.get('valor')
        label = 'Usuário de destino' if action == 'trocar_usuario' else 'Mesa de destino'
        what = ('Preencher o seletor com' if fill_only else
                'Entrar como' if action == 'trocar_usuario' else 'Abrir a mesa de')
        rows.extend([(0, label, f'{name} (ID {identifier})' if identifier else name),
                     (0, 'Ação ao autorizar', f'{what} {name}')])
    current = items.get('atual')
    proposed = items.get('proposto')
    comparisons = []
    if isinstance(current, dict) and isinstance(proposed, dict):
        items.pop('atual')
        items.pop('proposto')
        for key in dict.fromkeys([*current, *proposed]):
            comparisons.append((0, field_label(key), None))
            comparisons.extend(detail_rows('Atual', current.get(key), 1))
            comparisons.extend(detail_rows('Proposto', proposed.get(key), 1))
    for key, value in items.items():
        rows.extend(detail_rows(field_label(key), value))
    if rows:
        sections.append(('O que será feito', rows))
    if comparisons:
        sections.append(('Valores da alteração', comparisons))
    return heading, sections


def draw_header(canvas, width, height, brand, heading, brand_font, headline):
    canvas.delete('all')
    stops = (0, round(width * 0.58), width)
    for left, right, start, end in zip(stops, stops[1:], SPA_HEADER_COLORS, SPA_HEADER_COLORS[1:]):
        first = tuple(channel // 257 for channel in canvas.winfo_rgb(start))
        last = tuple(channel // 257 for channel in canvas.winfo_rgb(end))
        for x in range(left, right, 4):
            fraction = (x - left) / (right - left)
            color = '#{:02x}{:02x}{:02x}'.format(
                *(round(a + (b - a) * fraction) for a, b in zip(first, last)))
            canvas.create_rectangle(x, 0, min(x + 4, right), height, fill=color, width=0)
    canvas.create_text(16, 10, text=brand, anchor='nw', font=brand_font, fill='#ffffff')
    canvas.create_text(16, 30, text=heading, anchor='nw', font=headline, fill='#ffffff')


def is_isolated_desktop():
    """Detecta se o processo roda em um desktop Windows isolado (ex.: exebox)."""
    if os.name != 'nt':
        return False

    class StartupInfo(ctypes.Structure):
        _fields_ = [
            ('cb', ctypes.c_uint32), ('lpReserved', ctypes.c_void_p),
            ('lpDesktop', ctypes.c_wchar_p), ('lpTitle', ctypes.c_wchar_p),
            ('dwX', ctypes.c_uint32), ('dwY', ctypes.c_uint32),
            ('dwXSize', ctypes.c_uint32), ('dwYSize', ctypes.c_uint32),
            ('dwXCountChars', ctypes.c_uint32), ('dwYCountChars', ctypes.c_uint32),
            ('dwFillAttribute', ctypes.c_uint32), ('dwFlags', ctypes.c_uint32),
            ('wShowWindow', ctypes.c_uint16), ('cbReserved2', ctypes.c_uint16),
            ('lpReserved2', ctypes.c_void_p), ('hStdInput', ctypes.c_void_p),
            ('hStdOutput', ctypes.c_void_p), ('hStdError', ctypes.c_void_p),
        ]

    info = StartupInfo()
    info.cb = ctypes.sizeof(StartupInfo)
    ctypes.windll.kernel32.GetStartupInfoW(ctypes.byref(info))
    desktop = (info.lpDesktop or '').casefold()
    return desktop.startswith('exebox-')


def build_confirmation_html(heading, brand, sections):
    """Monta a página HTML autocontida para confirmação no navegador."""
    section_blocks = []
    for section_title, rows in sections:
        row_items = []
        for depth, label, value in rows:
            indent = 16 * depth
            label_html = f'<span class="label">{html.escape(label)}</span> ' if label else ''
            value_html = f'<span class="val">{html.escape(value)}</span>' if value is not None else ''
            row_items.append(f'<div class="row" style="padding-left:{indent}px">{label_html}{value_html}</div>')
        section_blocks.append(
            f'<section><h2>{html.escape(section_title)}</h2>{"".join(row_items)}</section>'
        )
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>SPA Support — {html.escape(heading)}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: "Segoe UI", system-ui, sans-serif; background: {SPA_PAPER}; color: {SPA_INK}; display: flex; min-height: 100vh; align-items: center; justify-content: center; padding: 24px; }}
  .card {{ width: 100%; max-width: 680px; background: #fff; border: 1px solid #dce3ec; border-radius: 10px; overflow: hidden; box-shadow: 0 12px 32px rgba(14, 50, 99, 0.12); }}
  header {{ background: linear-gradient(90deg, {SPA_HEADER_COLORS[0]}, {SPA_HEADER_COLORS[1]} 58%, {SPA_HEADER_COLORS[2]}); color: #fff; padding: 14px 20px 16px; }}
  .brand {{ font-size: 12px; font-weight: 700; letter-spacing: 0.04em; opacity: 0.92; margin-bottom: 4px; }}
  h1 {{ margin: 0; font-size: 22px; font-weight: 700; }}
  main {{ padding: 16px 20px; max-height: 62vh; overflow-y: auto; }}
  section {{ margin-bottom: 14px; }}
  section:last-child {{ margin-bottom: 0; }}
  h2 {{ margin: 0 0 6px; font-size: 14px; color: {SPA_HEADER_COLORS[0]}; border-bottom: 1px solid #eef2f7; padding-bottom: 4px; }}
  .row {{ font-size: 14px; line-height: 1.5; margin: 3px 0; }}
  .label {{ font-weight: 600; }}
  footer {{ display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 14px 20px; background: {SPA_PAPER}; border-top: 1px solid #dce3ec; }}
  .timer {{ font-size: 13px; color: {SPA_INK}; }}
  .actions {{ display: flex; gap: 8px; }}
  button {{ font-family: inherit; font-size: 14px; font-weight: 600; padding: 8px 16px; border-radius: 6px; cursor: pointer; border: 1px solid #aeb9c8; background: #eef2f7; color: {SPA_INK}; }}
  button:hover {{ background: #dfe6ef; }}
  button.primary {{ background: {SPA_BLUE}; border-color: {SPA_BLUE}; color: #fff; }}
  button.primary:hover {{ background: #1456a0; }}
</style>
</head>
<body>
  <div class="card">
    <header>
      <div class="brand">{html.escape(brand)}</div>
      <h1>{html.escape(heading)}</h1>
    </header>
    <main>{"".join(section_blocks)}</main>
    <footer>
      <span class="timer" id="timer">Esta aba fecha após 3 minutos.</span>
      <div class="actions">
        <button type="button" id="cancel">Cancelar</button>
        <button type="button" id="approve" class="primary">Autorizar</button>
      </div>
    </footer>
  </div>
  <script>
    window.__spaDecision = null;
    document.getElementById('approve').addEventListener('click', () => {{ window.__spaDecision = true; }});
    document.getElementById('cancel').addEventListener('click', () => {{ window.__spaDecision = false; }});
    document.addEventListener('keydown', (e) => {{ if (e.key === 'Escape') window.__spaDecision = false; }});
    let left = 180;
    const timer = document.getElementById('timer');
    const tick = setInterval(() => {{
      left -= 1;
      if (left <= 0) {{ clearInterval(tick); window.__spaDecision = false; return; }}
      const m = Math.floor(left / 60), s = String(left % 60).padStart(2, '0');
      timer.textContent = `Prazo restante: ${{m}}:${{s}}`;
    }}, 1000);
  </script>
</body>
</html>"""


def confirm_in_browser(page, title, context, details):
    """Abre uma aba de confirmação no mesmo navegador da sessão CDP."""
    from playwright.sync_api import Error as BrowserError

    heading, sections = present_confirmation(title, context, details)
    org = context.get('orgao')
    brand = f'SPA  ·  {org}' if org else 'SPA'
    dialog_page = page.context.new_page()
    try:
        dialog_page.set_content(build_confirmation_html(heading, brand, sections), wait_until='domcontentloaded')
        dialog_page.bring_to_front()
        dialog_page.wait_for_function('() => window.__spaDecision !== null', timeout=182_000)
        return bool(dialog_page.evaluate('() => window.__spaDecision === true'))
    except BrowserError:
        return False
    finally:
        try:
            if not dialog_page.is_closed():
                dialog_page.close()
        except BrowserError:
            pass
        try:
            page.bring_to_front()
        except BrowserError:
            pass


def confirm_action(title, context, details, page=None):
    import tkinter as tk
    from tkinter import font
    from tkinter import ttk
    from tkinter.scrolledtext import ScrolledText

    if page is not None and (is_isolated_desktop() or os.environ.get('SPA_ROBO_CONFIRMACAO') == 'navegador'):
        return confirm_in_browser(page, title, context, details)

    try:
        window = tk.Tk()
    except tk.TclError:
        if page is not None:
            return confirm_in_browser(page, title, context, details)
        raise RoboError('Abra o robô no desktop para o usuário conferir e autorizar.', 'confirmacao_indisponivel') from None
    heading, sections = present_confirmation(title, context, details)
    window.title(f'SPA Support — {heading}')
    window.attributes('-topmost', True)
    window.minsize(510, 350)
    width = min(680, window.winfo_screenwidth() - 32)
    height = min(550, window.winfo_screenheight() - 64,
                 250 + 32 * sum(1 + len(rows) for _, rows in sections))
    left = max(0, (window.winfo_screenwidth() - width) // 2)
    top = max(0, (window.winfo_screenheight() - height) // 3)
    window.geometry(f'{width}x{height}+{left}+{top}')
    text_font = font.nametofont('TkDefaultFont').copy()
    text_font.configure(size=max(13, text_font.cget('size')))
    strong = text_font.copy()
    strong.configure(weight='bold')
    headline = strong.copy()
    headline.configure(size=max(22, strong.cget('size') + 4))
    brand_font = strong.copy()
    brand_font.configure(size=11)
    style = ttk.Style(window)
    style.theme_use('clam')
    style.configure('Approval.TFrame', background=SPA_PAPER)
    style.configure('Approval.TLabel', background=SPA_PAPER, foreground=SPA_INK, font=text_font)
    style.configure('Approval.TButton', font=text_font, padding=(10, 4),
                    background='#eef2f7', foreground=SPA_INK, bordercolor='#aeb9c8')
    style.map('Approval.TButton', background=[('active', '#dfe6ef')])
    style.configure('Primary.Approval.TButton', background=SPA_BLUE, foreground='#ffffff',
                    bordercolor=SPA_BLUE)
    style.map('Primary.Approval.TButton', background=[('active', '#1456a0')])
    org = context.get('orgao')
    brand = f'SPA  ·  {org}' if org else 'SPA'
    header = tk.Canvas(window, height=76, highlightthickness=0, background=SPA_HEADER_COLORS[0])
    header.bind('<Configure>', lambda event: draw_header(
        header, event.width, event.height, brand, heading, brand_font, headline))
    header.pack(fill='x')
    pane = ttk.Frame(window, padding=14, style='Approval.TFrame')
    pane.pack(fill='both', expand=True)
    body = ScrolledText(pane, wrap='word', font=text_font, padx=12, pady=8, bd=0,
                        background='#ffffff', foreground=SPA_INK,
                        highlightthickness=1, highlightbackground='#dce3ec')
    body.tag_configure('section', font=strong, foreground=SPA_HEADER_COLORS[0], spacing1=6, spacing3=4)
    body.tag_configure('label', font=strong)
    body.tag_configure('row', spacing3=4)
    for section, rows in sections:
        body.insert('end', section + '\n', 'section')
        for depth, label, value in rows:
            indent = f'indent-{depth}'
            body.tag_configure(indent, lmargin1=16 * depth, lmargin2=16 * depth)
            if label:
                body.insert('end', label + ('  ' if value is not None else ''), (indent, 'label'))
            body.insert('end', (value or '') + '\n', (indent, 'row'))
    body.configure(state='disabled')
    buttons = ttk.Frame(pane, style='Approval.TFrame')
    buttons.pack(side='bottom', fill='x', pady=(10, 0))
    body.pack(fill='both', expand=True)
    approved = False

    def approve():
        nonlocal approved
        approved = True
        window.destroy()

    ttk.Button(buttons, text='Autorizar', style='Primary.Approval.TButton', command=approve).pack(side='right')
    cancel = ttk.Button(buttons, text='Cancelar', style='Approval.TButton', command=window.destroy)
    cancel.pack(side='right', padx=(0, 8))
    ttk.Label(buttons, text='A janela fecha após 3 minutos.', style='Approval.TLabel').pack(side='left')
    cancel.focus_set()
    window.bind('<Escape>', lambda _event: window.destroy())
    window.after(180_000, window.destroy)
    window.mainloop()
    return approved
