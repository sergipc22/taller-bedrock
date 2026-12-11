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
        if s.access_key_id:
            rows = [
                _row("Consola de AWS", console_url),
                _row("Usuario", s.user),
                _row("Contraseña", s.password),
                _row("Región", region),
                _row("Carpeta de documentos", s.s3_prefix),
                _row("Access key ID", s.access_key_id),
                _row("Secret access key", s.secret_access_key),
            ]
        else:
            rows = [
                _row("Usuario", s.user),
                _row("Estado", "Ya existía: sin credenciales nuevas (consulta la hoja anterior)"),
                _row("Carpeta de documentos", s.s3_prefix),
            ]
        pages.append(
            f'<section class="hoja"><h1>Taller Bedrock</h1><dl>{"".join(rows)}</dl></section>'
        )
    return (
        '<!DOCTYPE html><html lang="es"><head><meta charset="utf-8">'
        f"<title>Hojas del taller</title><style>{CSS}</style></head><body>"
        + "".join(pages)
        + "</body></html>"
    )
