// Código base del formato Berlín (skill diapositivas-formato-berlin), sin cambios.
const pptxgen = require('pptxgenjs');
const p = new pptxgen(); p.layout = 'LAYOUT_WIDE';
const W = 13.333;
const C = { olive:'455F51', sand:'E3DED1', lime:'99CB38', green:'63A537', gold:'CC9700', cyan:'4EB3CF', blue:'378DA6', white:'FFFFFF', ink:'2B2B2B', grey:'6E7B74', lgrey:'F2F3F0', red:'B0413E' };
const FH='Tw Cen MT Condensed', FB='Tw Cen MT', MONO='Courier New', SERIF='Times New Roman', CODEFONT='Consolas';
const VS = { fg:'D4D4D4', tag:'569CD6', punc:'808080', attr:'9CDCFE', str:'CE9178', comment:'6A9955', num:'B5CEA8', fn:'DCDCAA', type:'4EC9B0', bg:'1E1E1E', bar:'323233', gutter:'858585' };
const RR=p.ShapeType.roundRect, RE=p.ShapeType.rect, EL=p.ShapeType.ellipse, LN=p.ShapeType.line, CAN=p.ShapeType.can;
const M = { blue:{c:'378DA6',bg:'E3F1F6'}, ocre:{c:'B8860B',bg:'F9EFD8'}, green:{c:'4E8F2C',bg:'E6F2DD'},
            gold:{c:'CC9700',bg:'FBF3DC'}, red:{c:'B0413E',bg:'F6E3E2'}, olive:{c:'455F51',bg:'E8EDEA'}, cyan:{c:'2E8B9A',bg:'E0F2F4'} };
let PAGE=0;

function newSlide(){ const s=p.addSlide(); s.background={color:C.white}; PAGE++; return s; }
function titleBlock(s,kicker,title){
  s.addText(title.toUpperCase(),{x:0.6,y:0.36,w:12.1,h:0.85,isTextBox:true,fontFace:FH,fontSize:33,bold:true,color:C.olive,align:'left',valign:'middle',margin:0});
  s.addText(kicker.toUpperCase(),{x:0.62,y:1.16,w:12.0,h:0.4,isTextBox:true,fontFace:FB,fontSize:14.5,bold:true,color:C.green,charSpacing:2,align:'left',valign:'middle',margin:0}); }
function footer(s,light){
  s.addShape(RE,{x:0,y:7.34,w:W,h:0.16,fill:{color:C.lime}});
  s.addShape(RE,{x:0,y:7.34,w:4.4,h:0.16,fill:{color:C.gold}});
  s.addText(String(PAGE),{x:12.5,y:6.98,w:0.6,h:0.3,isTextBox:true,fontFace:FB,fontSize:11,color:light?'D8E0D2':C.grey,align:'right',margin:0}); }
function icon(s,x,y,d,fill,img){ s.addShape(EL,{x,y,w:d,h:d,fill:{color:fill}}); const pad=d*0.27; s.addImage({path:`assets/${img}.png`,x:x+pad,y:y+pad,w:d-2*pad,h:d-2*pad}); }
// Texto enriquecido: 'texto', ['negrita','b',color?], ['code','c',color?], ['cursiva','i']
function R(parts,fs,color){ fs=fs||15; color=color||C.ink;
  return parts.map(pt=>{ if(typeof pt==='string') return {text:pt,options:{fontFace:FB,fontSize:fs,color}};
    const [t,st,col]=pt;
    if(st==='b') return {text:t,options:{fontFace:FB,fontSize:fs,color:col||C.olive,bold:true}};
    if(st==='c') return {text:t,options:{fontFace:MONO,fontSize:fs-1.5,color:col||C.blue,bold:true}};
    if(st==='i') return {text:t,options:{fontFace:FB,fontSize:fs,color:col||color,italic:true}};
    return {text:t,options:{fontFace:FB,fontSize:fs,color}}; }); }
function para(s,parts,x,y,w,h,fs,opts){ s.addText(R(parts,fs,(opts||{}).color),{x,y,w,h,isTextBox:true,align:'left',valign:'top',margin:0,lineSpacing:(fs||15)+6,...(opts||{})}); }
function intro(s,parts){ s.addText(R(parts.map(pt=>typeof pt==='string'?pt:[pt[0],'b',pt[2]||C.green]),17),{x:0.6,y:1.66,w:12.1,h:0.68,isTextBox:true,align:'left',valign:'middle',margin:0}); }
function keyIdea(s,parts){
  s.addShape(RR,{x:0.6,y:1.68,w:12.1,h:0.64,rectRadius:0.1,fill:{color:C.olive}});
  icon(s,0.74,1.76,0.48,C.lime,'key');
  s.addText([{text:'IDEA CLAVE   ',options:{fontFace:FH,fontSize:16,bold:true,color:C.lime,charSpacing:1}},
    ...parts.map(pt=>typeof pt==='string'?{text:pt,options:{fontFace:FB,fontSize:17,color:C.white}}:{text:pt[0],options:{fontFace:FB,fontSize:17,color:C.lime,bold:true}})],
    {x:1.38,y:1.68,w:11.2,h:0.64,isTextBox:true,align:'left',valign:'middle',margin:0}); }
function note(s,x,y,w,h,parts,kind){
  const bg=kind==='warn'?'F9EFD8':'EAF3E0', lc=kind==='warn'?C.gold:C.green, lab=kind==='warn'?'Atención: ':'Recuerda: ';
  s.addShape(RR,{x,y,w,h,rectRadius:0.08,fill:{color:bg}});
  s.addText([{text:lab,options:{fontFace:FH,fontSize:15,bold:true,color:lc}},...R(parts,13)],{x:x+0.25,y,w:w-0.5,h,isTextBox:true,align:'left',valign:'middle',margin:0,lineSpacing:18}); }
function qhace(s,x,y,w,h,parts,label){
  s.addShape(RR,{x,y,w,h,rectRadius:0.06,fill:{color:'E3F1F6'}});
  s.addShape(RE,{x,y,w:0.11,h,fill:{color:C.blue}});
  s.addText([{text:(label||'Qué hace')+': ',options:{fontFace:FH,fontSize:16,bold:true,color:C.blue}},...R(parts,14)],{x:x+0.3,y,w:w-0.45,h,isTextBox:true,align:'left',valign:'middle',margin:0,lineSpacing:19}); }
function iconCard(s,x,y,w,h,col,ic,title,parts,fs){
  s.addShape(RR,{x,y,w,h,rectRadius:0.08,fill:{color:C.lgrey}});
  icon(s,x+0.16,y+0.14,0.46,col,ic);
  s.addText(title,{x:x+0.72,y:y+0.12,w:w-0.85,h:0.5,isTextBox:true,fontFace:FB,fontSize:17,bold:true,color:C.olive,align:'left',valign:'middle',margin:0});
  para(s,parts,x+0.18,y+0.7,w-0.32,h-0.76,fs||13.5); }
function headCard(s,x,y,w,h,col,title){
  s.addShape(RR,{x,y,w,h,rectRadius:0.08,fill:{color:C.lgrey}});
  s.addShape(RR,{x,y,w,h:0.55,rectRadius:0.08,fill:{color:col}});
  s.addShape(RE,{x,y:y+0.28,w,h:0.27,fill:{color:col}});
  s.addText(title,{x:x+0.22,y,w:w-0.4,h:0.55,isTextBox:true,fontFace:FH,fontSize:16,bold:true,color:C.white,align:'left',valign:'middle',margin:0}); }
// Tabla con cabecera olive. opts: first ('code'|'bold'), rowH, fs, colors[i][j], monoCols:[j]
function table(s,x,y,head,rows,cols,opts){ opts=opts||{}; const fs=opts.fs||13, rh=opts.rowH||0.44;
  const hc=t=>({text:t,options:{fill:{color:C.olive},color:C.white,bold:true,fontFace:FB,fontSize:fs+1,align:'left',valign:'middle'}});
  const body=rows.map((r,i)=>r.map((c,j)=>{ const fl=i%2?'FFFFFF':'F4F5F2';
    const o={fill:{color:fl},color:C.ink,fontFace:FB,fontSize:fs,align:'left',valign:'middle'};
    if(j===0&&opts.first==='code') Object.assign(o,{fontFace:MONO,color:C.blue,bold:true,fontSize:fs});
    if(j===0&&opts.first==='bold') Object.assign(o,{bold:true,color:C.olive});
    if(opts.colors&&opts.colors[i]&&opts.colors[i][j]) Object.assign(o,{color:opts.colors[i][j],bold:true});
    if(opts.monoCols&&opts.monoCols.includes(j)) Object.assign(o,{fontFace:CODEFONT,fontSize:fs-0.5});
    return {text:c,options:o}; }));
  s.addTable([head.map(hc),...body],{x,y,w:cols.reduce((a,b)=>a+b,0),colW:cols,rowH:[0.4,...rows.map(()=>rh)],border:{type:'solid',color:'FFFFFF',pt:1.5},margin:[2,8,2,8]}); }
function img(s,name,x,y,w,h){ s.addImage({path:`assets/${name}.png`,x,y,w,h}); }

// ---- Formas para diagramas ----
function arrow(s,x1,y1,x2,y2,col,dash,w){
  const o={x:Math.min(x1,x2),y:Math.min(y1,y2),w:Math.abs(x2-x1)||0.001,h:Math.abs(y2-y1)||0.001,
    line:{color:col,width:w||2,endArrowType:'triangle',...(dash?{dashType:'dash'}:{})}};
  if(x2<x1) o.flipH=true; if(y2<y1) o.flipV=true; s.addShape(LN,o); }
function chip(s,x,y,w,h,txt,col,bg,fs,mono){
  s.addShape(RR,{x,y,w,h,rectRadius:0.08,fill:{color:bg||C.white},line:{color:col,width:1.75}});
  s.addText(txt,{x:x+0.08,y,w:w-0.16,h,isTextBox:true,fontFace:mono===false?FB:CODEFONT,fontSize:fs||13,bold:true,color:mono===false?C.ink:col,align:'center',valign:'middle',margin:0}); }
function box2(s,x,y,w,h,col,bg,title,lines,opts){ opts=opts||{};
  s.addShape(RR,{x,y,w,h,rectRadius:0.08,fill:{color:bg||C.white},line:{color:col,width:opts.lw||1.75,...(opts.dash?{dashType:'dash'}:{})}});
  const runs=[{text:title,options:{fontFace:opts.titleMono===false?FB:CODEFONT,fontSize:opts.tfs||14,bold:true,color:col,breakLine:lines.length>0}}];
  lines.forEach((l,i)=>runs.push(...R(typeof l==='string'?[l]:l,opts.fs||12).map((r,k,arr)=>{ if(k===arr.length-1&&i<lines.length-1) r.options.breakLine=true; return r; })));
  s.addText(runs,{x:x+0.12,y,w:w-0.24,h,isTextBox:true,align:opts.align||'center',valign:'middle',margin:0,lineSpacing:opts.ls||18}); }
function cyl(s,x,y,w,h,col,bg,title,lines){
  s.addShape(CAN,{x,y,w,h,fill:{color:bg},line:{color:col,width:1.75}});
  const runs=[{text:title,options:{fontFace:CODEFONT,fontSize:14,bold:true,color:col,breakLine:true}}];
  lines.forEach((l,i)=>runs.push({text:l,options:{fontFace:FB,fontSize:12,color:C.ink,breakLine:i<lines.length-1}}));
  s.addText(runs,{x:x+0.1,y:y+h*0.18,w:w-0.2,h:h*0.78,isTextBox:true,align:'center',valign:'middle',margin:0,lineSpacing:17}); }
function lab(s,x,y,w,t,col,opts){ opts=opts||{}; s.addText(t,{x,y,w,h:opts.h||0.26,isTextBox:true,fontFace:opts.mono?CODEFONT:FB,fontSize:opts.fs||11.5,bold:!!opts.bold,italic:!!opts.italic,color:col||C.grey,align:opts.align||'center',valign:'middle',margin:0}); }
function badge(s,x,y,n,col,d){ d=d||0.3; s.addShape(EL,{x,y,w:d,h:d,fill:{color:col}});
  s.addText(String(n),{x,y,w:d,h:d,isTextBox:true,fontFace:FB,fontSize:d>0.28?12:11,bold:true,color:C.white,align:'center',valign:'middle',margin:0}); }

// ---- Resaltado de código ----
const KW=new Set('import from as def return if else elif for in while try except with class and or not is None True False lambda pass raise finally'.split(' '));
const TY=new Set('int float str bool list dict tuple set np npt pd Path ValueError TypeError KeyError'.split(' '));
function hlPy(line){ const out=[]; if(!line.trim().length) return [{t:line||' ',c:VS.fg}];
  const re=/(#.*$)|(f?"(?:[^"\\]|\\.)*")|(\b\d[\d_]*\.?\d*\b)|(@?[A-Za-z_][A-Za-z0-9_]*)|(\s+)|(.)/g; let m;
  while((m=re.exec(line))){
    if(m[1]) out.push({t:m[1],c:VS.comment}); else if(m[2]) out.push({t:m[2],c:VS.str}); else if(m[3]) out.push({t:m[3],c:VS.num});
    else if(m[4]){ const w=m[4], next=line[re.lastIndex]; out.push({t:w,c:w[0]==='@'?VS.fn:KW.has(w)?VS.tag:TY.has(w)?VS.type:next==='('?VS.fn:VS.attr}); }
    else out.push({t:m[0],c:VS.fg}); }
  return out; }
function splitComment(v){ let q=null; for(let i=0;i<v.length;i++){ const ch=v[i]; if(q){ if(ch===q) q=null; continue; }
    if(ch==='"'||ch==="'") q=ch; else if(ch==='#'&&(i===0||/\s/.test(v[i-1]))) return [v.slice(0,i),v.slice(i)]; }
  return [v,'']; }
function hlYaml(line){ if(!line.trim().length) return [{t:line||' ',c:VS.fg}];
  const lead=line.match(/^\s*/)[0]; let rest=line.slice(lead.length); const out=[{t:lead,c:VS.fg}];
  if(rest.startsWith('#')) return [...out,{t:rest,c:VS.comment}];
  if(rest.startsWith('- ')){ out.push({t:'- ',c:VS.fg}); rest=rest.slice(2); const [v,cm]=splitComment(rest); out.push({t:v,c:VS.str}); if(cm) out.push({t:cm,c:VS.comment}); return out; }
  const m=rest.match(/^(<<|[A-Za-z0-9_.\-]+)(:)(.*)$/);
  if(!m) return [...out,{t:rest,c:VS.fg}];
  out.push({t:m[1],c:m[1]==='<<'?VS.fn:VS.tag},{t:m[2],c:VS.fg});
  const [v,cm]=splitComment(m[3]); const vm=v.match(/^(\s*)(.*?)(\s*)$/);
  if(vm[1]) out.push({t:vm[1],c:VS.fg});
  if(vm[2]) out.push({t:vm[2],c:/^[&*]/.test(vm[2])?VS.fn:VS.str});
  if(vm[3]) out.push({t:vm[3],c:VS.fg});
  if(cm) out.push({t:cm,c:VS.comment});
  return out; }
function hlBash(line){ if(!line.trim().length) return [{t:line||' ',c:VS.fg}];
  if(line.trim().startsWith('#')) return [{t:line,c:VS.comment}];
  const [code,cm]=splitComment(line); const out=[]; const m=code.match(/^(\$\s+)(\S+)(.*)$/);
  if(m){ out.push({t:m[1],c:VS.punc},{t:m[2],c:VS.fn},{t:m[3],c:VS.fg}); } else out.push({t:code,c:VS.fg});
  if(cm) out.push({t:cm,c:VS.comment}); return out; }
function hlEnv(line){ if(!line.trim().length) return [{t:line||' ',c:VS.fg}];
  if(line.startsWith('#')) return [{t:line,c:VS.comment}];
  const i=line.indexOf('='); if(i<0) return [{t:line,c:VS.fg}];
  return [{t:line.slice(0,i),c:VS.attr},{t:'=',c:VS.fg},{t:line.slice(i+1),c:VS.str}]; }
function hlDocker(line){ if(!line.trim().length) return [{t:line||' ',c:VS.fg}];
  const out=[]; const m=line.match(/^([A-Z]+)(\s+)(.*)$/); if(!m) return [{t:line,c:VS.fg}];
  out.push({t:m[1],c:VS.tag},{t:m[2],c:VS.fg});
  m[3].split(/("[^"]*")/).forEach(q=>{ if(q) out.push({t:q,c:q.startsWith('"')?VS.str:VS.fg}); }); return out; }
// HTML (Lenguaje de Marcas)
function tokTag(tag){ const out=[]; const m=tag.match(/^(<\/?)([a-zA-Z0-9!]+)([\s\S]*?)(\/?>)$/);
  if(!m) return [{t:tag,c:VS.fg}];
  out.push({t:m[1],c:VS.punc},{t:m[2],c:VS.tag});
  let attrs=m[3],last=0,a; const are=/(\s+)([a-zA-Z-]+)(?:(=)("[^"]*"))?/g;
  while((a=are.exec(attrs))){ if(a.index>last) out.push({t:attrs.slice(last,a.index),c:VS.fg});
    out.push({t:a[1],c:VS.fg},{t:a[2],c:VS.attr}); if(a[3]) out.push({t:a[3],c:VS.punc},{t:a[4],c:VS.str}); last=a.index+a[0].length; }
  if(last<attrs.length) out.push({t:attrs.slice(last),c:VS.fg});
  out.push({t:m[4],c:VS.punc}); return out; }
function hlHTML(line){ const out=[]; if(/^\s*<!--/.test(line)) return [{t:line,c:VS.comment}];
  const re=/<\/?[a-zA-Z!][^>]*>/g; let m,last=0;
  while((m=re.exec(line))){ if(m.index>last) out.push({t:line.slice(last,m.index),c:VS.fg}); out.push(...tokTag(m[0])); last=m.index+m[0].length; }
  if(last<line.length) out.push({t:line.slice(last),c:VS.fg});
  if(!out.length) out.push({t:line||' ',c:VS.fg}); return out; }
function hlPlain(line){ return [{t:line||' ',c:VS.fg}]; }
const HL={py:hlPy,yaml:hlYaml,bash:hlBash,env:hlEnv,plain:hlPlain,docker:hlDocker,html:hlHTML};
// Pega los espacios a la palabra de al lado: nunca un fragmento de solo espacios
function mergeWS(toks){ const out=[]; let pre='';
  toks.forEach(tk=>{ if(!tk.t.length) return;
    if(/^\s+$/.test(tk.t)){ if(out.length) out[out.length-1].t+=tk.t; else pre+=tk.t; }
    else { out.push({t:pre+tk.t,c:tk.c}); pre=''; } });
  if(pre) out.push({t:pre,c:VS.fg});
  return out.length?out:[{t:'\u00A0',c:VS.fg}]; }
function codeRuns(lines,fs,hl){ const runs=[];
  lines.forEach(ln=>{ const ind=ln.replace(/^ +/,m=>'\u00A0'.repeat(m.length));
    mergeWS(hl(ind)).forEach(tk=>runs.push({text:tk.t,options:{color:tk.c,fontFace:CODEFONT,fontSize:fs}}));
    runs[runs.length-1].options.breakLine=true; });
  delete runs[runs.length-1].options.breakLine;
  return runs; }
const FILEC={py:'3572A5',yaml:'CB171E',bash:'4E7A3A',env:'CC9700',plain:'CC9700',docker:'2496ED',html:'E34F26'};
const edH=(n,fs)=>0.56+n*(fs+5)/72+0.14;
const CHW=fs=>fs*0.602/72;
function fitFs(blocks,w,hMax,marked){ const extra=marked?1.2:0.8;
  for(let fs=13; fs>10; fs-=0.5){
    const alto=blocks.reduce((a,l)=>a+edH(l.length,fs),0)+(blocks.length-1)*0.15;
    const ancho=Math.max(...blocks.flat().map(l=>l.length))*CHW(fs);
    if(alto<=hMax && ancho<=w-extra) return fs; }
  return 10; }
// Editor con líneas marcadas: marks=[{l, col, n}] (l desde 1; n opcional). Devuelve la y donde termina.
function editor(s,x,y,w,lines,fs,fn,lang,marks){ marks=marks||[];
  const ls=fs+5, lh=ls/72, h=edH(lines.length,fs);
  s.addShape(RR,{x,y,w,h,rectRadius:0.06,fill:{color:VS.bg}});
  s.addShape(RR,{x,y,w,h:0.4,rectRadius:0.06,fill:{color:VS.bar}});
  s.addShape(RE,{x,y:y+0.2,w,h:0.2,fill:{color:VS.bar}});
  ['FF5F56','FFBD2E','27C93F'].forEach((c,i)=>s.addShape(EL,{x:x+0.2+i*0.22,y:y+0.14,w:0.12,h:0.12,fill:{color:c}}));
  s.addShape(RE,{x:x+1.0,y:y+0.13,w:0.14,h:0.14,fill:{color:FILEC[lang]||'888888'}});
  s.addText(fn,{x:x+1.22,y:y+0.02,w:w-1.4,h:0.36,isTextBox:true,fontFace:CODEFONT,fontSize:11.5,color:VS.fg,align:'left',valign:'middle',margin:0});
  const cy=y+0.56, off=0.02;
  marks.forEach(m=>{ const yy=cy+off+(m.l-1)*lh;
    s.addShape(RE,{x:x+0.56,y:yy,w:w-0.62,h:lh,fill:{color:m.col,transparency:62}});
    s.addShape(RE,{x:x+0.56,y:yy,w:0.05,h:lh,fill:{color:m.col}});
    if(m.n) badge(s,x+w-0.36,yy+(lh-0.26)/2,m.n,m.col,0.26); });
  s.addText(lines.map((_,i)=>String(i+1)).join('\n'),{x:x+0.08,y:cy,w:0.4,h:h-0.62,isTextBox:true,fontFace:CODEFONT,fontSize:fs,color:VS.gutter,align:'right',valign:'top',margin:0,lineSpacing:ls});
  s.addText(codeRuns(lines,fs,HL[lang]),{x:x+0.66,y:cy,w:w-(marks.length?0.95:0.8),h:h-0.62,isTextBox:true,align:'left',valign:'top',margin:0,lineSpacing:ls});
  return y+h; }
// Tarjetas numeradas en columna (reparten el alto): items=[{ns:[1,2], m:M.blue, t:[...]}]
function callouts(s,x,y,w,yMax,items,fs){ fs=fs||13; const gap=0.1, n=items.length;
  const hI=(yMax-y-gap*(n-1))/n;
  items.forEach(it=>{
    s.addShape(RR,{x,y,w,h:hI,rectRadius:0.08,fill:{color:it.m.bg}});
    s.addShape(RE,{x,y,w:0.08,h:hI,fill:{color:it.m.c}});
    it.ns.forEach((k,j)=>badge(s,x+0.2+j*0.33,y+(hI-0.28)/2,k,it.m.c,0.28));
    const tx=x+0.28+it.ns.length*0.33;
    s.addText(R(it.t,fs),{x:tx,y,w:x+w-tx-0.12,h:hI,isTextBox:true,align:'left',valign:'middle',margin:0,lineSpacing:fs+4});
    y+=hI+gap; });
  return y-gap; }
// Fila de tarjetas numeradas con título: items=[{ns, m, title, t}]
function calloutRow(s,y,h,items,fs){ fs=fs||13; const n=items.length, gap=0.2, w=(12.1-gap*(n-1))/n;
  items.forEach((it,i)=>{ const x=0.6+i*(w+gap);
    s.addShape(RR,{x,y,w,h,rectRadius:0.08,fill:{color:it.m.bg}});
    s.addShape(RE,{x,y,w:0.08,h,fill:{color:it.m.c}});
    it.ns.forEach((k,j)=>badge(s,x+0.2+j*0.33,y+0.16,k,it.m.c,0.28));
    if(it.title) s.addText(it.title,{x:x+0.28+it.ns.length*0.33,y:y+0.08,w:w-0.4-it.ns.length*0.33,h:0.4,isTextBox:true,fontFace:FB,fontSize:15,bold:true,color:it.m.c,align:'left',valign:'middle',margin:0});
    s.addText(R(it.t,fs),{x:x+0.2,y:y+0.5,w:w-0.32,h:h-0.54,isTextBox:true,align:'left',valign:'top',margin:0,lineSpacing:fs+4}); }); }
function warnIf(y,t){ if(y>6.95) console.warn(`DESBORDE ${y.toFixed(2)} · ${t}`); }

// ---- Panel «Resultado en el navegador» (HTML) ----
function result(s,x,y,w,h){
  s.addShape(RR,{x,y,w,h,rectRadius:0.06,fill:{color:'FFFFFF'},line:{color:'D9DCD7',width:1.5}});
  s.addShape(RR,{x,y,w,h:0.4,rectRadius:0.06,fill:{color:C.lgrey}});
  s.addShape(RE,{x,y:y+0.2,w,h:0.2,fill:{color:C.lgrey}});
  s.addText('Resultado en el navegador',{x:x+0.22,y,w:w-0.44,h:0.4,isTextBox:true,fontFace:FB,fontSize:11.5,bold:true,color:C.grey,align:'left',valign:'middle',margin:0});
  return y+0.55; }
function lbl(s,x,y,w,t,fs){ s.addText(t,{x,y,w,h:0.34,isTextBox:true,fontFace:SERIF,fontSize:fs||13,color:'111111',align:'left',valign:'middle',margin:0}); }
function box(s,x,y,w,h,t,col){ s.addShape(RE,{x,y,w,h:h||0.3,fill:{color:'FFFFFF'},line:{color:'8A8A8A',width:1}}); if(t) s.addText(t,{x:x+0.06,y,w:w-0.1,h:h||0.3,isTextBox:true,fontFace:FB,fontSize:11,color:col||'777777',align:'left',valign:'middle',margin:0}); }
function btn(s,x,y,w,t){ s.addShape(RR,{x,y,w,h:0.3,rectRadius:0.04,fill:{color:'EFEFEF'},line:{color:'8A8A8A',width:1}}); s.addText(t,{x,y,w,h:0.3,isTextBox:true,fontFace:FB,fontSize:11,color:'111111',align:'center',valign:'middle',margin:0}); }

// ---- Portada, secciones y cierre ----
function cover(title,subtitle,right){ const s=newSlide();
  s.addImage({path:'assets/cover.jpeg',x:0,y:0,w:W,h:4.35});
  s.addShape(RE,{x:0,y:4.35,w:W,h:2.35,fill:{color:C.olive}});
  s.addText(title.toUpperCase(),{x:0.7,y:4.6,w:8.2,h:1.0,isTextBox:true,fontFace:FH,fontSize:title.length>26?29:34,bold:true,color:C.white,align:'left',valign:'middle',margin:0});
  s.addText(subtitle.toUpperCase(),{x:0.72,y:5.65,w:8.0,h:0.5,isTextBox:true,fontFace:FB,fontSize:18,bold:true,color:C.lime,charSpacing:3,align:'left',valign:'middle',margin:0});
  s.addShape(LN,{x:9.05,y:4.9,w:0,h:1.5,line:{color:C.lime,width:2}});
  s.addText(right.map((t,i)=>({text:t,options:{breakLine:i<right.length-1,fontSize:i===0?16:14,bold:i===0,color:i===0?C.white:'D8E0D2'}})),{x:9.3,y:4.9,w:3.7,h:1.5,isTextBox:true,fontFace:FB,align:'left',valign:'middle',margin:0,lineSpacing:24});
  footer(s); }
function section(n,total,title,items){ const s=p.addSlide(); PAGE++; s.background={color:C.olive};
  s.addText(String(n),{x:0.5,y:1.35,w:3.6,h:3.9,isTextBox:true,fontFace:FH,fontSize:250,bold:true,color:C.lime,align:'center',valign:'middle',margin:0});
  s.addShape(LN,{x:4.35,y:1.75,w:0,h:3.2,line:{color:C.lime,width:2}});
  s.addText(`SECCIÓN ${n} DE ${total}`,{x:4.75,y:1.75,w:8.0,h:0.4,isTextBox:true,fontFace:FB,fontSize:16,bold:true,color:C.lime,charSpacing:4,align:'left',valign:'middle',margin:0});
  s.addText(title.toUpperCase(),{x:4.75,y:2.2,w:8.0,h:1.5,isTextBox:true,fontFace:FH,fontSize:50,bold:true,color:C.white,align:'left',valign:'middle',margin:0,lineSpacing:52});
  s.addText(items.map((t,i)=>({text:t,options:{breakLine:i<items.length-1,bullet:{code:'25AA'},color:'D8E0D2'}})),{x:4.75,y:3.85,w:8.0,h:0.36*items.length+0.1,isTextBox:true,fontFace:FB,fontSize:16,align:'left',valign:'top',margin:0,paraSpaceAfter:4});
  for(let i=1;i<=total;i++){ const cur=i===n;
    s.addShape(EL,{x:4.75+(i-1)*0.36,y:6.35,w:0.2,h:0.2,fill:{color:cur?C.lime:(i<n?'8FA396':C.olive)},line:{color:cur?C.lime:'8FA396',width:1.25}}); }
  footer(s,true); }
function closing(authors,subject){ const s=p.addSlide(); s.background={color:C.olive};
  s.addText('¿PREGUNTAS?',{x:0,y:2.55,w:W,h:1.4,isTextBox:true,fontFace:FH,fontSize:60,bold:true,color:C.white,align:'center',valign:'middle',margin:0});
  s.addShape(LN,{x:W/2-0.9,y:4.15,w:1.8,h:0,line:{color:C.lime,width:3}});
  s.addText([{text:authors,options:{breakLine:true,fontSize:18,bold:true,color:C.white}},{text:subject,options:{fontSize:14,color:'D8E0D2'}}],{x:0,y:4.4,w:W,h:1.0,isTextBox:true,fontFace:FB,align:'center',valign:'top',margin:0,lineSpacing:26});
  s.addShape(RE,{x:0,y:7.34,w:W,h:0.16,fill:{color:C.lime}}); s.addShape(RE,{x:0,y:7.34,w:4.4,h:0.16,fill:{color:C.gold}}); }
