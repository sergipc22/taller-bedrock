# Fuentes de las diapositivas

Diapositivas del taller en formato Berlín (skill `diapositivas-formato-berlin`). El contenido vive en `build.js`; `helpers.js` y `extra.js` son el código base de la skill, sin cambios. La diapositiva «De config.yaml a RetrieveAndGenerate» lee las líneas 11-19 de `config.yaml` del repo, así que el código que se proyecta es siempre el real (si esas líneas cambian, la compilación falla con un aviso). Igual las tres diapositivas de código del backend («POST /api/ask: la puerta», «retrieve_and_generate: la llamada» y «La vuelta: texto y citas»): leen `main.py` y `bedrock.py` de `app/backend/taller/` buscando la línea de inicio de cada trozo, y fallan si falta esa línea o alguna de las líneas marcadas.

Herramientas del sistema: Node, `zip` (lo usa `npm run build`), Docker (render a PDF) y `pdftoppm` de poppler-utils (imágenes para revisar).

Compilar desde esta carpeta (antes, una vez: `npm ci`, que instala las versiones exactas de `package-lock.json`):

    npm run iconos   # regenera los PNG de assets/ (solo si cambias la lista de iconos)
    npm run build    # escribe ../diapositivas.pptx

## PDF y revisión visual

Sin LibreOffice en local, se convierte en Docker con `Dockerfile.render` (Debian + LibreOffice Impress). La imagen instala `fuentes-render.conf`, que hace que Consolas se dibuje con DejaVu Sans Mono y Courier New con Liberation Mono, así el código sale monoespaciado y sin huecos dentro de las palabras:

    docker build -q -t lo-render -f Dockerfile.render .
    mkdir -p render && cp ../diapositivas.pptx render/
    docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -v "$PWD/render":/d -w /d lo-render \
      soffice -env:UserInstallation=file:///tmp/lo --headless \
      --convert-to 'pdf:impress_pdf_Export:{"UseLosslessCompression":{"type":"boolean","value":"true"}}' diapositivas.pptx
    pdftoppm -jpeg -r 75 render/diapositivas.pdf render/s   # una imagen por diapositiva
    cp render/diapositivas.pdf ../diapositivas.pdf

La compresión sin pérdida evita que LibreOffice guarde los iconos como JPEG: ni el `.pptx` ni el PDF llevan imágenes JPEG (la portada se dibuja con formas, sin foto).

El contenedor no tiene Tw Cen MT y la sustituye por DejaVu Sans, más ancha: lo que cabe en ese render cabe con las fuentes reales. Para el PDF definitivo, mejor exportarlo desde PowerPoint.

Comprobaciones de la skill: `validate.py` de la skill `pptx` y, con python-pptx, que no haya fragmentos de Consolas que sean solo espacios.

En esta carpeta no se versionan `node_modules/`, `_build.js`, `render/` ni los PDF. El PDF entregable, `../diapositivas.pdf`, sí se versiona junto al `.pptx`.
