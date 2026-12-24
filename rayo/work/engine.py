"""Cut-out puppet engine: every frame is a pure function of t."""
import cv2,numpy as np,skia,math,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
cv2.setNumThreads(1)
BGR=lambda h:(int(h[5:7],16),int(h[3:5],16),int(h[1:3],16))
def ss(a,b,x): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def spring(t,f=2.6,z=.32):   # 0->1 with overshoot
    if t<=0: return 0.
    w=2*math.pi*f; return 1-math.exp(-z*w*t)*(math.cos(w*math.sqrt(1-z*z)*t)+z/math.sqrt(1-z*z)*math.sin(w*math.sqrt(1-z*z)*t))
def noise(t,s): return (math.sin(t*2.13+s*1.7)+math.sin(t*3.71+s*4.1)*.6+math.sin(t*5.9+s*2.3)*.35)/1.95
# pose table, in "p" units (4x upscale of the source drawing)
# eyes: (cx,cy,rx,ry); mouth warp: (cx,top,bottom,halfw,angle,chin) ; draw: (cx,cy,halfw,curve,angle)
P=dict(
 talk=dict(f=(385,650),h=290,neck=(400,775),eyes=[(336,656,24,28),(429,652,27,29)],warp=(393,706,757,46,-9,772),pins=[]),
 finger=dict(f=(385,645),h=290,neck=(400,770),eyes=[(330,656,23,27),(422,648,27,29)],warp=(388,701,746,48,-12,768),pins=[((225,770),130,(270,960),'hand')]),
 smug=dict(f=(390,655),h=290,neck=(405,775),eyes=[],draw=(404,722,44,1,-9),pins=[]),
 three=dict(f=(410,490),h=290,neck=(415,625),eyes=[(355,490,24,26),(442,498,28,28)],draw=(393,563,30,0,3),pins=[((235,600),130,(330,790),'hand')]),
 sign=dict(f=(390,600),h=290,neck=(400,735),eyes=[],draw=(380,683,32,-1,0),pins=[]),
 phones=dict(f=(400,440),h=290,neck=(400,585),eyes=[(339,470,25,27),(433,466,30,30)],draw=(384,543,36,0,-2),pins=[]),
 hero=dict(f=(385,390),h=250,neck=(375,515),eyes=[(343,400,20,20),(423,394,24,23)],draw=(388,440,38,1,-8),pins=[((170,640),190,(330,560),'cape')]),
 scared=dict(f=(340,570),h=450,neck=(345,775),eyes=[(265,562,39,42),(398,554,45,45)],pup=[(265,564),(388,560)],pr=13,warp=(330,656,730,56,0,757),pins=[]),
 whisper=dict(f=(440,650),h=640,neck=(400,930),eyes=[(345,688,57,49),(520,693,43,46)],warp=(455,807,866,30,0,900),pins=[((600,860),150,(610,1090),'hand')]),
 ragehs=dict(f=(350,520),h=480,neck=(360,770),eyes=[],pup=[(330,548),(394,536)],pr=0,warp=(355,640,745,86,-6,775),pins=[],full=1),
 desk=dict(f=(2750,1450),h=1150,neck=(2850,1960),eyes=[(2578,1545,86,86),(2904,1480,100,97)],warp=(2820,1690,1895,168,-10,1960),pins=[((3760,1320),420,(3560,1960),'pad'),((2330,1960),260,(2480,2360),'hand')]),
 shock=dict(f=(2740,880),h=1300,neck=(2800,1480),eyes=[(2510,825,98,133),(2942,890,126,149)],pup=[(2510,855),(2905,905)],pr=50,warp=(2690,1100,1360,165,3,1440),pins=[]),
 rage=dict(f=(1530,1950),h=2200,neck=(1540,3300),eyes=[],pup=[(1155,1985),(1890,1965)],pr=60,warp=(1535,2420,3080,480,0,3260),pins=[],full=1),
 phone=dict(f=(1450,2330),h=2400,neck=(1650,3300),eyes=[(1020,2300,240,120),(1850,2215,275,140)],draw=(1500,2875,185,-1,0),pins=[],full=1,lid=1),
 side=dict(f=(1290,780),h=900,neck=(1190,1060),eyes=[(1330,712,64,74)],mc=(1392,905,47,.7,4),chin=1045,pins=[((1560,1240),330,(1100,1300),'hand')]),
 low=dict(f=(1350,420),h=520,neck=(1350,625),eyes=[(1258,400,46,32),(1437,400,46,32)],mc=(1345,494,66,.7,-4),chin=605,pins=[((880,1090),420,(1180,800),'cape'),((1880,1060),360,(1560,800),'capeR')]),
 high=dict(f=(1400,700),h=640,neck=(1400,915),eyes=[(1263,690,66,64),(1502,660,66,64)],pup=[(1283,682),(1487,660)],pr=27,mc=(1405,846,44,-.6,-4),chin=912,pins=[]),
 ots=dict(f=(1390,760),h=1000,neck=(1390,1060),eyes=[],pins=[((880,1200),230,(960,1400),'hand'),((2030,1150),230,(1850,1400),'handR')]),
 throw=dict(f=(1850,2450),h=720,neck=(1790,2830),eyes=[(1775,2480,76,54),(2000,2475,58,52)],warp=(1845,2615,2745,120,3,2800),pins=[((1050,2380),300,(1330,2800),'hand')],full=1),
)
TWO={'ragehs','scared','whisper','talk','finger','smug','three','sign','phones','hero'}
_c={}; PM=False; NAT=.66
def sprite(n):
    if n in _c: return _c[n]
    d=P[n]; k=2 if n in TWO else 1
    if n in('side','low','high','ots'): k=1
    im=cv2.imread(f'q_{n}.png' if k==2 else (f'P_{n}.png' if n in('desk','throw') else f'p_{n}.png'))
    if d.get('full'): a=np.full(im.shape[:2],255,np.uint8)
    else:
        a=cv2.imread(f'F_{n}.png',0); 
        if a.shape!=im.shape[:2]: a=cv2.resize(a,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_AREA)
    im=np.dstack([im,a])
    if n in('desk','shock','rage','phone','throw'): im=cv2.resize(im,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); k=.5
    # clean plate for mouth
    clean=None
    if 'draw' in d:
        cx,cy,hw,cu,an=d['draw']; r=[int((cx-hw*1.7)*k),int((cy-hw*1.0)*k),int((cx+hw*1.7)*k),int((cy+hw*1.0)*k)]
        pt=im[r[1]:r[3],r[0]:r[2],:3].copy(); g=pt.astype(np.float32).sum(2); bg=cv2.medianBlur(pt,int(hw*k*.6)//2*2+1 if hw*k<120 else 71)
        m=((cv2.GaussianBlur(bg,(0,0),6).astype(np.float32).sum(2)-g)>22).astype(np.uint8)
        yy,xx=np.mgrid[:m.shape[0],:m.shape[1]]; el=((xx-m.shape[1]/2)/(hw*k*1.32))**2+((yy-m.shape[0]/2)/(hw*k*.62))**2<1
        m=cv2.dilate(m&el.astype(np.uint8),np.ones((int(6*k)|1 if k>=1 else 9,)*2)); clean=(r,cv2.inpaint(pt,m,5,cv2.INPAINT_TELEA))
    if os.path.exists(f'C_{n}.npz'): z=np.load(f'C_{n}.npz'); clean=(tuple(int(v) for v in z['r']),z['pt'])
    _c[n]=(im,k,clean); return _c[n]
def sk(w,h,arr=None):
    s=skia.Surface(np.zeros((h,w,4),np.uint8) if arr is None else arr); return s
def paint(c,st=None,w=1): 
    p=skia.Paint(AntiAlias=True,Color=skia.Color(*c)); 
    if st: p.setStyle(skia.Paint.kStroke_Style);p.setStrokeWidth(w);p.setStrokeCap(skia.Paint.kRound_Cap);p.setStrokeJoin(skia.Paint.kRound_Join)
    return p
def over(dst,rgba,x,y):   # premultiplied RGBA from skia onto BGR(A) at x,y
    h,w=rgba.shape[:2];H,W=dst.shape[:2];x0,y0=max(0,x),max(0,y);x1,y1=min(W,x+w),min(H,y+h)
    if x1<=x0 or y1<=y0: return
    s=rgba[y0-y:y1-y,x0-x:x1-x].astype(np.float32); d=dst[y0:y1,x0:x1,:3]; a=s[...,3:]/255
    dst[y0:y1,x0:x1,:3]=np.clip(d*(1-a)+s[...,2::-1]*(a if not PM else 1),0,255).astype(np.uint8)
MS=dict(shock=1.42,scared=1.45,ragehs=1.18,whisper=1.35,desk=1.1,throw=1.0)
def mspec(n):
    """mouth centre, half width, smile curve, angle, chin height (p units)"""
    d=P[n]
    if n in _m: return _m[n]
    if 'mc' in d: v=(*d['mc'],d['chin'])
    elif 'draw' in d: cx,cy,hw,cu,an=d['draw']; v=(cx,cy,hw*1.0,cu,an,cy+d['h']*.155)
    elif 'warp' in d: cx,t,b,hw,an,ch=d['warp']; v=(cx,t*.66+b*.34,hw*.74*MS.get(n,1),DC.get(n,0),an,ch)
    else: v=None
    _m[n]=v; return v
_m={}
def draw_mouth(T,n,k,m):
    cx,cy,hw,cu,an,ch=mspec(n); wd,up,dn,tt,tb,tg,rd=m; R=int(hw*k*2.1); X0,Y0=int(cx*k)-R,int(cy*k)-R
    buf=np.zeros((2*R,2*R,4),np.uint8); s=skia.Surface(buf); c=s.getCanvas(); c.translate(cx*k-X0,cy*k-Y0); c.rotate(an); h=hw*k; W=h*wd; U=h*up; D=h*dn; cv=cu*h*.16
    lw=h*.085; ink=(24,12,16)
    if D+U<h*.07:
        p=skia.Path(); p.moveTo(-W,-cv*.7); p.quadTo(0,cv*1.3,W,-cv*.7); c.drawPath(p,paint(ink,1,lw*1.15)); s.flushAndSubmit(); over(T,skia_rgba(buf),X0,Y0); return
    q=.30+.28*rd; e=-cv*.7*(1-rd)   # corners soften and round up for O / U
    p=skia.Path(); p.moveTo(-W,e); p.cubicTo(-W*(1-.1*rd),e-U*(.5+.8*rd),-W*q,-U+cv*.3,0,-U+cv*.3); p.cubicTo(W*q,-U+cv*.3,W*(1-.1*rd),e-U*(.5+.8*rd),W,e)
    p.cubicTo(W*(1.0+.02*rd),e+D*.62,W*(.62),D,0,D); p.cubicTo(-W*.62,D,-W*(1.0+.02*rd),e+D*.62,-W,e); p.close()
    c.drawPath(p,paint((92,20,30))); c.save(); c.clipPath(p,skia.ClipOp.kIntersect,True); H=U+D
    c.drawOval(skia.Rect.MakeLTRB(-W*.75,-U+H*.22,W*.75,D*1.2),paint((58,10,20)))
    if tg>.05:
        ty=D-H*(.12+.34*tg); c.drawOval(skia.Rect.MakeLTRB(-W*.58,ty,W*.62,ty+H*1.1),paint((214,92,94))); c.drawOval(skia.Rect.MakeLTRB(-W*.30,ty+H*.05,W*.12,ty+H*.17),paint((236,138,134)))
    if tt>.12:
        th=min(H*.62,h*.27)*tt; g=skia.Path(); g.moveTo(-W*1.1,-U-h); g.lineTo(W*1.1,-U-h); g.lineTo(W*.94,e+th*.55); g.quadTo(0,-U+cv*.6+th*1.35,-W*.94,e+th*.55); g.close(); c.drawPath(g,paint((252,250,244))); c.drawPath(g,paint((120,70,76),1,lw*.35))
    if tb>.12: th=H*.36*tb; c.drawRect(skia.Rect.MakeLTRB(-W,D-th,W,D+h),paint((240,236,228))); c.drawLine(-W,D-th,W,D-th,paint((120,70,76),1,lw*.4))
    c.restore(); c.drawPath(p,paint(ink,1,lw))
    if D>h*.22: l=skia.Path(); y=D+h*.17; l.moveTo(-W*.24,y); l.quadTo(0,y+h*.05,W*.24,y); c.drawPath(l,paint((190,104,88),1,lw*.6))
    s.flushAndSubmit(); over(T,skia_rgba(buf),X0,Y0)
RM=np.array([(240,205),(270,186),(380,193),(470,183),(545,157),(565,160),(602,200),(642,290),(658,380),(648,480),(614,538),(560,550),(430,531),(330,548),(270,558),(212,522),(182,430),(182,340),(203,260)],np.float32)+[350,1000]
def rage_mouth(im,m):
    """the artist's own screaming mouth as a separate part: opened, closed and narrowed per syllable"""
    if 'rm' not in _m:
        M=np.zeros(im.shape[:2],np.uint8); cv2.fillPoly(M,[RM.astype(np.int32)],255); G=cv2.dilate(M,np.ones((9,9))); c=im[...,:3].astype(np.float32); y0,y1,x0,x1=1100,1620,460,1070
        c=c[y0:y1,x0:x1]; g=G[y0:y1,x0:x1]; ring=((cv2.dilate(g,np.ones((7,7)))==0)&(c[...,2]>170)&(c.min(2)<190)&(c[...,1]>70)).astype(np.uint8); ring[:, :]=cv2.erode(ring,np.ones((9,9))); ring[470:]=0
        acc=np.zeros_like(c);W=np.zeros(c.shape[:2],np.float32);s=14.
        for i in range(6):
            w=cv2.GaussianBlur(ring.astype(np.float32),(0,0),s);a=cv2.GaussianBlur(c*ring[...,None],(0,0),s);q=np.clip(w/.05,0,1)*(1-W);acc+=a/np.maximum(w,1e-4)[...,None]*q[...,None];W+=q;s*=1.6
        f=cv2.GaussianBlur((g>0).astype(np.float32),(0,0),4)[...,None]; b=im.copy(); b[y0:y1,x0:x1,:3]=(c*(1-f)+acc/np.maximum(W,1e-3)[...,None]*f).clip(0,255); b=b
        t=im.copy(); t[...,3]=cv2.GaussianBlur(M,(0,0),1.3); _m['rm']=(b,t)
    b,t=_m['rm']; wd,up,dn,*_=m; T=b.copy(); sy=.17+.86*min(1,dn+.10*up)/.98; sx=.70+.30*min(1,wd); cx,cy=770.,1190.
    A=np.float32([[sx,0,cx*(1-sx)],[0,sy,cy*(1-sy)+22*(1-sy)*4]]); y0,y1,x0,x1=1100,1640,460,1070; A[0,2]-=x0; A[1,2]-=y0
    g=cv2.warpAffine(t,A,(x1-x0,y1-y0),flags=cv2.INTER_AREA); a=g[...,3:]/255.; T[y0:y1,x0:x1,:3]=T[y0:y1,x0:x1,:3]*(1-a)+g[...,:3]*a; return T
def face(n,m,blink,look):
    """returns texture with blink / gaze / mouth applied. m = viseme vector or None for the original drawing"""
    im,k,clean=sprite(n); d=P[n]; T=im
    if n=='rage': return rage_mouth(im,m)
    if blink<=0 and look is None and m is None: return im
    T=im.copy()
    if m is not None and clean and mspec(n):
        (x0,y0,x1,y1),pt=clean; T[y0:y1,x0:x1,:3]=pt; draw_mouth(T,n,k,m)
    if look is not None and d.get('pr'):
        for (px,py) in d['pup']:
            r=d['pr']*k; e=min(d['eyes'],key=lambda e:abs(e[0]-px)) if d['eyes'] else (px,py,170,150); X,Y=int(px*k),int(py*k)
            wv=T[int((py-d['pr']*1.75)*k),X,:3].tolist(); cv2.circle(T,(X,Y),int(r*1.4),wv+[255],-1,cv2.LINE_AA)
            lx,ly=look; nx=px+lx*e[2]*.5; ny=py+ly*e[3]*.45
            q=(int(nx*k*16),int(ny*k*16)); cv2.circle(T,q,int(r*1.02*16),(16,14,22,255),-1,cv2.LINE_AA,4); cv2.circle(T,(q[0]-int(r*5),q[1]-int(r*5)),int(r*.3*16),(255,255,255,255),-1,cv2.LINE_AA,4)
    if blink>0:
        for (ex,ey,rx,ry) in d['eyes']:
            R=1.19; x0,y0=int((ex-rx*1.3)*k),int((ey-ry*1.3)*k); w,h=int(rx*2.6*k),int(ry*2.6*k)
            col=max((np.median(T[int((ey+q*ry)*k)-2:int((ey+q*ry)*k)+3,int((ex-rx*.4)*k):int((ex+rx*.4)*k),:3].reshape(-1,3),0) for q in(-1.3,-1.45,1.42)),key=lambda c:c[1])
            buf=np.zeros((h,w,4),np.uint8); s=skia.Surface(buf); c=s.getCanvas(); c.translate(ex*k-x0,ey*k-y0)
            c.save(); c.clipRect(skia.Rect.MakeLTRB(-w,-h,w,-ry*R*k+2*ry*R*k*blink)); E=skia.Rect.MakeLTRB(-rx*R*k,-ry*R*k,rx*R*k,ry*R*k)
            c.drawOval(E,paint((int(col[2]),int(col[1]),int(col[0])))); c.restore()
            yy=(-1+2*blink)*ry*R*k*.93; hwx=rx*R*k*math.sqrt(max(.05,1-min(.97,abs(-1+2*blink)*.8)**2)); q=skia.Path(); q.moveTo(-hwx,yy*.8); q.quadTo(0,yy*1.15+ry*k*.1,hwx,yy*.8); c.drawPath(q,paint((20,14,16),1,max(2.5,rx*k*.13)))
            s.flushAndSubmit(); over(T,skia_rgba(buf),x0,y0)
    return T
DC=dict(talk=1,finger=1,whisper=0,scared=-1,shock=-1,desk=1,throw=-1,ragehs=-1)
def skia_rgba(b): return b if skia.kN32_ColorType==skia.kRGBA_8888_ColorType else b[...,[2,1,0,3]]
def warp(n,T,W,H,A,st):
    """A: 2x3 p-units -> screen. st: dict(o, head=(ang,dx,dy), breathe, pins{name:(ang,dx,dy)}, ws)"""
    im,k,_=sprite(n); d=P[n]; q=4; gw,gh=W//q+2,H//q+2
    X,Y=np.meshgrid(np.arange(gw,dtype=np.float32)*q,np.arange(gh,dtype=np.float32)*q)
    I=cv2.invertAffineTransform(np.float64(A)); x=(I[0,0]*X+I[0,1]*Y+I[0,2]).astype(np.float32); y=(I[1,0]*X+I[1,1]*Y+I[1,2]).astype(np.float32)
    h=d['h']; nx,ny=d['neck']
    # breathing
    b=st.get('breathe',0); y=y+b*h*ss(ny+h*1.4,ny,y)
    for (c,r,pv,name) in d['pins']:
        a,dx,dy=st['pins'].get(name,(0,0,0)); w=1-ss(.45,1,np.hypot(x-c[0],y-c[1])/r)
        if name[:4]=='cape': a=a+dx*np.sin((x-pv[0])/60.+dy)*.5
        ca=-a*w; rx,ry=x-pv[0],y-pv[1]; xn=pv[0]+rx*np.cos(ca)-ry*np.sin(ca); yn=pv[1]+rx*np.sin(ca)+ry*np.cos(ca)
        if name[:4]!='cape': xn-=dx*w*h; yn-=dy*w*h
        x,y=xn,yn
    a,dx,dy=st['head']; w=ss(ny+h*.10,ny-h*.22,y)
    if d.get('full'): fx,fy=d['f']; w=w*(1-ss(h*.62,h*.95,np.hypot(x-fx,(y-fy))))
    rx,ry=x-nx-dx*h*w,y-ny-dy*h*w; ca=-a*w; x=nx+rx*np.cos(ca)-ry*np.sin(ca); y=ny+rx*np.sin(ca)+ry*np.cos(ca)
    if mspec(n) and st.get('m') is not None:   # jaw: chin follows the mouth
        cx,cy,hw,cu,an,ch=mspec(n); jd=hw*st['m'][2]*(.26 if n!='rage' else .10); lo=ch+h*.02; w=ss(cy-hw*.1,ch,y)*(1-ss(lo,lo+h*.20,y))*(1-ss(.10,.40,np.abs(x-cx)/h)); y=y-jd*w
    x=(x*k).astype(np.float32); y=(y*k).astype(np.float32); mx=cv2.resize(x,(gw*q,gh*q),interpolation=cv2.INTER_LINEAR); my=cv2.resize(y,(gw*q,gh*q),interpolation=cv2.INTER_LINEAR)
    # cv2.resize is centre aligned: shift back
    M=np.float32([[1,0,(q-1)/2],[0,1,(q-1)/2]]); mx=cv2.warpAffine(mx,M,(W,H),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP); my=cv2.warpAffine(my,M,(W,H),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
    return cv2.remap(T,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE if d.get('full') else cv2.BORDER_CONSTANT,borderValue=0)
def aff(f,scr,s,rot=0,sx=1,sy=1):
    c,n=math.cos(rot),math.sin(rot); M=np.array([[c*s*sx,-n*s*sy],[n*s*sx,c*s*sy]]); t=np.array(scr)-M@np.array(f); return np.hstack([M,t[:,None]])
