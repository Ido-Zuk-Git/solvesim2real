// The home page hero, "the shared grasp": a sampled robot gripper and its solid twin reach for the same brass cube.
// Data: the inline #hero-data JSON ({benchmarks: [{name, n, sent, merged}]}, written by build.py with the same counting as
// the Benchmarks table: a PR once per URL; closed without merging = sent).  Sent PRs bring the sampled hand closer and gild
// its fingertips; merges spread solid metal toward the wrist.  Runs only while the figure is on screen and the tab is
// visible; a still pose under prefers-reduced-motion.  Visitors can move the cube (see "Play" below); a quiet hint
// fades after the first interaction.  Loaded on the home page only.
(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const panel = byId('grasp');
  const svg = panel.querySelector('.scene');
  const data = JSON.parse(byId('hero-data').textContent).benchmarks;
  const total = data.reduce((sum, b) => sum + b.n, 0);
  const format = n => n.toLocaleString('en-US');
  const count = (n, word) => format(n)+' '+word+(n===1?'':'s');
  const tau = 2 * Math.PI;
  const fix = n => Number(n.toFixed(2));
  let seed = 4917;
  function random() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
  }

  // One set of machined faces supplies both the solid casting and its sampled twin.
  const stock = [];
  const samples = [];
  const cutEdges = [];
  const swatches = ['#789e8e','#9dbfae','#bad9bf','#e0e7c6'];
  // Tile the scanner returns so the renderer can reuse them across every face.
  const returns=swatches.map(()=>[]);
  for (let row=0; row<16; row++) {
    for (let col=0; col<16; col++) {
      if (random()<.15) continue;
      const x=(col+.2+random()*.4)*54/16, y=(row+.2+random()*.35)*51/16;
      const band=Math.min(3,Math.floor(random()*random()*5));
      returns[band].push('M'+fix(x)+' '+fix(y)+'h.22');
    }
  }
  byId('g-returns').innerHTML=returns.map((d,i)=>stipple(d.join(''),swatches[i],1+i*.17,1)).join('');
  const face = (points, finish) => {
    const outline = points.map(p => p.join(',')).join(' ');
    cutEdges.push('<polygon points="'+outline+'"/>');
    stock.push('<polygon points="'+outline+'" fill="url(#g-'+finish+')" stroke="#2d3b32" stroke-width=".85" stroke-linejoin="round"/>');
    samples.push('<polygon points="'+outline+'" fill="#1c3029" fill-opacity=".85" stroke="#98b9a4" stroke-opacity=".58" stroke-width=".65"/>');
    const opacity={rubber:.54, bright:1, metal:.84, edge:.72}[finish];
    samples.push('<polygon points="'+outline+'" fill="url(#g-returns)" opacity="'+opacity+'"/>');
  };

  // The near face is drawn last so it naturally occludes the return walls.
  function casting(points, depth=10, finish='metal') {
    const back = points.map(([x,y]) => [x-depth*.65,y-depth]);
    face(back, 'edge');
    for (let i=0; i<points.length; i++) {
      const j=(i+1)%points.length;
      const [ax,ay]=points[i], [bx,by]=points[j];
      if ((bx-ax)*depth-(by-ay)*depth*.65 > 0) {
        face([back[i],back[j],points[j],points[i]], by-ay>14?'edge':'bright');
      }
    }
    face(points,finish);
  }
  function stroke(d, ink, width, sampled=false) {
    stock.push('<path d="'+d+'" fill="none" stroke="'+ink+'" stroke-width="'+width+'" stroke-linecap="round" stroke-linejoin="round"/>');
    if (sampled) samples.push('<path d="'+d+'" fill="none" stroke="#b4d4b9" stroke-width=".8" opacity=".64"/>');
  }
  function disc(x,y,r,fill,edge='#485c50') {
    stock.push('<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+fill+'" stroke="'+edge+'" stroke-width=".9"/>');
    if (r>4) samples.push('<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="#21362d" stroke="#91b39e" stroke-width=".9"/>');
  }
  function bolt(x,y,r=3) {
    disc(x,y,r,'#53665c','#d5ddcb');
    stroke('M'+(x-r*.37)+' '+(y+r*.37)+'l'+(r*.74)+' '+(-r*.74),'#1b2b24',1.2);
  }
  function pivot(x,y,r) {
    disc(x,y,r,'url(#g-rubber)');
    disc(x-1,y-1,r*.84,'url(#g-bearing)','#dbe1cc');
    disc(x-1,y-1,r*.61,'none','#819283');
    disc(x-1,y-1,r*.33,'url(#g-edge)');
    for (let i=0; i<6; i++) {
      const a=i*tau/6+.2;
      bolt(x-1+Math.cos(a)*r*.69,y-1+Math.sin(a)*r*.69,1.8);
    }
  }

  // From proximal link to replaceable jaw pads, in painter's order.
  casting([[-825,-88],[-650,-106],[-420,-24],[-376,15],[-392,55],[-453,53],[-661,-15],[-825,-8]],19);
  stroke('M-810 -58 Q-685 -94 -583 -44 L-440 9','#586d60',7,true);
  casting([[-463,10],[-432,-7],[-248,-47],[-221,-33],[-222,11],[-407,74],[-447,66],[-465,44]],18);
  casting([[-413,9],[-270,-25],[-256,-21],[-260,-13],[-408,31],[-423,26]],4,'rubber');
  stroke('M-401 14 -276 -17','#96a99b',2,true);
  stroke('M-410 48 -261 1','#738779',2,true);
  pivot(-430,32,39);
  pivot(-249,-8,32);
  casting([[-240,-33],[-211,-35],[-196,-22],[-196,21],[-216,31],[-239,23]],8,'rubber');
  for (let i=0;i<5;i++) {
    const x=-231+i*5.2;
    stroke('M'+x+' -31 q-6 24 0 55','#798b7f',2.2,true);
  }
  casting([[-209,-48],[-194,-62],[-135,-62],[-116,-49],[-114,44],[-128,60],[-190,60],[-207,43]],15);
  casting([[-142,-52],[-125,-52],[-117,-44],[-117,43],[-124,50],[-142,50]],4,'rubber');
  stroke('M-135 -46v88','#819287',2,true);
  for(let i=0;i<5;i++) {
    const y=-16+i*6.2;
    stroke('M-194 '+y+'h27','#6c7e73',2.7,true);
  }
  for (const x of [-192,-152]) for (const y of [-45,42]) bolt(x,y,3.4);
  // Parallel jaws share the same section, including the inset rail and pad screws.
  for (const side of [-1,1]) {
    const mirror = pts => {
      const p=pts.map(([x,y]) => [x,side*y]);
      return side<0?p.reverse():p;
    };
    casting(mirror([[-132,28],[-108,28],[-103,35],[-103,57],[-132,57]]),7,'edge');
    casting(mirror([[-116,37],[-81,37],[-52,23],[-17,20],[-11,27],[-22,36],[-49,40],[-78,56],[-112,56],[-119,50]]),9);
    stroke('M-106 '+(side*47)+'h22l30 '+(-side*14)+' 24 '+(-side*4),'#75887c',2,true);
    casting(mirror([[-35,19],[-10,16],[-4,20],[-6,27],[-29,30],[-36,27]]),4,'rubber');
    for (let i=0;i<5;i++) {
      const x=-29+i*4;
      stroke('M'+x+' '+(side*(22-i*.48))+'l1 '+(side*4),'#89948a',1.2);
    }
    bolt(-106,side*46,2.4);
  }
  byId('g-stock').innerHTML=stock.join('');
  byId('g-cloud').innerHTML=samples.join('');
  byId('g-cut').innerHTML=cutEdges.join('');

  // Light grain and airborne samples are generated once. Only groups move per frame.
  function dots(count, point) {
    const d=[];
    for(let i=0;i<count;i++) {
      const [x,y]=point(i);
      d.push('M'+fix(x)+' '+fix(y)+'h.12');
    }
    return d.join('');
  }
  function stipple(d,color,width,opacity) {
    return '<path d="'+d+'" fill="none" stroke="'+color+'" stroke-width="'+width+'" stroke-linecap="round" opacity="'+opacity+'"/>';
  }
  byId('g-grain').innerHTML=stipple(dots(445,()=>[random()*117,random()*107]),'#bed0c0',.68,.43)
    +stipple(dots(440,()=>[random()*117,random()*107]),'#06100a',.85,.72);
  const dust=[];
  for(let k=0;k<4;k++) {
    dust.push(stipple(dots(Math.min(850,Math.ceil(total/4)),()=>[(random()-.52)*1440,(random()-.5)*600]),
      k===3?'#d1c49d':'#bfd4c6',.64+k*.29,.15+k*.035));
  }
  byId('g-dust').innerHTML=dust.join('');
  const tracks=[], arrivals=[];
  for(let i=0;i<16;i++) {
    const spread=(i-7.5)/7.5;
    const x=-535-random()*126, y=spread*(128+random()*42)+26;
    const d='M'+x+' '+y+' C-396 '+(y+spread*80)+' -235 '+(-spread*101+55)+' -138 '+(spread*44+31)
      +' S-52 '+(spread*22+8)+' -13 '+(spread*11);
    tracks.push('<path d="'+d+'" stroke="'+(i%4===0?'#e6c66f':'#aacbb5')+'" stroke-width=".9" stroke-dasharray=".7 '+(3+random()*5)+'" opacity="'+(.12+random()*.24)+'"/>');
    arrivals.push('<path d="'+d+'" pathLength="100" stroke="'+(i%4===0?'#ffda75':'#d6e4c8')+'" stroke-width="'+(1+random()*.65)+'" stroke-dasharray=".26 99.74" stroke-dashoffset="'+(-random()*100)+'"/>');
  }
  const trailGroup=byId('g-trails'), incoming=byId('g-arrivals');
  [trailGroup,incoming].forEach(g=>{g.setAttribute('fill','none'); g.setAttribute('stroke-linecap','round')});
  trailGroup.innerHTML=tracks.join('');
  incoming.innerHTML=arrivals.join('');
  const travelers=Array.from(incoming.children, (el,i)=>({el, phase:Number(el.getAttribute('stroke-dashoffset')),speed:3.3+(i%6)*.45}));

  // A chamfered calibration weight. Affine face coordinates keep the tooling marks
  // and the three recessed bores in the same perspective as the metal.
  const cube=byId('g-cube');
  cube.innerHTML='<path d="M-25 -15 -2 -28 26 -16 27 -12 26 15 3 29 -1 29 -25 17 -27 13 -27 -12Z" fill="#c79d42" stroke="#ffe194" stroke-width="1.1"/>'
    +'<g transform="matrix(.94 .43 0 1 -25 -12)"><rect width="28" height="28" rx="1.4" fill="url(#g-brass)"/><circle cx="14" cy="14" r="5.2" fill="#ad8131" stroke="#ffe9a0"/><circle cx="14" cy="14" r="3.6" fill="#795d2b"/><path d="M3 23h7m-7 2h4" stroke="#b48a32" stroke-width=".7"/></g>'
    +'<g transform="matrix(.84 -.48 0 1 2 1)"><rect width="28" height="26" rx="1.3" fill="url(#g-cube-side)"/><circle cx="14" cy="13" r="4.7" fill="#6d5029" stroke="#cfaa50"/></g>'
    +'<g transform="matrix(.9 .415 -.82 .465 -2 -26)"><rect width="28" height="27" rx="1.5" fill="url(#g-cube-top)"/><circle cx="14" cy="13" r="4.8" fill="#ae8634" stroke="#fff1b2"/><path d="M10 14q4-5 8 .2" fill="none" stroke="#7d6534"/></g>'
    +'<path d="m-25 -12 26 12 24-14M1 0v26" fill="none" stroke="#fff1b6" stroke-width="1.25"/>';

  const left=byId('g-left'), right=byId('g-right'), world=byId('g-world');
  const front=byId('g-front'), weld=byId('g-weld'), contact=byId('g-contact');
  const dustLayer=byId('g-dust'), glow=byId('g-glow');
  const hint=panel.querySelector('.hint');
  let previousEdge=null;
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const review=byId('grasp-review');
  let time=0, previous=null, frame=0, visible=false;
  let wantedSent=0, wantedMerged=0, sent=0, merged=0;
  let px=0, py=0, aimX=0, aimY=0, approach=1;
  let width=0, height=0, scale=1;
  // Play: the visitor moves the cube. The solid (real) gripper holds it on a stiff, damped spring; the sampled twin
  // chases the real one on a looser spring that lags, overshoots and wobbles in proportion to what is left to fix,
  // and tightens to an exact copy as sent and merged fixes grow.  Positions are in scene units around the cube.
  const real={x:0,y:0,vx:0,vy:0}, twin={x:0,y:0,vx:0,vy:0};
  let goalX=0, goalY=0, holding=false, lastInput=0, holdFor=0, limitX=0, limitUp=0, limitDown=0, moved=0, lastX=null, lastY=null;
  let touchStart=null, letGoUntil=0;
  const clamp=(v,lo,hi)=>Math.min(hi,Math.max(lo,v));
  // Skip DOM writes whose value did not change (most transforms while the scene is idle).
  const put=(el,name,value)=>{
    const key='_g_'+name;
    if (el[key]!==value) {el[key]=value; el.setAttribute(name,value)}
  };
  function select(later) {
    let s=0, m=0;
    for (const benchmark of data) {
      s+=later ? Math.round(benchmark.n * .12) : benchmark.sent;
      m+=later ? Math.round(benchmark.n * .064) : benchmark.merged;
    }
    wantedSent=Math.sqrt(Math.min(1,s/Math.max(1,total)));
    wantedMerged=Math.sqrt(Math.min(1,m/Math.max(1,total)));
    const status=format(s)+(s===1?' fix':' fixes')+' sent upstream';
    byId('g-sent').textContent=status;
    byId('g-scope').textContent=count(total,'case')+' · '+count(data.length,'benchmark');
    panel.setAttribute('aria-label','A sampled robot gripper and its solid twin reach for the same brass cube. '
      +(later?'Later preview. ':'')+status+', '+format(m)+' merged across '+count(total,'case')+' in '+count(data.length,'benchmark')+'.');
    review?.querySelectorAll('[data-state]').forEach(b=>b.setAttribute('aria-pressed',String((b.dataset.state==='later')===later)));
    if (reduced.matches || !visible || document.hidden) settle();
    draw();
  }
  function settle() {
    sent=wantedSent; merged=wantedMerged; approach=1; px=0; py=0;
    Object.assign(real,{x:0,y:0,vx:0,vy:0}); Object.assign(twin,real);
  }
  function resize() {
    const rect=svg.getBoundingClientRect();
    width=rect.width; height=rect.height;
    if (!width || !height) return;
    svg.setAttribute('viewBox','0 0 '+width+' '+height);
    for (const id of ['g-backdrop','g-film','g-bottom']) {
      byId(id).setAttribute('width',width); byId(id).setAttribute('height',height);
    }
    // Keep the fingers and cube large enough to read. Wider frames reveal the elbows.
    scale=Math.max(width/1290,Math.min(height/405,.61+width/2850));
    // How far the cube may travel: the arms run about 839 (left) and 803 (right) units out from the cube, and their
    // ends must stay past the panel edges; the cube stays clear of the labels and the caption, and rises less than it
    // sinks because the real hand sits above it.
    const ox=width*.507, reach=Math.min(scale*839-ox, ox+scale*803-width);
    limitX=Math.max(0,Math.min(reach-36,width*.2))/scale;
    limitUp=height*.13/scale; limitDown=height*.2/scale;
    if (hint) {hint.style.left=fix(ox)+'px'; hint.style.top=fix(height*.433+scale*60)+'px'}
    draw();
  }
  function draw() {
    if (!width || !height) return;
    const still=reduced.matches, t=still?2:time;
    const breath=Math.sin(t*.61), sway=Math.sin(t*.29+.8);
    const alignment=.55*sent+.45*merged, loose=1-alignment;
    put(world,'transform','translate('+fix(width*.507+px*2.7)+' '+fix(height*.433+py*2.4)+') scale('+fix(scale)+')');
    const gap=(1-alignment)*(24+breath*4)+(1-approach)*54;
    // The twin may run ahead of the real hand only up to half its gap, eased, so it never passes through the cube.
    const cap=gap*.5, lead=twin.x-real.x, ahead=lead<=cap?lead:cap+6*Math.tanh((lead-cap)/6);
    const tilt=clamp(twin.y*.035,-4,4)+loose*clamp(twin.vy*.012,-6,6);
    put(left,'transform','translate('+fix(-13-gap+real.x+ahead)+' '+fix(4+gap*.31+sway*2+twin.y)+') rotate('+fix(-13.5+breath*1.5+tilt)+')');
    put(right,'transform','translate('+fix(16+breath*1.15+real.x)+' '+fix(-2+sway*1.5+real.y)+') rotate('+fix(-17.5+.7*breath-clamp(real.y*.035,-4,4))+') scale(-1 1)');
    put(glow,'transform','translate('+fix(real.x)+' '+fix(real.y)+')');
    put(cube,'transform','translate('+fix(real.x)+' '+fix(sway*1.7+real.y)+') rotate('+fix(-11+Math.sin(t*.52)*3+clamp(real.vx*.02,-8,8))+') scale(.85)');
    // Submitted fixes reveal the contact surface. Merges carry it up the wrist.
    const firstFix=Math.min(1,sent*Math.sqrt(Math.max(1,total)));
    const edge=fix(-28+firstFix*36+sent*225+merged*560);
    if (edge!==previousEdge) {
      front.setAttribute('x1',-edge-16); front.setAttribute('x2',-edge+22);
      weld.setAttribute('x1',-edge-17); weld.setAttribute('x2',-edge+13);
      contact.setAttribute('opacity',sent>0?1:0);
      previousEdge=edge;
    }
    put(dustLayer,'transform','translate('+fix(4*Math.sin(t*.17)-px*4)+' '+fix(3*Math.cos(t*.19)-py*3)+')');
    // The sampled streams feed the twin's fingertips, so they travel with it.
    const stream='translate('+fix(twin.x)+' '+fix(breath*3+twin.y)+')';
    put(trailGroup,'transform',stream);
    put(incoming,'transform',stream);
    travelers.forEach(({el,phase,speed})=>{
      const position=((t*speed-phase)%100)/100;
      put(el,'stroke-dashoffset',fix(-position*100));
      const endFade=Math.min(1,position*12,(1-position)*12);
      put(el,'opacity',fix(endFade*endFade*(3-2*endFade)));
    });
  }
  function spring(body,x,y,stiffness,damping,h) {
    body.vx+=(stiffness*stiffness*(x-body.x)-2*damping*stiffness*body.vx)*h;
    body.vy+=(stiffness*stiffness*(y-body.y)-2*damping*stiffness*body.vy)*h;
    body.x+=body.vx*h; body.y+=body.vy*h;
  }
  function tick(now) {
    frame=0;
    if (!visible || document.hidden || reduced.matches) return;
    const dt=previous===null?0:Math.min((now-previous)/1000,.064);
    previous=now; time+=dt;
    const ease=1-Math.exp(-4*dt);
    sent+=(wantedSent-sent)*ease; merged+=(wantedMerged-merged)*ease;
    // After a click or tap the twin opens quickly, then reaches in again at the first-view pace.
    approach+=now<letGoUntil ? -approach*(1-Math.exp(-9*dt)) : (1-approach)*(1-Math.exp(-1.45*dt));
    // A few idle seconds, or the pointer leaving, hands the cube back to its resting place.
    if (holding && performance.now()-lastInput>holdFor) {holding=false; aimX=0; aimY=0}
    px+=(aimX-px)*ease; py+=(aimY-py)*ease;
    const alignment=Math.min(1,.55*sent+.45*merged);
    const gx=holding?goalX:0, gy=holding?goalY:0;
    for (let rest=dt; rest>0; rest-=1/120) {
      const h=Math.min(1/120,rest);
      spring(real,gx,gy,11,1,h);
      spring(twin,real.x,real.y,11*(.3+.7*alignment),.32+.68*alignment,h);
    }
    draw();
    frame=requestAnimationFrame(tick);
  }
  function sync() {
    cancelAnimationFrame(frame); frame=0; previous=null;
    panel.classList.toggle('live',!reduced.matches);
    if (hint) hint.hidden=reduced.matches;
    if (reduced.matches) {holding=false; settle(); draw()}
    else if (visible && !document.hidden) frame=requestAnimationFrame(tick);
  }
  review?.addEventListener('click',e=>{
    const button=e.target.closest('button');
    if (!button) return;
    if (button.id==='g-replay') {
      time=0; approach=reduced.matches?1:0; previous=null; draw();
    } else select(button.dataset.state==='later');
  });
  function found() {hint?.classList.add('gone')}
  function follow(e) {
    const r=svg.getBoundingClientRect();
    aimX=(e.clientX-r.left)/r.width*2-1; aimY=(e.clientY-r.top)/r.height*2-1;
    // Soft limits: the cube sits under the pointer near the middle and eases to a stop toward the edges.
    const soft=(v,l)=>l>0?l*Math.tanh(v/l):0;
    goalX=soft((e.clientX-r.left-width*.507)/scale,limitX);
    const dy=(e.clientY-r.top-height*.433)/scale;
    goalY=soft(dy,dy<0?limitUp:limitDown);
    if (lastX!==null) moved+=Math.hypot(e.clientX-lastX,e.clientY-lastY);
    lastX=e.clientX; lastY=e.clientY;
    if (moved>40) found();
    holding=true; lastInput=performance.now();
  }
  // Mouse and pen: hovering moves the cube.  Touch: a sideways drag moves it (touch-action: pan-y leaves vertical
  // swipes to page scrolling, which cancels the pointer).  A click or tap makes the twin let go and reach again.
  panel.addEventListener('pointermove',e=>{
    if (reduced.matches) return;
    if (e.pointerType==='touch') {
      // Engage only on a mostly sideways drag, so the start of a scroll never tugs the cube.
      if (!touchStart) return;
      if (!touchStart.on) {
        const dx=Math.abs(e.clientX-touchStart.x), dy=Math.abs(e.clientY-touchStart.y);
        if (dx<8 || dx<dy) return;
        touchStart.on=true; lastX=null; holdFor=Infinity;
      }
    } else holdFor=3500;
    follow(e);
  });
  panel.addEventListener('pointerdown',e=>{
    if (e.pointerType==='touch') touchStart={x:e.clientX, y:e.clientY, on:false};
  });
  function letGo(e) {
    if (e.pointerType!=='touch') return;
    touchStart=null;
    if (holding) {holdFor=1200; lastInput=performance.now()}
  }
  panel.addEventListener('pointerup',letGo);
  panel.addEventListener('pointercancel',letGo);
  panel.addEventListener('pointerleave',e=>{
    if (e.pointerType!=='touch') {holding=false; aimX=0; aimY=0; lastX=null}
  });
  panel.addEventListener('click',()=>{
    if (reduced.matches) return;
    letGoUntil=performance.now()+350; found();
  });
  reduced.addEventListener('change',sync);
  document.addEventListener('visibilitychange',sync);
  if (hint && matchMedia('(pointer: coarse)').matches) hint.textContent='drag the cube';
  select(false); resize();
  // select() settles the pose while the figure is not yet visible; start from the open approach instead, so the
  // first view plays it (Replay's starting point).  Reduced motion keeps the settled still pose.
  if (!reduced.matches) {approach=0; sent=0; merged=0; draw();}
  panel.classList.toggle('live',!reduced.matches);
  if (hint) hint.hidden=reduced.matches;
  new ResizeObserver(resize).observe(svg);
  new IntersectionObserver(([entry])=>{
    visible=entry.isIntersecting;
    if (visible) hint?.classList.add('on');
    sync();
  }).observe(panel);
})();
