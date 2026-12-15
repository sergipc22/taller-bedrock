// Añadidos del formato Berlín para fragmentos con salida (skill diapositivas-formato-berlin).
const L = s => s.replace(/^\n/,'').replace(/\n\s*$/,'').split('\n');   // bloque de texto → líneas
function hlJson(line){ if(!line.trim().length) return [{t:line||' ',c:VS.fg}];
  const out=[]; const re=/("(?:[^"\\]|\\.)*")(\s*:)?|(-?\b\d[\d.]*\b)|\b(true|false|null)\b|(\s+)|(.)/g; let m;
  while((m=re.exec(line))){
    if(m[1]){ out.push({t:m[1],c:m[2]?VS.attr:VS.str}); if(m[2]) out.push({t:m[2],c:VS.fg}); }
    else if(m[3]) out.push({t:m[3],c:VS.num}); else if(m[4]) out.push({t:m[4],c:VS.tag});
    else out.push({t:m[0],c:VS.fg}); }
  return out; }
const SQLKW=new Set('CREATE TABLE PRIMARY KEY NOT NULL INSERT INTO VALUES ON CONFLICT DO NOTHING SELECT FROM WHERE'.split(' '));
const SQLTY=new Set('integer text boolean timestamptz double precision numeric'.split(' '));
function hlSql(line){ if(!line.trim().length) return [{t:line||' ',c:VS.fg}];
  const out=[]; const re=/('(?:[^'])*')|(\b\d[\d.]*\b)|([A-Za-z_][A-Za-z0-9_]*)|(\s+)|(.)/g; let m;
  while((m=re.exec(line))){
    if(m[1]) out.push({t:m[1],c:VS.str}); else if(m[2]) out.push({t:m[2],c:VS.num});
    else if(m[3]) out.push({t:m[3],c:SQLKW.has(m[3])?VS.tag:SQLTY.has(m[3])?VS.type:VS.attr});
    else out.push({t:m[0],c:VS.fg}); }
  return out; }
HL.json=hlJson; HL.sql=hlSql; FILEC.json='CC9700'; FILEC.sql='378DA6';
// Recuadro de salida real. opts: marks=[{l,col,n}], label, err, compact. Devuelve la y final.
const outH=(n,fs,c)=>(c?0.2:0.4)+n*(fs+4)/72+0.12;
function outBox(s,x,y,w,lines,fs,opts){ opts=opts||{}; const ls=fs+4, lh=ls/72, h=outH(lines.length,fs,opts.compact);
  const err=!!opts.err;
  s.addShape(RR,{x,y,w,h,rectRadius:0.06,fill:{color:err?'F6E3E2':'F2F3F0'}});
  if(!opts.compact) lab(s,x+0.18,y+0.06,4,opts.label||'Salida',err?C.red:C.grey,{bold:true,fs:11,align:'left',h:0.26});
  const ty=y+(opts.compact?0.16:0.36);
  (opts.marks||[]).forEach(m=>{ const yy=ty+0.02+(m.l-1)*lh;
    s.addShape(RE,{x:x+0.1,y:yy,w:w-0.2,h:lh,fill:{color:m.col,transparency:70}});
    s.addShape(RE,{x:x+0.1,y:yy,w:0.05,h:lh,fill:{color:m.col}});
    if(m.n) badge(s,x+w-0.38,yy+(lh-0.26)/2,m.n,m.col,0.26); });
  s.addText(lines.map((l,i)=>({text:(l||' ').replace(/ /g,'\u00A0'),options:{fontFace:CODEFONT,fontSize:fs,color:err?C.red:C.ink,breakLine:i<lines.length-1}})),
    {x:x+0.2,y:ty,w:w-0.3,h:h-0.42,isTextBox:true,align:'left',valign:'top',margin:0,lineSpacing:ls});
  return y+h; }
// Código + salida apilados: el mayor tamaño (10–13) que cabe en ancho w y hasta yMax. Devuelve {y, fs}.
function codeOut(s,x,y,w,code,out,fn,lang,marks,outMarks,yMax){ yMax=yMax||6.87; let fs=10;
  for(let f=13; f>=10; f-=0.5){
    const alto=edH(code.length,f)+(out.length?0.12+outH(out.length,f):0);
    const ancho=Math.max(Math.max(...code.map(l=>l.length))*CHW(f)+((marks&&marks.length)?1.2:0.8),
                         out.length?Math.max(...out.map(l=>l.length))*CHW(f)+((outMarks&&outMarks.length)?0.85:0.45):0);
    if(y+alto<=yMax && ancho<=w){ fs=f; break; } }
  let ye=editor(s,x,y,w,code,fs,fn,lang,marks);
  if(out.length) ye=outBox(s,x,ye+0.12,w,out,fs,{marks:outMarks});
  warnIf(ye,fn); return {y:ye,fs}; }
