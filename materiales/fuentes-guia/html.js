const fs = require('fs');
const s = JSON.parse(fs.readFileSync('guia.json', 'utf8'));
const esc = t => t.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const rich = t => esc(t).replace(/`([^`]*)`/g, '<code>$1</code>').replace(/\*\*([^*]*)\*\*/g, '<b>$1</b>');
const logo = fs.readFileSync('logo_ies.png').toString('base64');
const svg = `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="642" height="72" viewBox="0 0 642 72"><text x="642" y="44" text-anchor="end" font-family="Carlito, Calibri" font-weight="bold" font-size="12.7" fill="#455F51">${esc(s.unidad)}</text><text x="642" y="60" text-anchor="end" font-family="Carlito, Calibri" font-size="12.7" fill="#6E7B74">${esc(s.ciclo)}</text><rect x="0" y="68" width="642" height="2" fill="#99CB38"/></svg>`;
const svgUri = 'data:image/svg+xml;base64,' + Buffer.from(svg).toString('base64');
const png = f => { const b = fs.readFileSync('img/' + f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };
let out = [], secN = 0, stepN = 0;
for (const [k, a, b, c] of s.cuerpo) {
  if (['h', 'h3', 'p', 'tienes', 'b', 'chk'].includes(k)) stepN = 0;
  if (k === 'h') out.push(`<h2><span class="num">${++secN}</span>${esc(a.toUpperCase())}</h2>`);
  else if (k === 'h3') out.push(`<h3>${esc(a)}</h3>`);
  else if (k === 'p') out.push(`<p>${rich(a)}</p>`);
  else if (k === 'b') out.push(`<div class="li"><span class="mk">•</span><span>${rich(a)}</span></div>`);
  else if (k === 'n') out.push(`<div class="li st"><span class="mk">${++stepN}.</span><span>${rich(a)}</span></div>`);
  else if (k === 'chk') out.push(`<div class="li"><span class="mk ck">☐</span><span>${rich(a)}</span></div>`);
  else if (k === 'code') out.push(`<pre>${a.map(esc).join('\n')}</pre>`);
  else if (k === 'warn') out.push(`<div class="box w"><b>Atención: </b>${rich(a)}</div>`);
  else if (k === 'nota') out.push(`<div class="box r"><b>Recuerda: </b>${rich(a)}</div>`);
  else if (k === 'tienes') out.push(`<div class="box t"><b>¿Lo tienes?</b>${a.map(x => `<div class="li"><span class="mk ck">☐</span><span>${rich(x)}</span></div>`).join('')}</div>`);
  else if (k === 'img') { out.push(`<figure><img src="img/${a}" style="width:${b}px">${c ? `<figcaption>${rich(c)}</figcaption>` : ''}</figure>`); }
}
const html = `<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>${esc(s.kicker + ' ' + s.titulo)}</title><style>
@page { size: A4; margin: 3.3cm 2cm 2.2cm 2cm;
  @top-left { content: url("${svgUri}"); vertical-align: bottom; width: 17cm; padding-bottom: 0.3cm; background: url("data:image/png;base64,${logo}") no-repeat 0 calc(100% - 7px) / 118px 66px; background-origin: content-box; }
  @bottom-left { content: "${s.kicker} · ${s.titulo}"; font: 8.5pt Carlito, Calibri; color: #6E7B74; border-top: 0.5pt solid #D9DCD7; padding-top: 4pt; vertical-align: top; width: 12cm; }
  @bottom-right { content: "Página " counter(page) " de " counter(pages); font: 8.5pt Carlito, Calibri; color: #6E7B74; border-top: 0.5pt solid #D9DCD7; padding-top: 4pt; vertical-align: top; text-align: right; width: 5cm; } }
html { font-family: Carlito, Calibri, sans-serif; font-size: 12pt; color: #2B2B2B; }
body { margin: 0; line-height: 1.5; text-align: justify; hyphens: manual; }
.kicker { font-size: 11pt; font-weight: bold; color: #63A537; letter-spacing: 2pt; text-transform: uppercase; margin: 3pt 0 0; line-height: 1.2; }
h1 { font-size: 24pt; color: #455F51; margin: 0 0 3pt; line-height: 1.2; }
h2 { font-size: 12.5pt; color: #455F51; letter-spacing: .6pt; border-bottom: 2.5pt solid #99CB38; padding-bottom: 3pt; margin: 15pt 0 6.5pt; break-after: avoid; line-height: 1.3; text-align: left; }
h2 .num { color: #63A537; font-size: 14pt; margin-right: 8pt; }
h3 { font-size: 13pt; color: #455F51; margin: 10pt 0 5pt; break-after: avoid; text-align: left; line-height: 1.3; }
p { margin: 0 0 10pt; }
code { overflow-wrap: anywhere; font-family: "Courier New", monospace; font-size: 10.5pt; color: #378DA6; font-weight: bold; }
b { color: #455F51; }
.li { display: flex; margin: 0 0 7pt; padding-left: 0; break-inside: avoid; }
.li .mk { flex: 0 0 23pt; color: #63A537; font-weight: bold; }
.li .mk.ck { color: #455F51; font-family: "Segoe UI Symbol", "DejaVu Sans", sans-serif; font-weight: normal; }
.li span:last-child { flex: 1; }
pre { font-family: "Courier New", monospace; font-size: 8.5pt; line-height: 12pt; background: #F2F3F0; border-left: 6pt solid #455F51; margin: 3pt 0 9pt; padding: 3pt 5pt 3pt 8.5pt; text-align: left; break-inside: avoid; white-space: pre-wrap; }
.box { padding: 5pt 5pt 5pt 8.5pt; border-left: 6pt solid; margin: 5pt 0 9pt; break-inside: avoid; }
.box.w { background: #F9EFD8; border-color: #CC9700; } .box.w > b:first-child { color: #CC9700; }
.box.r { background: #EAF3E0; border-color: #63A537; } .box.r > b:first-child { color: #63A537; }
.box.t { background: #EAF3E0; border-color: #63A537; margin-top: 10pt; margin-bottom: 14pt; padding-bottom: 1pt; } .box.t > b:first-child { color: #63A537; display: block; margin-bottom: 3pt; }
.box.t .li { margin-bottom: 4pt; }
figure { margin: 4pt 0 10pt; text-align: center; break-inside: avoid; }
figure img { display: block; margin: 0 auto; border: .5pt solid #D9DCD7; }
figcaption code { font-size: 8.5pt; } figcaption { font-size: 9.5pt; font-style: italic; color: #6E7B74; margin-top: 3pt; line-height: 1.3; }
.li.st + figure, .li + figure { }
</style></head><body><div class="kicker">${esc(s.kicker)}</div><h1>${esc(s.titulo)}</h1>${out.join('\n')}</body></html>`;
fs.writeFileSync('guia.html', html);
