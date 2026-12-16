// Motor de presentaciones Berlín. No hace falta tocarlo: todo se declara en index.html.
// Flechas ← → cambian de diapositiva. ↑ ↓ y espacio manejan el análisis paso a paso de la diapositiva.
(()=>{
const $$=(s,r=document)=>[...r.querySelectorAll(s)], $=s=>document.querySelector(s), NS='http://www.w3.org/2000/svg';
const D=$$('.d'), quieto=matchMedia('(prefers-reduced-motion:reduce)').matches, extra={};
let n=0,k=0,turno=0,reloj=null;
const crea=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const svg=(p,t,a)=>{const e=document.createElementNS(NS,t);for(const i in a)if(a[i]!=null)e.setAttribute(i,a[i]);p.append(e);return e};

// ---- Resaltado de código (línea a línea) ----
const PAL={py:'import from as def return if else elif for in while try except with class and or not is None True False lambda pass raise finally async await yield',
 js:'const let var function return if else for of in while do class new this import from export default async await try catch finally throw true false null undefined typeof switch case break continue',
 sql:'CREATE TABLE PRIMARY KEY FOREIGN REFERENCES NOT NULL INSERT INTO VALUES ON CONFLICT DO NOTHING SELECT FROM WHERE JOIN LEFT RIGHT INNER GROUP BY ORDER HAVING AS AND OR IN UPDATE SET DELETE LIMIT DISTINCT DROP ALTER ADD',
 java:'public private protected class interface extends implements static final void return if else for while new this super import package try catch throw throws true false null int double boolean char long',
 json:'true false null',docker:'FROM RUN COPY WORKDIR CMD EXPOSE ENV ENTRYPOINT ARG VOLUME USER ADD',bash:'if then else fi for do done in export sudo'};
const COM={py:'#.*',bash:'(?:^|(?<=\\s))#.*',yaml:'(?:^|(?<=\\s))#.*',docker:'^#.*',env:'^#.*',js:'//.*|/\\*.*?\\*/',java:'//.*|/\\*.*?\\*/',css:'/\\*.*?\\*/',sql:'--.*'};
const CAD=`[fr]?"(?:[^"\\\\]|\\\\.)*"|[fr]?'(?:[^'\\\\]|\\\\.)*'|\`[^\`]*\``;
function trozos(l,g){
  if(g==='plain')return [[l,'']];
  if(g==='html'){const o=[];l.split(/(<!--.*?-->|<\/?[a-zA-Z!][^>]*>)/).forEach(x=>{if(!x)return;if(x.startsWith('<!--'))return o.push([x,'com']);const m=x.match(/^(<\/?)([\w!-]+)([^]*?)(\/?>)$/);if(!m)return o.push([x,'']);
    o.push([m[1],'pun'],[m[2],'pal']);m[3].split(/("[^"]*"|[\w:-]+)/).forEach(a=>a&&o.push([a,a[0]==='"'?'cad':/^\w/.test(a)?'id':'pun']));o.push([m[4],'pun'])});return o}
  const pal=new Set((PAL[g]||'').split(' ')),re=new RegExp(`(${COM[g]||'(?!)'})|(${CAD})|(\\b\\d[\\d_.]*\\b)|([@$]?[A-Za-zÀ-ÿ_][\\wÀ-ÿ-]*)`,'g'),o=[];let u=0,m;
  while(m=re.exec(l)){if(m.index>u)o.push([l.slice(u,m.index),'']);u=re.lastIndex;const w=m[4],sig=l.slice(u);
    if(w&&w.includes('-')&&/^(py|js|java|sql)$/.test(g)){re.lastIndex=u=m.index+w.indexOf('-');const a=w.split('-')[0];o.push([a,pal.has(a)?'pal':'id']);continue}
    o.push([m[0],m[1]?'com':m[2]?(g==='json'&&/^\s*:/.test(sig)?'id':'cad'):m[3]?'num':pal.has(g==='sql'?w.toUpperCase():w)?'pal':g==='yaml'?(/^:/.test(sig)?'pal':'cad'):g==='css'?(/^\s*:/.test(sig)?'id':'cad'):g==='bash'?(/^\s*(\$ )?$/.test(l.slice(0,m.index))?'fun':''):w[0]==='@'||/^\(/.test(sig)?'fun':/^[A-Z]/.test(w)&&g!=='sql'?'tip':'id'])}
  if(u<l.length)o.push([l.slice(u),'']);return o}
const limpia=t=>t.replace(/^\s*\n/,'').replace(/\s+$/,'').split('\n');
function sinSangria(L){const s=Math.min(...L.filter(x=>x.trim()).map(x=>x.match(/^ */)[0].length));return L.map(x=>x.slice(s))}
$$('script.codigo').forEach(s=>{const {leng='plain',archivo='',marcas=''}=s.dataset,e=crea('div','editor'),h=crea('header');
  ['#FF5F56','#FFBD2E','#27C93F'].forEach(c=>{const i=crea('i');i.style.background=c;h.append(i)});h.append(crea('span','',archivo));
  const B=crea('div','lineas'),L=sinSangria(limpia(s.textContent)).map((l,i)=>{const d=crea('div');d.dataset.l=i+1;const t=crea('span','t');trozos(l,leng).forEach(([x,c])=>t.append(c?crea('span','k-'+c,x):x));d.append(t);B.append(d);return d});
  // data-marcas="3:blue:1, 5-6:ocre:2:4" → líneas : color : número [: paso]. Sin paso, el paso es el número; paso 0 = siempre visible
  marcas.split(',').filter(x=>x.trim()).forEach(q=>{const [r,c,num,p]=q.trim().split(':'),[a,b=a]=r.split('-').map(Number);for(let i=a;i<=b;i++){if(!L[i-1]){console.error(`MARCA fuera del código: línea ${i} de ${archivo}`);continue}
    const m=crea('div','marca '+c);const ps=p??num;if(ps&&ps!=='0')m.dataset.p=ps;if(i===a&&num)m.append(crea('b','',num));L[i-1].prepend(m)}});
  e.append(h,B);s.replaceWith(e)});
$$('script.salida').forEach(s=>{const d=crea('div',s.className,limpia(s.textContent).join('\n'));Object.assign(d.dataset,s.dataset);d.dataset.tit=s.dataset.tit||'Salida';s.replaceWith(d)});

// ---- Iconos, posiciones, numeración y secciones ----
$$('[data-ico]').forEach(e=>{const i=ICONOS[e.dataset.ico];if(!i)return console.error('ICONO desconocido: '+e.dataset.ico);e.classList.add('ico');svg(svg(e,'svg',{viewBox:i[0],'aria-hidden':'true'}),'path',{d:i[1]})});
$$('[data-c]').forEach(e=>{const [x,y,w,h]=e.dataset.c.split(/\s+/);Object.assign(e.style,{left:x+'px',top:y+'px',width:w+'px',height:h+'px'})});
const S=D.filter(d=>d.matches('.seccion'));
S.forEach((d,i)=>{const t=d.querySelector('.t');d.prepend(crea('div','n',i+1));t.prepend(crea('small','',`SECCIÓN ${i+1} DE ${S.length}`));const p=crea('div','puntos');S.forEach((_,j)=>p.append(crea('i',j<i?'ya':j===i?'act':'')));d.append(p)});
D.forEach((d,i)=>{if(!d.matches('.cierre,.portada'))d.append(crea('div','num',i+1))});

// ---- Flechas: <i class="flecha blue" data-de="a" data-a="b" data-p="2" data-viaja data-texto="GET"> ----
const borde=(c,p)=>{const dx=p.x-c.x,dy=p.y-c.y,s=Math.min(dx?c.w/2/Math.abs(dx):9,dy?c.h/2/Math.abs(dy):9);return{x:c.x+dx*s,y:c.y+dy*s}};
$$('.diagrama').forEach(dg=>{const s=svg(dg,'svg',{'aria-hidden':'true'}),caja=id=>{const e=dg.querySelector(`[data-id="${id}"]`);if(!e){console.error('NODO desconocido en una flecha: '+id);return}return{x:e.offsetLeft+e.offsetWidth/2,y:e.offsetTop+e.offsetHeight/2,w:e.offsetWidth,h:e.offsetHeight}};
  $$('.flecha',dg).forEach(f=>{const o=f.dataset,A=caja(o.de),B=caja(o.a);f.hidden=true;if(!A||!B)return;let a=borde(A,B),b=borde(B,A);
    const L=Math.hypot(b.x-a.x,b.y-a.y),ux=(b.x-a.x)/L,uy=(b.y-a.y)/L,q=+(o.aparta||0);a.x-=uy*q;a.y+=ux*q;b.x-=uy*q;b.y+=ux*q; // data-aparta separa dos flechas paralelas
    const cu=+(o.curva||0),cx=(a.x+b.x)/2-uy*cu*2,cy=(a.y+b.y)/2+ux*cu*2,vx=b.x-cx,vy=b.y-cy,v=Math.hypot(vx,vy),fx=b.x-vx/v*13,fy=b.y-vy/v*13;
    const g=svg(s,'g',{class:f.className.replace('flecha','')});['p','foco'].forEach(x=>o[x]&&(g.dataset[x]=o[x]));
    const c=svg(g,'path',{d:`M${a.x} ${a.y}Q${cx} ${cy} ${fx} ${fy}`,class:'fl'+(o.linea==='discontinua'?' disc':'')});if(o.linea==='no')c.style.stroke='none';
    else svg(g,'path',{class:'pt',d:'M0 0L-15 -8V8Z',transform:`translate(${b.x} ${b.y}) rotate(${Math.atan2(vy,vx)*180/Math.PI})`});
    if(o.texto){const t=svg(g,'text',{x:(a.x+b.x)/2-uy*cu+(+(o.dx||0)),y:(a.y+b.y)/2+ux*cu-10+(+(o.dy||0))});t.textContent=o.texto}
    if('viaja' in o||'bucle' in o)g._v={c,bucle:'bucle' in o,vuelta:'vuelta' in o}})});
function viaja(g){const t=turno,{c,bucle,vuelta}=g._v,L=c.getTotalLength(),ms=Math.max(700,Math.min(1600,L*3.2));if(quieto)return;
  (bucle?[0,1/3,2/3]:[0]).forEach(d=>{const o=svg(g,'circle',{r:bucle?7:11,class:'paq'}),t0=performance.now();(function f(h){const p=Math.max(0,h-t0)/ms;if(t!==turno||(!bucle&&p>=(vuelta?2:1)))return o.remove();let q=bucle?(p/2+d)%1:p>1?2-p:p;if(!bucle)q=q<.5?2*q*q:1-2*(1-q)**2;const z=c.getPointAtLength(q*L);o.setAttribute('cx',z.x);o.setAttribute('cy',z.y);requestAnimationFrame(f)})(t0)})}

// ---- Análisis paso a paso ----
// k=0 es el reposo: un diagrama se ve entero; un código con marcas, atenuado.
const rango=s=>{const [a,b=a]=s.split('-').map(Number);return[a,b]};
const SVG={rei:'M3 2h3v5.2L15 2v12L6 8.8V14H3z',ant:'M12 2v12L3 8z',play:'M4 2l10 6-10 6z',pausa:'M3 2h4v12H3zM9 2h4v12H9z',sig:'M4 2v12l9-6z'};
const boton=(c,t,i,f)=>{const b=crea('button',c);b.type='button';b.title=t;b.setAttribute('aria-label',t);svg(svg(b,'svg',{viewBox:'0 0 16 16','aria-hidden':'true'}),'path',{d:SVG[i]});b.onclick=f;return b};
D.forEach((d,i)=>{const cod=d.querySelector('.marca[data-p]'),anim=cod||d.querySelector('.diagrama,.barras')||d.dataset.pasos,P=$$('[data-p]',d);
  if(d.querySelector('[data-solo]'))console.error(`[${i+1}] data-solo ya no existe: los textos se acumulan, no se sustituyen`);
  if(!anim&&P.length)console.error(`[${i+1}] TEXTO animado sin diagrama ni código: se muestra entero, quitar data-p`);
  d._pasos=anim?Math.max(+(d.dataset.pasos||0),...P.map(e=>+e.dataset.p),...$$('[data-foco]',d).map(e=>rango(e.dataset.foco)[1]),0):0;
  if(!d._pasos)return;d.classList.add(cod?'cod':'dia');
  const m=crea('div','mando');m.setAttribute('role','group');m.setAttribute('aria-label','Analizar paso a paso');
  m.append(boton('rei',cod?'Volver al principio':'Ver entero','rei',()=>{para();paso(0)}),boton('menos','Paso anterior','ant',()=>{para();paso(k-1)}),boton('play','Reproducir','play',()=>reloj?para():reproduce()),boton('mas','Paso siguiente','sig',()=>{para();paso(k+1)}),crea('span'));d.append(m)});
function pinta(d,p,avanza){const todo=p==='todo'||(p===0&&!d.classList.contains('cod'));
  $$('[data-p]',d).forEach(e=>{const q=+e.dataset.p;e.classList.toggle('v',todo||p>=q);e.classList.toggle('ahora',p===q)});
  $$('[data-foco]',d).forEach(e=>{const [a,b]=rango(e.dataset.foco);e.classList.toggle('foco',p>=a&&p<=b)});
  $$('.lineas>div',d).forEach(l=>l.classList.toggle('luz',todo||p===d._pasos||!!l.querySelector('.marca.v')));
  if(d.classList.contains('on'))$$('g',d).forEach(g=>{if(!g._v||p==='todo')return;const q=+(g.dataset.p||0);if(p>0&&(g._v.bucle?p>=q:avanza&&p===q))viaja(g)});
  if(extra[d.id])extra[d.id](p==='todo'?d._pasos:p,d,avanza);
  const m=d.querySelector('.mando');if(m){m.querySelector('span').textContent=p?`${p} / ${d._pasos}`:`${d._pasos} pasos`;m.querySelector('.menos').disabled=m.querySelector('.rei').disabled=!p;m.querySelector('.mas').disabled=p===d._pasos}}
function rotulo(){const b=D[n].querySelector('.mando .play');if(!b)return;const t=reloj?'Pausar':'Reproducir';b.title=t;b.setAttribute('aria-label',t);b.querySelector('path').setAttribute('d',SVG[reloj?'pausa':'play'])}
function para(){clearInterval(reloj);reloj=null;rotulo()}
function reproduce(){const d=D[n];if(!d._pasos)return;if(k>=d._pasos)paso(0);paso(k+1);if(k>=d._pasos)return;reloj=setInterval(()=>{paso(k+1);if(k>=d._pasos)para()},+(d.dataset.ritmo||document.body.dataset.ritmo||2800));rotulo()}
function paso(p){const a=k;turno++;k=Math.max(0,Math.min(D[n]._pasos,p));pinta(D[n],k,k>a);marca()}
const marca=()=>{try{history.replaceState(null,'',`#${n+1}${k?'.'+k:''}`)}catch(e){}};
function ve(i,p=0){para();turno++;n=Math.max(0,Math.min(D.length-1,i));k=Math.max(0,Math.min(D[n]._pasos,p));
  D.forEach((d,j)=>{d.classList.toggle('on',j===n);d.setAttribute('aria-hidden',j!==n)});pinta(D[n],k);
  $('#cont').textContent=`${n+1} / ${D.length}`;$('#prog i').style.width=(n+1)/D.length*100+'%';$('#ant').disabled=!n;$('#sig').disabled=n===D.length-1;marca()}

// ---- Barra inferior ----
const nav=crea('nav');nav.innerHTML='<button id="ant" aria-label="Diapositiva anterior">◀</button><span id="cont"></span><button id="sig" aria-label="Diapositiva siguiente">▶</button><div id="prog"><i></i></div><button id="pdf" title="Descargar la presentación en PDF">PDF ↓</button><button id="fs">Ampliar</button>';document.body.append(nav);
// empaquetar.py añade data-pdf al body; sin él, se abre el diálogo de impresión (Guardar como PDF)
function pdf(){const u=document.body.dataset.pdf;if(!u)return print();const a=crea('a');a.href=u;a.download=document.title+'.pdf';document.body.append(a);a.click();a.remove()}
const enFs=()=>document.fullscreenElement||document.webkitFullscreenElement;
function ampliar(){const d=document,h=d.documentElement;if(enFs())return(d.exitFullscreen||d.webkitExitFullscreen).call(d);const f=h.requestFullscreen||h.webkitRequestFullscreen,otra=()=>open(location.href,'_blank');
  f&&(d.fullscreenEnabled||d.webkitFullscreenEnabled)?Promise.resolve(f.call(h)).catch(otra):otra()}
$('#ant').onclick=()=>ve(n-1);$('#sig').onclick=()=>ve(n+1);$('#pdf').onclick=pdf;$('#fs').onclick=ampliar;
['fullscreenchange','webkitfullscreenchange'].forEach(e=>document.addEventListener(e,()=>$('#fs').textContent=enFs()?'Salir':'Ampliar'));
const mas=()=>n<D.length-1&&ve(n+1),menos=()=>n&&ve(n-1);
addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey||e.target.matches('input,textarea,select'))return;const t=e.key;
  const f={ArrowRight:mas,PageDown:mas,ArrowLeft:menos,PageUp:menos,ArrowDown:()=>{para();paso(k+1)},ArrowUp:()=>{para();paso(k-1)},Home:()=>ve(0),End:()=>ve(D.length-1),f:ampliar,F:ampliar,' ':e.target.matches('button')?null:()=>reloj?para():reproduce()}[t];if(f){e.preventDefault();f()}});
let tx=0;$('#marco').addEventListener('touchstart',e=>tx=e.changedTouches[0].clientX,{passive:true});$('#marco').addEventListener('touchend',e=>{const x=e.changedTouches[0].clientX-tx;if(Math.abs(x)>50)x<0?mas():menos()});
function ajusta(){const m=$('#marco'),z=Math.min(m.clientWidth/1280,m.clientHeight/720);$('#lienzo').style.transform=`scale(${z}) translate(-50%,-50%)`;$('#lienzo').style.setProperty('--mando',Math.max(1,Math.min(2,.75/z)))}
addEventListener('resize',ajusta);
addEventListener('beforeprint',()=>{para();D.forEach(d=>pinta(d,'todo'))});addEventListener('afterprint',()=>ve(n,k));
addEventListener('hashchange',()=>{const [a,b]=location.hash.slice(1).split('.').map(Number);if(a)ve(a-1,b||0)});

// ---- Tamaño del código: el mayor entre 14 y 20 px que cabe en su .pila ----
function cabe(){$$('.pila').forEach(p=>{if(!p.querySelector('.editor,.salida'))return;let f=20;for(;f>=14;f-=.5){p.style.setProperty('--fs',f+'px');if(p.scrollHeight<=p.clientHeight&&$$('.lineas,.salida',p).every(x=>x.scrollWidth<=x.clientWidth))break}
  if(f<14){p.style.setProperty('--fs','14px');console.error(`CÓDIGO no cabe a 14 px en la diapositiva ${D.indexOf(p.closest('.d'))+1}`)}})}
window.Berlin={alPaso:(id,f)=>extra[id]=f,ir:(i,p=0)=>ve(i-1,p),todo:()=>pinta(D[n],'todo'),pasos:()=>D.map(d=>d._pasos)};
ajusta();
(document.fonts?document.fonts.ready:Promise.resolve()).then(()=>{cabe();const [a,b]=location.hash.slice(1).split('.').map(Number);ve((a||1)-1,b||0);document.body.dataset.listo=1});
})();
