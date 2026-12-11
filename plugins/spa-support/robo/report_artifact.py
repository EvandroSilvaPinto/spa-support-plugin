from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile


DATA_BLOCK = re.compile(r'(<script id="dados" type="application/json">).*?(</script>)', re.S)


def output_path(value, extension):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Informe o caminho do arquivo {extension}.")
    path = Path(value).expanduser().absolute()
    if path.suffix.lower() != extension:
        raise ValueError(f"O caminho de saída deve terminar em {extension}.")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def write_text(path, content):
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        stream.write(content)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def render_html(template, data):
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("</", r"<\/")
    html, count = DATA_BLOCK.subn(lambda match: match[1] + payload + match[2], template)
    if count != 1:
        raise ValueError("O modelo requer exatamente um bloco JSON com id dados.")
    return html


def write_html(template, output, data, *, previous_templates=()):
    original = template.read_text(encoding="utf-8")
    if output.exists():
        current = output.read_text(encoding="utf-8")
        empty = DATA_BLOCK.sub(r"\1\2", current)
        if (empty != DATA_BLOCK.sub(r"\1\2", original)
                and sha256(empty.encode("utf-8")).hexdigest() not in previous_templates):
            raise ValueError("O arquivo existente usa outro modelo de relatório. Informe outro caminho.")
    write_text(output, render_html(original, data))


def reference_time(params):
    return params.get("reference") or datetime.now().astimezone().isoformat(timespec="seconds")
