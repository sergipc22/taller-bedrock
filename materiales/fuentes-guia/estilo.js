const fs = require('fs');
const { Document, Packer, Paragraph, TextRun, Header, Footer, AlignmentType, BorderStyle, ShadingType, LevelFormat, PageNumber, ImageRun, Table, TableRow, TableCell, WidthType, TabStopType, VerticalAlign } = require('docx');

const F = 'Calibri', M = 'Courier New';
const OLIVE = '455F51', GREEN = '63A537', LIME = '99CB38', GOLD = 'CC9700', GREY = '6E7B74', LGREY = 'F2F3F0', INK = '2B2B2B';
const NONE = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
const W = 9638; // ancho útil en DXA (A4 con márgenes de 2 cm)
// Formato accesible (siempre): 12 pt, interlineado 1,5, más aire y cada ejercicio en página nueva
let SZ = 24, LINE = 360, ALIGN = AlignmentType.JUSTIFIED, AFTER_P = 200, AFTER_B = 140, BREAK_EJ = true, nEj = 0;

// Texto con `código` y **negrita**
const rich = (text, o = {}) => text.split(/(`[^`]*`|\*\*[^*]*\*\*)/).filter(Boolean).map(t =>
  t[0] === '`' ? new TextRun({ text: t.slice(1, -1), font: M, size: (o.size || SZ) - 3, color: '378DA6', bold: true })
  : t.startsWith('**') ? new TextRun({ text: t.slice(2, -2), font: F, size: o.size || SZ, bold: true, color: OLIVE })
  : new TextRun({ text: t, font: F, size: o.size || SZ, color: o.color || INK }));
const p = (text, o = {}) => new Paragraph({ alignment: ALIGN, spacing: { after: AFTER_P, line: LINE }, ...o, children: rich(text) });
const bullet = text => new Paragraph({ numbering: { reference: 'vin', level: 0 }, alignment: ALIGN, spacing: { after: AFTER_B, line: LINE }, children: rich(text) });
const check = text => new Paragraph({ numbering: { reference: 'chk', level: 0 }, alignment: ALIGN, spacing: { after: AFTER_B, line: LINE }, children: rich(text) });
let secN = 0;
// num: undefined → numeración automática; '' → sin número; texto → ese número (p. ej. "Ejercicio 5")
const h = (text, pts, num) => new Paragraph({ spacing: { before: 300, after: 130 }, keepNext: true, pageBreakBefore: BREAK_EJ && !!num && (nEj++ > 0), tabStops: [{ type: TabStopType.RIGHT, position: W }],
  border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: LIME, space: 3 } },
  children: [ ...(num === '' ? [] : num !== undefined ? [new TextRun({ text: `${num.toUpperCase()}  ·  `, font: F, size: 25, bold: true, color: GREEN, characterSpacing: 12 })] : [new TextRun({ text: `${++secN}  `, font: F, size: 28, bold: true, color: GREEN })]),
              new TextRun({ text: text.toUpperCase(), font: F, size: 25, bold: true, color: OLIVE, characterSpacing: 12 }),
              ...(pts ? [new TextRun({ text: `\t${pts}`, font: F, size: 19, bold: true, color: GREY })] : []) ] });
const code = lines => lines.map((l, i) => new Paragraph({ alignment: AlignmentType.LEFT, keepLines: true, keepNext: i < lines.length - 1,
  spacing: { before: i === 0 ? 60 : 0, after: i === lines.length - 1 ? 180 : 0, line: 240 },
  shading: { type: ShadingType.CLEAR, fill: LGREY }, indent: { left: 170, right: 100 },
  border: { left: { style: BorderStyle.SINGLE, size: 24, color: OLIVE, space: 8 } },
  children: [new TextRun({ text: l === '' ? ' ' : l, font: M, size: 17, color: INK })] }));
const callout = (kind, text) => { const warn = kind === 'warn';
  return new Paragraph({ alignment: ALIGN, spacing: { before: 100, after: 180, line: LINE }, indent: { left: 170, right: 100 },
    shading: { type: ShadingType.CLEAR, fill: warn ? 'F9EFD8' : 'EAF3E0' },
    border: { left: { style: BorderStyle.SINGLE, size: 24, color: warn ? GOLD : GREEN, space: 8 } },
    children: [new TextRun({ text: warn ? 'Atención: ' : 'Recuerda: ', font: F, size: SZ, bold: true, color: warn ? GOLD : GREEN }), ...rich(text)] }); };


const png = f => { const b = fs.readFileSync(f); return { data: b, w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; };
const IMGDIR = __dirname + '/img/';
const figure = (file, width, cap) => { const im = png(IMGDIR + file); const height = Math.round(width * im.h / im.w);
  const out = [new Paragraph({ alignment: AlignmentType.CENTER, keepNext: !!cap, spacing: { before: 80, after: cap ? 40 : 200, line: 240 },
    children: [new ImageRun({ type: 'png', data: im.data, transformation: { width, height }, altText: { title: (cap || file).replace(/`/g, ''), description: (cap || file).replace(/`/g, ''), name: file } })] })];
  if (cap) out.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200, line: 260 }, children: rich(cap, { size: 19, color: GREY }).map(r => r) }));
  return out; };
const h3 = text => new Paragraph({ keepNext: true, spacing: { before: 200, after: 100 }, children: [new TextRun({ text, font: F, size: 26, bold: true, color: OLIVE })] });
let stepN = 0;
const step = text => new Paragraph({ alignment: ALIGN, spacing: { after: AFTER_B, line: LINE }, indent: { left: 460, hanging: 460 }, tabStops: [{ type: TabStopType.LEFT, position: 460 }],
  children: [new TextRun({ text: `${++stepN}.`, font: F, size: SZ, bold: true, color: GREEN }), new TextRun({ text: '\t', font: F, size: SZ }), ...rich(text)] });
const tienes = items => { const all = ['¿Lo tienes?', ...items]; return all.map((t, i) => new Paragraph({ alignment: ALIGN, keepLines: true, keepNext: i < all.length - 1,
  spacing: { before: i === 0 ? 160 : 0, after: i === all.length - 1 ? 260 : 0, line: LINE }, indent: { left: 170, right: 100 },
  shading: { type: ShadingType.CLEAR, fill: 'EAF3E0' }, border: { left: { style: BorderStyle.SINGLE, size: 24, color: GREEN, space: 8 } },
  children: i === 0 ? [new TextRun({ text: t, font: F, size: SZ, bold: true, color: GREEN })] : [new TextRun({ text: '☐  ', font: 'Segoe UI Symbol', size: SZ, color: OLIVE }), ...rich(t)] })); };

function practica(s) {
  secN = 0; nEj = 0;
  const kids = [
    new Paragraph({ spacing: { before: 60, after: 0 }, children: [new TextRun({ text: s.kicker.toUpperCase(), font: F, size: 22, bold: true, color: GREEN, characterSpacing: 40 })] }),
    new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: s.titulo, font: F, size: 48, bold: true, color: OLIVE })] }),
  ];
  for (const [k, a, b, c] of s.cuerpo) {
    if (['h', 'h3', 'p', 'tienes', 'b', 'chk'].includes(k)) stepN = 0;
    if (k === 'img') { kids.push(...figure(a, b, c)); continue; } if (k === 'h3') { kids.push(h3(a)); continue; } if (k === 'n') { kids.push(step(a)); continue; } if (k === 'tienes') { kids.push(...tienes(a)); continue; }
    if (k === 'h') kids.push(h(a, b)); else if (k === 'hx') kids.push(h(b, undefined, a)); else if (k === 'p') kids.push(p(a)); else if (k === 'b') kids.push(bullet(a));
    else if (k === 'chk') kids.push(check(a)); else if (k === 'code') kids.push(...code(a)); else if (k === 'nota') kids.push(callout('nota', a)); else if (k === 'warn') kids.push(callout('warn', a));
    else if (k === 'poema') kids.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 240, line: LINE }, children: a.map((l, i) => new TextRun({ text: l, font: F, size: SZ, italics: true, color: GREY, break: i ? 1 : 0 })) }));
  }
  return new Document({
    creator: 'Sergi Pérez Castaños', title: `${s.kicker} ${s.titulo}`,
    styles: { default: { document: { run: { font: F, size: 22 } } }, paragraphStyles: [{ id: 'Footer', name: 'footer', basedOn: 'Normal', run: { font: F, size: 17, color: GREY } }] },
    numbering: { config: [
      { reference: 'vin', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 420, hanging: 250 } }, run: { color: GREEN, bold: true } } }] },
      { reference: 'chk', levels: [{ level: 0, format: LevelFormat.BULLET, text: '☐', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 460, hanging: 330 } }, run: { font: 'Segoe UI Symbol', color: OLIVE } } }] } ] },
    sections: [{
      properties: { page: { margin: { top: 2150, bottom: 1250, left: 1134, right: 1134, header: 500, footer: 560 } } },
      headers: { default: new Header({ children: [
        new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [2600, W - 2600],
          rows: [new TableRow({ children: [
            new TableCell({ width: { size: 2600, type: WidthType.DXA }, verticalAlign: VerticalAlign.BOTTOM, borders: { top: NONE, bottom: NONE, left: NONE, right: NONE }, margins: { left: 0, right: 0, top: 0, bottom: 40 },
              children: [new Paragraph({ spacing: { after: 0 }, children: [new ImageRun({ type: 'png', data: fs.readFileSync(__dirname + '/logo_ies.png'), transformation: { width: 118, height: 66 }, altText: { title: 'Logo', description: 'Logo del IES Pere Maria Orts', name: 'logo' } })] })] }),
            new TableCell({ width: { size: W - 2600, type: WidthType.DXA }, verticalAlign: VerticalAlign.BOTTOM, borders: { top: NONE, bottom: NONE, left: NONE, right: NONE }, margins: { left: 0, right: 0, top: 0, bottom: 60 },
              children: [
                new Paragraph({ alignment: AlignmentType.RIGHT, spacing: { after: 0 }, children: [new TextRun({ text: s.unidad, font: F, size: 19, bold: true, color: OLIVE })] }),
                new Paragraph({ alignment: AlignmentType.RIGHT, spacing: { after: 0 }, children: [new TextRun({ text: s.ciclo, font: F, size: 19, color: GREY })] }) ] }) ] })] }),
        new Paragraph({ spacing: { before: 0, after: 0, line: 120 }, border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: LIME, space: 1 } }, children: [] }) ] }) },
      // El pie necesita el estilo 'Footer': sin él, LibreOffice dibuja los números de página a otro tamaño.
      footers: { default: new Footer({ children: [ new Paragraph({ style: 'Footer', spacing: { before: 0 }, tabStops: [{ type: TabStopType.RIGHT, position: W }],
        border: { top: { style: BorderStyle.SINGLE, size: 6, color: 'D9DCD7', space: 5 } },
        children: [ new TextRun({ text: `${s.kicker} · ${s.titulo}`, font: F, size: 17, color: GREY }),
          new TextRun({ text: '\tPágina ', font: F, size: 17, color: GREY }), new TextRun({ children: [PageNumber.CURRENT], font: F, size: 17, color: GREY }), new TextRun({ text: ' de ', font: F, size: 17, color: GREY }), new TextRun({ children: [PageNumber.TOTAL_PAGES], font: F, size: 17, color: GREY }) ] }) ] }) },
      children: kids }] });
}
module.exports = { practica };
if (require.main === module) {
  const s = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  Packer.toBuffer(practica(s)).then(b => { fs.writeFileSync(process.argv[3], b); console.log('ok'); });
}