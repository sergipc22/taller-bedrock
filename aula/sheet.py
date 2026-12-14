"""Hoja imprimible con las credenciales: un alumno por página."""
from html import escape

CSS = """
body{font-family:system-ui,sans-serif;margin:0}
.hoja{padding:2cm;page-break-after:always;break-after:page}
.hoja:last-child{page-break-after:auto;break-after:auto}
dt{font-weight:600;margin-top:1em}
dd{margin:0;font-family:ui-monospace,monospace;font-size:1.1em;word-break:break-all}
"""


def _row(label: str, value: str) -> str:
    return f"<dt>{escape(label)}</dt><dd>{escape(value)}</dd>"


def render_sheets(students, console_url: str, region: str) -> str:
    pages = []
    for s in students:
        rows = [_row("Consola de AWS", console_url), _row("Usuario", s.user)]
        if s.password:
            rows.append(_row("Contraseña", s.password))
        rows += [_row("Región", region), _row("Carpeta de documentos", s.s3_prefix)]
        if s.kb_role:
            rows.append(_row("Rol de la Knowledge Base", s.kb_role))
        if s.access_key_id:
            rows += [
                _row("Access key ID", s.access_key_id),
                _row("Secret access key", s.secret_access_key),
            ]
        if not (s.password and s.access_key_id):
            rows.append(_row("Aviso", "Faltan credenciales: ya existían o no se pudieron crear (consulta hojas anteriores)"))
        pages.append(
            f'<section class="hoja"><h1>Taller Bedrock</h1><dl>{"".join(rows)}</dl></section>'
        )
    return (
        '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
        f"<title>Hojas del taller</title><style>{CSS}</style></head><body>"
        + "".join(pages)
        + "</body></html>"
    )
