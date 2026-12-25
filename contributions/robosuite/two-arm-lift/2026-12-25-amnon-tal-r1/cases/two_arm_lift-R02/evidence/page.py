"""Builds explanation.html from the logged data: python3 page.py CASEDIR"""
import json, math, re, sys
C=sys.argv[1]; J=lambda f:json.load(open(f"{C}/evidence/{f}")); S=J("series.json"); Y=J("layout.json")
A,K=S["as_is"],S["corrected"]
css=open("pjl/explanation_template.html").read(); css=css[css.index("<style>"):css.index("</style>")+8]
css=css.replace("</style>",".pjl svg .cs { stroke: var(--ref); stroke-width: 2.5; fill: none; }\n.pjl svg .hot { stroke: var(--force); stroke-width: 2.5; fill: none; }\n.pjl svg .hd { fill: var(--force); stroke: none; }\n.pjl svg .arm { stroke: var(--fg); stroke-width: 5; fill: none; opacity: .55; stroke-linejoin: round; }\n</style>")
# ---- svg helpers
def ln(x1,y1,x2,y2,c="ax"): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{c}"/>'
def head(x,y,ang,c,s=10): 
    p=[(x,y)]+[(x-s*math.cos(ang)+k*s*.42*math.sin(ang),y-s*math.sin(ang)-k*s*.42*math.cos(ang)) for k in(1,-1)]
    return '<path d="M'+" L".join(f"{a:.1f},{b:.1f}" for a,b in p)+f' Z" class="{c} head"/>'
def arr(x1,y1,x2,y2,c):
    a=math.atan2(y2-y1,x2-x1); return ln(x1,y1,x2-8*math.cos(a),y2-8*math.sin(a),c)+head(x2,y2,a,c)
def dim(x1,y1,x2,y2):
    a=math.atan2(y2-y1,x2-x1); return ln(x1,y1,x2,y2,"dim")+head(x2,y2,a,"dim",8)+head(x1,y1,a+math.pi,"dim",8)
def tx(x,y,s,c="",a="start"):   # _x_ subscript
    s=re.sub(r"_([^_]+)_([^_]*)",r'<tspan dy="5" font-size="15">\1</tspan><tspan dy="-5">\2</tspan>',s).replace("◉",'<tspan class="meas">◉</tspan>')
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}"'+(f' class="{c}"' if c else "")+f'>{s}</text>'
def poly(P,c): return '<polygon points="'+" ".join(f"{a:.1f},{b:.1f}" for a,b in P)+f'" class="{c}"/>'
def pl(P,c): return '<polyline points="'+" ".join(f"{a:.1f},{b:.1f}" for a,b in P)+f'" class="{c}"/>'
def dot(x,y,r=4,c=None): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" '+(f'class="{c}"/>' if c else 'style="fill:var(--fg)"/>')
def svg(h,lab,b,c="inset"): return f'<svg viewBox="0 0 480 {h}" class="{c}" role="img" aria-label="{lab}" xmlns="http://www.w3.org/2000/svg">\n'+"\n".join(b)+"\n</svg>"
def arc(cx,cy,r,a0,a1,c,hd=True):  # degrees, ccw positive on screen
    p=lambda a:(cx+r*math.cos(math.radians(a)),cy-r*math.sin(math.radians(a)))
    n=[p(a0+(a1-a0)*i/24) for i in range(25)]; s=pl(n[:-1] if hd else n,c)
    if hd: q,w=n[-3],n[-1]; s+=head(*w,math.atan2(w[1]-q[1],w[0]-q[0]),c)
    return s
class Plot:
    def __init__(s,h,xr,yr,xt,yt,xl,yl,L=64,B=46):
        s.L,s.R,s.T,s.B=L,462,36,h-B; s.xr,s.yr,s.h=xr,yr,h; b=s.b=[ln(L,s.B,s.R,s.B),ln(L,s.T,L,s.B)]
        for t in xt: b+=[ln(s.X(t),s.B,s.X(t),s.B+5),tx(s.X(t),s.B+21,f"{t:g}","lab","middle")]
        for t in yt: b+=[ln(L-5,s.Y(t),L,s.Y(t)),tx(L-9,s.Y(t)+5,f"{t:g}".replace("-","−"),"lab","end")]
        b+=[tx(s.R,h-6,xl,"","end"),tx(6,20,yl)]
    def X(s,v): return s.L+(v-s.xr[0])/(s.xr[1]-s.xr[0])*(s.R-s.L)
    def Y(s,v): return s.B-(v-s.yr[0])/(s.yr[1]-s.yr[0])*(s.B-s.T)
    def line(s,x,y,c): s.b.append(pl([(s.X(a),s.Y(min(max(b,s.yr[0]),s.yr[1]))) for a,b in zip(x,y)],c))
    def svg(s,lab): return svg(s.h,lab,s.b,"plot")
# ---- math helpers
def m(t):
    """tiny notation -> MathML: tokens separated by spaces; a_b subscript; frac{..|..}; # = text number"""
    out="";i=0;toks=[]
    def item(k):
        if k.startswith("{") : return "<mrow>"+m(k[1:-1].replace("~"," "))+"</mrow>"
        if "_" in k and len(k)>1: a,b=k.split("_",1); return f"<msub>{item(a)}<m{'n' if b.isdigit() else 'i'}>{b}</m{'n' if b.isdigit() else 'i'}></msub>"
        if re.fullmatch(r"[\d.,]+",k): return f"<mn>{k}</mn>"
        if k==";": return '<mspace width="0.9em"/>'
        if k in "=+−×()≤≥<>|≈⇒⇔,/∈·⟂": return f"<mo{chr(32)+chr(115)+'tretchy="false"' if k in "()" else ""}>{k.replace('<','&lt;').replace('>','&gt;')}</mo>"
        if k.endswith("²"): return f"<msup>{item(k[:-1])}<mn>2</mn></msup>"
        if k.endswith("′"): return f"<msup>{item(k[:-1])}<mo>′</mo></msup>"
        return f"<mi>{k}</mi>"
    for k in re.findall(r"frac\[[^\]]*\]|\S+",t):
        if k.startswith("frac["): a,b=k[5:-1].split("::"); out+=f"<mfrac><mrow>{m(a)}</mrow><mrow>{m(b)}</mrow></mfrac>"
        else: out+=item(k)
    return out
def eq(rows,n,why,dr,num):
    rows=rows if isinstance(rows,list) else [rows]
    M=m(rows[0]) if len(rows)==1 else '<mtable columnalign="left" rowspacing="0.5em">'+"".join(f"<mtr><mtd>{m(r)}</mtd></mtr>" for r in rows)+"</mtable>"
    return f'<div class="eq"><math display="block">{M}</math><span class="n">({n})</span>\n<span class="why">{V(why)}</span>\n'+(f'<span class="dir">{V(dr)}</span>\n' if dr else "")+f'<span class="num">{V(num)}</span>\n</div>'
def V(s):   # $x_y$ -> italic with subscript
    def f(q):
        q=q.group(1); a,_,b=q.partition("_"); return f"<var>{a}</var>"+(f"<sub>{b}</sub>" if b else "")
    return re.sub(r"\$([^$]+)\$",f,s).replace("◉",'<span class="meas">◉</span>')
def steps(L): return '<details class="steps"><summary>Show every step</summary>\n<ol class="lines">\n'+"\n".join(f'<li>{V(a)} <span class="r">— {V(b)}</span></li>' for a,b in L)+"\n</ol></details>"
def bg(t,P): return f'<details class="bg"><summary>Background: {t}</summary>\n'+"\n".join(p if p.startswith("<") else f"<p>{V(p)}</p>" for p in P)+"\n</details>"
def step(i,claim,e,*d): return f'<div class="step" id="s{i}">\n<p class="claim">{V(f"Step {i}. "+claim)}</p>\n{e}\n'+"\n".join(d)+"\n</div>"
def table(H,R): return '<div class="scroll"><table>\n<thead><tr>'+"".join(f"<th>{V(h)}</th>" for h in H)+"</tr></thead>\n<tbody>\n"+"\n".join("<tr>"+"".join(f"<td>{V(str(c))}</td>" for c in r)+"</tr>" for r in R)+"\n</tbody></table></div>"
def fig(b,cap,i=""): return f'<figure{f" id={chr(34)}{i}{chr(34)}" if i else ""}>\n{b}\n<figcaption>{V(cap)}</figcaption>\n</figure>'
P=lambda s:f"<p>{V(s)}</p>"
# ---- Figure 1
u=Y["2.28"]; s1=250; X=lambda p:(240+p[1]*s1*1.28,172-p[0]*-s1*1.28)   # world y to the right, world x down the page
b=[tx(8,22,"(a) from above, 2.28 s, to scale","lab")]
b+=[poly([X((-.4,-.4)),X((-.4,.4)),X((.4,.4)),X((.4,-.4))],"ground"),tx(118,292,"table","lab")]
R=u["potR"]; pc=u["pot"]; q=lambda a,c:X((pc[0]+R[0]*a+R[1]*c,pc[1]+R[3]*a+R[4]*c))
b+=[poly([q(-.07,-.07),q(-.07,.07),q(.07,.07),q(.07,-.07)],"body")]
for r in(0,1):
    c=u[f"across{r}"]; h=u[f"bar{r}"]; a=(-c[1],c[0]); p=lambda i,j:X((h[0]+a[0]*i+c[0]*j,h[1]+a[1]*i+c[1]*j)); b+=[poly([p(-.055,-.01),p(.055,-.01),p(.055,.01),p(-.055,.01)],"pad")]
    b+=[pl([X(x) for x in u[f"arm{r}"]],"arm")]+[dot(*X(x),4,"hd") for x in u[f"tips{r}"]]
    z=X(u[f"base{r}"]); b+=[f'<circle cx="{z[0]:.1f}" cy="{z[1]:.1f}" r="{.08*s1*1.28:.1f}" class="body"/>',dot(*z)]
b+=[tx(62,220,"robot 1","lab","middle"),tx(418,220,"robot 2","lab","middle"),tx(247,181,"pot","lab","middle"),
    arr(30,282,68,282,"ax"),arr(30,282,30,314,"ax"),dot(30,282,3),tx(74,288,"y"),tx(12,316,"x"),tx(40,272,"z up","lab")]
Fa=svg(326,"Figure 1a: the scene from above",b)
# (b) side view base + shoulder ball, 1 mm = 0.9 units
k=.95; ox,oz=215,405; Z=lambda x,z:(ox+x*k,oz-z*k)
b=[tx(8,22,"(b) base joint from the side, to scale","lab"),ln(30,oz,450,oz,"ax"),
   poly([Z(-80,0),Z(80,0),Z(80,240),Z(-80,240)],"ground"),tx(ox-68,oz-14,"base,","lab"),tx(ox+8,oz-14,"fixed","lab"),
   f'<circle cx="{Z(80,310)[0]:.1f}" cy="{Z(80,310)[1]:.1f}" r="{70*k:.1f}" class="body"/>']
cx,cz=Z(80,310); px,pz=Z(80,240)
b[2:2]=[]; b+=[tx(cx+72,cz-22,"shoulder ball","lab"),dot(cx,cz,3),dot(px,pz,4.5),
   ln(ox,oz+8,ox,56,"guide"),arc(ox,44,22,200,-20,"v") if 0 else "",tx(ox-8,90,"axis z of joint 1","lab","end"),
   dim(48,oz,48,pz),ln(48,pz,ox-80*k,pz,"guide"),tx(56,300,"H = 240"),
   dim(432,oz,432,cz),ln(cx,cz,432,cz,"guide"),tx(425,270,"s = 310","","end"),
   dim(cx,cz,cx+70*k*math.cos(.6),cz+70*k*math.sin(.6)-0),tx(cx-54,cz+30,"r = 70"),
   dim(ox,cz-0,cx,cz) if 0 else dim(ox,68,cx,68),tx(ox-8,72,"ℓ = 80","","end"),ln(cx,68,cx,cz,"guide"),
   arr(px,pz-2,px,pz-0-42,"f") if 0 else "",tx(px+10,pz+24,"P: gap g = 0"),tx(px+10,pz+46,"computed g_c_ ◉"),tx(8,436,"lengths in mm","lab")]
Fb=svg(444,"Figure 1b: base cylinder and shoulder ball from the side",[x for x in b if x])
# (c) top view of the base at 0.960 s
ox,oy,k=190,190,1.55; b=[tx(8,22,"(c) base joint from above, 0.960 s","lab"),f'<circle cx="{ox}" cy="{oy}" r="{80*k:.0f}" class="ground"/>',dot(ox,oy,4)]
th=math.degrees(-A["q_1s"]*0-Y["0.96"]["turn0"]*-1)   # turn since the start, deg (negative = clockwise)
al=0; Px,Py=ox+80*k,oy
b+=[f'<circle cx="{Px}" cy="{Py}" r="{70*k:.0f}" class="ref" style="stroke:var(--fg);stroke-dasharray:none;stroke-width:1.5"/>',dot(Px,Py,4.5),
   dim(ox+5,oy,Px-6,Py),tx(ox+62,oy-8,"ℓ","","middle"),tx(Px+10,Py+22,"P"),
   arc(ox,oy,102,66,96,"dim"),tx(ox+8,oy-78,"+q"),arc(ox,oy,62,205,140,"v"),tx(ox-98,oy-54,"ω = 0.244 rad/s ◉","vt"),
   arr(Px,Py-4,Px,Py-130,"f"),tx(Px+12,Py-120,"T = 2029 N ◉","ft"),
   arc(ox,oy,34,250,110,"f"),tx(ox-98,oy+58,"τ = 12.7 N m ◉","ft"),
   arc(ox,oy,92,-125,-55,"f"),tx(ox,oy+146,"M = 162 N m ◉","ft","middle"),
   tx(240,362,"N = 2029 N ◉ at P, pointing out of the page","ft","middle"),
   ln(8,378,472,378,"guide"),tx(8,400,"Values of the contact at P inside the solver:","lab"),
   tx(16,426,"μ = 1","p"),tx(120,426,"b = 105.3 s⁻¹","p"),tx(270,426,"Δt = 0.002 s (one step)","p"),
   tx(16,454,"A = 1.07 × 10⁻³ kg⁻¹","p"),tx(236,454,"R_n_ = 2.98 × 10⁻⁶ kg⁻¹","p"),
   tx(16,482,"α_0_ = 1.38 rad/s²","vt"),tx(236,482,"R_t_ = 1.49 × 10⁻⁷ kg⁻¹","p"),
   tx(16,510,"I = 6.01 kg m² (about the axis z)","p"),tx(16,538,"p = 0.12 ◉ (share of time steps with contact)","p")]
Fc=svg(550,"Figure 1c: base joint from above with torques",b)
# (d) hand over bar, 3.4 units per mm
k=3.4; ox,oz=262,150; e=24.1; mid=ox-e*k; b=[tx(8,22,"(d) hand of robot 1 at the bar, 2.28 s, to scale","lab"),poly([(ox-10*k,oz),(ox+10*k,oz),(ox+10*k,oz+20*k),(ox-10*k,oz+20*k)],"pad"),tx(ox-29,oz+44,"bar","lab")]
for s_ in(-1,1): 
    x0=mid+s_*30*k; b+=[poly([(x0,62),(x0+s_*8*k,62),(x0+s_*8*k,oz),(x0,oz)],"body")]
b+=[poly([(mid-40*k,40),(mid+40*k,40),(mid+40*k,64),(mid-40*k,64)],"body"),tx(mid,57,"hand","lab","middle"),
   ln(mid,64,mid,oz+100,"guide"),ln(ox,oz-30,ox,oz+100,"guide"),dim(mid,oz+92,ox,oz+92),tx((mid+ox)/2,oz+114,"e = 24.1 mm ◉","","middle"),
   dim(mid-30*k,oz-14,mid,oz-14),tx(mid-15*k,oz-22,"h = 30 mm","","middle"),dim(ox,oz+76,ox+10*k,oz+76) ,tx(ox+10*k+8,oz+82,"w = 10 mm"),
   tx(ox+54,oz-40,"finger lands","ft"),tx(ox+54,oz-20,"on the bar","ft")]
Fd=svg(276,"Figure 1d: fingers and bar",b)
cap1="""Figure 1. The scene map, seed 2, as is (a seed is the number of a random start; each of the 10 seeds gives another pose of the pot and arms). <b>(a)</b> Two Sawyer arms (thick lines through their joints) reach for the two handle bars (grey) of a pot; red dots: finger tips; circles: the fixed bases. World axes $x$, $y$, $z$ ($z$ up); to scale, the side of the square table is 0.8 m. <b>(b)</b> The simulator's collision shapes at the base joint of robot 1: a cylinder of height $H$ fixed to the pedestal, and a ball of radius $r$ that belongs to the turning shoulder, its centre at height $s$ and at distance ℓ from the axis; $g$ is the exact gap between them at $P$ and $g_c$ the gap the program computes. <b>(c)</b> The same from above at the hardest contact of the reach, not to scale in force: the shoulder turns clockwise, opposite to +<var>q</var>, at speed <var>ω</var>, so $P$ moves down the page and the friction $T$ points up; the motor torque <var>τ</var> and the acceleration <var>α</var><sub>0</sub> it would have without the contact act the same way (<var>α</var><sub>0</sub> is the motor torque less 4.4 N m of air drag, divided by $I$: 8.3/6.01 = 1.38 rad/s² [E10]); the contact gives this friction force $T$ on the ball, hence a braking torque $M$, and a normal force $N$ straight up, which in this view points at the reader. The arrows give directions and the labels magnitudes, so <var>ω</var> is a speed, the size of d<var>q</var>/d<var>t</var> without its sign; <var>ω</var>, <var>τ</var>, <var>α</var><sub>0</sub> count positive along the motion and $T$, $M$ against it. +<var>q</var> marks the positive sense of the angle turned. Listed below the line, for the solver (the part of MuJoCo that computes the contact forces): the friction coefficient <var>μ</var>, the inertia $I$ of the arm about the axis and the solver values explained in section 5. <b>(d)</b> Seen along the bar: half opening $h$ of the fingers, half width $w$ of the bar, and the miss $e$, the sideways distance between the middle of the hand and the middle of the bar. Red: forces and torques; green: motion; purple: parameters; ◉: read from the log [E1, E2, E4]."""
N=[("$x$, $y$, $z$","world axes, $z$ up; $z$ is also the direction of the axis of joint 1","–","–","(a), (b)","[E1]"),
("$P$","point where ball and cylinder are nearest","–","–","(b), (c)","[E1]"),
("ℓ","distance of $P$ from the axis","mm","80","(b), (c)","[E7], [S2]"),
("$H$, $s$, $r$","height of the cylinder; height of the ball's centre; radius of the ball","mm","240, 310, 70","(b)","[E7], [S2]"),
("$g$","exact gap between ball and cylinder","m","0","(b)","eq. (1)"),
("$g_c$","the same gap as the program computes it, with rounding error","m","−1.7 × 10<sup>−16</sup> or ≥ 0 ◉","(b)","[E2]"),
("<var>q</var>","angle turned by joint 1 since the start; positive counter-clockwise from above","rad","−0.113 at 0.960 s ◉","(c)","[E1]"),
("<var>ω</var>, <var>ω</var>′","turning speed of joint 1 (size of d<var>q</var>/d<var>t</var>), before and after one step","rad/s","0.244, 0.193 ◉","(c); eq. (5)","[E2]"),
("<var>α</var>, <var>α</var><sub>0</sub>","acceleration of joint 1, positive along the motion, so a negative value slows the joint: actual; without the contact","rad/s²","−25.6; 1.38 at 0.960 s, different in every step","eq. (2); (c)","[E2]"),
("<var>τ</var>","motor torque on joint 1","N m","12.7 ◉; limit 80","(c)","[E2], [S2]"),
("$I$","inertia that joint 1 has to turn (arm and motor)","kg m²","6.01 in the lift, eqs. (4), (5); 6.2 when all other joints are held, in the test of eqs. (2), (6), (7)","(c)","[E2], [E5]"),
("$N$, $T$","normal and friction force at $P$ on the ball","N","2029, 2029 ◉","(c)","[E2]"),
("$M$","braking torque of the contact, ℓ$T$","N m","162 ◉","(c)","[E2]"),
("<var>μ</var>","friction coefficient at $P$","1","1","(c), list","[E7]"),
("$A$, $a_d$","inverse inertia the friction force acts on; slip acceleration the friction has to undo","kg<sup>−1</sup>, m/s²","1.07 × 10<sup>−3</sup>; 2.17","(c), list; eq. (4)","[E2]"),
("$R_n$, $R_t$","solver softness for $N$ and for $T$: how much a large force is penalised","kg<sup>−1</sup>","2.98 × 10<sup>−6</sup>, 1.49 × 10<sup>−7</sup>","(c), list","[E2], [S6]"),
("<var>b</var>","damping rate the solver gives to slip","s<sup>−1</sup>","105.3","(c), list","[S5], [E2]"),
("Δ<var>t</var>","time step","s","0.002","(c), list","[E2]"),
("<var>t</var>","time in the run","s","–","plot axes","[E1]"),
("<var>p</var>","share of time steps in which the pair touches","1","0.12 in the lift; 0.109 in the test of Figure 7, 0.102 in the same test without air; 1 in other scenes ◉","(c), list","[E2], [E5], [E10]"),
("<var>ω</var><sub>∞</sub>","steady speed under a constant motor torque","rad/s","1.0 predicted; 1.08 without air","eq. (7)","eq. (7)"),
("$h$, $w$","half opening of the fingers; half width of the bar","mm","30, 10","(d)","[E1]"),
("$e$","miss: distance between the middle of the hand and the middle of the bar","mm","24.1 ◉","(d)","[E3]")]
notation='<div class="scroll"><table>\n<thead><tr><th>Symbol</th><th>Meaning</th><th>Unit</th><th>Value in this scene</th><th>Where in Figure 1</th><th>Source</th></tr></thead>\n<tbody>\n'+"\n".join('<tr><td class="sym">'+"</td><td>".join(V(c) for c in r)+"</td></tr>" for r in N)+"\n</tbody></table></div>"
# ---- plots
p=Plot(320,(0,1.6),(-.36,.02),(0,.4,.8,1.2,1.6),(0,-.1,-.2,-.3),"t (s)","q (rad)")
i=[n for n,t in enumerate(A["t"]) if t<=1.6]; p.line([A["t"][n] for n in i],[A["q"][n] for n in i],"hot"); p.line([K["t"][n] for n in i],[K["q"][n] for n in i],"cs")
p.b+=[tx(p.X(1.16),p.Y(-.105),"as is ◉","ft"),tx(p.X(.52),p.Y(-.27),"corrected ◉","rt","end")]; P3=p.svg("joint 1 angle against time")
p=Plot(320,(0,10.6),(0,60),(0,2,4,6,8,10),(0,20,40,60),"t (s)","e (mm)")
n=[i for i,t in enumerate(A["t2"]) if t<=10.6 and abs(A["miss"][i])<=60]; p.line([A["t2"][i] for i in n],[abs(A["miss"][i]) for i in n],"hot"); p.b.append(ln(p.X(0),p.Y(20),p.X(10.6),p.Y(20),"ref")); n=[i for i,t in enumerate(K["t2"]) if t<=10.6 and abs(K["miss"][i])<=60]; p.line([K["t2"][i] for i in n],[abs(K["miss"][i]) for i in n],"cs")
p.b+=[tx(p.X(4),p.Y(26),"as is ◉: on top of the bar","ft"),tx(p.X(3.2),p.Y(3.5),"corrected ◉: bar between the fingers","rt"),tx(p.X(3.2),p.Y(13),"limit h − w = 20")]; P4=p.svg("miss against time")
# physics: circle path
b=[tx(8,22,"side view of the ball's path as joint 1 turns","lab"),poly([(120,130),(320,130),(320,230),(120,230)],"ground"),tx(136,214,"base","lab"),ln(220,40,220,236,"guide"),tx(228,214,"axis z","lab")]
for f_,st in((0,""),(50,"opacity:.45"),(100,"opacity:.45"),(180,"opacity:.45")):
    x=220+100*math.cos(math.radians(f_)); b.append(f'<circle cx="{x:.1f}" cy="82" r="48" class="body" style="fill:none;{st}"/>')
b+=[ln(120,82,320,82,"v"),head(330,82,0,"v"),dim(410,130,410,82),ln(320,130,420,130,"guide"),ln(320,82,420,82,"guide"),tx(402,112,"r","","end"),tx(376,170,"s = H + r,"),tx(376,192,"constant")]
b=[x for x in b]; P5=svg(244,"the ball's centre stays at the same height while the joint turns",b,"plot")
p=Plot(330,(0,.25),(0,180),(0,.05,.1,.15,.2,.25),(0,50,100,150),"ω (rad/s)","M (N m)")
p.b.append(ln(p.X(0),p.Y(0),p.X(.25),p.Y(6.01*105.26*.25),"pl")); p.b+=[f'<circle cx="{p.X(a):.1f}" cy="{p.Y(c):.1f}" r="3" class="vd"/>' for a,c in A["pts"]]
p.b+=[tx(p.X(.125),p.Y(118),"M = I b ω","p","end"),tx(p.X(.17),p.Y(60),"logged steps ◉","vt")]; P6=p.svg("contact torque against speed")
def traj(f): 
    r=[tuple(map(float,l.split(",")[::1])) for l in open(f"{C}/evidence/torque/{f}").read().split("\n")[1:] if l]; return r
p=Plot(330,(0,4),(0,2.4),(0,1,2,3,4),(0,.5,1,1.5,2),"t (s)","ω (rad/s), motor at 80 N m")
ta=traj("TwoArmLift_opposed_as_is_0.traj.csv"); tl=traj("Lift_as_is_0.traj.csv"); tc=traj("TwoArmLift_opposed_corrected_0.traj.csv")
for d,c,z in((ta,"hot",5),(tl,"pl",20),(tc,"cs",10)): dd=[x for x in d if x[0]<=4][::z]; p.line([x[0] for x in dd],[x[2] for x in dd],c)
p.b+=[ln(p.X(0),p.Y(1.48),p.X(4),p.Y(1.48),"ref"),tx(p.X(4),p.Y(1.54),"real robot, fast setting: 1.48","rt","end"),tx(p.X(1.0),p.Y(2.3),"corrected ◉","rt"),tx(p.X(4),p.Y(1.86),"as is, this scene ◉","ft","end"),tx(p.X(4),p.Y(.07),"as is, one-arm scene ◉: 0.0004","p","end")]; P7=p.svg("speed under full motor torque")
md=lambda f:[[c.strip() for c in l.strip().strip("|").split("|")] for l in open(f"{C}/evidence/{f}").read().split("\n") if l.startswith("|")][2:]
tq=[r for r in md("torque/table.md") if r[0]=="as is"]; tcq={(r[1],r[2]):r for r in md("torque/table.md") if r[0]=="corrected"}
nm={"TwoArmLift:opposed":"two arms facing (this scene)","TwoArmLift:parallel":"two arms side by side","Lift":"one arm, lift a cube","Stack":"one arm, stack cubes","Door":"one arm, open a door","NutAssembly":"one arm, nut on a peg"}
T7=table(["robosuite scene","robot","share <var>p</var>, as is","top speed as is, rad/s","top speed corrected, rad/s"],[(nm[r[1]],int(r[2])+1,f"{float(r[5]):.2g}",f"{float(r[6]):.2g}",f"{float(tcq[r[1],r[2]][6]):.3g}") for r in sorted(tq,key=lambda r:list(nm).index(r[1]))])
ms=md("miss.md"); mf=lambda x:float(x.split("(")[0]); D={(r[0],r[1]):r for r in ms}
H={(r[0],r[1]):r for r in md("hands.md")}; end=lambda s,v:"lifted" if int(D[s,v][2]) else ("fails: on the table" if float(H[s,v][3])<1 else f"fails: tipped {float(H[s,v][4]):.0f}°")
T8=table(["seed","as is: larger miss $e$ of the two hands, mm","as is","corrected: larger miss, mm","corrected"],[(s,f"{max(mf(D[str(s),'as is'][4]),mf(D[str(s),'as is'][5])):.1f}",end(str(s),'as is'),f"{max(mf(D[str(s),'corrected'][4]),mf(D[str(s),'corrected'][5])):.1f}",end(str(s),'corrected')) for s in range(10)])
sec=lambda i,h,*b:f'<section id="{i}"><h2>{h}</h2>\n'+"\n".join(b)+"\n</section>"
page=[]
page.append(V("""<h1>The simulated Sawyer robot's shoulder scrapes on its own base, so its hands miss the pot they should lift</h1>
<p class="lede">In the simulator (robosuite, which computes its physics with the engine MuJoCo), two collision shapes at the robot's base joint touch with a gap of exactly zero, and friction there brakes the joint with up to 162 N m, twice the motor's 80 N m limit; in the real robot nothing rubs there, and the files of its maker, Rethink Robotics, say that this pair must not be tested for collision [S1]. Of 10 lifts from different starts, 5 succeed as is and 9 succeed when this one false contact is switched off, and no success is lost; a lift succeeds if at the end of the run the pot is more than 100 mm above the table and tilted by less than 30 degrees.</p>
<p class="lede"><small>two_arm_lift-R02 · robosuite 1.5.2 (commit 5ce6643f) · MuJoCo 3.9.0 · seed 2 · demo correction</small></p>"""))
page.append(sec("map","1. The scene",fig("\n".join((Fa,Fb,Fc,Fd)),cap1,"fig1"),P("Joints, robots and steps are numbered from 1; joint 1 and robot 1 are joint 0 and robot 0 in the code."),notation))
page.append(sec("roadmap","2. The argument in six steps",'<figure class="roadmap"><ol>\n'+"\n".join(f'<li>{V(a)} <a href="#{l}">{n}</a></li>' for a,l,n in(
("As is, the base joint turns less than half as far in the first second, both hands arrive more than 20 mm off, and in the run shown the pot stays on the table.","see","§3"),
("In the real robot nothing presses the shoulder on the base while it turns, so there is nothing to scrape.","physics","§4"),
("In the simulator the two shapes have a gap of exactly zero, so rounding error decides in which time steps they “touch”.","algorithm","§5"),
("In each touching step the solver creates a friction force as large as needed to stop the slip, and it brakes the joint.","algorithm","§5"),
("Averaged over the steps, that brake keeps the joint, even at full motor torque, below the real robot's fast setting; in other scenes it locks the joint completely.","gap","§6"),
("Excluding this one pair from collision removes the brake, and nothing else.","fix","§8")))+"\n</ol>\n<figcaption>Figure 2. The argument. Each box names the section that proves it.</figcaption></figure>"))
page.append(sec("see","3. What is observed",
'<figure>\n<video src="evidence/key.mp4" poster="evidence/key_poster.png" controls muted loop playsinline preload="metadata"></video>\n<figcaption>'+V("Video 1. The same start, seed 2, and the same controller, from the front camera: left as is, right corrected. Run time is the clock stamped in the picture. The video starts at run time 1 s, ends at 11 s and plays in real time, so run time = video time + 1 s; the still is run time 5 s. Watch the fingers at the green and blue handles from 1.3 s into the video (run time 2.3 s): on the left one finger of each hand stands on top of the bar, on the right the bar is between the fingers. The camera follows the pot, so a lifted pot stays in the middle of the picture and the table drops away below it: this is what happens on the right from 3 s into the video (run time 4 s). On the left the pot and the table do not move; at 9 s (run time 10 s) the hands go up empty. Final pot height: 0 mm on the left, 196 mm on the right [E3].")+"</figcaption>\n</figure>",
fig(P3,"Figure 3. Angle <var>q</var> of joint 1 of robot 1 during the reach; negative is clockwise. After 1.0 s it has turned 0.121 rad as is (red) and 0.272 rad corrected (blue) [E1]."),
fig(P4,"Figure 4. The miss $e$ of robot 1's hand. Below 20 mm (dashed) both fingers clear the bar, eq. (8). As is, the finger tips come down to the height of the bar at 2.28 s (height from the same log, not plotted) with $e$ = 24.1 mm (before that, at 1.4–2.1 s, the hand is still well above the bar, so a small $e$ there does not put the bar between the fingers) and stays on top of it until the controller gives up at 7.9 s [E1, E3]."),
P("The controller is the program that watches the hands and the pot and commands the motors. It is the same in both runs, and so is the start; only the contact at $P$ differs.")))
page.append(sec("physics","4. What the real system does",
fig(P5,"Figure 5. The simulator's ball at four angles of joint 1, from the side, not to scale. Its centre moves on a horizontal circle around the axis, which looks like a straight line from the side (green), so its lowest point keeps the same height."),
step(1,"The simulator's two stand-in shapes exactly touch, and turning the joint never changes that.",eq(["g = s − r − H = 0","frac[d g::d q] = 0"],1,"Heights read from Figure 1(b). The second line is read from Figure 5: the axis is vertical, so $s$ does not depend on <var>q</var>.","Follows for every angle of joint 1: the two shapes can neither approach nor separate. This is a statement about the simulator's shapes, not about the real parts.","Here: 310 mm − 70 mm − 240 mm = 0 mm [E7]. The numbers are Rethink's own: robosuite copied them from the maker's robot description [S2]."),
steps([("Height of the ball's lowest point: $s$ − $r$ = 310 − 70 = 240 mm.","Figure 1(b)"),("Height of the cylinder's top: $H$ = 240 mm.","Figure 1(b)"),("$g$ is the difference: 240 − 240 = 0 mm.","subtract"),("$s$, $r$, $H$ are constants, so d$g$/d<var>q</var> = 0.","differentiate a constant")])),
step(2,"In the real robot the motor torque only accelerates the arm.",eq("α = frac[τ::I]",2,"Newton's second law for rotation about the axis in Figure 1(c). There is no term for shoulder rubbing on base: in the real robot the two parts are joined by a bearing, which carries the arm, and the maker lists the pair as “Adjacent”, not to be tested for collision [S1].","Assumed: the bearing's own friction is small beside the motor's 80 N m. No measured value is published; the maker's model for another simulator, Gazebo, uses 5 N m plus 10 N m per rad/s [S2], 20 N m at 1.48 rad/s (see section 9). Air drag is left out too: on the model's arm links of realistic size it is below 0.2 N m even at 2.24 rad/s [E10].","Here: 80 N m / 6.2 kg m² = 12.9 rad/s², so 1.48 rad/s, the maker's fastest planning speed for this joint [S7], takes 0.11 s: the motor is strong enough to bring the real joint to working speed almost at once. Units: N m / (kg m²) = s<sup>−2</sup>."),
steps([("Sum of torques about the axis = $I$<var>α</var>.","Newton's second law"),("Only <var>τ</var> acts, because gravity is parallel to the vertical axis and has no torque about it.","Figure 1(b)"),("<var>α</var> = <var>τ</var>/$I$.","divide by $I$"),("1.48 rad/s ÷ 12.9 rad/s² = 0.11 s.","constant acceleration from rest")]),
bg("collision shapes and the parts of a joint",["A simulator does not test the robot's detailed surfaces for contact. It uses simple stand-ins: here a cylinder for the base and a ball for the shoulder. The stand-ins need not fit together the way the real parts do. At a joint, neighbouring stand-ins often touch or overlap although the real parts are separated by a bearing.","For this reason robot makers publish, next to the shapes, a list of pairs that must not be tested. Sawyer's list names the base and the shoulder with the reason “Adjacent” [S1]. The shapes without the list are an incomplete description."]))))
page.append(sec("algorithm","5. What the simulator computes",
'<figure><pre>&lt;body name="right_arm_base_link"&gt;\n  &lt;geom type="cylinder"\n        pos="0 0 0.12" size="0.08 0.12"/&gt;\n  &lt;body name="right_l0" pos="0 0 0.08"&gt;\n    &lt;joint name="right_j0" axis="0 0 1"/&gt;\n    &lt;geom type="sphere"\n          pos="0.08 0 0.23" size="0.07"/&gt;</pre>\n<figcaption>'+V("Listing 1. The two shapes in robosuite's Sawyer model (sawyer/robot.xml, lines 135–146, other attributes left out) [E7]. Lengths are in metres; a cylinder's size is its radius and half its height, so $H$ = 2 × 0.12 m; a position is relative to the enclosing part, so $s$ = 0.08 + 0.23 = 0.31 m. The file has no list of excluded pairs. robosuite's Baxter, Spot and GR1 models do have one.")+"</figcaption></figure>",
P("MuJoCo normally ignores contacts between a part and the part it is mounted on, “to avoid permanent contacts within bodies and joints” [S3]. It makes one exception: when the lower part is fixed to the world, as this base is."),
step(3,"With a gap of zero, rounding error decides whether the shapes touch.",eq("touch ; ⇔ ; g_c < 0",3,"The collision test creates a contact exactly when the computed gap $g_c$ is negative. The exact gap $g$ is 0 by (1), so $g_c$ holds nothing but the rounding error of the computed heights.","Holds in both directions: a negative $g_c$ always creates a contact, and there is no contact otherwise. Separately: no contact, no force at $P$. Whether a step touches says nothing about the robot; it depends on the last digit of the arithmetic.","Here: in every touching step the logged $g_c$ is −1.7 × 10<sup>−16</sup> m, a millionth of an atom's diameter. That happens in 144 of the first 1200 steps, <var>p</var> = 0.12 [E2]."),
bg("rounding error",["A computer stores a number with about 16 significant digits. Heights near 1 m are therefore known to about 10<sup>−16</sup> m, and a difference that should be exactly 0 can come out slightly negative, here −1.7 × 10<sup>−16</sup>, or not. Which one appears changes with the angle of the joint and with where the robot stands, in a pattern that looks random."])),
step(4,"In a touching step, the solver chooses the friction that would undo the slip, and invents the normal force that this friction needs.",eq(["T = frac[a_d::A + R_t + R_n] ≈ frac[a_d::A] , ; N = T","a_d = ℓ ( α_0 + b ω ) , ; A = frac[ℓ²::I]"],4,"MuJoCo picks the forces that minimise ½($A$ + $R_t$)$T$² + ½$R_n$$N$² − $a_d$$T$ with $T$ ≤ <var>μ</var>$N$, <var>μ</var> = 1 [S4]. In words: $T$ is the force that removes the unwanted slip acceleration $a_d$ from a body of inverse inertia $A$. All terms act at $P$ in Figure 1(c).","Assumed: the pair touches. A real friction force needs a normal force first; here $N$ is whatever $T$ requires, at almost no cost, because $R_n$ is about 360 times smaller than $A$.","Here: $a_d$ = 0.08 m × (1.38 + 105.3 × 0.2444) rad/s² = 2.17 m/s²; $T$ = 2.17/(1.07 × 10<sup>−3</sup>) = 2030 N; logged $T$ = $N$ = 2029 N, ten times the weight of the whole moving arm in the model (19.0 kg × 9.81 m/s² = 187 N), although nothing presses there. Over all touching steps the formula gives 1.00 times the logged force (median) [E2]. Units: m s<sup>−2</sup>/kg<sup>−1</sup> = N."),
steps([("The general rule [S4]: minimise ½<b>f</b>·(<b>A</b> + <b>R</b>)<b>f</b> + <b>f</b>·(<b>a</b><sub>u</sub> − <b>a</b><sub>ref</sub>), where <b>f</b> lists the contact forces, <b>a</b><sub>u</sub> the accelerations without them and <b>a</b><sub>ref</sub> the accelerations the solver aims at.","the source's definition"),
("Normal direction: turning does not change the gap, eq. (1), so $N$ cannot accelerate the joint: its inverse inertia is 0, and because the shapes neither overlap nor approach each other, the solver has nothing to correct: its aim is 0. Only ½$R_n$$N$² is left.","eq. (1)"),
("Friction direction: a force $T$ at distance ℓ gives the torque ℓ$T$, the angular acceleration ℓ$T$/$I$ and the acceleration ℓ²$T$/$I$ at $P$. So $A$ = ℓ²/$I$ = 0.0064/6.01 = 1.07 × 10<sup>−3</sup> kg<sup>−1</sup>.","torque and Newton's second law; other joints free to move"),
("Without friction $P$ accelerates by ℓ<var>α</var><sub>0</sub>. The aim for a friction direction is pure damping, −<var>b</var> × slip speed = −<var>b</var>ℓ<var>ω</var> [S4]. The difference is $a_d$ = ℓ(<var>α</var><sub>0</sub> + <var>bω</var>).","the source; <var>α</var><sub>0</sub> and <var>ω</var> point the same way here"),
("$N$ only costs, so it takes its smallest allowed value, $N$ = $T$/<var>μ</var> = $T$.","minimum over $N$, <var>μ</var> = 1"),
("What is left is ½($A$ + $R_t$ + $R_n$)$T$² − $a_d$$T$. Its derivative is zero at $T$ = $a_d$/($A$ + $R_t$ + $R_n$).","minimum of a parabola"),
("$R_t$ = $R_n$/20: MuJoCo makes friction stiffer than the normal force by a chosen ratio (its option impratio) [S6], which robosuite sets to 20; both are below 0.3 % of $A$ and can be left out.","numbers in Figure 1(c)"),
("<var>b</var> = 2/(0.95 × 0.02 s) = 105.3 s<sup>−1</sup>. The 0.02 s is the contact's time constant, the time in which the solver tries to remove an error; the 0.95 is its largest strength (1 would be perfectly hard). Both are MuJoCo's default values.","rule from [S5]; values from the logged contact [E2]")]),
bg("how MuJoCo computes contact forces",["Many simulators find contact forces by solving a small optimisation problem in every time step. The unknowns are the forces. The function to minimise rewards forces that bring the contact close to a desired motion (no overlap, no slip) and adds a small penalty on large forces, the softness $R_n$ and $R_t$, so that there is always exactly one answer.","Coulomb's law enters as a limit: friction at most <var>μ</var> times normal force. In a normal situation, such as a box on a table, the weight fixes $N$, and that limits $T$. At $P$ nothing fixes $N$: raising it moves nothing, because the ball can neither sink in nor lift off. The optimiser is free to raise $N$ until the limit no longer matters."])),
step(5,"One touching step cancels the motor's push and removes a fifth of the joint's speed.",eq(["M = ℓ T = I ( α_0 + b ω )","α = α_0 − frac[M::I] = − b ω","ω′ = ( 1 − b Δt ) ω"],5,"Eq. (4) times ℓ, with $A$ = ℓ²/$I$; then Newton's second law for rotation; then one time step of length Δ<var>t</var>.","Holds for every touching step, whatever the motor does: <var>α</var><sub>0</sub> cancels.","Here: $M$ = 6.01 × (1.38 + 25.7) = 163 N m, logged 162; <var>ω</var>′/<var>ω</var> = 1 − 105.3 × 0.002 = 0.789, logged 0.193/0.244 = 0.790 [E2]. Units: kg m² s<sup>−2</sup> = N m."),
steps([("$M$ = ℓ$T$ = ℓ$a_d$/$A$ = ℓ · ℓ(<var>α</var><sub>0</sub> + <var>bω</var>) · $I$/ℓ².","insert (4)"),("ℓ² cancels: $M$ = $I$(<var>α</var><sub>0</sub> + <var>bω</var>).","cancel"),("<var>α</var> = <var>α</var><sub>0</sub> − $M$/$I$ = <var>α</var><sub>0</sub> − <var>α</var><sub>0</sub> − <var>bω</var> = −<var>bω</var>.","$M$ opposes the motion"),("<var>ω</var>′ = <var>ω</var> + <var>α</var>Δ<var>t</var> = (1 − <var>b</var>Δ<var>t</var>)<var>ω</var>.","one time step")])),
fig(P6,"Figure 6. Braking torque $M$ against speed <var>ω</var> for the 144 touching steps of robot 1 before 2.4 s, as is [E1]. Purple: eq. (5) with <var>α</var><sub>0</sub> = 0. The points lie above the line by the remaining term $I$<var>α</var><sub>0</sub>, the push of the arm's motors, which varies. The contact is a brake whose torque grows with speed.")))
page.append(sec("gap","6. Where they part ways",
fig(P7,"Figure 7. A test without any controller: the motor of joint 1 gives a constant 80 N m, its limit, and every other joint is held [E5]. Red: this scene, as is; the speed drops each time the shapes touch. Purple, along the axis: robosuite's one-arm lifting scene, as is. Blue: this scene, corrected; it levels off at 2.24 rad/s because of the model's air drag, a separate error that is in both versions (step 6, section 9), and it ends when the joint has turned 6 rad. Dashed: the real robot's fastest planning speed [S7]."),
step(6,"Averaged over many steps, the false contact is a strong brake on the joint.",eq("α = ( 1 − p ) frac[τ::I] − p b ω",6,"A share 1 − <var>p</var> of the steps follows eq. (2) and a share <var>p</var> follows eq. (5).","Assumed: touching steps are spread evenly. With <var>p</var> = 0 this is eq. (2), the joint without the false contact. Left out here and in (2), (7) and (9): the model's resistance in the joint's bearing, which is 0.1 N m per rad/s of damping (not the solver's <var>b</var>) plus a constant 0.1 N m of dry friction, and its air drag. The drag is about 1 N m at 0.24 rad/s when only this joint turns, 4.4 N m at the hardest contact of the lift and at most 12.4 N m in the whole reach, small beside the 162 N m brake; but it grows with <var>ω</var>² and reaches 79.7 N m at 2.24 rad/s, where it stops the blue curve [E10].","Here, for Figure 7: <var>p</var> = 0.109, so <var>p b</var> = 11.4 s<sup>−1</sup>: without the motor the joint would lose 63 % of its speed in 0.09 s [E5]."),
steps([("In 1 − <var>p</var> of the steps <var>α</var> = <var>τ</var>/$I$.","eq. (2)"),("In <var>p</var> of the steps <var>α</var> = −<var>bω</var>.","eq. (5)"),("Mean = (1 − <var>p</var>)<var>τ</var>/$I$ − <var>p b ω</var>.","weighted mean"),("With <var>τ</var> = 0 the speed falls as exp(−<var>p b t</var>); 1/(<var>p b</var>) = 1/11.4 s = 0.088 s, and 1 − 1/e = 63 %.","solution of d<var>ω</var>/d<var>t</var> = −<var>p b ω</var>")])),
step(7,"Even at full motor torque the simulated joint, as is, stays slower than the real one, and it stops completely if the shapes touch in every step.",eq("ω_∞ = frac[( 1 − p ) τ::p b I]",7,"Eq. (6) with <var>α</var> = 0.","Follows from (6). For <var>p</var> = 1 it gives 0: the joint is locked.","Here: 0.891 × 80 / (0.109 × 105.3 × 6.2) = 1.0 rad/s; logged mean 0.90 rad/s. The difference is mostly the air drag left out of (6), which uses up part of the motor's torque: with it the same balance gives 0.86 rad/s, and in a test without air (<var>p</var> = 0.102) eq. (7) gives 1.08 and the logged mean is 1.10 rad/s [E10]. The real robot's fast setting is 1.48 rad/s [S7]. For <var>p</var> = 1, logged: 0.0004 rad/s [E5]. Units: N m / (s<sup>−1</sup> kg m²) = s<sup>−1</sup>."),
steps([("0 = (1 − <var>p</var>)<var>τ</var>/$I$ − <var>p b ω</var><sub>∞</sub>.","steady speed"),("<var>ω</var><sub>∞</sub> = (1 − <var>p</var>)<var>τ</var>/(<var>p b I</var>).","solve"),("71.3/71.2 = 1.0 rad/s.","arithmetic"),("With air drag: the drag torque is <var>c ω</var>², with <var>c</var> = 79.7/2.24² = 15.9 N m per (rad/s)² (a helper used only here). It is subtracted from <var>τ</var> in the steps without contact; in a touching step the solver cancels it with the rest of <var>α</var><sub>0</sub>, eq. (5).","measured drag at 2.24 rad/s [E10]"),("0 = (1 − <var>p</var>)(<var>τ</var> − <var>c ω</var>²) − <var>p b I ω</var>, that is 14.2 <var>ω</var>² + 71.2 <var>ω</var> − 71.3 = 0, so <var>ω</var> = 0.86 rad/s.","positive root of the quadratic")])),
fig(T7,"Table 1. The same test in six robosuite scenes. Where the robot stands changes the rounding, and with it <var>p</var>. This scene is the mild case: in the other five the base joint of the simulated Sawyer cannot turn [E5]. “Top speed” is the highest speed reached. The arm controller that robosuite itself supplies cannot turn the joint either: told to move the hand sideways for 2 s in the one-arm lifting scene, joint 1 turns 0.0002 rad as is and 0.47 rad corrected [E6]."),
step(8,"A hand that arrives more than 20 mm off centre puts a finger on top of the bar.",eq("e ≤ h − w",8,"Figure 1(d): the finger on the bar's side is at distance $h$ − $e$ from the middle of the bar, and it clears the bar if that is at least $w$.","Required of each hand separately, for the bar to pass straight between its fingers. If it fails, a finger lands on the bar. Then either the bar bears it and the fingers close above the bar on nothing (seeds 0, 2, 9 as is), or the finger pushes its handle down and tips the pot (seeds 1, 4 as is), or the hand slides back into place (seed 0 corrected); see Table 2.","Here: 30 mm − 10 mm = 20 mm. For robots 1 and 2 of seed 2, as is, $e$ = 24.1 and 22.6 mm: both land on the bar. Corrected: 12.5 and 14.7 mm [E3]."),
steps([("Distance from the hand's middle to the inner face of a finger: $h$.","Figure 1(d)"),("The bar's middle is at distance $e$ from the hand's middle, toward one finger (the right one in the figure). That finger is therefore $h$ − $e$ from the bar's middle; the other one is $h$ + $e$ away and always clears.","Figure 1(d)"),("Clear if $h$ − $e$ ≥ $w$, that is $e$ ≤ $h$ − $w$.","rearrange")])),
P("The false contact causes the miss: it is the only difference between the two runs. How the slowed joint leads to this particular miss, through the other six joints and the controller, was not traced.")))
alt=[("Intended or documented behaviour","a reason for this contact in robosuite, or a maker's file that wants it","The maker excludes the pair [S1]; so does another published MuJoCo model of the robot [S8]; robosuite excludes such pairs for Baxter, Spot and GR1 [E7]. MuJoCo's rule for fixed bases is documented [S3] and leaves the exclusion to the model's author. No robosuite issue mentions it [S9]."),
("An artefact of this scene, its controller or its recording","a normal base joint without this controller, or in other scenes","With a constant motor torque and no controller the joint is braked here and locked in five other scenes (Table 1); it is also locked under robosuite's own controller [E5, E6]."),
("The real system would do the same","a real base joint slower than about 1 rad/s at full torque","The maker's motion planner, whose output the real arm must follow, moves this joint at up to 0.88 rad/s by default and 1.48 rad/s in its fast setting [S7]. The maker gives 1.74 rad/s as its absolute limit [S2]. The simulated joint averages 0.90 rad/s here and 0.0004 rad/s elsewhere [E5]."),
("The shapes really overlap, and the contact is a fair response","a contact that survives a tiny change of size","Making the ball's radius 1 µm smaller opens a gap of 1 µm. This gives, for all 10 seeds, runs identical to the last bit to the corrected ones [E8]. Parts that really pressed on each other would still touch after so small a change."),
("The lifts are saved by chance: any small change flips them","as many flips from changes that should not matter","Changing the friction at $P$ by ±5 % changes the result of 1 of 20 runs (10 seeds, once with +5 % and once with −5 %); the correction changes 4 of 10, that is 40 % against 5 %. Under six other ±5 % changes, 5–6 of 10 lifts succeed as is and 9 of 10 corrected, each time; none is lost [E9]."),
("Another effect of the contact, not its friction, is the cause","a brake that remains without friction","Friction at $P$ set to almost zero: the pair still touches, and the joint reaches 2.24 rad/s, as corrected [E8]."),
("The model's too large air drag, not the contact, does the damage","no gain from the correction once the air is removed","Air removed from both versions: 10 of 20 lifts succeed as is, 20 of 20 corrected, none is lost [E10]."),
("A numerical setting (step size, solver accuracy, friction model)","no brake with other settings","Quarter time step, tighter solver, or the other friction model of MuJoCo: still locked in the one-arm scene; here the top speed is 1.3–1.9 rad/s, against 2.24 rad/s corrected [E8].")]
page.append(sec("alternatives","7. Other explanations, and how each was ruled out",table(["Alternative","If it were true, we would see","Test and result","Verdict"],[(*a,"refuted") for a in alt])))
page.append(sec("fix","8. The correction and why it works",
'<figure><pre>  &lt;contact&gt;\n    &lt;exclude body1="right_arm_base_link"\n             body2="right_l0"/&gt;\n  &lt;/contact&gt;</pre>\n<figcaption>'+V("Listing 2. The whole demo correction: added at the end of the Sawyer model file. It tells MuJoCo not to test this one pair, as the maker's own list does [S1].")+"</figcaption></figure>",
step(9,"Without the pair there are no touching steps, and the false brake is gone.",eq("p = 0 ; ⇒ ; α = frac[τ::I]",9,"Eq. (6) with <var>p</var> = 0 is eq. (2).","As in (6), air drag, damping and dry friction are left out. The correction does not touch them: the model's too large air drag is a separate error, unrelated to this contact and present in both versions (section 9). No contact that the real robot has is lost, because by eq. (1) the two shapes never move toward each other; both are still tested against every other object.","Here: 0 touching steps; joint 1 turns 0.272 rad in the first second instead of 0.121; the hands miss by 12.5 and 14.7 mm instead of 24.1 and 22.6; the pot is lifted 196 mm [E1, E3]."),
steps([("Insert <var>p</var> = 0: <var>α</var> = (1 − 0)<var>τ</var>/$I$ − 0.","eq. (6)"),("<var>α</var> = <var>τ</var>/$I$.","eq. (2)")])),
fig(T8,"Table 2. Ten starts. “Miss” is the larger $e$ of the two hands when the finger tips reach the bar [E3]. As is, eq. (8) separates all ten: every lift with a miss above 20 mm fails and every other one succeeds. “Lifted” means success as defined at the top of the page. A failed lift ends in one of two ways [E11]. “On the table”: both hands closed on nothing and rose empty. “Tipped”: while the hands were still coming down, a finger pressed on a handle and tipped the pot by about 50 degrees, which left one bar about 117 mm lower; both hands then closed on their bars and raised the tipped pot by about 220 mm, too tilted to count. Corrected, seed 0 lands on the bar and then slips into place, and seed 1 still misses."),
P("Four of the five failures become successes and no success is lost. In seed 1 the hand of robot 2 still arrives 22.0 mm off, and the pot is tipped.")))
page.append(sec("open","9. What remains open",table(["Open point","Bearing on the result"],[
("The real joint's own friction is not published. The maker's settings for the simulator Gazebo (step 2) are 5 N m on joint 1 plus smaller values on the others [S2]. With these friction values added to the model, both as is and corrected, the correction saves 2 lifts of 10 instead of 4; with the maker's damping values added as well, 1. None is lost [E9].","the false contact is a bug either way; how many lifts it costs in this scene depends on how well the rest of the arm is modelled"),
("Seed 1 still fails when corrected: one hand misses by 22.0 mm, more than eq. (8) allows. If the model's air drag is removed as well, seed 1 is lifted [E10].","the rest of its miss depends on the separate drag error of the next row, not on this contact"),
("How the slowed base joint leads to a miss of 24 mm rather than some other value was not traced joint by joint.","none on the cause: removing only this contact removes the miss"),
("Another error of the model remains in both versions: too much air drag. MuJoCo replaces each part by a solid box with the same mass and inertia and computes the push of the air on that box; a light part with much inertia therefore gets a huge box. The model gives four finger parts of 10–20 g the inertia of boxes 1.73 and 2.45 m wide, and three extra parts of the arm, with a mass of 0.01 mg each, that of boxes 2.45 m wide. Together they cause 79.5 of the 79.7 N m of drag that hold the corrected joint at 2.24 rad/s (Figure 7) [E10].","the finding does not depend on it: with the air removed from both versions, 10 of 20 lifts (seeds 0–19) succeed as is and 20 of 20 corrected; none is lost [E10]"),
("Only the facing arrangement was run as a full lifting task. In the other scenes of Table 1 only the joint was tested.","there the lock is complete, so the effect on those tasks should be larger, but it was not measured"),
("With the model's own air, ten seeds were run here; ten more are left for an independent check.","ten runs are few. The correction changed 4 of 10 results, harmless changes 1 of 20. If the correction were in truth as harmless, a difference at least this large would still appear by chance in 3 % of such tests (computed with Fisher's exact test)")])))
src=[l[2:].split(" | ") for l in open(f"{C}/case.md").read().split("## sources")[1].split("##")[0].strip().split("\n")]
ev=[("E1","evidence/series.json, layout.json (series.py, layout.py): joint angle, speed, contact, miss and positions of seed 2, as is and corrected; page.py draws the figures from them"),
("E2","evidence/solver.md, peak.md (solver.py, peak.py): every touching step before 2.4 s against eq. (4), and the hardest one in full"),
("E3","evidence/miss.md (miss.py): miss at the bar, joint turn and result for seeds 0–9; evidence/key.mp4"),
("E4","evidence/angles/: the two runs from every camera"),
("E5","evidence/torque/ (torque.py, torque_all.sh): 80 N m on joint 1 in six scenes; table.md"),
("E6","evidence/lift_push_as_is.csv, lift_push_corrected.csv (lift_push.py): robosuite's own controller in its Lift scene, three seeds"),
("E7","sim/robosuite/robosuite/models/assets/robots/sawyer/robot.xml lines 131–146; exclude lists in baxter/, spot/ and gr1/robot.xml, same folder"),
("E8","evidence/controls.md, gap1um.md (controls.sh, diffs/gap1um.diff): one change at a time to the as-is model"),
("E9","evidence/flips.md (pjl/flip.py), cloud.md (cloud.py, diffs/): results under small changes and with the maker's friction"),
("E10","evidence/drag.md (drag.py): air drag, damping and dry friction on joint 1, their size in the test of Figure 7 and in the lift, and the test without air; noair.md (cloud.py, diffs/asis_noair.diff, excl_noair.diff): 20 seeds without air"),
("E11","evidence/hands.md, hands_time.md (hands.py, hands_time.py): how each run of seeds 0–9 ends, what each hand touches, and the two hands over time in seeds 1, 2 and 4")]
esc=lambda s:s.replace("&","&amp;").replace("<","&lt;")
page.append('<section id="sources"><h2>Sources</h2>\n<p><b>References</b> (numbers as in the case)</p>\n<ul class="src">\n'+"\n".join(f"<li>[{s[0]}] {esc(s[2])}. {esc(s[1])}</li>" for s in src)+'\n</ul>\n<p><b>Evidence</b> (paths in the case directory unless they start with sim/)</p>\n<ul class="src">\n'+"\n".join(f"<li>[{a}] {b}</li>" for a,b in ev)+"\n</ul>\n</section>")
open(f"{C}/explanation.html","w").write('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>two_arm_lift-R02 explanation</title>\n'+css+'\n</head>\n<body>\n<main class="pjl">\n'+"\n".join(page)+"\n</main>\n</body>\n</html>\n")
