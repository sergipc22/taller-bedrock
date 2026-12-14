# Fuentes de la guía del alumno

Compilar desde esta carpeta (necesita `docx` de npm: `NODE_PATH=<carpeta con node_modules>`):

    python3 contenido.py                          # genera guia.json
    node estilo.js guia.json ../guia-alumno.docx  # Word
    node html.js                                  # genera guia.html
    google-chrome --headless --no-pdf-header-footer --print-to-pdf=../guia-alumno.pdf guia.html

`guia.json` y `guia.html` no se versionan. El texto vive en `contenido.py`; las imágenes, en `img/`.
