---
version: 1
slug: "app-frontend-src-chat-chatpage-tsx"
primary_target: "app/frontend/src/chat/ChatPage.tsx"
related_targets: []
---

# Chat del asistente

Scope: app/frontend/src/chat (pantalla única). Mode: operate. Solo escritorio (1280-1440 px).
Audience: alumnado de FP en un taller de Bedrock; profesor proyectando. Job: preguntar a su RAG y ver de dónde sale cada respuesta.

## Direction contract
THESIS: la respuesta se demuestra con fichas, no con un chat genérico de burbujas; rechaza el chat de dos columnas de burbujas sin fuentes.
OWN-WORLD: fichero de biblioteca: fichas blancas con cabecera (número, documento, página) y pauta de 1px en el color del alumno, fondo gris frío, banda de cabecera en el color del alumno, Atkinson Hyperlegible Next, ámbar para lo que no tiene respaldo.
STORY: el alumno pregunta, lee la respuesta con marcas, salta a la ficha y comprueba el pasaje; si no hay respaldo lo ve al momento; si config.yaml o AWS fallan, sabe qué tocar.
FIRST VIEWPORT: banda de 64px con emoji, nombre y "Nueva conversación"; bienvenida a 1.75rem con lista de ejemplos; campo de pregunta fijo abajo con "Enviar".
FORM: candidato 5 de 7 (ficha de biblioteca), signature move: marca numérica que salta y señala su ficha. seed:4aca189114babcab
RISK: el mundo se lee sobre todo en la columna de fichas; el resto es convención de chat a propósito.
