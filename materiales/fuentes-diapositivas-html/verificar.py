"""Comprueba la presentación antes de proyectarla.
uso: python3 verificar.py carpeta_presentacion
- Hay exactamente 26 diapositivas (<section class="d ...">, como las cuenta el motor).
- El código de config.yaml, main.py y bedrock.py está copiado literal del repositorio:
  cada línea no vacía que no sea de omisión («...» o «# ...») aparece tal cual en el fichero.
Sale con 0 e imprime «OK 26 diapositivas»; si no, imprime lo que no cuadra y sale con 1."""
import re, sys, pathlib

ESPERADAS = 26
carpeta = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).parent).resolve()
raiz = carpeta.parents[1]  # materiales/fuentes-diapositivas-html → raíz del repo
FICHEROS = {"config.yaml": raiz / "config.yaml",
            "main.py": raiz / "app/backend/taller/main.py",
            "bedrock.py": raiz / "app/backend/taller/bedrock.py"}

html = (carpeta / "index.html").read_text(encoding="utf-8")
fallos = []
# Las <section> dentro de bloques de código no cuentan
sin_codigo = re.sub(r'<script type="text/plain".*?</script>', "", html, flags=re.S)
sin_codigo = re.sub(r"<!--.*?-->", "", sin_codigo, flags=re.S)
n = len(re.findall(r'<section\s+class="d(?:\s[^"]*)?"', sin_codigo))
if n != ESPERADAS:
    fallos.append(f"DIAPOSITIVAS: hay {n}, deberían ser {ESPERADAS}")

for attrs, cuerpo in re.findall(r'<script type="text/plain"([^>]*)>(.*?)</script>', html, flags=re.S):
    if 'class="codigo"' not in attrs:
        continue
    m = re.search(r'data-archivo="([^"]*)"', attrs)
    nombre = pathlib.PurePosixPath(m[1]).name if m else ""
    if nombre not in FICHEROS:
        continue
    reales = {l.rstrip() for l in FICHEROS[nombre].read_text(encoding="utf-8").split("\n")}
    for linea in cuerpo.split("\n"):
        l = linea.rstrip()
        if not l.strip() or re.match(r"(#\s*)?\.\.\.", l.strip()):
            continue
        if l not in reales:
            fallos.append(f"DISTINTO {nombre}: {l}")

if fallos:
    print("\n".join(fallos))
    sys.exit(1)
print(f"OK {n} diapositivas")
