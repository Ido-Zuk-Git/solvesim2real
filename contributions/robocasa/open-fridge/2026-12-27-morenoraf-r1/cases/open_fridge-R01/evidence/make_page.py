"""make_page.py CASEDIR OUT.html : builds explanation.html (figures drawn from evidence/*.csv; style from pjl/explanation_template.html)."""
import sys, re, csv, math, json
case,out=sys.argv[1:3]; ev=case+"/evidence/"
style=re.search(r"<style>.*?</style>",open("pjl/explanation_template.html").read(),re.S).group(0)
rd=lambda n:[[float(x) for x in r] for r in list(csv.reader(open(ev+n+".csv")))[1:]]
A2,B2,A0,B0=rd("pull_as_is"),rd("pull_corrected"),rd("pull_as_is_s0"),rd("pull_corrected_s0")
# ---------- small SVG kit
def T(x,y,s,c="",a=""): return f'<text x="{x:.1f}" y="{y:.1f}"{f" class={chr(34)}{c}{chr(34)}" if c else ""}{f" text-anchor={chr(34)}{a}{chr(34)}" if a else ""}>{s}</text>'
def Ln(x1,y1,x2,y2,c): return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{c}"/>'
def head(x,y,ang,c,s=11):
    p=[(x,y)]+[(x-s*math.cos(ang+k),y-s*math.sin(ang+k)) for k in (.4,-.4)]
    return '<path d="M'+" L".join(f"{a:.1f},{b:.1f}" for a,b in p)+f' Z" class="{c} head"/>'
def Ar(x1,y1,x2,y2,c):
    a=math.atan2(y2-y1,x2-x1); return Ln(x1,y1,x2-9*math.cos(a),y2-9*math.sin(a),c)+head(x2,y2,a,c)
def Dim(x1,y1,x2,y2): return Ar((x1+x2)/2,(y1+y2)/2,x1,y1,"dim")+Ar((x1+x2)/2,(y1+y2)/2,x2,y2,"dim")
def arc(cx,cy,r,a0,a1,c,tip=True):   # angles in svg sense (radians, y down); drawn from a0 to a1
    x0,y0,x1,y1=cx+r*math.cos(a0),cy+r*math.sin(a0),cx+r*math.cos(a1),cy+r*math.sin(a1); sw=1 if a1>a0 else 0
    s=f'<path d="M{x0:.1f},{y0:.1f} A{r},{r} 0 {1 if abs(a1-a0)>math.pi else 0} {sw} {x1:.1f},{y1:.1f}" class="{c}"/>'
    return s+(head(x1,y1,a1+(math.pi/2 if sw else -math.pi/2)*(1-10/(r*4)),c) if tip else "")
def sub(a,b): return f'{a}<tspan dy="5" font-size="15">{b}</tspan><tspan dy="-5">&#8203;</tspan>'
M='<tspan class="meas">◉</tspan>'
def svg(w,h,label,body,c="inset"): return f'<svg viewBox="0 0 {w} {h}" class="{c}" role="img" aria-label="{label}" xmlns="http://www.w3.org/2000/svg">\n{body}\n</svg>\n'
def poly(pts,c): return '<polygon points="'+" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)+f'" class="{c}"/>'
class Plot:
    def __init__(s,x0,x1,y0,y1,xl,yl,xt,yt,h=330):
        s.r=(x0,x1,y0,y1); s.h=h; s.b=""; B=h-60
        s.X=lambda x:62+(x-x0)/(x1-x0)*398; s.Y=lambda y:B-(y-y0)/(y1-y0)*(B-42)
        s.b+=Ln(62,B,462,B,"ax")+Ln(62,42,62,B,"ax")
        for v in xt: s.b+=Ln(s.X(v),B,s.X(v),B+5,"ax")+T(s.X(v),B+22,f"{v:g}","lab","middle")
        for v in yt: s.b+=Ln(57,s.Y(v),62,s.Y(v),"ax")+T(53,s.Y(v)+5,f"{v:g}","lab","end")
        s.b+=T(460,B+46,xl,"","end")+T(8,24,yl)
    def curve(s,p,c): s.b+='<path d="M'+" L".join(f"{s.X(x):.1f},{s.Y(y):.1f}" for x,y in p)+f'" class="{c}"/>'
    def hl(s,y,c): s.b+=Ln(62,s.Y(y),462,s.Y(y),c)
    def t(s,x,y,txt,c="",a="",dy=0): s.b+=T(s.X(x),s.Y(y)+dy,txt,c,a)
    def svg(s,l): return svg(480,s.h,l,s.b,"plot")
# ---------- MathML kit
def mi(x): return f"<mi>{x}</mi>"
def mn(x): return f"<mn>{x}</mn>"
def mo(x): return f"<mo>{x}</mo>"
def ms(a,b): return f"<msub><mi>{a}</mi><mi>{b}</mi></msub>"
def fr(a,b): return f"<mfrac><mrow>{a}</mrow><mrow>{b}</mrow></mfrac>"
SP='<mspace width="0.2em"/>'
def step(n,claim,eq,why,dir_,num,lines,bg=""):
    L="".join(f'<li>{a} <span class="r">— {b}</span></li>\n' for a,b in lines)
    return f'''<div class="step" id="s{n}">
<p class="claim">Step {n}. {claim}</p>
<div class="eq"><math display="block">{eq}</math><span class="n">({n})</span>
<span class="why">{why}</span>
{f'<span class="dir">{dir_}</span>' if dir_ else ''}
<span class="num">{num}</span></div>
<details class="steps"><summary>Show every step</summary><ol class="lines">
{L}</ol></details>
{bg}</div>
'''
v=lambda a,b="":f"<var>{a}</var>"+(f"<sub>{b}</sub>" if b else "")
Fo=v("F","o"); S0=v("S","0"); qs=v("q","s"); qr=v("q","r"); vr=v("v","r"); qe=v("q","e"); qg=v("q","g"); md=v("m","d"); mf=v("m","f"); Aw=v("A","w"); Dq="Δ<var>q</var>"
meas='<span style="color:var(--motion)">◉</span>'
# ---------- Figure 1
sc=690; hx,hy=420,120; w2=.417*sc; b=T(8,22,"(a) from above, door closed (scene A)","lab")
b+=poly([(hx-w2,40),(hx+20,40),(hx+20,hy-14),(hx-w2,hy-14)],"ground")+T(270,78,"refrigerator","lab","middle")
b+=poly([(hx-w2,hy-14),(hx+6,hy-14),(hx+6,hy+14),(hx-w2,hy+14)],"body")+T(270,hy+6,"door","lab","middle")
b+=f'<circle cx="{hx}" cy="{hy}" r="5" style="fill:var(--fg)"/>'+T(hx+12,hy+6,"hinge","lab")
hxh=hx-w2+8; b+=poly([(hxh-6,hy+14),(hxh+6,hy+14),(hxh+6,hy+30),(hxh-6,hy+30)],"pad")+T(hxh+14,hy+34,"handle","lab")
b+=Ar(hxh,hy+34,hxh,hy+122,"f")+T(hxh+14,hy+112,f"F = 24 N peak {M}","ft")
b+=arc(hx,hy,52,2.5,3.05,"f")+T(hx-44,hy+84,sub("S","0")+" = 9.4 N m","ft","end")
b+=T(478,hy+34,"c = 1 N m","p","end")+T(478,hy+56,"d = 1 N m s","p","end")
b+=Ln(hxh,hy+130,hxh,hy+168,"guide")+Ln(hx,hy+140,hx,hy+168,"guide")+Dim(hxh,hy+160,hx,hy+160)+T((hx+hxh)/2,hy+184,"r = 0.417 m","","middle")
f1a=svg(480,318,"Figure 1a: closed door from above",b)
sc=300; hx,hy=400,70; W=.698*sc; u=lambda q,l:(hx-l*sc*math.cos(q),hy+l*sc*math.sin(q)); q=1.087
b=T(8,22,"(b) from above, hand lets go (scene B)","lab")+Ln(hx,hy,hx-W-20,hy,"guide")+T(hx-W-20,hy+22,"closed, q = 0","lab")
gx,gy=u(1.414,.80); b+=Ln(hx,hy,gx,gy,"ref")+T(478,gy+14,sub("q","g")+" = 1.414 rad","rt","end")+T(8,250,f"t = 7.65 s {M}","lab")+T(8,272,"⊕ centre of mass","lab")
nx,ny=math.sin(q)*9,math.cos(q)*9; e=u(q,.698); b+=poly([(hx+nx,hy+ny),(e[0]+nx,e[1]+ny),(e[0]-nx,e[1]-ny),(hx-nx,hy-ny)],"body")
b+=f'<circle cx="{hx}" cy="{hy}" r="5" style="fill:var(--fg)"/>'+T(hx+10,hy-8,"hinge","lab")
c_=u(q,.349); b+=f'<circle cx="{c_[0]:.1f}" cy="{c_[1]:.1f}" r="6" class="body"/><path d="M{c_[0]:.1f},{c_[1]:.1f} h6 a6,6 0 0 1 -6,6 Z M{c_[0]:.1f},{c_[1]:.1f} h-6 a6,6 0 0 1 6,-6 Z" style="fill:var(--fg)"/>'
b+=T(c_[0]-62,c_[1]+14,"m = 104 kg","p","end")+T(c_[0]-62,c_[1]+38,"I = 16.9 kg m²","p","end")
b+=arc(hx,hy,96,math.pi,math.pi-q,"v")+T(hx-112,hy+54,sub("q","r")+f" = 1.087 rad {M}","vt","end")
hd=u(q,.622); b+=Ar(e[0]+nx,e[1]+ny,e[0]+nx+math.sin(q)*50,e[1]+ny+math.cos(q)*50,"v")+T(e[0]+30,e[1]+56,sub("v","r")+f" = 0.39–0.41 rad/s {M}","vt","end")
b+=arc(hx,hy,30,1.0,2.4,"f",True)+T(hx+72,hy+58,"c + d v","ft","end")
f1b=svg(480,330,"Figure 1b: open door from above",b)
b=T(8,22,"(c) the door's face, from the front (scene B)","lab")+poly([(50,50),(207,50),(207,275),(50,275)],"body")+Dim(50,292,207,292)+T(128,316,"w = 0.698 m","","middle")+Dim(30,50,30,275)+'<text x="20" y="162" text-anchor="middle" transform="rotate(-90 20 162)">H = 1.000 m</text>'
b+=T(128,150,"A = w H","","middle")+T(128,172,"= 0.698 m²","","middle")
b+=T(232,66,"as is: solid blocks","lab")+T(232,90,"ρ = 1000 kg/m³","p")+T(232,114,"V = 0.104 m³","p")
b+=T(232,156,"real: panel and food","lab")+T(232,180,sub("m","d")+" = 13.45 kg","p")+T(232,204,sub("m","f")+" = 18.53 kg","p")+T(232,228,"on "+sub("A","w")+" = 0.887 m²","p")+T(232,252,"σ = 36.06 kg/m²","p")
f1c=svg(480,326,"Figure 1c: door face",b)
def row(s,m,u_,val,wh,src): return f'<tr><td class="sym">{s}</td><td>{m}</td><td>{u_}</td><td>{val}</td><td>{wh}</td><td>{src}</td></tr>\n'
nota="".join([
 row(v("t"),"time since the run began","s","7.65 in (b)","(b)","[E1]"),
 row(v("q"),"door angle: 0 closed; positive opens (counter-clockwise from above)","rad","0 to 1.571","(b)","[E1]"),
 row(v("v"),"door's turning speed d<var>q</var>/d<var>t</var>","rad/s","plot","(b)","[E1]"),
 row(qg,"angle at which the task counts as done (90 % of the range)","rad","1.414","(b)","[E1]"),
 row(v("r"),"distance from the hinge to the handle","m","A: 0.417; B: 0.622","(a), for A","[E2]"),
 row(v("F"),"pull of the robot on the door, across the door, at the handle","N",f"A: up to 24 with the seal {meas}","(a)","[E1]"),
 row(Fo,"smallest pull at the handle that starts a closed door","N","real 25; as is 2.4 (A), 1.6 (B)","eq. (1)","[S1], eqs. (1), (6)"),
 row(v("S")+", "+S0,"closing torque of the door seal at angle <var>q</var>, and at <var>q</var> = 0","N m","as is 0; corrected 9.4 (A), 14.6 (B)","(a), eq. (2)","eq. (2), [E2]"),
 row(qs,"angle at which the seal has let go","rad","0.07 (chosen)","Figure 4","step 2, after [S1]"),
 row(v("c")+", "+v("d"),"friction torque of the hinge, and its damping (torque per unit of <var>v</var>)","N m, N m s","1, 1 (not changed)","(a), (b)","[E7]"),
 row(v("w")+", "+v("H")+", "+v("A"),"width, height and area of the door's face","m, m, m²","B: 0.698, 1.000, 0.698","(c)","[E2]"),
 row(md+", "+mf+", "+Aw,"a real door: mass empty, food put in it by its maker for a test, area of its face","kg, kg, m²","13.45, 18.53, 0.887","(c)","[S2]"),
 row(v("σ"),"mass of a loaded real door per area of its face","kg/m²","36.06","(c), eq. (3)","eq. (3)"),
 row(v("ρ")+", "+v("V"),"density the simulator gives the door's solids, and their volume","kg/m³, m³","1000, 0.104 (B)","(c)","[S5], [E2]"),
 row(v("m"),"mass of the door","kg","B: 104 as is, 25.1 corrected","(b)","[E2]"),
 row(v("I"),"moment of inertia of the door about the hinge","kg m²","B: 16.93 as is, 4.09 corrected","(b)","[E2], eq. (4)"),
 row(qr+", "+vr,"angle and speed of the door just after the hand has let go","rad, rad/s",f"B: 1.087, 0.413 as is; 1.083, 0.392 corrected {meas}","(b)","[E3]"),
 row(Dq,"angle the free door still turns through before it stops","rad","B: 1.14 as is, 0.25 corrected","eq. (5)","eq. (5)")])
# ---------- plots
def thin(R,k=2): return R[::k]
p=Plot(0,12,0,1.65,"t (s)","q (rad)",[0,2,4,6,8,10,12],[0,.5,1,1.5],300); p.hl(1.414,"ref"); p.t(.2,1.414,"needed: 1.414","rt","",-7)
p.curve([(r[0],r[1]) for r in thin(A2,8) if r[0]<=12],"vs"); p.curve([(r[0],r[1]) for r in thin(B2,8) if r[0]<=12],"f"); p.t(3.7,.35,"as is ◉","vt"); p.t(8,0.06,"corrected ◉","ft","",-3)
g1=p.svg("door angle, scene A")
p=Plot(4,12,0,1.65,"t (s)","q (rad)",[4,6,8,10,12],[0,.5,1,1.5],300); p.hl(1.414,"ref"); p.t(4.1,1.414,"needed: 1.414","rt","",-7)
p.curve([(r[0],r[1]) for r in thin(A0,8) if 4<=r[0]<=12],"vs"); p.curve([(r[0],r[1]) for r in thin(B0,8) if 4<=r[0]<=12],"f"); p.t(9.0,1.571,"as is ◉","vt","",-5); p.t(12,1.321,"corrected ◉: 1.321","ft","end",22)
CT=json.load(open(ev+"contacts.json")); p.b+=Ln(p.X(7.62),p.Y(0),p.X(7.62),p.Y(1.075),"guide"); p.t(7.52,.24,"hand lets","lab","end"); p.t(7.52,.08,"go, 7.6 s","lab","end")
for i,k in enumerate([k for k in CT["B_as_is"]["contacts"] if k["t"][0]>7.7]):
    a,b_=k["t"]; p.b+=f'<rect x="{p.X(a):.1f}" y="{p.Y(.85):.1f}" width="{p.X(b_)-p.X(a):.1f}" height="{p.Y(0)-p.Y(.85):.1f}" style="fill:var(--muted);opacity:.35"/>'; p.t((a+b_)/2,.85,str(i+1),"lab","middle",-5)
p.b+=f'<circle cx="{p.X(8.56):.1f}" cy="{p.Y(1.414):.1f}" r="5" style="fill:var(--fg)"/>'
g2=p.svg("door angle, scene B")
p=Plot(0,12,0,42,"door angle (degrees)","pull at the handle (N)",[0,2,4,6,8,10,12],[0,10,20,30,40],320)
D=math.degrees; c1=lambda q:(1+max(0,9.43*(1-q/.07)))/.417
p.curve([(0,41),(.5,32),(1.5,24),(2,15.5),(3,8),(4,4.7),(5,3),(6,2.6),(8,2.4),(10,2.6),(12,2.2)],"rsd")
p.curve([(x/20,c1(math.radians(x/20))) for x in range(0,241)],"rs"); p.curve([(0,2.4),(12,2.4)],"vs")
p.t(.55,36,"one real refrigerator [S1]","rt"); p.t(2.2,19,"corrected door","rt"); p.t(12,2.4,"as is: 2.4 N","vt","end",-14)
g3=p.svg("pull needed against angle")
def smooth(R,k=2): return [(R[i][0],sum(x[4] for x in R[i-k:i+k+1])/(2*k+1)) for i in range(k,len(R)-k)]
p=Plot(2.9,3.3,0,32,"t (s)","pull F (N), 50 ms mean",[2.9,3.0,3.1,3.2,3.3],[0,10,20,30],320)
p.hl(25,"ref"); p.t(3.3,25,"middle real door: 25 N","rt","end",-24); p.hl(2.4,"pld"); p.t(3.3,2.4,"as is needs 2.4 N","p","end",-7)
p.curve([x for x in smooth(A2) if 2.9<=x[0]<=3.3],"vs"); p.curve([x for x in smooth(B2) if 2.9<=x[0]<=3.3],"f"); p.t(3.175,14.5,"as is ◉","vt"); p.t(2.905,21,"corrected ◉","ft")
g4=p.svg("pull of the hand, scene A"); pk=max(x[1] for x in smooth(B2) if 2.9<=x[0]<=3.3)
rows_=[("0",104.17,25.14),("5",52.41,28.61),("2",40.31,25.75),("9",40.15,29.42),("12",29.63,25.55),("1",29.94,26.73),("3",26.53,23.38),("4",10.24,27.10)]
b=T(8,24,"mass of the door (kg), eight attempts"); X=lambda k:70+k*3.5
for i,(s,a,c_) in enumerate(rows_):
    y=44+i*32; b+=T(60,y+17,"no. "+s,"lab","end")+f'<rect x="70" y="{y}" width="{a*3.5:.1f}" height="11" class="vd"/><rect x="70" y="{y+12}" width="{c_*3.5:.1f}" height="11" style="fill:var(--ref)"/>'+T(X(max(a,c_))+6 if a<95 else X(a)-6,y+(17 if a<95 else 27),f"{a:.0f} → {c_:.0f}","lab","start" if a<95 else "end")
b+=T(250,250,"green: as is","vt")+T(250,274,"blue: corrected","rt")
g5=svg(480,308,"door masses",b,"plot")
# ---------- steps
s1=step(1,"A closed door starts to move only when the pull beats the seal and the hinge together.",
 ms("F","o")+SP+mi("r")+mo("=")+ms("S","0")+mo("+")+mi("c"),
 f"Newton's second law for rotation about the hinge in Figure 1(a), at the instant of starting, when the angular acceleration is still zero, so the torques balance: the pull turns the door open with torque {v('F')} {v('r')}; the seal ({S0}) and the hinge friction ({v('c')}) resist.",
 f"Assumed: door closed and at rest. Follows: it stays shut while {v('F')} is below {Fo}, and starts to move above it. This also defines {Fo}.",
 "Real household appliances (refrigerators, freezers and one microwave): 25 N is the middle value of 13, which range from about 15 to 35 N [S1]. Units: N × m = N m.",
 [(f"The pull {v('F')} acts across the door at distance {v('r')} from the hinge, so its torque is {v('F')} {v('r')}.","right angle in Figure 1(a)"),
  (f"The seal's torque {S0} and the friction torque act the other way; friction can resist with at most {v('c')}.","Figure 1(a)"),
  (f"At the point of starting, the angular acceleration is still zero: {v('F')} {v('r')} − {S0} − {v('c')} = 0.","sum of torques"),
  (f"Call this limiting pull {Fo} and rearrange: (1).","algebra"),
  ("The histogram in [S1], Fig. 7, has 13 appliances: one each near 15, 17.5, 20 and 22.5 N, four near 25 N, one each near 30 and 32.5 N, three near 35 N. The seventh of 13 lies near 25 N.","read off the plot; bins 2.5 N wide")],
 '<details class="bg"><summary>Background: why a refrigerator door sticks</summary><p>A soft magnetic strip runs around the door and pulls itself onto the steel frame, so that no warm air leaks in. In addition, air that was just cooled inside takes less space, which leaves a slightly lower pressure behind the door. Both hold the door against the frame. As soon as a gap opens, air flows in and the strip leaves the steel, so the force is gone after a few degrees. United States safety rules limit the force needed to push such a door open from the inside to 66.7 N at its edge [S3]; that is only an upper limit, for comparison; the 25 N used here comes from [S1].</p></details>\n')
s2=step(2,"This fixes how strong the seal of a real door is.",
 ms("S","0")+mo("=")+ms("F","o")+SP+mi("r")+mo("−")+mi("c"),
 f"Eq. (1), solved for {S0}, with the measured {Fo} [S1] and this hinge's {v('c')}.",
 "Assumed: a handle pull of 25 N, the hinge friction the simulator already has. Follows: the seal torque a real door of this size would have.",
 "Scene A: 25 N × 0.417 m − 1 N m = 9.4 N m. Scene B: 25 N × 0.622 m − 1 N m = 14.6 N m.",
 [("Subtract <var>c</var> from both sides of (1).","algebra"),("25 × 0.417 = 10.43; 10.43 − 1 = 9.43.","scene A"),("25 × 0.622 = 15.55; 15.55 − 1 = 14.55.","scene B"),
  (f"In [S1], Fig. 1, the force of one refrigerator starts near 41 N, has halved by about 2° and is 2 to 4 N from about 5° on. The corrected door uses a straight line from {S0} at 0 to zero at {qs} = 0.07 rad = 4.0°.","Figure 4"),
  ("Check of <var>c</var> and <var>d</var>: the doors in [S1] were opened at 18 to 27 °/s = 0.31 to 0.47 rad/s. (1 + 0.31) / 0.622 = 2.1 N and (1 + 0.47) / 0.622 = 2.4 N, inside the measured 2 to 4 N.","so the hinge itself needs no change")])
s3=step(3,"A real door, even full of food, has about 36 kg per square metre of its face.",
 mi("σ")+mo("=")+fr(ms("m","d")+mo("+")+ms("m","f"),ms("A","w"))+mo(",")+'<mspace width="0.8em"/>'+mi("m")+mo("=")+mi("σ")+SP+mi("A"),
 "Definition of mass per area, applied to a refrigerator door that was weighed and loaded with food for a test in a study with its maker, Whirlpool of India [S2]; then used for the door of Figure 1(c).",
 "Assumed: doors of one kind are equally heavy per area, and this one carries the full test load. Follows: the mass a door of area <var>A</var> should have. An empty door would be lighter: 13.45 kg / 0.887 m² = 15 kg/m².",
 "(13.45 + 18.53) kg / 0.887 m² = 36.06 kg/m². Scene B: 36.06 × 0.698 = 25.2 kg (25.1 in the compiled model [E2]).",
 [("The door of [S2] measures 1.276 m × 0.695 m = 0.887 m².","[S2], Section V.B"),("Its mass is 13.45 kg empty; the food loads in its four bins are 0.95, 4.27, 7.64 and 5.67 kg, together 18.53 kg.","[S2], Sections V.F and VII"),
  ("31.98 kg / 0.887 m² = 36.06 kg/m².","divide"),("Another maker allows 60 to 87 lb (27 to 39 kg) in the fresh-food doors of its models [S4], so 18.5 kg is a normal, fairly full load.","comparison"),("0.698 m × 1.000 m = 0.698 m²; × 36.06 = 25.2 kg.","scene B")])
s4=step(4,"The mass and the width give the inertia, the door's resistance to being sped up or slowed down.",
 mi("I")+mo("=")+fr(mn(1),mn(3))+SP+mi("m")+SP+f"<msup><mi>w</mi><mn>2</mn></msup>",
 "Moment of inertia of a flat plate about one edge: only the distance from the hinge counts, so the height plays no part, and the thickness is small enough to neglect; width <var>w</var> from Figure 1(c), hinge at the edge in Figure 1(b).",
 "Assumed: mass spread evenly over the width. Follows: <var>I</var> is proportional to <var>m</var>.",
 "Door with real mass, scene B: 25.1 kg × (0.698 m)² / 3 = 4.08 kg m² (compiled model 4.09). As is: 104 kg × (0.698 m)² / 3 = 16.9 kg m² (compiled model 16.93) [E2].",
 [("A strip at distance <var>x</var> from the hinge, of width d<var>x</var>, has mass (<var>m</var>/<var>w</var>) d<var>x</var>.","even spread; <var>x</var> is used only here"),("Its contribution is <var>x</var>² (<var>m</var>/<var>w</var>) d<var>x</var>.","definition of moment of inertia"),("Integrate from 0 to <var>w</var>: (<var>m</var>/<var>w</var>) <var>w</var>³/3 = <var>m w</var>²/3.","integral of x²")],
 '<details class="bg"><summary>Background: moment of inertia</summary><p>For straight motion, force equals mass times acceleration. For turning about a hinge, torque equals moment of inertia times angular acceleration. The moment of inertia adds up every piece of mass times the square of its distance from the hinge, so mass far from the hinge counts most. A door with a large moment of inertia is hard to start and equally hard to stop.</p></details>\n')
s5=step(5,"Once the hand has let go, how far the door still turns is proportional to its inertia.",
 '<mi>Δ</mi>'+mi("q")+mo("=")+fr(mi("I"),mi("d"))+SP+'<mrow><mo>[</mo>'+ms("v","r")+mo("−")+fr(mi("c"),mi("d"))+SP+'<mi>ln</mi>'+SP+'<mrow><mo>(</mo>'+mn(1)+mo("+")+fr(mi("d")+SP+ms("v","r"),mi("c"))+'<mo>)</mo></mrow><mo>]</mo></mrow>',
 f"Newton's second law for the free door of Figure 1(b): only the hinge's friction {v('c')} and damping {v('d')} {v('v')} act, both against the motion (a very weak hinge spring, at most 0.08 N m, is neglected here and included in step 10). Adding up the turning until the door stands still gives (5); the integral is under <i>Show every step</i>. The seal is long gone at this angle ({qr} is far above {qs}).",
 f"Assumed: nobody touches the door, and it does not reach its end stop. The corrected door of scene B meets this from 7.62 s to the end of the run, the as-is door only until 7.94 s (step 9). Follows: {Dq}, and with it whether the door coasts past {qg}.",
 f"Door with real mass, scene B: 4.09 × [0.392 − ln 1.392] = 0.25 rad, so it stops near 1.083 + 0.25 = 1.33 rad, below {qg} = 1.414. Units: kg m² / (N m s) = s; s × rad/s = rad.",
 [(f"{v('I')} d{v('v')}/d{v('t')} = −({v('c')} + {v('d')} {v('v')}).","second law; both torques oppose the motion"),(f"d{v('v')}/d{v('t')} = {v('v')} d{v('v')}/d{v('q')}, so d{v('q')} = −{v('I')} {v('v')} d{v('v')} / ({v('c')} + {v('d')} {v('v')}).","chain rule, rearranged"),
  (f"{v('v')}/({v('c')} + {v('d')} {v('v')}) = (1/{v('d')}) [1 − {v('c')}/({v('c')} + {v('d')} {v('v')})].","split the fraction"),(f"Integrate {v('v')} from {vr} down to 0: {Dq} = ({v('I')}/{v('d')}) [{vr} − ({v('c')}/{v('d')}) ln(1 + {v('d')} {vr}/{v('c')})].","integral of 1/(c + d v)"),
  ("With <var>c</var> = 1 N m and <var>d</var> = 1 N m s: 0.3916 − ln 1.3916 = 0.3916 − 0.3304 = 0.0612; × 4.09 = 0.250.","numbers [E3]"),
  ("The hinge also has a very weak spring, 0.05 N m per rad, left out here. A step-by-step integration that includes it gives a stop at 1.3217 rad instead of 1.333.","[E3]")])
s6=step(6,"With no seal in the model, a pull of about 2 N opens the closed door.",
 ms("F","o")+mo("=")+fr(mi("c"),mi("r")),
 f"Eq. (1) with {S0} = 0: no refrigerator model and no code of the simulator contains a closing torque [E7].",
 "Assumed: the model as shipped. Follows: the pull needed is set by the hinge friction alone.",
 "Scene A: 1 N m / 0.417 m = 2.4 N. This is the smallest pull that starts the door; the robot pulls harder (step 8). Scene B: 1 / 0.622 = 1.6 N. A real door needs 25 N: 10 to 16 times more.",
 [(f"Put {S0} = 0 into (1): {Fo} {v('r')} = {v('c')}.","the term is absent from the model"),("Divide by <var>r</var>.","algebra"),("The compiled models confirm it: the closing torque is 0 at every angle.","[E2]")])
s7=step(7,"The simulator fills the door's solids with matter as dense as water.",
 mi("m")+mo("=")+mi("ρ")+SP+mi("V"),
 "Mass = density × volume. In 49 of the 50 refrigerator models, scenes A and B included, the door's solids state no density, so the physics engine uses its default, 1000 kg/m³, \"the density of water\" [S5]; the remaining model writes the same 1000 itself [E7].",
 "Assumed: the model as shipped. Follows: the door's mass depends on how many solid blocks were used to draw it, not on what doors weigh.",
 "Scene B: 1000 kg/m³ × 0.104 m³ = 104 kg, 4.1 times the 25.1 kg of eq. (3).",
 [("The door of scene B is drawn with a 0.7 m wide main block and many smaller blocks for its inside shelves; some shelf blocks are listed twice in the file and so count twice. This adds about 6 kg; without it the door would still weigh about 98 kg.","[E7], evidence/shelf_double.txt"),("Their volumes add up to 0.104 m³ after the whole refrigerator has been resized to fit the kitchen of scene B.","compiled model [E2]"),("A real door is a thin steel and plastic shell around light foam.","so its average density is far below water's")])
s8=step(8,"In scene A the hand's pull is enough for the simulated door and just not enough for a door that needs the middle real value, 25 N.",
 mn("2.4 N")+mo("&lt;")+mi("F")+mo("&lt;")+mn("25 N")+'<mspace width="0.8em"/><mtext>(largest pull, corrected)</mtext>',
 "The 2.4 N is from eq. (6). The 25 N is the middle one of the 13 measured values in eq. (1) [S1]. <var>F</var> is here the largest pull, averaged over 50 ms, that the hand reaches on the corrected door, which stays closed (Figure 6).",
 "Compared: the same hand motion against both doors. The margin is narrow, about 1 N, and 4 of the 13 appliances of [S1] need only 15 to 22.5 N, less than this pull; so (8) speaks for a door of the middle value, not for every real door. Follows: as is the door opens; with a seal it stays shut, and the hand moves on until the fingers slide off the handle. The as-is pull above 25 N in Figure 6 comes later, when that door is already open by 0.02 rad or more.",
 f"Pull averaged over 50 ms: as is the door is already moving at 14.5 N (3.00 s). With the seal the pull reaches {pk:.0f} N, the door moves 0.001 rad, and contact is lost at 3.10 s [E1]. Margin: 25 − 23.9 = 1.1 N. Spikes of a few milliseconds go above 25 N but are too short to open the door (<i>Show every step</i>).",
 [("The contact forces between fingers and door are logged every 2 ms.","[E1]"),("Each force times its lever arm about the hinge, added, gives the robot's torque on the door; divided by <var>r</var> it is <var>F</var>.","definition of <var>F</var>"),("The fingers rattle on the handle, so the pull jumps: before 3.10 s single 2 ms samples on the corrected door reach 79 N, 10 ms means reach 31 N, 50 ms means 23.9 N.","[E8]; Figure 6 shows the 50 ms mean"),("A spike above 25 N does start the door, but it never lasts longer than 8 ms. It gives the door at most 0.06 rad/s, and between spikes the seal and the friction, together 10.4 N m on an inertia of 1.42 kg m², take 7.3 rad/s away per second, so the door stands again after about 0.06 / 7.3 = 0.008 s.","second law; [E8]"),("In all, the door moves 0.001 rad, far less than the 0.07 rad at which the seal lets go. To open it, the pull must stay high enough over that whole angle, which a mean over a longer time measures and a single spike does not.","[E8]"),("After 3.10 s no finger touches the door again before the run ends; the door stays at 0.","[E1]")])
s9=step(9,"In scene B the simulated door coasts past the goal, and a door with real mass stops before it.",
 '<mi>Δ</mi>'+ms("q","real")+mo("&lt;")+ms("q","g")+mo("−")+ms("q","r")+mo("&lt;")+'<mi>Δ</mi>'+ms("q","sim"),
 f"Eq. (5) with the two inertias of eq. (4); the subscripts real and sim name which inertia is used.",
 "Assumed: hand lets go at the same place (it does, within 0.005 rad). Follows: only the simulated door completes the task.",
 "Needed: 1.414 − 1.083 = 0.33 rad (as is, from 1.087: also 0.33 rad). With the real mass: 0.25 rad. As is: 16.93 × [0.413 − ln 1.413] = 1.14 rad, more than needed. In the run the hand brakes this door slightly on the way (7.94 to 8.19 s); it still passes 1.414 rad at 8.56 s, turning at 0.31 rad/s with no hand on it [E8].",
 [("ln 1.4129 = 0.3456; 0.4129 − 0.3456 = 0.0673; × 16.93 = 1.14.","as is, eq. (5)"),("0.25 &lt; 0.33 &lt; 1.14.","compare"),("The as-is door is not free all the way. From 7.94 to 8.19 s the hand touches it again and takes away 0.42 N m s of its turning motion (torque × time), so it passes the goal at 8.56 s; a door left alone from 7.65 s would pass it at 8.52 s. The hand made the success a little harder, not easier.","[E8]"),("From 8.58 to 9.02 s the hand pushes the door hard (+7.5 N m s) into its end stop, at 1.571 rad. This comes after the goal and does not decide the result.","[E8]"),("A cross-check with the inertias exchanged on purpose: the release angle and speed of the as-is run with the real inertia, 4.09 kg m², give a stop at 1.35 rad; those of the corrected run with the as-is inertia, 16.93 kg m², reach the end stop. So the inertia decides, not the release.","[E3]")])
s10=step(10,"With the correction, the free door stops where the calculation says.",
 ms("q","e")+mo("=")+ms("q","r")+mo("+")+'<mi>Δ</mi>'+mi("q"),
 f"Definition of the stopping angle {qe}; {Dq} from eq. (5), now with the weak hinge spring added to friction and damping. It pulls the door back a little, so the door stops at 1.32 instead of 1.33 rad (step 5).",
 "Predicted from the state just after release. The logged run is an independent check of it.",
 "Predicted 1.3217 rad; logged 1.3213 rad [E3]. The task needs 1.414 rad.",
 [("Start at <var>q</var> = 1.0834, <var>v</var> = 0.3916 (7.65 s, no contact).","corrected run"),("Integrate <var>I</var> d<var>v</var>/d<var>t</var> = −(1 + <var>v</var> + 0.05 <var>q</var>) with <var>I</var> = 4.09 in 1 ms steps until <var>v</var> = 0.","[E3]"),("Result 1.3217; the log ends at 1.3213.","comparison")])
html=f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>open_fridge-R01 explanation</title>
{style}
</head><body><main class="pjl">
<h1>The simulated refrigerator door has no seal and weighs up to 104 kg, so a robot opens it too easily</h1>
<p class="lede">A pull of about 2 N opens the closed door of the simulator; real refrigerators need about 25 N [S1]. The door is also as heavy as water of the same volume, 104 kg instead of about 25 kg, so it keeps swinging after the robot lets go. In an independent check on 26 attempts that this case had not used, a seal and a realistic mass turn 3 successes into failures, and changing friction and density by 5 % alters none [E9].</p>
<section id="map"><h2>1. The scene</h2>
<figure id="fig1">{f1a}{f1b}{f1c}
<figcaption>Figure 1. The scene map. A robot hand opens the door of a kitchen refrigerator. The simulated task has numbered attempts; each attempt has its own kitchen, refrigerator and recorded human motion. Two attempts are used: <b>scene A</b> (attempt 2, a 0.42 m wide door) and <b>scene B</b> (attempt 0, a 0.70 m wide door). "As is" is the simulator as shipped; "corrected" is the same attempt with a changed door. <b>(a)</b> Scene A at the first pull, 1 m = 690 units; the seal torque <var>S</var><sub>0</sub> (curved arrow, turning the door shut) and the peak of <var>F</var> are those of the corrected door, as is there is no seal; <var>c</var> and <var>d</var> are the hinge's own. <b>(b)</b> Scene B just after the hand has let go, 1 m = 300 units; values of <var>m</var> and <var>I</var> as is. <b>(c)</b> The face of the door of scene B, 1 m = 225 units. Thicknesses are schematic. Red: forces and torques; green: motion; purple: parameters; blue: reference values; grey: geometry. ◉ marks values read from the logs of the runs.</figcaption></figure>
<div class="scroll"><table><thead><tr><th>Symbol</th><th>Meaning</th><th>Unit</th><th>Value</th><th>In Figure 1</th><th>Source</th></tr></thead><tbody>
{nota}</tbody></table></div></section>
<section id="roadmap"><h2>2. The argument in five steps</h2>
<figure class="roadmap"><ol>
<li>The robot opens the door in both scenes; with a door of realistic mass and a seal that takes 25 N at the handle to open, the same robot motion fails in both. <a href="#see">§3</a></li>
<li>A real closed door needs about 25 N at the handle, and a real door with food weighs about 36 kg per m² of face. <a href="#physics">§4</a></li>
<li>The simulator has no seal (about 2 N is enough) and fills the door with matter as dense as water. <a href="#algorithm">§5</a></li>
<li>In scene A the robot's pull, at most 24 N, opens the simulated door but just misses the middle real value, 25 N; in scene B only the too-heavy door coasts past the goal. <a href="#gap">§6</a></li>
<li>With a seal and a real mass, the door behaves as the calculation predicts. <a href="#fix">§8</a></li>
</ol><figcaption>Figure 2. The argument. Each box names the section that proves it.</figcaption></figure></section>
<section id="see"><h2>3. What is observed</h2>
<figure><video src="evidence/key.mp4" poster="evidence/key_poster.png" controls muted loop playsinline preload="metadata"></video>
<figcaption>Video 1, scene A, seen from the front at an angle. Left: as is. Right: corrected (seal and real mass). Run time 2.4 to 4.4 s, 2× slower than real time. Watch the refrigerator's tall door that the hand holds: from 3.0 s of the run (1.2 s into the video) it swings open in the left picture, and stays shut in the right picture while the fingers slip off its handle at 3.10 s. The still image shows run time 4.2 s: 0.77 rad against 0.00 rad [E1].</figcaption></figure>
<figure>{g1}{g2}
<figcaption>Figure 3. Door angle over time. Top: scene A. Bottom: scene B. Green: as is. Red: corrected. Blue dashed: the angle the task requires. As is, both succeed. Corrected, scene A never leaves 0, and scene B stops at 1.321 rad, short of 1.414. The flat part in scene A, as is, is the door standing still between two pushes: the hand loses it at 3.9 s and touches it again at 6.5 s [E1]. Grey bands in the bottom plot: the hand touches the as-is door of scene B again, (1) 7.94 to 8.19 s, braking it slightly, (2) 8.58 to 9.02 s, pushing it hard into its end stop (the hinge's limit, 1.571 rad), (3) 9.42 to 9.61 s. Black dot: that door passes the required angle at 8.56 s, before the push (2), with no hand on it. The corrected door is not touched after 7.62 s [E8].</figcaption></figure>
<figure><video src="evidence/coast.mp4" poster="evidence/coast_poster.png" controls muted loop playsinline preload="metadata"></video>
<figcaption>Video 2, scene B, from above. Left: as is. Right: corrected. Run time 7.0 to 9.2 s, 2× slower. The hand leaves the door at 7.6 s (1.2 s into the video) in both (at 7.65 s, the time of Figure 1(b), it no longer touches it); the left door swings on past the goal, which it passes at 8.56 s (3.1 s into the video), and the right one slows down and stops short of it. The hand brushes the left door from 7.94 to 8.19 s, which slows it slightly, and pushes it into its end stop from 8.58 s on, after the goal; it never touches the right door again [E8]. The still image shows run time 8.9 s, during that push [E1].</figcaption></figure>
<p>The robot follows the same recorded human demonstration in both columns. Only the door differs.</p></section>
<section id="physics"><h2>4. What the real system does</h2>
<figure>{g3}
<figcaption>Figure 4. Pull needed at the handle against door angle. Blue dashed: one real refrigerator, read by eye off [S1], Fig. 1, slower trials; it starts near 41 N, above the 15 to 35 N of the 13 appliances, and is used only for how fast the force fades, not for its strength. Blue solid: the corrected door of scene A, which starts at the middle value of 13 appliances, 25 N, and loses its seal by {qs} = 0.07 rad = 4°. Green: the simulated door as is.</figcaption></figure>
<p>Steps 1 and 2 describe the start of the motion. Steps 3 to 5 describe what happens afterwards.</p>
{s1}{s2}{s3}{s4}{s5}</section>
<section id="algorithm"><h2>5. What the simulator computes</h2>
<figure><pre>&lt;joint name="fridge_door_joint" type="hinge"
  range="0.0 1.5707963267948966" damping="1"
  frictionloss="1" armature=".01" stiffness="0.05"/&gt;
&lt;geom name="fridge_door_main" class="collision"
  type="box" size="0.368 0.019 0.515"/&gt;</pre>
<figcaption>Listing 1. The door in the refrigerator model of scene B, shortened (Refrigerator055/model.xml, line 70 on, of robocasa, the software that supplies the kitchens of this simulator). The hinge has friction (frictionloss, <var>c</var>, in N m) and damping (<var>d</var>, in N m s). Its spring (stiffness, 0.05 N m per rad) gives no torque when the door is closed and at most 0.05 × 1.571 = 0.08 N m when open, so it does not hold the door shut; armature adds 0.01 kg m² to <var>I</var>, which is negligible. <code>size</code> gives half-lengths in the model file, before the refrigerator is resized for the kitchen; after it, the door's face is 0.698 m × 1.000 m. The solid block, one of many in this door, states no density. All 83 upright door hinges of the 50 refrigerator models have the same values [E7].</figcaption></figure>
<figure>{g5}
<figcaption>Figure 5. Mass of the opened door in eight of the attempts, as is (green) and corrected (blue) [E2]. The as-is masses scatter from 10 to 104 kg for doors of similar size; the corrected ones lie between 23 and 29 kg. One door (attempt 4) becomes heavier.</figcaption></figure>
{s6}{s7}</section>
<section id="gap"><h2>6. Where they part ways</h2>
<figure>{g4}
<figcaption>Figure 6. Scene A: pull of the hand on the door at the handle, averaged over 50 ms. Green: as is. Red: corrected. Blue dashed: the middle value of the pull that real doors need. Purple dotted: pull the simulated door needs. The hand pulls alike in both runs until 3.08 s. As is, the pull later rises to 27 N, but only because the door is already swinging and the grip holds; with the seal the grip is lost first [E1].</figcaption></figure>
{s8}{s9}</section>
<section id="alternatives"><h2>7. Other explanations, and how each was ruled out</h2>
<div class="scroll"><table><thead><tr><th>Alternative</th><th>If it were true, we would see</th><th>Test and result</th><th>Verdict</th></tr></thead><tbody>
<tr><td>Intended or documented behaviour</td><td>a comment, document or issue that explains a free or heavy door</td><td>None in robocasa's fixture code or issues. For its cabinet doors the same project sets a density by hand, 10 kg/m³; its refrigerator code sets none. Of the 50 refrigerator model files, 49 state no density and one writes 1000 kg/m³, without a comment. That number is the engine's default, so writing it changes nothing, and it is still the density of water: it does not show that anyone chose a door mass [E7].</td><td>refuted</td></tr>
<tr><td>The scene's controller lets go too early</td><td>the hand in the recorded human motion staying on the door until it is fully open</td><td>In the recording behind scene B the door already moves as a free door from 7.50 s, from 1.02 to 1.48 rad, following the free-door motion of step 5 within 0.01 rad. So the person had already let go there; the simulated robot, at 7.6 s, does not let go earlier [E4].</td><td>refuted</td></tr>
<tr><td>The real door would do the same</td><td>real doors that open at 2 N or weigh 100 kg</td><td>13 appliances need 15 to 35 N [S1]; a door of 0.887 m² weighs 13.45 kg, 32 kg with food [S2].</td><td>refuted</td></tr>
<tr><td>Food in the door explains the mass</td><td>food of about 94 kg in one door (104 kg minus 10.6 kg for an empty door of 0.698 m² at 15.2 kg/m², step 3)</td><td>The correction includes 18.5 kg of food per 0.887 m². Another maker allows at most 27 to 39 kg of food in a whole door, by model [S4].</td><td>refuted</td></tr>
<tr><td>Any small change alters these results</td><td>changed results also when hinge friction and door density move by only 5 % (the harmless change)</td><td>34 attempts, each with +5 % and with −5 %: 0 of 68 change. Refrigerators with two doors side by side (French doors): 1 of 40 [E5].</td><td>refuted</td></tr>
<tr><td>Only one of the two errors matters</td><td>one part alone giving all six changes</td><td>Six attempts change with both parts (three with a single door, three with French doors). Neither part alone gives all six: one changes with the seal alone, three with the mass alone, and two change whichever part is used alone: 1 + 3 + 2 = 6 [E6].</td><td>refuted; both count</td></tr>
</tbody></table></div></section>
<section id="fix"><h2>8. The correction and why it works</h2>
<figure><pre># fridge.py, for every upright door
torque  = 25 * arm - frictionloss     # eq. (2)
density = 36.06 * face / volume       # eqs. (3), (7)
# kitchen.py: closing torque on the hinge
#   closing torque: full at 0 rad, fades to 0 at 0.07 rad</pre>
<figcaption>Listing 2. The core of the demonstration correction, shortened from demo.diff. It changes the refrigerator doors only (arm = <var>r</var>, frictionloss = <var>c</var>, face = <var>A</var>, volume = <var>V</var>; in scene B the density becomes 25.1 kg / 0.104 m³ = 241 kg/m³); the hinge friction and damping, the robot and the recorded motion stay as they were.</figcaption></figure>
{s10}
<div class="scroll"><table><thead><tr><th>Quantity</th><th>As is</th><th>Corrected</th><th>Real</th></tr></thead><tbody>
<tr><td>Pull that opens the door, scene A</td><td>2.4 N</td><td>25.0 N</td><td>25 N (15 to 35) [S1]</td></tr>
<tr><td>Door mass, scene B</td><td>104 kg</td><td>25.1 kg</td><td>25.2 kg, eq. (3)</td></tr>
<tr><td>Largest door angle, scene A (the end stop at 1.571 is slightly springy, so a door can pass it by a few thousandths)</td><td>1.574 rad</td><td>0.001 rad</td><td>–</td></tr>
<tr><td>Largest door angle, scene B (as is, the hand pushes the door over the last part, after the goal)</td><td>1.574 rad</td><td>1.321 rad</td><td>–</td></tr>
<tr><td>Results that change, independent check, 26 attempts [E9]</td><td>–</td><td>3 (all success to failure)</td><td>–</td></tr>
</tbody></table></div>
<p>The seal only ever pulls the door shut; it never pushes it open. The lighter door is easier to speed up, but it also stops sooner. The correction is a demonstration, not the final repair.</p></section>
<section id="open"><h2>9. What remains open</h2>
<div class="scroll"><table><thead><tr><th>Open point</th><th>Bearing on the result</th></tr></thead><tbody>
<tr><td>The effect is moderate and uneven. Single door: attempts 17 to 33, used for the first formal test, show 0 of 17 changes. Adding attempts 0 to 16 gives 3 of 34 (attempts 0, 2 and 13), but this count confirms nothing: attempts 0 and 2 had already been seen to change with this same correction. French doors: 3 of 20 change, against 1 of 40 with the ±5 % change [E5].</td><td>The size of the effect is uncertain.</td></tr>
<tr><td>The independent check, made by the Judge of this case and not by its author, on attempts nobody had corrected before (single door 34 to 49, French doors 20 to 29): "3 of 26 results change (3 success to failure, 0 failure to success); a harmless change flips 0 of 52: flips" [E9].</td><td>It passes (<i>p</i> = 0.034, the chance of a count at least this uneven if the correction mattered no more than the harmless change), but with the smallest count that can pass. The Judge's notes find that in one of the three (attempt 43) the hand happened to stay in touch and drag the door shut, which is not the coasting or the seal shown here.</td></tr>
<tr><td>In scene A the pull misses 25 N by only 1.1 N, and 4 of 13 real appliances need less than this pull (step 8).</td><td>The robot might open a real door with such a weaker seal; scene B does not depend on the seal.</td></tr>
<tr><td>How much food a door carries. The full test load of [S2] was used. With an empty door, 3 of attempts 17 to 33 change instead of 0 [E5].</td><td>In these attempts a lighter door made the effect larger.</td></tr>
<tr><td>The spread of real seals, 15 to 35 N. At 35 N, 2 of attempts 17 to 33 change [E5].</td><td>25 N is the middle value, fixed before any corrected run.</td></tr>
<tr><td>The seal's straight-line fading is a simplification of the measured curve (Figure 4).</td><td>Small: the seal acts only over the first 4°.</td></tr>
</tbody></table></div></section>
<section id="sources"><h2>Sources</h2>
<p><b>References</b> (numbers as in the case)</p><ul class="src">
<li>[S1] A. Jain, H. Nguyen, M. Rath, J. Okerman, C. C. Kemp, "The Complex Structure of Simple Devices", BioRob 2010, Fig. 1 (top), Fig. 7 (left), Sec. IV-D: "The force profile thus has a high peak when the door is closed and is very small after that." https://sites-gatech-edu.wpmucdn.com/231/files/2016/05/biorob10_everyday_mechanics.pdf?bid=231</li>
<li>[S2] M. N. Kapadia, P. D. Sonawane, A. Marhatta, "Experimentation &amp; Analysis of Door Sag for Refrigerator", IJRTE 8(2), 2019, Sections V.B, V.F, VII.B: door 1276 × 695 × 71 mm, 13.45 kg, food load 18.53 kg. https://www.ijrte.org/wp-content/uploads/papers/v8i2/B3034078219.pdf</li>
<li>[S3] 16 CFR 1750.5 (a)(1): 66.7 N (15 lb) along the latch edge, from the inside. https://www.govinfo.gov/content/pkg/CFR-2002-title16-vol2/html/CFR-2002-title16-vol2-chapII-subchapF.htm</li>
<li>[S4] GE Appliances, "Top Freezer Refrigerator - Door Bin &amp; Door Shelf Weight Limits": fresh-food door 60 lb (18 cu. ft.) to 87 lb (25 cu. ft.). https://products.geappliances.com/appliance/gea-support-search-content?contentId=22251</li>
<li>[S5] MuJoCo 3.3.1 XML reference, body/geom, density: "The internal default of 1000 is the density of water in SI units." https://mujoco.readthedocs.io/en/3.3.1/XMLreference.html</li></ul>
<p><b>Evidence</b> (paths in the case directory)</p><ul class="src">
<li>[E1] Logs runs/as_is, runs/corrected (scene A, seed 2), runs/as_is_s0, runs/corrected_s0 (scene B, seed 0); evidence/pull_*.csv from door_pull.py; key.mp4, coast.mp4.</li>
<li>[E2] evidence/doors_as_is.jsonl, doors_corrected.jsonl (compiled models: mass, inertia, face, handle distance, closing torque), from check_model.py.</li>
<li>[E3] evidence/coast.json, from coast.py.</li>
<li>[E4] evidence/demo_coast.txt, from demo_coast.py.</li>
<li>[E5] evidence/flips.md (single door, seeds 0–33), flips_middle_third.md, flips_french_0-19.md, sensitivity_middle_third.md.</li>
<li>[E6] evidence/parts.md: each part alone on the six flipping runs.</li>
<li>[E7] robocasa at the pinned commit: models/assets/fixtures/fridges/*/model.xml, models/fixtures/fridge.py, cabinet_panels.py line 670; GitHub issue searches.</li>
<li>[E8] evidence/contacts.json, from contacts.py: when the hand touches the door of scene B, and the single-sample pull in scene A.</li>
<li>[E9] runs/judge/flips_pooled.json: the independent check, made by the Judge of this case; not part of the counts in [E5].</li></ul></section>
</main></body></html>
'''
open(out,"w").write(html); print("peak corrected pull 50ms",round(pk,1), len(html))
