# Diapositivas del taller en HTML

Fuentes de `materiales/diapositivas.html` (formato Berlín, skill `presentaciones-html-berlin`).
Mismo contenido y orden que el PPTX de `materiales/fuentes-diapositivas/`, que sigue de respaldo.

- `index.html`: las 26 diapositivas. `css/propio.css` y `js/iconos-propios.js` son lo propio del taller;
  `css/berlin.css` y `js/motor.js` son de la plantilla y no se tocan.
- El código de las diapositivas 18-21 se copia literal de `config.yaml`, `app/backend/taller/main.py`
  y `app/backend/taller/bedrock.py`. Si cambian, vuelve a copiarlo y pasa el verificador.

Revisar (desde la raíz del repo):

    python3 materiales/fuentes-diapositivas-html/verificar.py materiales/fuentes-diapositivas-html
    uv run -q --with playwright --with pillow python ~/.claude/skills/presentaciones-html-berlin/scripts/qa.py materiales/fuentes-diapositivas-html /tmp/qa

Empaquetar y publicar el HTML único (el PDF y el zip no se versionan):

    uv run -q --with playwright python ~/.claude/skills/presentaciones-html-berlin/scripts/empaquetar.py materiales/fuentes-diapositivas-html "Tu asistente con Amazon Bedrock" /tmp/paquete
    cp "/tmp/paquete/Tu asistente con Amazon Bedrock.html" materiales/diapositivas.html
