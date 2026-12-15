// Diapositivas del taller de Amazon Bedrock (formato Berlín).
// Se compila con helpers.js y extra.js delante: ver README.md.
const fs = require('fs');
const YMAX = 6.87;
p.title = 'Tu asistente con Amazon Bedrock'; p.author = 'Sergi Pérez Castaños'; p.subject = 'Taller de Amazon Bedrock';
// Colores que enlazan diapositivas: RAG (documentos ocre, vectores cyan, búsqueda azul, prompt oro, generación verde)
const F = { doc: M.ocre, vec: M.cyan, bus: M.blue, pro: M.gold, gen: M.green, preg: M.olive };
// Arquitectura de la app: navegador, backend, Bedrock, claves
const A = { nav: M.olive, back: M.ocre, aws: M.green, key: M.red };
const MIE = '\n\nMiércoles (DAW/DAM): ';

// Cartel de las diapositivas «Ahora tú»: objetivo, «Lo tienes si…», aviso y enlace a la guía.
// o = { obj, checks:[parts], warn:parts, link:'apartado 3', fallos?:[parts], checksFs? }
function cartel(s, o) {
  const y0 = 2.45, wL = 12.1, yRow = 3.29, yEnd = 5.55;
  // Objetivo, en una línea
  s.addShape(RR, { x: 0.6, y: y0, w: wL, h: 0.7, rectRadius: 0.08, fill: { color: M.olive.bg } });
  icon(s, 0.76, y0 + 0.12, 0.46, C.olive, 'target');
  s.addText([{ text: 'OBJETIVO  ', options: { fontFace: FH, fontSize: 16, bold: true, color: C.green, charSpacing: 1 } }, ...R(o.obj, 18)],
    { x: 1.4, y: y0, w: wL - 0.95, h: 0.7, isTextBox: true, align: 'left', valign: 'middle', margin: 0 });
  // Lo tienes si… (y, en su caso, dónde más se falla)
  const wC = o.fallos ? 7.4 : wL;
  const lista = (x, w, titulo, col, ic, items, fs) => {
    s.addShape(RR, { x, y: yRow, w, h: yEnd - yRow, rectRadius: 0.08, fill: { color: C.lgrey } });
    s.addText(titulo, { x: x + 0.22, y: yRow + 0.08, w: w - 0.4, h: 0.36, isTextBox: true, fontFace: FH, fontSize: 16, bold: true, color: col, charSpacing: 1, align: 'left', valign: 'middle', margin: 0 });
    const top = yRow + 0.5, hI = (yEnd - 0.1 - top) / items.length;
    items.forEach((it, i) => {
      const y = top + i * hI;
      icon(s, x + 0.22, y + (hI - 0.32) / 2, 0.32, col, ic);
      s.addText(R(it, fs), { x: x + 0.66, y, w: w - 0.84, h: hI, isTextBox: true, align: 'left', valign: 'middle', margin: 0, lineSpacing: fs + 3 });
    });
  };
  lista(0.6, wC, 'LO TIENES SI…', M.green.c, 'check', o.checks, o.checksFs || 17);
  if (o.fallos) lista(0.6 + wC + 0.2, wL - wC - 0.2, 'DONDE MÁS SE FALLA', M.red.c, 'warn', o.fallos, 15);
  // Atención (como note(..., 'warn'), a 16 pt para leerse desde el fondo)
  const yN = yEnd + 0.13, hN = 0.76;
  s.addShape(RR, { x: 0.6, y: yN, w: 12.1, h: hN, rectRadius: 0.08, fill: { color: 'F9EFD8' } });
  s.addText([{ text: 'Atención: ', options: { fontFace: FH, fontSize: 17, bold: true, color: C.gold } }, ...R(o.warn, 16).map(r => r.text === '.\n' ? { text: '.', options: { ...r.options, breakLine: true } } : r)],
    { x: 0.85, y: yN, w: 11.6, h: hN, isTextBox: true, align: 'left', valign: 'middle', margin: 0, lineSpacing: 21 });
  // Enlace a la guía
  const yL = yN + hN + 0.06;
  s.addText(R(['Pasos y capturas  →  ', ['guía, ' + o.link, 'b']], 16, C.grey), { x: 0.6, y: yL, w: 12.1, h: YMAX - yL, isTextBox: true, align: 'left', valign: 'middle', margin: 0 });
  warnIf(yL + 0.3, 'cartel');
}

// Portada sin imagen: la parte superior (0–4,35 in) se dibuja con formas de la paleta Berlín.
// Lo demás es igual que cover() de helpers.js.
function portada(title, subtitle, right) {
  const s = newSlide();
  s.addShape(RE, { x: 0, y: 0, w: W, h: 4.35, fill: { color: C.lgrey } });
  // [x, y, w, h, color, transparencia]: elipses grandes, algunas cortadas por el borde (la banda olive tapa lo que baja de 4,35)
  [[-1.6, -2.3, 6.4, 5.4, C.sand, 0], [2.6, -1.5, 3.4, 3.4, C.gold, 72], [8.4, -2.6, 6.6, 5.6, C.lime, 45],
   [10.9, 1.3, 4.0, 4.0, C.green, 35], [6.3, 2.4, 5.8, 3.6, '9DB394', 45], [6.9, 0.7, 1.1, 1.1, C.lime, 25], [-0.9, 2.6, 2.6, 2.6, C.lime, 60]]
    .forEach(([x, y, w, h, color, transparency]) => s.addShape(EL, { x, y, w, h, fill: { color, transparency } }));
  s.addShape(RE, { x: 0, y: 4.35, w: W, h: 2.35, fill: { color: C.olive } });
  s.addText(title.toUpperCase(), { x: 0.7, y: 4.6, w: 8.2, h: 1.0, isTextBox: true, fontFace: FH, fontSize: title.length > 26 ? 29 : 34, bold: true, color: C.white, align: 'left', valign: 'middle', margin: 0 });
  s.addText(subtitle.toUpperCase(), { x: 0.72, y: 5.65, w: 8.0, h: 0.5, isTextBox: true, fontFace: FB, fontSize: 18, bold: true, color: C.lime, charSpacing: 3, align: 'left', valign: 'middle', margin: 0 });
  s.addShape(LN, { x: 9.05, y: 4.9, w: 0, h: 1.5, line: { color: C.lime, width: 2 } });
  s.addText(right.map((t, i) => ({ text: t, options: { breakLine: i < right.length - 1, fontSize: i === 0 ? 16 : 14, bold: i === 0, color: i === 0 ? C.white : 'D8E0D2' } })),
    { x: 9.3, y: 4.9, w: 3.7, h: 1.5, isTextBox: true, fontFace: FB, align: 'left', valign: 'middle', margin: 0, lineSpacing: 24 });
  footer(s);
}

// 1 · Portada
portada('Tu asistente con Amazon Bedrock', 'Taller de IA generativa en AWS', ['Taller de Amazon Bedrock', 'CE IABD · DAW · DAM', 'Sergi Pérez Castaños']);
p.slides[p.slides.length - 1].addNotes(
  'Presentación: en tres horas cada uno monta su propio asistente sobre sus documentos con Amazon Bedrock. ' +
  'Todo en la cuenta de AWS del taller, con el usuario de la hoja impresa. Nadie programa: se configura y se entiende.' +
  MIE + 'insiste en que saldrán con una app web suya que pueden enseñar; es un adelanto de lo que se hace en IA y Big Data.');

// 2 · El taller en tres horas
(function () {
  const s = newSlide(); titleBlock(s, 'Hoy', 'El taller en tres horas');
  keyIdea(s, ['Sales con ', ['tu propio asistente'], ': tus documentos, tu modelo y tu app.']);
  const blocks = [
    ['0:00', 'Intro', 20, M.olive], ['0:20', 'Playground', 30, M.olive], ['0:50', 'Qué es un RAG', 15, M.ocre],
    ['1:05', 'Tu Knowledge Base', 35, M.ocre], ['1:40', 'Pausa', 10, null], ['1:50', 'Tu app', 40, M.green],
    ['2:30', 'Prueba cruzada', 20, M.green], ['2:50', 'Cierre', 10, M.gold]];
  const k = 12.1 / 180; let x = 0.6; const y = 2.95;
  blocks.forEach(([t, name, min, m]) => {
    const w = min * k;
    s.addShape(RE, { x: x + 0.02, y, w: w - 0.04, h: 0.5, fill: { color: m ? m.c : 'D9DCD7' } });
    lab(s, x, y - 0.32, 0.6, t, C.grey, { align: 'left', fs: 11.5, bold: true });
    s.addText(name, { x: x + 0.02, y: y + 0.56, w: Math.max(w - 0.04, 0.6), h: 0.5, isTextBox: true, fontFace: FB, fontSize: 12.5, bold: true, color: m ? m.c : C.grey, align: 'left', valign: 'top', margin: 0 });
    x += w; });
  const cy = 4.3, ch = 1.5, cw = 3.95;
  iconCard(s, 0.6, cy, cw, ch, M.olive.c, 'sliders', 'Playground', ['Compara ', ['Nova Micro, Lite y Pro'], ' con la misma pregunta.']);
  iconCard(s, 4.67, cy, cw, ch, M.ocre.c, 'db', 'Knowledge Base', ['Sube ', ['tus documentos'], ' y deja que Bedrock los trocee e indexe.']);
  iconCard(s, 8.74, cy, cw, ch, M.green.c, 'laptop', 'Tu app', ['Un chat con citas en tu ', ['Codespace'], ', configurado con ', ['config.yaml', 'c'], '.']);
  note(s, 0.6, 6.0, 12.1, 0.8, ['abre ya tu Codespace en ', ['codespaces.new/sergipc22/taller-bedrock', 'c'], ' (guía, apartado 2): tarda unos minutos y arranca mientras seguimos.'], 'warn');
  footer(s);
  s.addNotes('Agenda: intro, Playground, RAG, Knowledge Base, descanso, app, prueba cruzada y cierre. Cada color es una sección: olive, modelos y Playground; ocre, RAG y Knowledge Base; verde, la app y la prueba cruzada; oro, el cierre. La guía del alumno va apartado a apartado. ' +
    'Hacia el minuto 5: que todos abran el enlace del Codespace ahora, porque tarda unos minutos y arranca en segundo plano. Cuando vean VS Code, que pulsen «Confiar en la carpeta y continuar» y no ejecuten nada todavía.' +
    '\n\nMartes (IA y Big Data): intro más corta, para ganar 5 minutos de experimentos en la app.' +
    MIE + 'enséñales el resultado final (la app con su nombre y color) para que sepan a dónde van.');
})();

// 3 · Sección 1
section(1, 4, 'Modelos y Bedrock', ['Qué es un LLM', 'Amazon Bedrock y su catálogo', 'Tokens y coste']);
p.slides[p.slides.length - 1].addNotes('Primer bloque: 20 minutos de intro (qué es un modelo de lenguaje, qué ofrece Bedrock y cómo se paga) y después 30 de Playground como práctica.');

// 4 · Qué es un LLM
(function () {
  const s = newSlide(); titleBlock(s, 'Modelos', 'Qué es un LLM');
  intro(s, ['Un modelo de lenguaje ', ['predice el siguiente token'], ', una y otra vez.']);
  box2(s, 0.6, 2.75, 2.5, 1.3, F.preg.c, F.preg.bg, 'Tu texto', ['«Explica qué es una', 'base de conocimiento»'], { titleMono: false, tfs: 15, fs: 12.5 });
  arrow(s, 3.1, 3.4, 3.75, 3.4, C.grey);
  box2(s, 3.75, 2.75, 1.9, 1.3, F.gen.c, F.gen.bg, 'LLM', ['red neuronal', 'entrenada con texto'], { titleMono: false, tfs: 18, fs: 12 });
  arrow(s, 5.65, 3.4, 6.3, 3.4, C.grey);
  box2(s, 6.3, 2.75, 1.6, 1.3, F.gen.c, C.white, '«Una»', ['siguiente', 'token'], { titleMono: false, tfs: 16, fs: 12 });
  // Bucle: el token nuevo vuelve a entrar
  arrow(s, 7.1, 4.05, 7.1, 4.55, C.grey, true);
  s.addShape(LN, { x: 4.7, y: 4.55, w: 2.4, h: 0, line: { color: C.grey, width: 2, dashType: 'dash' } });
  arrow(s, 4.7, 4.55, 4.7, 4.05, C.grey, true);
  lab(s, 3.6, 4.65, 4.6, 'cada token nuevo se añade al texto y vuelve a entrar', C.grey, { italic: true, fs: 12 });
  // La respuesta, token a token
  lab(s, 0.6, 5.25, 7.3, 'La respuesta sale así, token a token (troceado ilustrativo):', C.olive, { align: 'left', bold: true, fs: 13 });
  const toks = ['Una', ' base', ' de', ' conoc', 'imiento', ' es', ' un', ' conjunto', '…'];
  let x = 0.6; toks.forEach((t, i) => { const w = 0.3 + t.length * 0.1;
    chip(s, x, 5.65, w, 0.5, t.replace(/^ /, '·'), i % 2 ? F.vec.c : F.bus.c, i % 2 ? F.vec.bg : F.bus.bg, 12.5); x += w + 0.08; });
  lab(s, 0.6, 6.3, 7.3, '«·» marca el espacio que va dentro del token', C.grey, { align: 'left', fs: 11.5, italic: true });
  iconCard(s, 8.3, 2.5, 4.4, 1.36, M.olive.c, 'brain', 'Sabe lo que leyó', ['Aprendió de mucho texto. ', ['No consulta tus documentos'], ' al responder.']);
  iconCard(s, 8.3, 3.98, 4.4, 1.36, M.gold.c, 'sliders', 'Temperatura', ['0 = respuestas más fijas; 1 = más variadas. Cambia la ', ['variabilidad'], ', no la verdad.'], 13);
  iconCard(s, 8.3, 5.46, 4.4, 1.36, M.red.c, 'warn', 'Puede inventar', ['Si no lo sabe, puede contestar ', ['con seguridad'], ' algo falso. Por eso el RAG.']);
  footer(s);
  s.addNotes('Un LLM no consulta datos como una base de datos: genera texto token a token, eligiendo el siguiente según lo que lleva escrito. ' +
    'Lo que sabe es lo que vio al entrenarse; no conoce tus documentos ni lo que pasó después. La temperatura controla cuánto se arriesga al elegir el siguiente token: con 0 repite casi siempre lo mismo; con 1 varía más. ' +
    'Como siempre produce algo plausible, puede inventar con mucha seguridad: es el problema que resuelve el RAG de la segunda parte.' +
    '\n\nMartes (IA y Big Data): ya conocen transformers y tokenizadores; pasa rápido y quédate con temperatura e invención.' +
    MIE + 'sin matemáticas: «es un autocompletar del móvil gigante que ha leído muchísimo». Señala el troceado: un token no es una palabra.');
})();

// 5 · Amazon Bedrock
(function () {
  const s = newSlide(); titleBlock(s, 'Modelos', 'Amazon Bedrock');
  intro(s, ['Un ', ['catálogo de modelos'], ' detrás de una sola API de AWS.']);
  box2(s, 0.6, 2.6, 2.8, 0.85, A.nav.c, A.nav.bg, 'Consola', ['Playground (menú «Probar»)'], { titleMono: false, tfs: 15, fs: 12 });
  box2(s, 0.6, 3.65, 2.8, 0.85, A.back.c, A.back.bg, 'Tu app', ['backend con boto3'], { titleMono: false, tfs: 15, fs: 12 });
  arrow(s, 3.4, 3.03, 4.2, 3.5, C.grey); arrow(s, 3.4, 4.08, 4.2, 3.6, C.grey);
  box2(s, 4.2, 2.6, 3.7, 1.9, C.olive, M.olive.bg, 'Amazon Bedrock', ['una API, pago por uso', 'región eu-central-1 (Fráncfort)', 'Knowledge Bases para el RAG'], { titleMono: false, tfs: 18, fs: 12.5, ls: 19 });
  arrow(s, 7.9, 3.55, 8.6, 3.55, C.grey);
  const prov = [['Amazon Nova', F.gen], ['Anthropic Claude', M.gold], ['Meta Llama', M.blue], ['Mistral', M.cyan]];
  prov.forEach(([t, m], i) => chip(s, 8.6 + (i % 2) * 2.1, 2.6 + Math.floor(i / 2) * 1.0, 1.95, 0.85, t, m.c, m.bg, 13.5, false));
  lab(s, 8.6, 4.55, 4.05, '…y más proveedores', C.grey, { italic: true, fs: 12 });
  const cy = 5.0, ch = 1.82;
  iconCard(s, 0.6, cy, 3.95, ch, M.gold.c, 'coins', 'Pagas por uso', ['Por ', ['tokens'], ' procesados: no hay servidores que encender ni apagar.']);
  iconCard(s, 4.67, cy, 3.95, ch, M.blue.c, 'globe', 'Perfil eu.', [['eu.amazon.nova-lite-v1:0', 'c'], ': un perfil de inferencia que reparte entre regiones de la UE.'], 13);
  iconCard(s, 8.74, cy, 3.95, ch, M.green.c, 'puzzle', 'Más que modelos', [['Knowledge Bases'], ' para el RAG y agentes, en el mismo servicio.']);
  footer(s);
  s.addNotes('Bedrock es un servicio gestionado: no descargas ni alojas modelos; los llamas por una API y pagas por lo que usas. ' +
    'La misma API la usa la consola (el Playground, en el menú «Probar») y nuestra app con boto3. ' +
    'Trabajamos en Fráncfort, eu-central-1. Los modelos se piden con un perfil de inferencia «eu.»: Bedrock puede atender la petición desde otra región de la UE, y es lo que usan la guía y config.yaml. ' +
    'Además de modelos, Bedrock trae Knowledge Bases (el RAG de hoy) y agentes (el siguiente paso, al final).' +
    '\n\nMartes (IA y Big Data): compáralo con montar tú el modelo (Ollama, vLLM, Hugging Face): aquí no gestionas GPU, a cambio de pagar por token y depender del proveedor.' +
    MIE + 'compáralo con una API web cualquiera: envías JSON, recibes JSON. La diferencia es que detrás hay un modelo y que se paga por uso.');
})();

// 6 · El catálogo
(function () {
  const s = newSlide(); titleBlock(s, 'Modelos', 'El catálogo de modelos');
  intro(s, ['Muchos proveedores; en el taller, ', ['Amazon Nova'], '.']);
  table(s, 0.6, 2.5, ['Proveedor', 'Modelos', 'En el taller'], [
    ['Amazon', 'Nova Micro, Nova Lite y Nova Pro (v1)', 'Sí: Playground y app'],
    ['Amazon', 'Titan Text Embeddings V2', 'Sí: embeddings de la Knowledge Base'],
    ['Anthropic', 'Claude', 'No: formulario de primer uso por cuenta'],
    ['Resto del catálogo', 'Nova 2, Llama, Mistral, OpenAI…', 'No: en una cuenta nueva salen con cuota 0'],
  ], [2.6, 4.2, 5.3], { first: 'bold', fs: 15, rowH: 0.56,
    colors: [[null, null, M.green.c], [null, null, M.green.c], [null, null, C.red], [null, null, C.grey]] });
  note(s, 0.6, 5.15, 12.1, 0.75, ['los modelos ', ['Claude', 'b', C.red], ' de Anthropic están en Bedrock, pero cada cuenta tiene que rellenar un ', ['formulario de primer uso'], ' antes de usarlos. Hoy no los usamos.'], 'warn');
  note(s, 0.6, 6.05, 12.1, 0.75, ['en la consola verás otros proveedores: usa solo ', ['Nova'], ' con el perfil ', ['EU'], ' (Micro, Lite o Pro, el que te diga el profesor).']);
  footer(s);
  s.addNotes('El catálogo tiene modelos de muchos proveedores. En una cuenta nueva como la del taller, solo Amazon Nova v1 trae cuota por defecto; el resto aparece con cuota 0 y habría que pedirla. ' +
    'Los de Anthropic (Claude) existen en Bedrock, pero exigen un formulario de primer uso por cuenta: por eso hoy no salen. ' +
    'Titan Text Embeddings V2 no conversa: convierte texto en vectores. Lo usaremos al crear la Knowledge Base.' +
    '\n\nMartes (IA y Big Data): el catálogo cambia rápido; lo que importa es elegir por calidad, latencia, coste y licencia, no por marca.' +
    MIE + 'quédate en «es como una tienda de modelos: elegimos los de Amazon porque están listos para usar en esta cuenta».');
})();

// 7 · Tokens
(function () {
  const s = newSlide(); titleBlock(s, 'Tokens y coste', 'Tokens');
  intro(s, ['El token es la ', ['unidad de coste'], ' y la ', ['unidad de límite'], '.']);
  box2(s, 0.6, 2.6, 3.4, 1.9, F.bus.c, F.bus.bg, 'Entrada', ['tu prompt', '+ las instrucciones', '+ los fragmentos (RAG)'], { titleMono: false, tfs: 17, fs: 13.5, ls: 20 });
  arrow(s, 4.0, 3.55, 4.75, 3.55, C.grey);
  box2(s, 4.75, 2.85, 1.6, 1.4, F.gen.c, F.gen.bg, 'Modelo', ['Nova'], { titleMono: false, tfs: 17, fs: 13 });
  arrow(s, 6.35, 3.55, 7.1, 3.55, C.grey);
  box2(s, 7.1, 2.6, 1.4, 1.9, F.gen.c, C.white, 'Salida', ['la', 'respuesta'], { titleMono: false, tfs: 17, fs: 13.5, ls: 20 });
  lab(s, 0.6, 4.65, 3.4, 'se cuentan los tokens de entrada', F.bus.c, { fs: 12.5, bold: true });
  lab(s, 6.6, 4.65, 2.4, '…y los de salida', F.gen.c, { fs: 12.5, bold: true });
  qhace(s, 0.6, 5.2, 7.9, 1.6, ['en el Playground, bajo cada respuesta, salen ', ['Entrada'], ' y ', ['Resultado'], ' (tokens) y la ', ['Latencia'], '. Anótalos en el reto de los tres modelos.'], 'Dónde verlo');
  iconCard(s, 8.75, 2.5, 3.95, 1.36, M.gold.c, 'coins', 'Se pagan por separado', ['Entrada y salida tienen precio distinto: ', ['la salida es más cara'], '.']);
  iconCard(s, 8.75, 3.98, 3.95, 1.36, M.blue.c, 'list', 'max_tokens', ['En ', ['config.yaml', 'c'], ': la longitud máxima de la respuesta (1 a 4096).'], 13);
  iconCard(s, 8.75, 5.46, 3.95, 1.36, M.red.c, 'tachometer', 'Límite por minuto', ['Peticiones y tokens por minuto, ', ['por modelo y para toda la cuenta'], '.'], 13);
  footer(s);
  s.addNotes('Un token es un trozo de texto: a veces una palabra, a veces media. Todo se mide en tokens: lo que entra (tu pregunta, las instrucciones y, en el RAG, los fragmentos) y lo que sale. ' +
    'Se pagan por separado y la salida cuesta más. max_tokens corta la respuesta. ' +
    'Además hay cuotas por minuto: peticiones por modelo y para toda la cuenta del taller. Si se superan, AWS devuelve throttling; por eso hoy hay reparto de modelos por filas.' +
    '\n\nMartes (IA y Big Data): en un RAG la entrada crece con el número de fragmentos; es el primer coste que se optimiza.' +
    MIE + 'compáralo con los datos móviles: pagas por lo que gastas, y hay un límite por minuto que compartimos toda la clase.');
})();

// 8 · Cuánto cuesta
(function () {
  const s = newSlide(); titleBlock(s, 'Tokens y coste', 'Cuánto cuesta');
  intro(s, ['Nova sube de precio por escalones: ', ['Micro, Lite y Pro'], '.']);
  table(s, 0.6, 2.5, ['Modelo', 'Entrada', 'Salida'], [
    ['Nova Micro', '0,046 $', '0,184 $'],
    ['Nova Lite', '0,078 $', '0,312 $'],
    ['Nova Pro', '1,05 $', '4,20 $'],
    ['Titan Text Embeddings V2', '0,20 $', '—'],
  ], [3.6, 1.9, 1.9], { first: 'bold', fs: 15, rowH: 0.52 });
  lab(s, 0.6, 5.0, 7.4, 'Por millón de tokens, bajo demanda, en Fráncfort (eu-central-1).', C.grey, { align: 'left', fs: 12.5 });
  lab(s, 0.6, 5.3, 7.4, 'Fuente: lista de precios oficial de AWS (Price List API), publicada el 11-12-2026.', C.grey, { align: 'left', fs: 12.5, italic: true });
  note(s, 0.6, 5.85, 7.4, 0.95, ['Nova Pro cuesta ', ['unas 13 veces'], ' lo que Nova Lite. Elige el modelo más pequeño que responda bien.']);
  // Estimación del guion
  s.addShape(RR, { x: 8.35, y: 2.5, w: 4.35, h: 2.45, rectRadius: 0.08, fill: { color: M.olive.bg } });
  lab(s, 8.6, 2.65, 3.9, 'UNA SESIÓN DEL TALLER', C.olive, { align: 'left', fs: 13, bold: true });
  s.addText('de céntimos a pocos dólares', { x: 8.6, y: 3.0, w: 3.9, h: 1.2, isTextBox: true, fontFace: FH, fontSize: 30, bold: true, color: C.olive, align: 'left', valign: 'middle', margin: 0 });
  lab(s, 8.6, 4.25, 3.9, 'estimación orientativa para toda la clase', C.grey, { align: 'left', fs: 12.5, italic: true });
  iconCard(s, 8.35, 5.15, 4.35, 1.65, M.blue.c, 'coins', 'Una pregunta', [['tokens × precio'], ', de entrada y de salida. Los tokens salen en el Playground.'], 13);
  footer(s);
  s.addNotes('Precios bajo demanda en Fráncfort, en dólares por millón de tokens, de la lista oficial de precios de AWS. ' +
    'Los tokens de cada pregunta los ven en el Playground (Entrada y Resultado): que multipliquen por el precio y verán que una pregunta cuesta muy poco. ' +
    'Para todo el taller, el guion estima de céntimos a pocos dólares por sesión. El coste real se mira al día siguiente en Cost Explorer (llega con hasta 24 h de retraso). ' +
    'Para estimar una pregunta: tokens de entrada por su precio más tokens de salida por el suyo (el precio de la tabla es por millón). ' +
    'Titan V2: en Fráncfort la lista oficial da 0,20 $/M; en la web pública verás 0,02 $/M, que es us-east-1.' +
    '\n\nMartes (IA y Big Data): calcula con ellos una pregunta con 5 fragmentos frente a 10, y Lite frente a Pro.' +
    MIE + 'no te detengas en la tabla: quédate con «Pro es unas 13 veces más caro que Lite» y con la cifra de la sesión.');
})();

// 9 · Ahora tú: Playground
(function () {
  const s = newSlide(); titleBlock(s, 'Ahora tú · guía, apartado 3', 'Playground: tres modelos');
  intro(s, ['Misma pregunta, ', ['tres modelos'], ': compara calidad, tokens y latencia.']);
  cartel(s, {
    obj: ['Misma pregunta a ', ['Nova Micro, Lite y Pro'], ': tokens y latencia.'],
    checks: [
      ['Has anotado ', ['latencia y tokens'], ' de al menos dos modelos Nova.'],
      ['Has visto qué cambia con ', ['temperatura 0 y con 1'], '.'],
      ['Con la petición del sistema, ', ['responde como un pirata'], '.'],
    ],
    warn: [['filas impares Nova Lite'], ' · ', ['filas pares Nova Micro'], ' · Nova Pro, solo cuando lo diga el profesor. Si sale un error de demasiadas peticiones, espera unos segundos.'],
    link: 'apartado 3',
  });
  footer(s);
  s.addNotes('30 minutos. Inicio de sesión con la hoja (URL, usuario, contraseña) y región Fráncfort: al entrar puede venir Estocolmo. ' +
    'Pregunta del reto: «Explica en tres frases qué es una base de conocimiento en IA.» Que comparen calidad, latencia y coste, no solo la respuesta. ' +
    'La petición del sistema se escribe antes de chatear; si ya hay chat, «Borrar el chat». Si dan throttling: «Es el límite de peticiones por minuto de la cuenta; espera unos segundos y reintenta».' +
    '\n\nMartes (IA y Big Data): unos 20 alumnos y 20 peticiones por minuto por modelo en toda la cuenta: no caben todos en un modelo. Reparto por filas desde el principio, como el miércoles: filas impares Nova Lite, filas pares Nova Micro. Nova Pro solo puntual, una fila cada vez, o tú en el proyector.' +
    MIE + 'reparto por filas: filas impares Nova Lite, filas pares Nova Micro. Nova Pro solo puntual, una fila cada vez, o tú en el proyector.');
})();

// 10 · Sección 2
section(2, 4, 'Qué es un RAG', ['Las piezas de un RAG', 'Fragmentos y embeddings', 'Búsqueda y generación con citas', 'Tu Knowledge Base']);
p.slides[p.slides.length - 1].addNotes('15 minutos de explicación y 35 de práctica: cada uno crea su Knowledge Base con sus documentos.');

// 11 · Las piezas de un RAG
(function () {
  const s = newSlide(); titleBlock(s, 'Qué es un RAG', 'Las piezas de un RAG');
  keyIdea(s, ['RAG = ', ['buscar en tus documentos'], ' + ', ['generar con lo encontrado'], '.']);
  lab(s, 0.6, 2.4, 7.4, 'Retrieval-Augmented Generation: generación aumentada por recuperación', C.grey, { align: 'left', italic: true, fs: 12.5, h: 0.28 });
  const ym = 3.5, num = (n, x, y, m) => badge(s, x, y, n, m.c, 0.3);
  // Usuario
  box2(s, 0.6, 2.95, 1.6, 1.1, F.preg.c, F.preg.bg, 'Usuario', ['hace una', 'pregunta'], { titleMono: false, tfs: 15, fs: 12.5, ls: 17 });
  arrow(s, 2.2, ym, 2.8, ym, F.preg.c); num(1, 2.35, ym - 0.42, F.preg);
  // Tu app: navegador → backend
  s.addShape(RR, { x: 2.8, y: 2.75, w: 3.0, h: 1.5, rectRadius: 0.08, fill: { color: C.lgrey }, line: { color: 'C9CEC8', width: 1.25 } });
  lab(s, 2.95, 2.8, 2.7, 'Tu app', C.olive, { align: 'left', bold: true, fs: 15, h: 0.36 });
  chip(s, 2.92, ym - 0.25, 1.42, 0.5, 'navegador', A.nav.c, A.nav.bg, 12.5, false);
  arrow(s, 4.34, ym, 4.52, ym, C.grey, false, 1.5);
  chip(s, 4.52, ym - 0.25, 1.16, 0.5, 'backend', A.back.c, A.back.bg, 12.5, false);
  lab(s, 2.95, 3.85, 2.7, 'React · FastAPI', C.grey, { align: 'left', fs: 12 });
  arrow(s, 5.8, ym, 8.0, ym, A.back.c); num(2, 5.95, ym - 0.42, A.back);
  lab(s, 6.3, ym - 0.42, 1.65, 'llama a Bedrock', A.back.c, { align: 'left', fs: 12, bold: true, h: 0.3 });
  lab(s, 5.8, ym + 0.08, 2.1, 'RetrieveAndGenerate', A.back.c, { fs: 12, mono: true, bold: true });
  // Amazon Bedrock: Knowledge Base y modelo
  s.addShape(RR, { x: 8.0, y: 2.5, w: 4.7, h: 3.45, rectRadius: 0.08, fill: { color: 'F7F9F5' }, line: { color: A.aws.c, width: 1.75 } });
  lab(s, 8.15, 2.53, 4.4, 'Amazon Bedrock', A.aws.c, { align: 'left', bold: true, fs: 15, h: 0.38 });
  s.addShape(RR, { x: 8.15, y: 2.95, w: 4.4, h: 1.2, rectRadius: 0.08, fill: { color: C.white }, line: { color: F.doc.c, width: 1.5 } });
  lab(s, 8.3, 2.99, 4.1, 'Knowledge Base', F.doc.c, { align: 'left', bold: true, fs: 14, h: 0.36 });
  chip(s, 8.3, 3.45, 1.6, 0.55, 'tus PDF en S3', F.doc.c, F.doc.bg, 12.5, false);
  chip(s, 10.05, 3.45, 2.35, 0.55, 'Titan V2 + S3 Vectors', F.vec.c, F.vec.bg, 12.5, false);
  arrow(s, 8.9, 4.15, 8.9, 4.75, F.bus.c); num(3, 9.05, 4.3, F.bus);
  lab(s, 9.45, 4.3, 3.1, 'los fragmentos más parecidos', F.bus.c, { align: 'left', fs: 12.5, bold: true, h: 0.3 });
  box2(s, 8.15, 4.75, 4.4, 1.05, F.gen.c, F.gen.bg, 'Modelo (Nova)', ['redacta con los fragmentos delante'], { titleMono: false, tfs: 15, fs: 12.5, ls: 18 });
  num(4, 8.3, 5.12, F.gen);
  // 5 · respuesta y citas, de vuelta al usuario
  s.addShape(LN, { x: 1.4, y: 5.27, w: 6.75, h: 0, line: { color: F.gen.c, width: 2 } });
  arrow(s, 1.4, 5.27, 1.4, 4.05, F.gen.c);
  num(5, 3.15, 4.85, F.gen);
  lab(s, 3.55, 4.87, 3.5, 'respuesta con citas', F.gen.c, { align: 'left', fs: 12.5, bold: true, h: 0.3 });
  note(s, 0.6, 6.07, 12.1, 0.8, ['el modelo ', ['no se reentrena'], ' ni aprende tus documentos: ', ['los lee en el momento'], ', cada vez que preguntas.']);
  footer(s);
  s.addNotes('Antes del detalle, las piezas. RAG es Retrieval-Augmented Generation, generación aumentada por recuperación: primero se busca en tus documentos y después el modelo genera con lo encontrado. ' +
    'Sigue los números: 1, la pregunta llega a la app; 2, el backend llama a Bedrock con RetrieveAndGenerate; 3, la Knowledge Base, que ya tiene tus PDF de S3 troceados y guardados como vectores en S3 Vectors, vectoriza la pregunta con Titan V2, busca en S3 Vectors los fragmentos más parecidos y los devuelve; ' +
    '4, Nova redacta la respuesta con esos fragmentos en el prompt; 5, la respuesta vuelve al usuario con citas a los documentos. ' +
    'El modelo no se reentrena ni aprende nada: lee tus documentos en el momento. La siguiente diapositiva lo cuenta paso a paso.' +
    '\n\nMartes (IA y Big Data): RAG frente a fine-tuning. El fine-tuning cuesta entrenar y hay que repetirlo cada vez que cambian los documentos; con RAG basta con volver a sincronizar, sale más barato y cada respuesta cita de dónde sale.' +
    MIE + 'es un examen con apuntes: primero buscas la página, luego contestas con ella delante. Sin detalle técnico.');
})();

// 12 · El RAG
(function () {
  const s = newSlide(); titleBlock(s, 'Qué es un RAG', 'Buscar y luego generar');
  intro(s, ['El modelo no conoce tus documentos: ', ['se los pasamos en el prompt'], '.']);
  const bw = 1.75, gx = 2.07, X = i => 0.6 + i * gx, o = { titleMono: false, tfs: 14.5, fs: 12, ls: 16 };
  // Al sincronizar
  lab(s, 0.6, 2.55, 6, 'AL SINCRONIZAR (UNA VEZ)', C.grey, { align: 'left', bold: true, fs: 12 });
  const ya = 2.85, ha = 1.05;
  box2(s, X(0), ya, bw, ha, F.doc.c, F.doc.bg, 'Documentos', ['tus PDF en S3'], o);
  arrow(s, X(0) + bw, ya + ha / 2, X(1), ya + ha / 2, F.doc.c);
  box2(s, X(1), ya, bw, ha, F.doc.c, F.doc.bg, 'Fragmentos', ['trozos de texto'], o);
  arrow(s, X(1) + bw, ya + ha / 2, X(2), ya + ha / 2, F.doc.c);
  box2(s, X(2), ya, bw, ha, F.vec.c, F.vec.bg, 'Vectores', ['Titan V2 +', 'S3 Vectors'], o);
  // Al preguntar
  lab(s, 0.6, 4.2, 6, 'AL PREGUNTAR (CADA VEZ)', C.grey, { align: 'left', bold: true, fs: 12 });
  const yb = 4.5, hb = 1.15, mb = yb + hb / 2;
  box2(s, X(0), yb, bw, hb, F.preg.c, F.preg.bg, 'Pregunta', ['«¿Cuánto es la', 'fianza?»'], o);
  box2(s, X(1), yb, bw, hb, F.vec.c, F.vec.bg, 'Embedding', ['de la pregunta,', 'con Titan V2'], o);
  box2(s, X(2), yb, bw, hb, F.bus.c, F.bus.bg, 'Búsqueda', ['los N fragmentos', 'más parecidos'], o);
  box2(s, X(3), yb, bw, hb, F.pro.c, F.pro.bg, 'Prompt', ['instrucciones +', 'fragmentos + pregunta'], o);
  box2(s, X(4), yb, bw, hb, F.gen.c, F.gen.bg, 'Generación', ['Nova redacta', 'la respuesta'], o);
  box2(s, X(5), yb, bw, hb, F.gen.c, C.white, 'Respuesta', ['con citas', 'a tus documentos'], o);
  [[0, F.preg], [1, F.vec], [2, F.bus], [3, F.pro], [4, F.gen]].forEach(([i, m]) => arrow(s, X(i) + bw, mb, X(i + 1), mb, m.c));
  arrow(s, X(2) + bw / 2, ya + ha, X(2) + bw / 2, yb, F.vec.c, true);
  lab(s, X(2) + bw / 2 + 0.08, ya + ha + 0.05, 1.9, 'compara vectores', F.vec.c, { align: 'left', fs: 11.5, italic: true });
  // Piezas en la consola
  lab(s, X(3), 2.95, 3.9, 'En la consola: Knowledge Base con', C.grey, { align: 'left', fs: 12.5 });
  lab(s, X(3), 3.25, 3.9, 'Titan Text Embeddings V2 y S3 Vectors.', C.grey, { align: 'left', fs: 12.5 });
  lab(s, X(3), 3.55, 3.9, 'En la app: RetrieveAndGenerate.', C.grey, { align: 'left', fs: 12.5 });
  note(s, 0.6, 5.95, 12.1, 0.85, ['si ningún fragmento responde a la pregunta, el asistente debe decir que ', ['no lo sabe'], ': en la app sale el aviso «No he encontrado esto en tus documentos».']);
  footer(s);
  s.addNotes('Dos momentos. Al sincronizar, una vez: los documentos se trocean en fragmentos, cada fragmento se convierte en un vector con Titan Text Embeddings V2 y se guarda en S3 Vectors. ' +
    'Al preguntar, cada vez: la pregunta también se convierte en vector, se buscan los fragmentos más parecidos y se meten en el prompt junto a las instrucciones. Nova redacta la respuesta y cita los fragmentos que ha usado. ' +
    'El modelo no ha aprendido tus documentos: los lee en el momento. Si no hay respaldo, debe decir que no lo sabe.' +
    '\n\nMartes (IA y Big Data): añade el tamaño de fragmento (la consola usa la fragmentación por defecto) y la puntuación de recuperación; N es «fragmentos» en config.yaml.' +
    MIE + 'quédate en la fila «al preguntar»: la pregunta busca los fragmentos más parecidos y Nova contesta con ellos; no hace falta entrar en vectores.');
})();

// 13 · Embeddings
(function () {
  const s = newSlide(); titleBlock(s, 'Qué es un RAG', 'Embeddings: un mapa de significados');
  intro(s, ['Cada fragmento se convierte en un ', ['vector'], ': lo parecido queda cerca.']);
  const x0 = 0.6, y0 = 2.5, w0 = 7.6, h0 = 4.3;
  s.addShape(RR, { x: x0, y: y0, w: w0, h: h0, rectRadius: 0.08, fill: { color: 'FAFAF8' }, line: { color: 'D9DCD7', width: 1.25 } });
  s.addShape(EL, { x: 3.6, y: 4.36, w: 3.2, h: 0.76, fill: { color: F.bus.bg, transparency: 40 }, line: { color: F.bus.c, width: 1.5, dashType: 'dash' } });
  const groups = [
    { m: F.doc, t: 'guia-biblioteca.pdf', cx: 1.0, cy: 2.75, pts: [['préstamo de libros', 0.1, 0.45], ['precio de imprimir', 0.5, 0.95], ['club de lectura', 0.05, 1.45]] },
    { m: F.bus, t: 'normas-aula-informatica.pdf', cx: 4.3, cy: 4.1, pts: [['fianza del portátil', 0.0, 0.5], ['carpeta de red', 0.6, 1.0], ['IA en las tareas', 0.1, 1.5]] },
    { m: F.gen, t: 'reglamento-torres-de-papel.pdf', cx: 4.6, cy: 2.65, pts: [['carta de lluvia', 0.3, 0.45], ['piso de piedra', 1.0, 0.85]] },
  ];
  groups.forEach(gp => {
    lab(s, gp.cx, gp.cy, 3.3, gp.t, gp.m.c, { align: 'left', fs: 12, bold: true, mono: true });
    gp.pts.forEach(([t, dx, dy]) => { const px = gp.cx + dx, py = gp.cy + dy;
      s.addShape(EL, { x: px, y: py + 0.05, w: 0.2, h: 0.2, fill: { color: gp.m.c } });
      lab(s, px + 0.28, py, 2.4, t, C.ink, { align: 'left', fs: 12.5 }); });
  });
  // La pregunta, cerca de su fragmento
  s.addShape(p.ShapeType.star5, { x: 3.83, y: 4.58, w: 0.32, h: 0.32, fill: { color: F.preg.c } });
  lab(s, 0.9, 6.35, 5.0, 'la pregunta «¿Cuánto es la fianza del portátil?»', F.preg.c, { align: 'left', fs: 12.5, bold: true });
  arrow(s, 2.6, 6.3, 3.9, 4.95, F.preg.c, true, 1.5);
  lab(s, 5.9, 6.4, 2.1, 'mapa ilustrativo en 2D', C.grey, { align: 'right', fs: 11, italic: true });
  iconCard(s, 8.6, 2.5, 4.1, 1.36, F.vec.c, 'map', 'Titan V2', ['Titan Text Embeddings V2 convierte ', ['fragmentos y preguntas'], ' en vectores.'], 13);
  iconCard(s, 8.6, 3.98, 4.1, 1.36, F.doc.c, 'db', 'S3 Vectors', ['Guarda los vectores. ', ['OpenSearch cobra por horas'], ': no lo elijas.'], 13);
  iconCard(s, 8.6, 5.46, 4.1, 1.36, F.bus.c, 'chart', 'Puntuación', ['De ', ['0 (nada) a 1 (idéntico)'], '. La verás en el panel de la app.'], 13);
  footer(s);
  s.addNotes('Un embedding es una lista de números que representa el significado de un texto. Textos que hablan de lo mismo dan vectores cercanos, aunque no compartan palabras. ' +
    'El mapa es ilustrativo y en dos dimensiones; los vectores reales tienen muchas más. Son los tres PDF de ejemplo: la pregunta de la fianza cae junto al fragmento de la fianza del portátil y ese es el que se recupera. ' +
    'La puntuación de cada fragmento recuperado sale en el panel «Qué se ha enviado a Bedrock» de la app.' +
    '\n\nMartes (IA y Big Data): la búsqueda devuelve los fragmentos más cercanos por significado; cuenta por qué fragmentos demasiado grandes mezclan temas y bajan la puntuación.' +
    MIE + 'la analogía del mapa: «en un supermercado, lo parecido está en el mismo pasillo; buscar es ir al pasillo de tu pregunta».');
})();

// 14 · Ahora tú: Knowledge Base
(function () {
  const s = newSlide(); titleBlock(s, 'Ahora tú · guía, apartados 4 y 5', 'Crea tu Knowledge Base');
  intro(s, ['Tus documentos, ', ['tu Knowledge Base'], ' y una prueba con citas.']);
  cartel(s, {
    obj: ['Crea, sincroniza y prueba ', ['tu Knowledge Base'], '.'],
    checks: [
      ['Tus documentos están en ', ['tu carpeta'], ', el origen de tu KB.'],
      ['La sincronización sale ', ['«Completado»'], '.'],
      ['«Probar» responde ', ['con citas'], '.'],
      ['Has copiado el ', ['ID'], ' de tu KB.'],
    ],
    fallos: [
      ['Etiqueta ', ['propietario', 'c'], ' = tu usuario, antes de «Siguiente».'],
      ['Rol de servicio ', ['existente'], ': el tuyo.'],
      [['«Amazon S3 Vectors - nuevo»'], ', no OpenSearch.'],
    ],
    checksFs: 16,
    warn: ['sincroniza ', ['solo cuando el profesor diga tu fila'], '. Si sale un error de límite, espera 30 s y vuelve a pulsar una sola vez.'],
    link: 'apartados 4 y 5',
  });
  footer(s);
  s.addNotes('35 minutos. Los pasos están en la guía; en la diapositiva quedan tres fallos típicos; repasa en voz alta estos cinco: la flecha del botón (la «administrada» tardó más de 17 minutos en los ensayos; con S3 Vectors, segundos), el rol existente (no pueden crear roles), ' +
    'la etiqueta propietario con su usuario (sin ella sale «explicit deny»: recargar y empezar de nuevo, no volver con «Editar»), su carpeta y no el bucket entero, y S3 Vectors, no OpenSearch. ' +
    'Sincronización por filas, de delante atrás: una fila cada ~60 s y, dentro de la fila, uno cada ~10 s de izquierda a derecha, en voz alta. Límite de la cuenta: 5 sincronizaciones a la vez. ' +
    'Su Knowledge Base queda aislada por la etiqueta: otro alumno ve el nombre en la lista, pero no puede consultarla, cambiarla ni borrarla. Plan B: la KB de ejemplo, ID BNTJBJU5GY, en config.yaml. ' +
    'S3 Vectors y no OpenSearch: OpenSearch cobra por horas aunque nadie pregunte; es la trampa de coste del taller.' +
    '\n\nMartes (IA y Big Data): con 20 alumnos, 4 filas, unos 4 minutos de sincronización.' +
    MIE + '7 filas, unos 7 minutos; mientras esperan su fila, que repasen la configuración.');
})();

// 15 · Sección 3
section(3, 4, 'Tu app', ['Navegador, backend y Bedrock', 'Por qué las claves no van en el navegador', 'De config.yaml a la petición', 'El código: de la pregunta a la respuesta']);
p.slides[p.slides.length - 1].addNotes('Después del descanso. Muchos Codespaces estarán parados: «Restart codespace» y esperar; .env y config.yaml siguen ahí.');

// 16 · Arquitectura
(function () {
  const s = newSlide(); titleBlock(s, 'Tu app', 'Arquitectura');
  keyIdea(s, ['Las claves viven en el ', ['backend'], ': el navegador nunca las ve.']);
  const y = 2.85, h = 1.7, o = { titleMono: false, tfs: 17, fs: 13, ls: 19 };
  box2(s, 0.6, y, 3.2, h, A.nav.c, A.nav.bg, 'Navegador', ['el chat (React)', 'pregunta y muestra', 'respuesta y citas'], o);
  s.addShape(RR, { x: 4.6, y: y - 0.1, w: 4.1, h: h + 0.2, rectRadius: 0.08, fill: { color: A.back.bg }, line: { color: A.back.c, width: 1.75 } });
  lab(s, 4.75, y + 0.02, 3.8, 'Backend FastAPI', A.back.c, { align: 'left', fs: 17, bold: true, h: 0.4 });
  lab(s, 4.75, y + 0.4, 3.8, 'en tu Codespace, puerto 8080', C.ink, { align: 'left', fs: 13 });
  chip(s, 4.8, y + 0.9, 1.75, 0.6, 'config.yaml', A.back.c, C.white, 13);
  chip(s, 6.75, y + 0.9, 1.75, 0.6, '.env', A.key.c, A.key.bg, 13);
  lab(s, 6.75, y + 1.48, 1.75, 'tus claves', A.key.c, { fs: 12, bold: true });
  box2(s, 9.5, y, 3.2, h, A.aws.c, A.aws.bg, 'Amazon Bedrock', ['tu Knowledge Base', 'y el modelo Nova'], o);
  arrow(s, 3.8, y + 0.65, 4.6, y + 0.65, A.nav.c); arrow(s, 4.6, y + 1.25, 3.8, y + 1.25, A.nav.c);
  arrow(s, 8.7, y + 0.65, 9.5, y + 0.65, A.aws.c); arrow(s, 9.5, y + 1.25, 8.7, y + 1.25, A.aws.c);
  lab(s, 3.55, y - 0.4, 1.3, 'JSON', A.nav.c, { fs: 12, bold: true });
  lab(s, 8.35, y - 0.4, 1.5, 'API de AWS', A.aws.c, { fs: 12, bold: true });
  lab(s, 3.55, y + h + 0.05, 1.3, 'sin claves', A.nav.c, { fs: 12, italic: true });
  lab(s, 8.35, y + h + 0.05, 1.5, 'firmada', A.aws.c, { fs: 12, italic: true });
  const cy = 5.0, ch = 1.82;
  iconCard(s, 0.6, cy, 3.95, ch, A.nav.c, 'eye', 'Todo se ve', ['El código y el tráfico del navegador se ven con las ', ['herramientas de desarrollo'], ': una clave ahí ya no es secreta.'], 13);
  iconCard(s, 4.67, cy, 3.95, ch, A.key.c, 'key', 'Clave = permiso', ['Quien la tenga usa Bedrock ', ['en tu nombre'], ' y gasta la cuota de la cuenta.'], 13);
  iconCard(s, 8.74, cy, 3.95, ch, A.back.c, 'lock', 'El backend decide', ['Devuelve respuesta, citas y lo enviado; ', ['nunca las claves'], '. ', ['.env', 'c'], ' está en ', ['.gitignore', 'c'], '.'], 13);
  footer(s);
  s.addNotes('Tres piezas. El navegador solo pinta el chat y habla con el backend por JSON. El backend, en Python con FastAPI, corre en su Codespace: lee config.yaml en cada petición y las claves de .env al arrancar, y es el único que llama a Bedrock con boto3. ' +
    'Por qué las claves no van en el navegador: todo lo que llega al navegador se puede leer con las herramientas de desarrollo, y con la clave cualquiera usaría Bedrock con sus permisos. ' +
    'El puerto público de la prueba cruzada expone el chat, no las claves; aun así gasta su cuota.' +
    '\n\nMartes (IA y Big Data): pasa rápido por aquí y dedica el tiempo a los experimentos y a la llamada RetrieveAndGenerate.' +
    MIE + 'este es su bloque. Abre las herramientas de desarrollo del navegador, pestaña Red: se ve la petición a /api/ask y su respuesta (respuesta, citas y lo que se envió a Bedrock), y en ningún sitio aparece la clave. Es el patrón de cualquier app web que usa una API de pago.');
})();

// 17 · Una pregunta, paso a paso
(function () {
  const s = newSlide(); titleBlock(s, 'Tu app', 'Una pregunta, paso a paso');
  intro(s, ['Cada pregunta hace ', ['dos llamadas'], ' a Bedrock.']);
  const L1 = 1.6, L2 = 4.6, L3 = 7.4, top = 2.5;
  [[L1, 'Navegador', A.nav], [L2, 'Backend', A.back], [L3, 'Bedrock', A.aws]].forEach(([x, t, m]) => {
    chip(s, x - 0.95, top, 1.9, 0.5, t, m.c, m.bg, 14, false);
    s.addShape(LN, { x, y: top + 0.5, w: 0, h: 6.8 - top - 0.5, line: { color: 'C9CEC8', width: 1.5, dashType: 'dash' } }); });
  const msg = (n, x1, x2, y, t, m, mono) => {
    arrow(s, x1, y, x2, y, m.c, false, 2);
    const lx = Math.min(x1, x2);
    badge(s, lx + 0.1, y - 0.36, n, m.c, 0.28);
    lab(s, lx + 0.45, y - 0.38, Math.abs(x2 - x1) - 0.5, t, m.c, { align: 'left', fs: 12.5, bold: true, mono }); };
  msg(1, L1, L2, 3.5, 'POST /api/ask', A.nav, true);
  // 2: el backend lee config.yaml (flecha sobre sí mismo)
  s.addShape(RR, { x: L2 - 0.2, y: 3.85, w: 0.4, h: 0.55, rectRadius: 0.05, fill: { color: A.back.bg }, line: { color: A.back.c, width: 1.5 } });
  badge(s, L2 + 0.3, 3.98, 2, A.back.c, 0.28);
  lab(s, L2 + 0.65, 3.98, 2.2, 'lee config.yaml', A.back.c, { align: 'left', fs: 12.5, bold: true, mono: true });
  msg(3, L2, L3, 4.95, 'retrieve_and_generate', A.aws, true);
  msg(4, L2, L3, 5.65, 'retrieve', A.aws, true);
  msg(5, L2, L1, 6.4, 'respuesta y citas', A.nav, false);
  callouts(s, 8.6, 2.5, 4.1, YMAX, [
    { ns: [1], m: A.nav, t: ['El chat envía la pregunta al backend. ', ['Sin claves'], '.'] },
    { ns: [2], m: A.back, t: ['Lee ', ['config.yaml', 'c'], ' en cada petición: no hace falta reiniciar.'] },
    { ns: [3], m: A.aws, t: ['Busca los fragmentos y genera la respuesta ', ['con citas'], '.'] },
    { ns: [4], m: A.aws, t: ['Repite solo la búsqueda para tener la ', ['puntuación'], ' de cada fragmento.'] },
    { ns: [5], m: A.nav, t: ['Respuesta, citas y el panel ', ['«Qué se ha enviado a Bedrock»'], '.'] },
  ], 13);
  footer(s);
  s.addNotes('Recorrido de una pregunta, tal como está en app/backend/taller/main.py y bedrock.py. ' +
    'El navegador hace POST /api/ask. El backend lee config.yaml en cada petición (por eso basta con guardar y recargar). ' +
    'Primera llamada: retrieve_and_generate, que busca en la Knowledge Base y genera la respuesta con citas; con sessionId, Bedrock recuerda la conversación. ' +
    'Segunda llamada: retrieve, que repite solo la búsqueda porque retrieve_and_generate no devuelve la puntuación de los fragmentos; sirve para el panel didáctico. Si falla, la respuesta sigue valiendo.' +
    '\n\nMartes (IA y Big Data): abre app/backend/taller/bedrock.py en el Codespace y enseña la función ask: son estas dos llamadas.' +
    MIE + 'enséñalo en el panel «Qué se ha enviado a Bedrock» de la app más que en el código: ahí se ve la petición y los fragmentos con su puntuación.');
})();

// 18 · De config.yaml a la petición
(function () {
  const s = newSlide(); titleBlock(s, 'Tu app', 'De config.yaml a RetrieveAndGenerate');
  intro(s, ['Lo que editas en ', ['config.yaml'], ' acaba en la petición a Bedrock.']);
  // Las líneas 11-19 de config.yaml del repo, tal cual
  const all = fs.readFileSync(__dirname + '/../../config.yaml', 'utf8').split('\n');
  const code = all.slice(10, 19);
  // Cada línea marcada debe tener la clave esperada (l empieza en 1)
  const esperadas = { 1: 'bedrock:', 2: '  knowledge_base_id:', 6: '  modelo:', 7: '  temperatura:', 8: '  max_tokens:', 9: '  fragmentos:' };
  Object.entries(esperadas).forEach(([l, k]) => { if (!code[l - 1].startsWith(k)) throw new Error(`config.yaml ha cambiado: la línea ${l} de la diapositiva «De config.yaml a RetrieveAndGenerate» debería empezar por «${k.trim()}»`); });
  const fsz = fitFs([code], 12.1, 3.2, true);
  const ye = editor(s, 0.6, 2.45, 12.1, code, fsz, 'config.yaml', 'yaml', [
    { l: 2, col: F.doc.c, n: 1 }, { l: 6, col: F.gen.c, n: 2 }, { l: 7, col: F.pro.c, n: 3 }, { l: 8, col: F.pro.c, n: 3 }, { l: 9, col: F.bus.c, n: 4 }]);
  warnIf(ye, 'config.yaml');
  calloutRow(s, ye + 0.2, YMAX - ye - 0.2, [
    { ns: [1], m: F.doc, title: 'knowledgeBaseId', t: ['Qué Knowledge Base se consulta: ', ['tus documentos'], '.'] },
    { ns: [2], m: F.gen, title: 'modelArn', t: ['El perfil ', ['eu.', 'c'], ' se convierte en el ARN del perfil de inferencia.'] },
    { ns: [3], m: F.pro, title: 'inferenceConfig', t: [['temperature', 'c'], ' y ', ['maxTokens', 'c'], ' de la generación.'] },
    { ns: [4], m: F.bus, title: 'numberOfResults', t: ['Cuántos fragmentos ', ['recupera'], ' la búsqueda.'] },
  ], 13);
  footer(s);
  s.addNotes('Este es el bloque bedrock de config.yaml, tal cual está en el repositorio. Cada clave acaba en un campo de la petición a RetrieveAndGenerate (app/backend/taller/bedrock.py): ' +
    'knowledge_base_id en knowledgeBaseId; modelo en modelArn (si empieza por eu., es un perfil de inferencia y el ARN lleva la cuenta); temperatura y max_tokens en textInferenceConfig; fragmentos en numberOfResults. ' +
    'El prompt de config.yaml va dentro de la plantilla de prompt: la app le añade los fragmentos y la regla de «sin respaldo», para que el alumno no pueda romper el formato. ' +
    'Todo esto se ve en el panel «Qué se ha enviado a Bedrock», en la petición JSON.' +
    '\n\nMartes (IA y Big Data): enlaza con los experimentos: fragmentos 1 frente a 10 cambia numberOfResults; compara también modelos por coste y latencia.' +
    MIE + 'quédate con la idea: «config.yaml es la configuración de tu app; el backend la traduce a la llamada a la API». No hace falta entrar en los nombres de los campos.');
})();

// Código de la app leído al compilar, para las tres diapositivas siguientes (la app no se toca).
// partes, en el orden del fichero: ['inicio', n] = n líneas literales desde la primera línea (tras la parte anterior)
// que, sin sangría, empieza por «inicio»; un texto = línea de elisión ('...  # comentario'), con su sangría.
function extracto(titulo, ruta, partes) {
  const all = fs.readFileSync(__dirname + '/../../' + ruta, 'utf8').split('\n');
  const out = []; let pos = 0;
  partes.forEach(pt => {
    if (typeof pt === 'string') { out.push(pt); return; }
    const [ini, n] = pt;
    const i = all.findIndex((l, k) => k >= pos && l.trim().startsWith(ini));
    if (i < 0) throw new Error(`${ruta} ha cambiado: en la diapositiva «${titulo}» falta la línea que empieza por «${ini}»`);
    out.push(...all.slice(i, i + n)); pos = i + n;
  });
  return out;
}
// Marca la única línea mostrada que, sin sangría, es exactamente «linea»: si cambia en el repo, la compilación falla.
function marca(titulo, ruta, code, linea, col, n) {
  const at = code.map((l, i) => (l.trim() === linea ? i : -1)).filter(i => i >= 0);
  if (at.length !== 1) throw new Error(`${ruta} ha cambiado: en la diapositiva «${titulo}» no está la línea marcada «${linea}»`);
  return { l: at[0] + 1, col, n };
}
// Editor a la izquierda, tan ancho como pide su línea más larga a 10 pt; devuelve {fs, x2} (x2 = borde derecho)
function editorIzq(s, code, fn, marks, hMax) {
  const w = Math.max(...code.map(l => l.length)) * CHW(10) + 1.25;
  const f = fitFs([code], w, hMax, true);
  const ye = editor(s, 0.6, 2.45, w, code, f, fn, 'py', marks);
  warnIf(ye, fn);
  return { fs: f, x2: 0.6 + w, ye };
}

// 19 · POST /api/ask: la puerta
(function () {
  const T = 'POST /api/ask: la puerta', RUTA = 'app/backend/taller/main.py';
  const s = newSlide(); titleBlock(s, 'Tu app', T);
  intro(s, ['El chat solo habla con el backend por ', ['una ruta HTTP'], ': ahí entra la pregunta.']);
  const code = extracto(T, RUTA, [
    ['@app.post("/api/ask")', 5],
    '            ...  # la pregunta, config.yaml y el cliente de Bedrock',
    '        ...  # except: los errores también vuelven en JSON',
    ['return {', 1],
    '            ...  # respuesta, citas y lo enviado a Bedrock; resto de main.py',
    ['def _agent_runtime():', 4],
  ]);
  const mk = (l, m, n) => marca(T, RUTA, code, l, m.c, n);
  const yB = 5.98;
  const ed = editorIzq(s, code, RUTA, [
    mk('@app.post("/api/ask")', A.nav, 1), mk('config = load_config(config_path)', A.back, 2),
    mk('answer = ask(', A.aws, 3), mk('return {', A.nav, 4), mk('return boto3.client(', A.key, 5)], yB - 0.13 - 2.45);
  callouts(s, ed.x2 + 0.25, 2.45, 12.7 - ed.x2 - 0.25, ed.ye, [
    { ns: [1], m: A.nav, t: ['Llega la pregunta del ', ['navegador'], ' en JSON.'] },
    { ns: [2], m: A.back, t: ['Lee ', ['config.yaml', 'c'], ' en cada petición.'] },
    { ns: [3], m: A.aws, t: ['Llama a ', ['ask', 'c'], ' de ', ['bedrock.py', 'c'], ': ahí está Bedrock.'] },
    { ns: [4], m: A.nav, t: ['Devuelve ', ['JSON'], ' al chat.'] },
    { ns: [5], m: A.key, t: ['Claves del entorno (', ['.env', 'c'], '): ', ['no salen del backend'], '.'] },
  ], 13);
  // Franja con los dos endpoints y la documentación de FastAPI
  const hB = YMAX - yB, wE = ed.x2 - 0.6;
  s.addShape(RR, { x: 0.6, y: yB, w: wE, h: hB, rectRadius: 0.08, fill: { color: C.lgrey } });
  [['GET', '/api/assistant', ['Nombre, color, emoji, bienvenida y ejemplos: pinta el chat.']],
   ['POST', '/api/ask', ['Recibe ', ['{question, …}', 'c'], ' → respuesta, citas y lo enviado.']]].forEach(([verbo, ruta, t], i) => {
    const y = yB + 0.06 + i * (hB - 0.12) / 2, h = (hB - 0.12) / 2;
    s.addText([{ text: verbo + ' ', options: { fontFace: CODEFONT, fontSize: 12.5, bold: true, color: A.back.c } }, { text: ruta, options: { fontFace: CODEFONT, fontSize: 12.5, bold: true, color: C.ink } }],
      { x: 0.8, y, w: 2.3, h, isTextBox: true, align: 'left', valign: 'middle', margin: 0 });
    s.addText(R(t, 13), { x: 2.95, y, w: wE - 2.45, h, isTextBox: true, align: 'left', valign: 'middle', margin: 0 });
  });
  note(s, ed.x2 + 0.25, yB, 12.7 - ed.x2 - 0.25, hB, ['FastAPI la documenta sola: añade ', ['/docs', 'c'], ' a la dirección.']);
  footer(s);
  s.addNotes('La puerta del backend. En app/backend/taller/main.py, la ruta POST /api/ask recibe la pregunta del chat, lee config.yaml en cada petición (por eso basta con guardar y recargar) y llama a ask, en bedrock.py, que es donde se habla con Bedrock. Lo que devuelve, respuesta, citas y lo enviado a Bedrock, va en JSON al chat. ' +
    'Abajo, _agent_runtime crea el cliente de boto3 para bedrock-agent-runtime: no lleva claves en el código; boto3 las toma de las variables de entorno, que ./arrancar carga del .env. Nunca salen del backend. ' +
    'La API tiene dos endpoints: GET /api/assistant (nombre, color, emoji, bienvenida y ejemplos de config.yaml para pintar el chat) y POST /api/ask. FastAPI genera sola la documentación interactiva: añadiendo /docs a la dirección de la app en el Codespace se ven los dos y se puede probar /api/ask sin el chat.' +
    '\n\nMartes (IA y Big Data): abre main.py en el Codespace y síguelo en directo; después abre /docs y lanza una pregunta desde ahí con «Try it out»: es la misma respuesta que pinta el chat. Pregunta cómo lo integrarían en su propio código: una ruta, una función y un cliente de boto3.' +
    MIE + 'quédate con que una llamada hace la búsqueda y la respuesta. Abre /docs y enséñalo como «es una API normal»: una ruta que recibe JSON y devuelve JSON, como cualquier API web que hayan usado.');
})();

// 20 · retrieve_and_generate: la llamada
(function () {
  const T = 'retrieve_and_generate: la llamada', RUTA = 'app/backend/taller/bedrock.py';
  const s = newSlide(); titleBlock(s, 'Tu app', T);
  intro(s, ['Toda la «magia» es ', ['una llamada a la API'], ': busca en tus documentos y responde.']);
  const code = extracto(T, RUTA, [
    ['request: dict = {', 11],
    '                    ...  # inferenceConfig y cierre del diccionario; sessionId; try:',
    ['response = agent_runtime.retrieve_and_generate(**request)', 1],
  ]);
  const mk = (l, m, n) => marca(T, RUTA, code, l, m.c, n);
  const yC = 5.99;
  const f = fitFs([code], 12.1, yC - 0.14 - 2.45, true);
  const ye = editor(s, 0.6, 2.45, 12.1, code, f, RUTA, 'py', [
    mk('"input": {"text": question},', F.preg, 1), mk('"knowledgeBaseId": b.knowledge_base_id,', F.doc, 2),
    mk('"modelArn": model_arn(b.model_id, region, account_id),', F.gen, 3), mk('"retrievalConfiguration": search,', F.bus, 4),
    mk('"promptTemplate": {"textPromptTemplate": build_prompt_template(config.instructions)},', F.pro, 5),
    mk('response = agent_runtime.retrieve_and_generate(**request)', A.aws, 6)]);
  warnIf(ye, RUTA);
  // Tres columnas de dos tarjetas: ①② · ③④ · ⑤⑥
  const it = [
    { ns: [1], m: F.preg, t: [['input', 'c'], ': la pregunta del chat.'] },
    { ns: [2], m: F.doc, t: [['knowledgeBaseId', 'c'], ': dónde busca.'] },
    { ns: [3], m: F.gen, t: [['modelArn', 'c'], ': el modelo que redacta.'] },
    { ns: [4], m: F.bus, t: [['retrievalConfiguration', 'c'], ': fragmentos.'] },
    { ns: [5], m: F.pro, t: ['Prompt + ', ['$search_results$', 'c'], '.'] },
    { ns: [6], m: A.aws, t: [['Una llamada'], ': busca y genera.'] },
  ];
  // La columna central, más ancha: retrievalConfiguration es largo
  [[0.6, 3.75], [4.45, 4.4], [8.95, 3.75]].forEach(([x, w], k) => callouts(s, x, yC, w, YMAX, it.slice(2 * k, 2 * k + 2), 13));
  footer(s);
  s.addNotes('El corazón de la app: la función ask de app/backend/taller/bedrock.py. Arma un diccionario request y hace una sola llamada, retrieve_and_generate: Bedrock busca en la Knowledge Base y genera la respuesta con citas. ' +
    'input es la pregunta; knowledgeBaseId, tu Knowledge Base; modelArn, el modelo (el perfil eu. de config.yaml convertido en ARN); retrievalConfiguration lleva search, con numberOfResults, el número de fragmentos; ' +
    'promptTemplate es la plantilla de prompt.py: tus instrucciones de config.yaml, la regla de «sin respaldo» y los marcadores $output_format_instructions$ y $search_results$, donde Bedrock mete los fragmentos que encuentra. ' +
    'Lo recortado: temperature y maxTokens (inferenceConfig), el sessionId para que recuerde la conversación y un reintento si la sesión ha caducado.' +
    '\n\nMartes (IA y Big Data): abre bedrock.py en el Codespace y sigue el diccionario en directo, comparándolo con la petición del panel «Qué se ha enviado a Bedrock». Pregunta cómo lo integrarían en su propio código: es un diccionario y una llamada de boto3; con retrieve harían solo la búsqueda y podrían generar con otro modelo.' +
    MIE + 'quédate con «una llamada hace la búsqueda y la respuesta». Enséñalo en el panel de la app, donde se ve esta misma petición en JSON, sin entrar en el código línea a línea.');
})();

// 21 · La vuelta: texto y citas
(function () {
  const T = 'La vuelta: texto y citas', RUTA = 'app/backend/taller/bedrock.py';
  const s = newSlide(); titleBlock(s, 'Tu app', T);
  intro(s, ['De la respuesta salen ', ['el texto, las citas'], ' y lo que ves en el panel.']);
  const code = extracto(T, RUTA, [
    ['# Segunda llamada, solo para el panel', 8],
    '        ...  # de cada resultado: texto, documento y score',
    '    ...  # si falla, retrieved = []; latencia',
    ['text, no_info = strip_no_info_marker(response["output"]["text"])', 2],
    '    ...  # limpia las citas; grounded; la frase de Bedrock, en castellano',
    ['return Answer(', 2],
    '        ...  # grounded, citas, sesión, configuración',
    ['bedrock={"request": request, "retrieved": retrieved, "latencyMs": latency_ms},', 2],
  ]);
  const mk = (l, m, n) => marca(T, RUTA, code, l, m.c, n);
  const ed = editorIzq(s, code, RUTA, [
    mk('found = agent_runtime.retrieve(', F.bus, 1),
    mk('text, no_info = strip_no_info_marker(response["output"]["text"])', F.gen, 2),
    mk('citations = [] if no_info else parse_citations(response)', F.doc, 3),
    mk('bedrock={"request": request, "retrieved": retrieved, "latencyMs": latency_ms},', A.nav, 4)], YMAX - 2.45);
  callouts(s, ed.x2 + 0.25, 2.45, 12.7 - ed.x2 - 0.25, YMAX, [
    { ns: [1], m: F.bus, t: [['retrieve', 'c'], ' repite la búsqueda ', ['solo para la puntuación'], ' del panel.'] },
    { ns: [2], m: F.gen, t: ['¿Empieza por ', ['SIN_RESPALDO:', 'c'], '? La app avisa: ', ['sin respaldo'], '.'] },
    { ns: [3], m: F.doc, t: ['Cada cita: ', ['documento y página'], ' (', ['citations.py', 'c'], ').'] },
    { ns: [4], m: A.nav, t: ['Lo que ves en ', ['«Qué se ha enviado a Bedrock»'], '.'] },
  ], 13);
  footer(s);
  s.addNotes('Lo que vuelve de Bedrock, al final de ask en bedrock.py. Primero, una segunda llamada, retrieve, que repite solo la búsqueda: retrieve_and_generate no devuelve la puntuación de los fragmentos y el panel la enseña. Si falla, la respuesta sigue valiendo. ' +
    'Después, el texto: strip_no_info_marker (prompt.py) mira si el modelo ha empezado por SIN_RESPALDO:, la regla que añade la plantilla; entonces no hay citas y la app muestra el aviso de «sin respaldo». ' +
    'Si no, parse_citations (citations.py) saca una cita por documento y página, con los textos que respalda cada una. ' +
    'Todo vuelve en un Answer; el campo bedrock (la petición, los fragmentos con su puntuación y la latencia) es lo que pinta el panel «Qué se ha enviado a Bedrock».' +
    '\n\nMartes (IA y Big Data): sigue el final de ask en el Codespace y abre citations.py para ver de dónde salen documento y página (metadatos de la Knowledge Base). Pregunta cómo lo integrarían en su propio código: guardar las citas, filtrar por puntuación, evaluar.' +
    MIE + 'quédate con «una llamada hace la búsqueda y la respuesta»; lo demás es ordenar lo que vuelve. Enséñalo en el panel de la app: la respuesta, las citas con su página y los fragmentos con su puntuación, sin entrar en el código línea a línea.');
})();

// 22 · Ahora tú: tu app y la prueba cruzada
(function () {
  const s = newSlide(); titleBlock(s, 'Ahora tú · guía, apartados 6 a 9', 'Tu app y la prueba cruzada');
  intro(s, ['Arranca, personaliza, ', ['experimenta'], ' y deja que un compañero intente engañarla.']);
  cartel(s, {
    obj: ['Tu asistente ', ['funcionando y personalizado'], ', y probado por un compañero.'],
    checks: [
      ['Tu app muestra ', ['tu nombre, tu color y tu bienvenida'], '.'],
      ['Responde a tus documentos ', ['con su fuente'], '.'],
      ['Has comparado ', ['fragmentos: 1', 'c'], ' y ', ['fragmentos: 10', 'c'], '.'],
      ['Tu puerto ha vuelto a ', ['«Private»'], '.'],
    ],
    warn: ['en ', ['config.yaml', 'c'], ', fila impar ', ['eu.amazon.nova-lite-v1:0', 'c'], ' y fila par ', ['eu.amazon.nova-micro-v1:0', 'c'], '.\n', 'Claves, ', ['solo en ', 'b'], ['.env', 'c'], ': nunca en el chat ni en capturas. Al terminar, puerto en ', ['«Private»'], '.'],
    link: 'apartados 6 a 9',
  });
  footer(s);
  s.addNotes('40 minutos de app y 20 de prueba cruzada. Claves de la hoja en .env, sin comillas ni espacios; las claves se leen solo al arrancar. config.yaml se lee en cada petición: guardar y recargar. ' +
    'Experimentos guiados (guía, apartado 8): fragmentos 1 frente a 10 con la pregunta doble, prompt estricto frente a laxo con «¿Quién ganó el Mundial de 2010?» (debe salir «sin respaldo»), cambio a Nova Micro y el panel. ' +
    'Preguntas de prueba con los PDF de ejemplo: ¿Cuánto es la fianza del portátil? ¿Cuántos libros puede llevarse un alumno de FP? ¿Qué hace la carta de lluvia? ' +
    'Prueba cruzada: el límite de peticiones es del modelo en toda la cuenta, no del alumno. Plan B si la KB falla: el ID de la KB de ejemplo en config.yaml.' +
    '\n\nMartes (IA y Big Data): modelo por filas en config.yaml, igual que el miércoles: impares eu.amazon.nova-lite-v1:0, pares eu.amazon.nova-micro-v1:0. Más tiempo en los experimentos: número de fragmentos, puntuación de los recuperados, comparación de modelos por coste y latencia.' +
    MIE + 'modelo por filas en config.yaml: impares eu.amazon.nova-lite-v1:0, pares eu.amazon.nova-micro-v1:0. Que disfruten personalizando nombre, color y emoji.');
})();

// 23 · Sección 4
section(4, 4, 'Cierre', ['Qué hemos montado y cuánto ha costado', 'Siguiente paso: agentes', 'Qué viene después']);
p.slides[p.slides.length - 1].addNotes('Últimos 10 minutos.');

// 24 · Qué hemos montado
(function () {
  const s = newSlide(); titleBlock(s, 'Cierre', 'Qué hemos montado');
  keyIdea(s, ['Playground, Knowledge Base y app: ', ['un RAG completo'], ' en tres horas.']);
  const it = [['sliders', 'Playground', 'modelos, tokens, temperatura', M.olive], ['db', 'Knowledge Base', 'fragmentos, embeddings, S3 Vectors', M.ocre], ['laptop', 'Tu app', 'backend, config.yaml, citas', M.green]];
  it.forEach(([ic, t, d, m], i) => { const x = 0.6 + i * 4.2;
    s.addShape(RR, { x, y: 2.6, w: 3.7, h: 1.25, rectRadius: 0.08, fill: { color: m.bg }, line: { color: m.c, width: 1.75 } });
    icon(s, x + 0.2, 2.9, 0.62, m.c, ic);
    s.addText([{ text: t, options: { fontFace: FB, fontSize: 18, bold: true, color: m.c, breakLine: true } }, { text: d, options: { fontFace: FB, fontSize: 13, color: C.ink } }],
      { x: x + 1.0, y: 2.6, w: 2.6, h: 1.25, isTextBox: true, align: 'left', valign: 'middle', margin: 0, lineSpacing: 20 });
    if (i < 2) arrow(s, x + 3.7, 3.22, x + 4.2, 3.22, C.grey); });
  // Coste
  s.addShape(RR, { x: 0.6, y: 4.15, w: 5.95, h: 2.65, rectRadius: 0.08, fill: { color: C.lgrey } });
  icon(s, 0.78, 4.3, 0.5, M.gold.c, 'coins');
  lab(s, 1.45, 4.33, 4.9, 'Cuánto ha costado', C.olive, { align: 'left', fs: 17, bold: true, h: 0.44 });
  s.addText('de céntimos a pocos dólares', { x: 0.85, y: 4.9, w: 5.5, h: 0.8, isTextBox: true, fontFace: FH, fontSize: 30, bold: true, color: C.olive, align: 'left', valign: 'middle', margin: 0 });
  para(s, ['La cifra real, en ', ['Cost Explorer'], ': llega con hasta ', ['24 h de retraso'], '.'], 0.85, 5.85, 5.5, 0.8, 14);
  // Antes de irte
  s.addShape(RR, { x: 6.75, y: 4.15, w: 5.95, h: 2.65, rectRadius: 0.08, fill: { color: C.lgrey } });
  icon(s, 6.93, 4.3, 0.5, M.red.c, 'check');
  lab(s, 7.6, 4.33, 4.9, 'Antes de irte', C.olive, { align: 'left', fs: 17, bold: true, h: 0.44 });
  s.addText(['El puerto 8080, en «Private».', 'Detén tu Codespace.', 'Cierra sesión en la consola de AWS.', 'Devuelve o rompe la hoja con las claves.'].map((t, i, a) => ({ text: t, options: { bullet: { code: '25AA' }, breakLine: i < a.length - 1 } })),
    { x: 7.0, y: 4.9, w: 5.5, h: 1.8, isTextBox: true, fontFace: FB, fontSize: 15, color: C.ink, align: 'left', valign: 'top', margin: 0, paraSpaceAfter: 6 });
  footer(s);
  s.addNotes('Recapitula: hemos probado modelos en el Playground, hemos montado una Knowledge Base con nuestros documentos y una app que la consulta con citas. Eso es un RAG completo. ' +
    'Coste: da la cifra orientativa del guion (de céntimos a pocos dólares por sesión) y confírmala al día siguiente en Cost Explorer de la cuenta de gestión, filtrando por la cuenta del taller; llega con hasta 24 h de retraso. ' +
    'Antes de irse: puerto en Private, Codespace parado, sesión cerrada en la consola y hoja devuelta o rota.' +
    MIE + 'recuerda que la app es suya: el código está en el repositorio público y la pueden abrir otra vez en un Codespace (sin claves, que se revocan hoy).');
})();

// 25 · Siguiente paso
(function () {
  const s = newSlide(); titleBlock(s, 'Cierre', 'Siguiente paso: agentes');
  intro(s, ['Un agente no solo responde: ', ['decide qué hacer'], ' y usa herramientas.']);
  // Diagrama del agente
  box2(s, 0.6, 3.55, 1.6, 1.0, F.preg.c, F.preg.bg, 'Tarea', ['del usuario'], { titleMono: false, tfs: 15, fs: 12 });
  arrow(s, 2.2, 4.05, 2.85, 4.05, C.grey);
  box2(s, 2.85, 3.3, 2.2, 1.5, F.gen.c, F.gen.bg, 'Modelo', ['planifica y decide', 'el siguiente paso'], { titleMono: false, tfs: 16, fs: 12.5 });
  const tools = [['Tu Knowledge Base', F.doc], ['Una API', F.bus], ['Una base de datos', F.vec]];
  tools.forEach(([t, m], i) => { const ty = 2.6 + i * 1.05;
    chip(s, 5.95, ty, 2.2, 0.75, t, m.c, m.bg, 13, false);
    arrow(s, 5.05, 4.05, 5.95, ty + 0.375, C.grey, false, 1.5); });
  // Bucle: el resultado de la herramienta vuelve al modelo
  s.addShape(LN, { x: 7.05, y: 5.45, w: 0, h: 0.2, line: { color: C.grey, width: 1.5, dashType: 'dash' } });
  s.addShape(LN, { x: 3.95, y: 5.65, w: 3.1, h: 0, line: { color: C.grey, width: 1.5, dashType: 'dash' } });
  arrow(s, 3.95, 5.65, 3.95, 4.8, C.grey, true, 1.5);
  lab(s, 2.85, 5.72, 5.3, 'usa una herramienta, mira el resultado y repite', C.grey, { italic: true, fs: 12.5 });
  qhace(s, 0.6, 6.15, 7.6, 0.67, [['Bedrock Agents'], ' y ', ['AgentCore'], '.'], 'En AWS');
  headCard(s, 8.5, 2.5, 4.2, 2.05, M.olive.c, 'EN IA Y BIG DATA');
  para(s, [['Evaluar'], ' un RAG, ', ['chunking'], ' (tamaño de fragmento) y ', ['métricas'], ' de recuperación y de respuesta.'], 8.72, 3.15, 3.8, 1.35, 14);
  headCard(s, 8.5, 4.75, 4.2, 2.05, M.green.c, 'EN TU APP WEB');
  para(s, ['Integrarlo en una app: el frontend llama a ', ['tu backend'], ', y tu backend a Bedrock, ', ['con las claves'], ' a salvo.'], 8.72, 5.4, 3.8, 1.35, 14);
  footer(s);
  s.addNotes('El RAG de hoy responde preguntas. Un agente va un paso más allá: recibe una tarea, el modelo decide qué herramienta usar (buscar en la Knowledge Base, llamar a una API, consultar una base de datos), mira el resultado y repite hasta acabar. ' +
    'En AWS hay dos piezas para eso: Bedrock Agents y AgentCore. Es el siguiente taller natural, y podría partir de esta misma app.' +
    '\n\nMartes (IA y Big Data): en el curso medimos si un RAG funciona: cómo evaluar respuestas, cómo cambia la recuperación con el tamaño y el solapamiento de los fragmentos, y qué métricas usar.' +
    MIE + 'cómo integrarlo en una app web: es el mismo patrón que han visto, un frontend que llama a su backend y un backend que llama a Bedrock. Y si les ha gustado, el curso de especialización en IA y Big Data va de esto.');
})();

// 26 · Cierre
closing('Sergi Pérez Castaños', 'Taller de Amazon Bedrock');
p.slides[p.slides.length - 1].addNotes('Preguntas. Recuerda: cerrar sesión en la consola y parar el Codespace.');

p.writeFile({ fileName: process.argv[2] || 'diapositivas.pptx' }).then(f => console.log('escrito', f, PAGE + 1, 'diapositivas'));
