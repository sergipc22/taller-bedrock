# Documentos de ejemplo

Tres documentos breves para la base de conocimiento de ejemplo del taller y para quien no traiga sus propios documentos. **Son inventados** y se han redactado para el taller, así que no tienen derechos de autor de terceros. El «IES Ejemplo» no existe.

| PDF | De qué trata | Preguntas para probar |
|---|---|---|
| `reglamento-torres-de-papel.pdf` | Reglamento de un juego de cartas inventado | ¿Qué hace la carta de lluvia? ¿Cuántos puntos vale un piso de piedra? ¿Se puede reforzar el cimiento? |
| `guia-biblioteca.pdf` | Guía de uso de la biblioteca de un instituto ficticio | ¿Cuántos libros puede llevarse un alumno de FP? ¿Cuánto cuesta imprimir? ¿Cuándo se reúne el club de lectura? |
| `normas-aula-informatica.pdf` | Normas del aula de informática y préstamo de portátiles | ¿Cuánto es la fianza del portátil? ¿Cuánto espacio tengo en la carpeta de red? ¿Puedo usar IA en las tareas? |

Pregunta **sin respaldo** para ver cómo responde la app cuando los documentos no lo dicen: «¿Quién ganó el Mundial de 2010?».

Los PDF se generan a partir de los Markdown de `fuentes/`:

```bash
uv run --with reportlab python materiales/documentos-ejemplo/generar_pdfs.py
```
