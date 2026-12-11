# Product

<!-- impeccable:product-schema 1 -->

> Escrito sin entrevista: el autor del taller no estaba disponible y el implementador no tenía herramienta de preguntas. Todo sale del spec `docs/superpowers/specs/2026-12-10-taller-bedrock-design.md`. Lo marcado *(inferido)* es una decisión razonable pendiente de confirmar.

## Platform

web

## Users

- **Alumnado de FP** en un taller práctico de 3 horas sobre Amazon Bedrock: un grupo del curso de especialización en IA y Big Data y otro de DAW/DAM (futuros candidatos al curso). Hasta 40 a la vez, cada uno en su GitHub Codespace, desde los ordenadores del aula (solo navegador).
- Su trabajo con la app: preguntar a su propio asistente RAG sobre los documentos que han elegido, ver las citas, experimentar con la configuración (`config.yaml`) y recargar para ver el efecto.
- **Compañeros** en la prueba cruzada: abren el asistente de otro e intentan que se invente cosas.
- **El profesor**, que la proyecta en clase *(inferido)*: tiene que leerse bien en un proyector.

## Product Purpose

Un chat sobre una Knowledge Base de Bedrock que cada alumno adapta tocando solo `config.yaml` (nombre, color, emoji, bienvenida, preguntas de ejemplo, prompt, modelo, parámetros). Sirve para entender qué es un RAG y cómo se integra Bedrock en una aplicación real. Éxito: el alumno sale con algo que funciona, que entiende y que quiere enseñar.

## Positioning

No es una caja negra: cada respuesta muestra sus fuentes (documento, página, pasaje) y, en una tarea posterior, un panel con lo que se envió a Bedrock y lo que devolvió. La app es material didáctico: el código está a la vista y es corto.

## Operating Context

- GitHub Codespaces, puerto 8080 reenviado; se abre en una pestaña nueva.
- Ciclo de uso: editar `config.yaml` → recargar → preguntar. Los errores de configuración y de AWS se muestran en pantalla, en castellano, con lo necesario para arreglarlos.
- Pantallas del aula y portátiles; también móvil al enseñarla *(inferido)*.

## Capabilities and Constraints

- Una sola pantalla de chat; sin login, sin router, sin i18n.
- Todo el texto de la interfaz en castellano.
- El color principal lo elige el alumno y puede ser cualquier `#RRGGBB`: el contraste del texto sobre él se calcula.
- Estados que existen: bienvenida con ejemplos, respuesta con citas, respuesta sin respaldo ("No he encontrado esto en tus documentos"), sesión reiniciada por cambio de configuración, error de configuración (ocupa la página), errores de AWS (credenciales, Knowledge Base, modelo, *throttling*, desconocido).
- Panel "Qué se ha enviado a Bedrock" bajo cada respuesta: pendiente (Tarea 7).

## Brand Commitments

- La marca es la del alumno: nombre, emoji y color de `config.yaml`. La app no impone marca propia ni rastro de la app de referencia (`chatbot_seguros`).

## Evidence on Hand

- Documentos de ejemplo y KB de ejemplo del profesor (plan B). No hay capturas, testimonios ni datos de uso: no inventarlos.

## Product Principles

1. Se entiende sin leer código: cada respuesta enseña de dónde sale.
2. Ningún fallo deja al alumno sin saber qué hacer: el error dice qué pasa y cómo arreglarlo.
3. Cualquier configuración del alumno se ve bien: ningún color o texto rompe la interfaz.
4. Herramienta de trabajo: rápida y nítida, sin adornos que distraigan del contenido.

## Accessibility & Inclusion

- Contraste WCAG AA con cualquier color del alumno *(inferido del cálculo de contraste del spec)*.
- Navegable con teclado; respeta `prefers-reduced-motion` *(inferido)*.
