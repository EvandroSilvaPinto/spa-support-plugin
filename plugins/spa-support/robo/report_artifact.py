from datetime import datetime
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


def write_html(template, output, data):
    original = template.read_text(encoding="utf-8")
    if output.exists():
        current = output.read_text(encoding="utf-8")
        if DATA_BLOCK.sub(r"\1\2", current) != DATA_BLOCK.sub(r"\1\2", original):
            raise ValueError("O arquivo existente usa outro modelo de relatório. Informe outro caminho.")
        original = current
    payload = json.dumps(data, ensure_ascii=False, allow_nan=False).replace("</", r"<\/")
    html, count = DATA_BLOCK.subn(lambda match: match[1] + payload + match[2], original)
    if count != 1:
        raise ValueError("O modelo requer exatamente um bloco JSON com id dados.")
    write_text(output, html)


def reference_time(params):
    return params.get("reference") or datetime.now().astimezone().isoformat(timespec="seconds")
