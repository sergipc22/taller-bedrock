---
name: Taller Bedrock — chat del asistente
description: Chat RAG de escritorio que enseña de dónde sale cada respuesta, con la marca que elige cada alumno.
colors:
  primary: "#1e3a8a"
  on-primary: "#ffffff"
  primary-soft: "color-mix(in oklab, var(--color-primary) 9%, white)"
  primary-rule: "color-mix(in oklab, var(--color-primary) 38%, white)"
  ground: "#f3f4f7"
  surface: "#ffffff"
  rule: "#dde0e7"
  ink: "#16181d"
  ink-soft: "#2b2f38"
  muted: "#5a5f6d"
  notice: "#fff5d9"
  notice-rule: "#ebcf85"
  notice-ink: "#573f00"
  danger: "#b42318"
  danger-soft: "#fef3f2"
  danger-rule: "#f3c5bf"
typography:
  welcome:
    fontFamily: "Atkinson Hyperlegible Next Variable, system-ui, sans-serif"
    fontSize: "1.75rem"
    fontWeight: 700
    lineHeight: 1.375
  title:
    fontFamily: "Atkinson Hyperlegible Next Variable, system-ui, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 700
  answer:
    fontFamily: "Atkinson Hyperlegible Next Variable, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.65
  body:
    fontFamily: "Atkinson Hyperlegible Next Variable, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Atkinson Hyperlegible Next Variable, system-ui, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 600
  code:
    fontFamily: "Atkinson Hyperlegible Mono Variable, ui-monospace, monospace"
    fontSize: "0.875rem"
    fontWeight: 500
rounded:
  sm: "4px"
  md: "6px"
  lg: "8px"
spacing:
  gutter: "32px"
  turn-gap: "48px"
  sources-column: "22rem"
  max-width: "72rem"
components:
  header-band:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    height: "64px"
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.md}"
    height: "44px"
    padding: "0 16px"
  marker:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.sm}"
    size: "1.15rem"
  ficha:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink-soft}"
    rounded: "{rounded.md}"
  question-bubble:
    backgroundColor: "{colors.primary-soft}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "10px 16px"
  notice-ungrounded:
    backgroundColor: "{colors.notice}"
    textColor: "{colors.notice-ink}"
    rounded: "{rounded.md}"
  notice-error:
    backgroundColor: "{colors.danger-soft}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
---

# Design System: Taller Bedrock — chat del asistente

## Overview

**Creative North Star: "La ficha de biblioteca"**

Cada respuesta se apoya en fichas: como en el fichero de una biblioteca, cada fuente es una tarjeta blanca con número, documento y página en la cabecera, una línea de pauta en el color del alumno y el pasaje debajo. La respuesta lleva marcas numéricas que saltan a su ficha. Lo que no sale de los documentos no tiene ficha y se ve distinto, en ámbar.

Es una herramienta de trabajo de escritorio (el taller se usa solo en ordenadores del aula y proyector): densidad media, una sola familia tipográfica muy legible, movimiento nítido. La marca es del alumno: una banda de cabecera en su color y nada más que lo imponga; todo lo demás funciona con cualquier `#RRGGBB`.

**Key Characteristics:**
- Banda de cabecera en el color del alumno; fondo neutro frío, sin crema.
- Respuesta a la izquierda (68ch), columna de fichas de 22rem a la derecha.
- Marcas y números de ficha en `primary` con texto `on-primary`: el contraste lo calcula `brand.ts`.
- Estados con color semántico propio: ámbar para "sin respaldo" y para esperar, rojo para errores.

## Colors

Neutros fríos más un acento que no se conoce de antemano: el del alumno.

- `primary` / `on-primary`: los fija `applyBrand()` en tiempo de ejecución. `on-primary` es blanco o `#17181c`, el que más contraste dé. Nunca se usa `primary` como color de texto sobre fondo claro (un amarillo sería ilegible): el texto va en `ink` y el acento en superficies, pautas y subrayados.
- `primary-soft` / `primary-rule`: mezclas del acento con blanco, para la burbuja de la pregunta, el hover de los ejemplos, la pauta de las fichas y el anillo de la ficha activa.
- `ground` (#f3f4f7) fondo, `surface` (#fff) fichas y campo, `rule` (#dde0e7) líneas.
- `ink` / `ink-soft` / `muted`: texto principal, pasajes y texto secundario (muted ≥ 4.5:1 sobre ground).
- `notice*`: respuesta sin respaldo y aviso de *throttling*. `danger*`: errores.

## Typography

Una sola familia: **Atkinson Hyperlegible Next** (variable, autoalojada con Fontsource), elegida por legibilidad en proyector y pantallas del aula. **Atkinson Hyperlegible Mono** solo para datos literales de config.yaml (nombre del campo, número de línea, detalle técnico de AWS). Escala fija en rem, sin tipografía fluida: 0.75 / 0.875 / 0.9375 / 1 / 1.0625 / 1.25 / 1.75. Sin mayúsculas tracked ni etiquetas sobre los títulos.

## Layout

- Contenedor de 72rem centrado con 32px de margen lateral; cabecera de 64px fija arriba y campo de pregunta fijo abajo.
- Turno: pregunta alineada a la derecha (burbuja), respuesta debajo. Si hay citas, rejilla `1fr | 22rem` con 40px de separación; sin citas, solo la columna de 68ch.
- Bienvenida: emoji grande, mensaje de bienvenida a 1.75rem (max 48rem) y lista de preguntas de ejemplo como filas de una misma lista.
- Solo escritorio (1280–1440 px y más): no hay diseño móvil por decisión del profesor.

## Elevation & Depth

Plano con un único nivel: fichas, campo de pregunta y tarjeta de error de configuración llevan una sombra corta con desplazamiento (`0 1px 2px rgb(22 24 29 / .06)`); la tarjeta de error de configuración, una más difusa porque ocupa la página. La ficha activa añade un anillo de 3px en `primary-rule`. Sin brillos ni sombras de color.

## Shapes

Radios pequeños y jerárquicos: 4px en marcas y números, 6px en fichas, botones y avisos, 8px en la lista de ejemplos, el campo y la burbuja (con la esquina inferior derecha a 2px, apuntando a quien pregunta).

## Components

- **Cabecera**: banda `primary`; emoji en un cuadrado con `on-primary` al 14%; nombre en 1.25rem bold; botón "Nueva conversación" con borde `on-primary` al 40% y hover al 12%.
- **Preguntas de ejemplo**: filas de una lista con borde común; hover `primary-soft`; al pulsar rellenan el campo y envían.
- **Marca**: botón diminuto superíndice con el número de la fuente; abre (enfoca y desplaza a) la ficha, que se señala 1,4 s.
- **Ficha**: cabecera con número, documento (bold, puede partir línea) y "pág. N" con cifras tabulares; pauta de 1px en `primary-rule`; pasaje entre comillas latinas, recortado a 320 caracteres con "Ver pasaje completo".
- **Sin respaldo**: caja ámbar con icono y "No he encontrado esto en tus documentos", y debajo la explicación del modelo.
- **Esperando**: "Buscando en tus documentos…" y tres líneas de esqueleto con brillo lineal (quieto con movimiento reducido).
- **ErrorNotice**: titular por tipo de error y debajo el mensaje del backend tal cual; *throttling* en ámbar con reloj y solo su frase.
- **ConfigErrorBanner**: tarjeta centrada que ocupa la página: mensaje, campo y línea, "Corrige config.yaml y recarga la página" y botón "Recargar" en `ink`.
- **Campo de pregunta**: textarea que crece con el contenido (`field-sizing`), Intro envía y Mayús+Intro añade línea; al enfocar, borde `ink` y anillo `primary-soft`. "Enviar" se desactiva sin texto o mientras se espera.
- **Movimiento**: pulsación `scale(.97)` en 140ms con `cubic-bezier(.23,1,.32,1)`; colores en 150ms; desplazamientos suaves solo sin `prefers-reduced-motion`.

## Do's and Don'ts

- Do: probar cualquier cambio con un color claro (#fde047) y uno oscuro (#1e3a8a).
- Do: mostrar el mensaje del backend tal cual; ya dice qué hacer.
- Don't: usar `primary` como color de texto o de icono sobre fondo claro.
- Don't: añadir tarjetas iguales, etiquetas en mayúsculas o mono como adorno.
- Don't: animar respuestas o fichas al entrar; el contenido aparece ya visible.
