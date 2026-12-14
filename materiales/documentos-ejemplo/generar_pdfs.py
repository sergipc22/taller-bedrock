"""Genera los PDF de ejemplo a partir de los Markdown de fuentes/.

Uso: uv run --with reportlab python materiales/documentos-ejemplo/generar_pdfs.py
"""

import re
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer

AQUI = Path(__file__).parent
ESTILOS = getSampleStyleSheet()


def inline(texto: str) -> str:
    texto = texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    texto = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texto)
    return re.sub(r"`(.+?)`", r"<font face='Courier'>\1</font>", texto)


def bloques(md: str) -> list:
    salida, lista, numerada = [], [], False

    def cerrar_lista():
        nonlocal lista
        if lista:
            items = [ListItem(Paragraph(inline(t), ESTILOS["BodyText"])) for t in lista]
            salida.append(ListFlowable(items, bulletType="1" if numerada else "bullet"))
            lista = []

    for linea in md.splitlines():
        linea = linea.rstrip()
        if m := re.match(r"^- (.*)", linea):
            numerada = False
            lista.append(m.group(1))
            continue
        if m := re.match(r"^\d+\. (.*)", linea):
            numerada = True
            lista.append(m.group(1))
            continue
        cerrar_lista()
        if linea.startswith("# "):
            salida.append(Paragraph(inline(linea[2:]), ESTILOS["Title"]))
        elif linea.startswith("## "):
            salida.append(Paragraph(inline(linea[3:]), ESTILOS["Heading2"]))
        elif linea:
            salida.append(Paragraph(inline(linea), ESTILOS["BodyText"]))
        else:
            salida.append(Spacer(1, 0.2 * cm))
    cerrar_lista()
    return salida


def main() -> None:
    for fuente in sorted((AQUI / "fuentes").glob("*.md")):
        destino = AQUI / f"{fuente.stem}.pdf"
        titulo = fuente.read_text(encoding="utf-8").splitlines()[0].lstrip("# ")
        doc = SimpleDocTemplate(
            str(destino), pagesize=A4, title=titulo, author="Taller de Bedrock",
            leftMargin=2.5 * cm, rightMargin=2.5 * cm, topMargin=2.5 * cm, bottomMargin=2.5 * cm,
        )
        doc.build(bloques(fuente.read_text(encoding="utf-8")))
        print(destino.name)


if __name__ == "__main__":
    main()
