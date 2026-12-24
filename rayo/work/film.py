import sys
from engine import *
from timeline import *
from visemes import shape,REST
from bidi.algorithm import get_display
VERT=len(sys.argv)>1 and sys.argv[1]=='v'
W,H=(1080,1920) if VERT else (1920,1080)
V=lambda v,h: v if VERT else h
env=np.load('env.npy') if os.path.exists('env.npy') else np.zeros(NF)
PL=cv2.imread('P_plate.png'); PL=cv2.GaussianBlur(PL,(0,0),2.2)
def tf(path,wg):
    t=skia.Typeface.MakeFromFile(path); a=skia.FontArguments(); co=skia.FontArguments.VariationPosition.Coordinates([skia.FontArguments.VariationPosition.Coordinate(int.from_bytes(b'wght','big'),wg)])
    a.setVariationDesignPosition(skia.FontArguments.VariationPosition(co)); return t.makeClone(a)
HE,LA=tf('he.ttf',650),tf('la.ttf',650)
def runs(txt,size):
    out=[];x=0
    for ch in get_display(txt):
        f=skia.Font(HE if '\u0590'<=ch<='\u05ff' or ch==' ' else LA,size); f.setSubpixel(True); out.append((ch,x,f)); x+=f.measureText(ch)
    return out,x
def text(c,txt,x,y,size,col=(255,255,255),stroke=None,sw=0,align='c'):
    r,w=runs(txt,size); x-= w/2 if align=='c' else w if align=='r' else 0
    if stroke:
        for ch,dx,f in r: c.drawString(ch,x+dx,y,f,paint(stroke,1,sw))
    for ch,dx,f in r: c.drawString(ch,x+dx,y,f,paint(col))
    return w
def layer(fr,fn,blur=0):
    buf=np.zeros((H,W,4),np.uint8); s=skia.Surface(buf); c=s.getCanvas(); fn(c); s.flushAndSubmit(); b=skia_rgba(buf)
    if blur: b=cv2.GaussianBlur(b,(0,0),blur)
    a=b[...,3:]; ys=np.flatnonzero(a.any((1,2))); 
    if len(ys): over(fr,b[ys[0]:ys[-1]+1],0,int(ys[0]))
def bg(cx,cy,vw,roll=0,tint=None,ta=0,dark=1.):
    s=W/(vw*4); M=aff((cx*4,cy*4),(W/2,H/2),s,roll); f=cv2.warpAffine(PL,M[:2],(W,H),flags=cv2.INTER_AREA if s<.6 else cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    if dark!=1 or tint: f=(f*dark*(1-ta)+np.array(tint or (0,0,0),np.float32)*ta).clip(0,255).astype(np.uint8)
    return f
def comp(f,g):
    a=g[...,3:].astype(np.float32)/255; return (f*(1-a)+g[...,:3]*a).astype(np.uint8)
def mouth(s,lt,i):
    """viseme pose for this frame, scaled a little by how loud the syllable is"""
    if not s['c'] or s['c'][0]==3 : return REST.copy()
    at=lt-s['pre']+s['c'][1]; m=shape(s['c'][0],at) if s['c'][1]-.06<=at<=s['c'][2]+.03 else REST.copy()
    e=env[max(0,i-1):i+2].max()/max(.05,env[s['f0']:s['f1']].max()); g=(.78+.34*min(1,e))*GAIN.get(s['n'],1); m[1:3]*=g; m[0]*=1+.06*(g-1); return m
GAIN=dict(hi=1.15,title=1.1,lag=1.2,rage=1.05,throw=1.15,whisper=.72,sticky=.72,deadpan=.62,sign=.75,smug=.85,shock=1.15)
SCREAM=np.array([.92,.24,1.05,1.,0.,.75,.45]); SMALL=np.array([.42,.10,.22,0.,0.,.1,1.])
def lerp(a,b,q): return a*(1-q)+b*q
def blinkf(lt,times):
    b=0
    for q in times:
        d=(lt-q)/.07
        if -1<d<2: b=max(b,1-abs(d) if d<0 else 1 if d<.6 else max(0,1-(d-.6)/1.4))
    return min(1,b)
def sub(fr,s,lt):
    if not s['sub'] or (s['c'] and lt<s['pre']-.05): return
    sz=V(58,46); r,w=runs(s['sub'],sz)
    lines=[s['sub']]
    if w>W*V(.86,.8): ws=s['sub'].split(' '); m=(len(ws)+1)//2; lines=[' '.join(ws[:m]),' '.join(ws[m:])]
    y0=V({'sign':1560,'rage':1790}.get(s['n'],1500),1046 if s['n'] in('sign','rage','lag') else 985)-(len(lines)-1)*sz*1.35
    def d(c):
        for i,l in enumerate(lines):
            _,w=runs(l,sz); y=y0+i*sz*1.36; c.drawRect(skia.Rect.MakeLTRB(W/2-w/2-18,y-sz*.92,W/2+w/2+18,y+sz*.36),skia.Paint(Color=skia.Color(18,14,18,175))); text(c,l,W/2,y,sz)
    layer(fr,d)
# title + logo cut from the user's own artwork
_t={}
def art(n):
    if n in _t: return _t[n]
    D=cv2.imread('p_desk.png'); L=cv2.imread('P_plate.png'); x0,y0,x1,y1=dict(title=(300,14,1035,262),logo=(22,20,226,170))[n]
    a=D[y0*4:y1*4,x0*4:x1*4]; b=L[y0*4:y1*4,x0*4:x1*4]
    hsv=cv2.cvtColor(a,cv2.COLOR_BGR2HSV); hot=((hsv[...,0]<34)|(hsv[...,0]>170))&(hsv[...,1]>120)&(hsv[...,2]>90)
    if n=='title':
        m=hot.copy(); m[:, :]&=True; K=np.load('A_kid.npy')[y0*4:y1*4,x0*4:x1*4]; m&=~K
    else:
        gm=np.full(a.shape[:2],cv2.GC_PR_BGD,np.uint8); poly=(np.array([(28,48),(38,38),(165,28),(200,24),(204,62),(192,80),(214,98),(220,138),(196,146),(170,152),(140,156),(66,166),(48,150),(40,110),(34,96)])-[x0,y0])*4
        mm=np.zeros(a.shape[:2],np.uint8); cv2.fillPoly(mm,[poly.astype(np.int32)],1); br=((hot|(a.min(2)>150))&(mm>0)).astype(np.uint8); kk,ll,ss_,_=cv2.connectedComponentsWithStats(br); br=np.isin(ll,[j for j in range(1,kk) if ss_[j,4]>250]).astype(np.uint8); cam=np.zeros_like(mm); cv2.fillPoly(cam,[((np.array([(118,112),(128,98),(160,96),(166,84),(180,82),(196,84),(200,94),(186,100),(204,96),(219,104),(220,138),(200,146),(178,142),(176,152),(126,155)])-[x0,y0])*4).astype(np.int32)],1); m=(cv2.dilate(br,cv2.getStructuringElement(2,(19,19)))|cam)>0
    m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((13,13))) if n=='title' else m.astype(np.uint8)
    k,l,st,_=cv2.connectedComponentsWithStats(m); keep=np.isin(l,[i for i in range(1,k) if st[i,4]>(500 if n=='title' else 100)]); m=keep.astype(np.uint8)
    if n=='title':
        inv=1-m; k,l,st,_=cv2.connectedComponentsWithStats(inv); 
        for i in range(1,k):
            if st[i,4]<2500: m[l==i]=1
    al=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.6)[...,None]*255; im=np.dstack([a.astype(np.float32),al]).astype(np.uint8)
    _t[n]=cv2.resize(im,None,fx=.6,fy=.6,interpolation=cv2.INTER_AREA); return _t[n]
def place(fr,im,x,y,s,rot=0,sq=1.):
    h,w=im.shape[:2]; M=aff((w/2,h/2),(x,y),s,rot,sq,2-sq); g=cv2.warpAffine(im,M[:2],(W,H),flags=cv2.INTER_LINEAR,borderValue=0); return comp(fr,g)
def pickle(c,x,y,s,rot,wob=0,bite=0):
    c.save(); c.translate(x,y); c.rotate(rot); c.scale(s*(1+wob),s*(1-wob))
    p=skia.Path(); p.moveTo(-60,-190); p.cubicTo(-10,-250,75,-215,85,-120); p.cubicTo(100,-20,105,90,70,175); p.cubicTo(40,240,-35,245,-68,180); p.cubicTo(-105,95,-60,20,-72,-60); p.cubicTo(-80,-110,-90,-150,-60,-190); p.close()
    if bite:
        q=skia.Path(); [q.addCircle(bx,by,br) for bx,by,br in((70,-215,48),(15,-240,46),(108,-160,40))]; p=skia.Op(p,q,skia.PathOp.kDifference_PathOp)
    c.drawPath(p,paint((74,168,52))); c.save(); c.clipPath(p,skia.ClipOp.kIntersect,True)
    c.drawOval(skia.Rect.MakeLTRB(10,-230,140,260),paint((48,130,40)))
    for i,(a,b,r) in enumerate([(-30,-130,15),(25,-80,18),(-40,-30,14),(30,10,17),(-28,70,16),(38,95,14),(-20,150,15),(45,170,12),(5,-175,12)]):
        c.drawCircle(a+4,b+5,r,paint((40,112,34))); c.drawCircle(a,b,r,paint((112,200,72))); c.drawCircle(a-r*.3,b-r*.35,r*.35,paint((214,245,170)))
    h=skia.Path(); h.moveTo(-45,-165); h.cubicTo(-68,-110,-50,-60,-52,-10); c.drawPath(h,paint((224,250,190),1,13)); c.restore()
    c.drawPath(p,paint((20,22,14),1,11)); c.restore()
def puppet(fr,n,scr,s,lt,i,S_,**k):
    m=k['m'] if 'm' in k else mouth(S_,(i-S_['f0'])/FPS,i); e=env[max(0,i-1)]/.17 if S_['c'] and S_['c'][0]!=3 else 0
    T=face(n,m,k.get('blink',0),k.get('look'))
    pop=spring(lt,3.2,.34) if k.get('pop',1) else 1; sq=1+(1-pop)*.10
    ha=k.get('ha',0)+.030*noise(lt*1.0,1+len(n))+.02*e*noise(lt*2.2,3); hd=k.get('hd',(0,0)); hy=hd[1]-.022*min(e,1)+.03*(1-pop)
    st=dict(m=m,head=(ha,hd[0]+.012*noise(lt*.9,5),hy),breathe=.012*math.sin(lt*3.2),pins=k.get('pins',{}))
    A=aff(P[n]['f'],scr,s/P[n]['h'],k.get('roll',0),1/sq,sq); g=warp(n,T,W,H,A,st)
    if k.get('light'): 
        L=np.array(k['light'][0],np.float32);q=k['light'][1]; g=g.copy(); g[...,:3]=(g[...,:3]*(1-q+q*L/255*1.5)).clip(0,255)
    return comp(fr,g) if not P[n].get('full') else g[...,:3].copy(),A
_b={}
def angle(n,c,vw,roll,lt,i,s,depth=1.02,**k):
    """a full camera set-up: own background plate + cut-out. c = look-at point, vw = visible width in drawing pixels"""
    if n not in _b: _b[n]=cv2.imread(f'B_{n}.png')
    sc=W/vw; c=(c[0]+5*noise(lt,2),c[1]+4*noise(lt,9)); A=aff(c,(W/2,H/2),sc,roll); fr=cv2.warpAffine(_b[n],A[:2],(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    if k.pop('screen',None) is not None: pass
    f=P[n]['f']; p=A@np.array([f[0],f[1],1.]); return puppet(fr,n,(p[0],p[1]),P[n]['h']*sc*depth,lt,i,s,roll=roll,pop=0,**k)
QS=np.float32([(352,238),(1338,212),(1338,842),(366,866)])
def back(lt,i,s,c,vw,tex):
    if 'ots' not in _b: _b['ots']=cv2.imread('B_ots.png')
    keep=_b['ots']
    if tex is None:   # live game on the monitor
        G=game(); sh=(6*math.sin(lt*50),5*math.sin(lt*41)); tex=cv2.warpAffine(G,np.float32([[1.06,0,-40+sh[0]],[0,1.06,-30+sh[1]]]),(G.shape[1],G.shape[0]),borderMode=cv2.BORDER_REFLECT)
    h,w=tex.shape[:2]; Mx=cv2.getPerspectiveTransform(np.float32([(0,0),(w,0),(w,h),(0,h)]),QS); x0,y0,x1,y1=340,200,1350,880; Mx=np.array([[1,0,-x0],[0,1,-y0],[0,0,1.]])@Mx
    t=cv2.warpPerspective(tex,Mx,(x1-x0,y1-y0),flags=cv2.INTER_AREA); a=cv2.warpPerspective(np.full((h,w),255,np.uint8),Mx,(x1-x0,y1-y0))[...,None]/255.
    b=keep.copy(); b[y0:y1,x0:x1]=b[y0:y1,x0:x1]*(1-a)+t*a; _b['ots']=b
    n=s['n']; mv=1 if n=='ots' else 0
    fr,_=angle('ots',c,vw,0,lt,i,s,m=None,depth=1.04+(.25*ss(.42,1.,lt) if mv else 0),pins={'hand':(.04*math.sin(lt*26)*mv,0,0),'handR':(.05*math.sin(lt*17)*mv,0,0)},ha=.05*math.sin(lt*9)*mv+(0 if mv else .10*spring(lt-.45,2.4,.4)),hd=(0,0 if mv else -.05*spring(lt-.1,3.5,.3)*(1-ss(.35,.6,lt))))
    _b['ots']=keep; return fr
def board_tex():
    if 'bt' not in _b:
        im=np.zeros((840,1300,3),np.uint8); im[:]=(52,20,26); s=skia.Surface(np.zeros((840,1300,4),np.uint8)); buf=np.zeros((840,1300,4),np.uint8); s=skia.Surface(buf); c=s.getCanvas()
        text(c,'טבלת המנצחים',650,170,120,(255,221,64)); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(60,260,1180,230),30,30),paint((255,196,58))); text(c,'1. סבתא_רחל_1948',1190,415,118,(38,16,34),align='r')
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(60,540,1180,190),30,30),paint((72,62,118))); text(c,'2. מלך הגיימינג',1190,675,96,(214,206,240),align='r'); s.flushAndSubmit(); over(im,skia_rgba(buf),0,0); _b['bt']=im
    return _b['bt']
def pov(lt):
    """over his shoulder: the chat with grandma on the phone"""
    im=_b.setdefault('pov',cv2.imread('q_back.png')); st=int(lt>.25)+int(lt>.85)
    if ('chat',st) not in _b:
        w,h=760,1500; buf=np.zeros((h,w,4),np.uint8); s=skia.Surface(buf); c=s.getCanvas(); c.clear(skia.Color(24,20,40)); c.drawRect(skia.Rect.MakeWH(w,290),paint((60,46,104))); text(c,'סבתא רחל',690,220,104,(255,255,255),align='r')
        for j,(tx,y) in enumerate((('קל מדי חחח',400),('עוד סיבוב?',670))):
            if st>j: _,tw=runs(tx,100); c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(700-tw-80,y,710,y+200),50,50),paint((255,196,58))); text(c,tx,670,y+134,100,(38,16,34),align='r')
        if st<2:
            y=400+270*st
            for j in range(3): c.drawCircle(560+j*56,y+90,18,paint((150,140,190)))
        s.flushAndSubmit(); t=skia_rgba(buf)[...,2::-1].copy()
        q=np.float32([(903,490),(1262,560),(1040,1338),(690,1262)]); M=cv2.getPerspectiveTransform(np.float32([(0,0),(w,0),(w,h),(0,h)]),q); tt=cv2.warpPerspective(t,M,(im.shape[1],im.shape[0]),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE)
        f=im.astype(np.float32); a=np.clip((f[...,1]-np.maximum(f[...,0],f[...,2])-25)/60,0,1); a=cv2.GaussianBlur(cv2.dilate(a,np.ones((3,3))),(0,0),.8)[...,None]; o=f.copy(); o[...,1]=np.minimum(f[...,1],np.where(a[...,0]>.02,np.maximum(f[...,0],f[...,2]),f[...,1])); _b[('chat',st)]=(o*(1-a)+tt*a).clip(0,255).astype(np.uint8)
    z=1+.10*lt; vw=V(1340,1392)/z; cy=V(1212,850); return cv2.warpAffine(_b[('chat',st)],aff((V(700,696)+6*noise(lt,2),cy+5*noise(lt,9)),(W/2,H/2),W/vw,V(0,.0)+.012*math.sin(lt*2))[:2],(W,H),flags=cv2.INTER_AREA if W/vw<1 else cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
def rays(fr,cx,cy,t,col,al,n=22,r0=.5):
    def d(c):
        rg=np.random.default_rng(int(t*12)); D=math.hypot(W,H)
        for j in range(n):
            a=j/n*2*math.pi+rg.uniform(-.1,.1); w=rg.uniform(.008,.03); q=D*r0*rg.uniform(.75,1.1); p=skia.Path(); p.moveTo(cx+q*math.cos(a),cy+q*math.sin(a)); p.lineTo(cx+D*math.cos(a-w),cy+D*math.sin(a-w)); p.lineTo(cx+D*math.cos(a+w),cy+D*math.sin(a+w)); p.close(); c.drawPath(p,paint((*col[:3],al) if 0 else col))
    layer(fr,lambda c:d(c)); return fr
def paint2(rgb,a): return skia.Paint(AntiAlias=True,Color=skia.Color(*rgb,int(a)))
def glare(fr):
    yy=np.linspace(0,1,H)[:,None]; xx=np.linspace(0,1,W)[None]; v=1-.35*ss(.55,1.0,np.hypot((xx-.5)*1.15,(yy-.5)*1.15)*1.25); fr[:]=(fr*v[...,None]).astype(np.uint8)
    fr[::4]=(fr[::4]*.88).astype(np.uint8)
def scene(i):
    s=next(q for q in SH if q['f0']<=i<q['f1']); n=s['n']; lt=(i-s['f0'])/FPS; u=lt/s['d']; hx,hy=6*noise(lt+s['t0'],2),5*noise(lt+s['t0'],9)
    C=(W/2+hx,0)
    if n=='hi':
        z=1+.05*u; fr=bg(760,330,V(330,900)/z,.05)
        fr,_=puppet(fr,'desk',(V(520,960)+hx,V(760,560)+hy),V(1000,960)*z,lt+.6,i,s,roll=-.05,pins={'pad':(.10*math.sin(lt*13),0,0),'hand':(.12*math.sin(lt*11),0,0)},pop=0)
        q=spring(lt-.62,2.8,.3)
        if lt>.62: layer(fr,lambda c:pickle(c,V(200,330),V(1950,1500)-V(560,760)*q,V(1.05,1.25)*(.6+.4*q),-14+8*math.sin(lt*14),.06*math.sin(lt*24)*math.exp(-3*(lt-.62))))
    elif n=='title':
        z=1+.05*u; k=.94-.02*spring(lt-.94,3,.3); fr=bg(V(790,700),378,V(425,1230)/z)
        if lt>.94: fr=(fr*.72).astype(np.uint8)
        fr,_=puppet(fr,'desk',(V(480,960)+hx,V(1010,690)+hy),V(700,560)*z,lt,i,s,blink=blinkf(lt,(.5,)),pins={'pad':(.16*math.sin(lt*9),0,-.02),'hand':(.14*math.sin(lt*12),0,0)},hd=(0,-.03*spring(lt-.94,3,.25)))
        if lt>.86:
            q=spring(lt-.86,3,.36); m=art('title'); fr=place(fr,m,W/2,V(420,205)+hy,V(.60,.68)*(2.2-1.2*min(q,1.12)),.05*(1-q)+.012*math.sin(lt*9))
    elif n in('finger','three','sign','phones') and not(n=='phones' and lt>.76):
        cfg=dict(talk=(700,330,640,430,640,.0),finger=(800,300,760,480,690,.04),smug=(860,330,900,510,860,-.03),three=(700,320,680,430,620,0),sign=(740,340,660,370,560,0),phones=(780,330,760,480,720,.0))[n]
        bx,by,vh,hv,hh,rl=cfg; z=1+dict(smug=.10,sign=.03,phones=.12).get(n,.05)*u
        fr=bg(bx-14*u,by,V(330,1000)/(1+.6*(z-1)),rl*.6)
        pins={}; kw={}; o={}
        if n=='finger': pins={'hand':(.10*math.sin(lt*12)*math.exp(-1.2*lt)+.05*math.sin(lt*7),0,-.05*spring(lt,3,.3)+.05)}; kw['blink']=blinkf(lt,(1.1,))
        if n=='talk': kw['blink']=blinkf(lt,(.75,))
        if n=='three': pins={'hand':(.12*math.sin(lt*10),0,0)}; kw['blink']=blinkf(lt,(1.3,)); kw['ha']=-.03
        if n=='smug': kw['ha']=.05*ss(.8,1.1,lt); kw['hd']=(0,-.02*math.sin(lt*6)); 
        if n=='phones': kw['blink']=blinkf(lt,(.35,)); kw['light']=((255,190,120),.35*u)
        fx=dict(three=V(600,1000),finger=V(610,1010),talk=V(560,980)).get(n,W/2)
        fy=V(700,hv) if n!='sign' else V(560,320)
        fr,A=puppet(fr,n,(fx+hx,fy+hy),V(vh,hh)*z,lt,i,s,pins=pins,roll=rl,**kw)
        if n=='sign':
            def d(c):
                m=skia.Matrix(); m.setAll(A[0,0],A[0,1],A[0,2],A[1,0],A[1,1],A[1,2],0,0,1); c.concat(m); c.rotate(.6)
                text(c,'מבחן מחר!',366,888,64,(40,28,24)); text(c,'(חשבון)',366,955,44,(150,40,34)) if VERT else None
            layer(fr,d)
        if n=='phones' : fr=(fr*(1-.15*u)).astype(np.uint8)
    elif n=='hero':   # camera on the floor, looking up
        z=1+.09*u; fr,_=angle('low',(1350,V(650,640)),V(980,2000)/z,V(-.05,-.07)+.03*u,lt,i,s,pins={'cape':(.05*math.sin(lt*6),.10,-lt*9),'capeR':(.05*math.sin(lt*6+1),.10,lt*9)},blink=blinkf(lt,(1.15,)),depth=1.03)
        def sp(c):
            for j in range(7):
                q=(lt*1.4+j*.37)%1; a=j*2.4; x,y=W/2+V(430,680)*math.cos(a),H*.42+V(520,330)*math.sin(a); r=26*math.sin(math.pi*q); p=skia.Path(); p.moveTo(x,y-r*1.8); p.quadTo(x,y,x+r*1.2,y); p.quadTo(x,y,x,y+r*1.8); p.quadTo(x,y,x-r*1.2,y); p.quadTo(x,y,x,y-r*1.8); c.drawPath(p,paint((255,246,200)))
        layer(fr,sp)
    elif n=='smug':   # ceiling camera: suddenly very small
        q=1-math.exp(-3.2*lt); fr,_=angle('high',(1400,V(800,760)),V(560,1180)*(1-q)+V(850,2250)*q,V(.10,.12)*(1-q)-.02,lt,i,s,blink=blinkf(lt,(1.25,1.45)),ha=.05*ss(.9,1.1,lt),depth=1.02)
    elif n in('talk','phones'):   # side camera
        if n=='phones': u=(lt-.76)/(s['d']-.76)+1
        z=1+.10*u; fr,_=angle('side',(V(1330,1560)+60*u,V(800,790)),V(850,2050)/z,0,lt,i,s,pins={'hand':(.03*math.sin(lt*19),0,.004*math.sin(lt*31))},blink=blinkf(lt,(.75,)),depth=1.03)
    elif n=='ots':    # behind his back, then dive into the screen
        q=ss(.42,1.0,lt)**1.6; vw=V(850,2500)*(1-q)+V(560,960)*q; fr=back(lt,i,s,(1390+(690-1390)*q,V(750,760)*(1-q)+V(560,540)*q),vw,None)
    elif n=='game':
        G=game(); hit=1.15; k=lt>=hit; tt=min(lt,hit); sh=0 if k else 9
        gx,gy=sh*math.sin(tt*61),sh*math.sin(tt*47); z=1.03+.10*tt+(.10*math.exp(-6*(lt-hit)) if k else 0); hh,ww=G.shape[:2]; sc=max(W/ww,H/hh)*z
        fr=cv2.warpAffine(G,aff((ww*V(.56,.5),hh/2),(W/2+gx,H/2+gy),sc)[:2],(W,H),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
        P0=lambda x,y:(W/2+gx+(x-V(.56,.5))*ww*sc,H/2+gy+(y-.5)*hh*sc)
        if not k:
            j=int((tt-.12)/.105)
            if tt>.12 and (tt-.12)%.105<.045:
                x,y=P0(.655,.565)
                def d(c):
                    for a in range(9): b=a/9*2*math.pi+j; p=skia.Path(); p.moveTo(x+22*math.cos(b-.4),y+22*math.sin(b-.4)); p.lineTo(x+V(150,170)*math.cos(b),y+V(150,170)*math.sin(b)); p.lineTo(x+22*math.cos(b+.4),y+22*math.sin(b+.4)); p.close(); c.drawPath(p,paint((255,225,110)))
                    c.drawCircle(x,y,42,paint((255,255,235)))
                layer(fr,d)
            if tt<.55:
                q=spring(tt,3.4,.35); layer(fr,lambda c:text(c,'קרב!',W/2,H*.44,V(230,230)*q,(255,221,64),(40,14,20),26))
        else:
            g=cv2.cvtColor(fr,cv2.COLOR_BGR2GRAY); r=ss(0,.15,lt-hit); fr=(fr*(1-r)+np.dstack([g*.34,g*.30,g*.72])*r).astype(np.uint8); q=spring(lt-hit-.05,3,.34)
            def d(c):
                c.save(); c.translate(W/2,H*.46); c.rotate(-5+4*(1-q)); c.scale(2.2-1.2*q,2.2-1.2*q); sz=V(240,300); text(c,'הפסדת!',0,sz*.3,sz,(255,72,60),(26,8,12),34); c.restore()
                if lt>hit+.45: text(c,'זמן משחק: שנייה אחת',W/2,H*.46+V(260,300),V(66,64),(255,255,255),(26,8,12),14)
            layer(fr,d); f=math.exp(-14*(lt-hit)); fr=(fr*(1-f)+255*f).astype(np.uint8)
        glare(fr)
    elif n=='shock':
        q=ss(.7,.85,lt); z=1+.03*lt+.22*spring(lt-.75,3,.3); fl=.5+.5*math.sin(lt*9)
        fr=bg(700,330,V(330,1000)/(1+.4*(z-1)),0,(60,50,235),.34+.12*fl); 
        if q>0: rays(fr,W/2,V(1150,480),lt,(255,226,214),0,24,.40)
        lk=(-.55,.0) if lt<.42 else (.05,.1); shk=q*7*math.sin(lt*70)*math.exp(-1.2*max(0,lt-.75))
        fr,_=puppet(fr,'shock',(V(500,1185)+hx+shk,V(1235,500)+hy),V(700,790)*z,lt+.5,i,s,look=lk,blink=blinkf(lt,(.30,.52)),m=lerp(lerp(REST,SMALL,ss(.35,.5,lt)),mouth(s,lt,i),ss(.72,.8,lt)) if lt<.8 else mouth(s,lt,i),pop=0)
    elif n=='lag':
        z=1+.08*u; k=8*math.exp(-3*lt); fr,_=puppet(None,'ragehs',(V(540,1010)+k*math.sin(lt*80),V(860,262)+k*math.sin(lt*67)),V(1144,1420)*z,lt+1,i,s,pop=0,roll=V(.05*noise(lt*3,2),0))
    elif n=='throw':
        z=1+.06*u; k=9*math.exp(-4*lt); sc=V(560,560)*z; x,y=V(610,1130)+k*math.sin(lt*77),V(800,520)+k*math.sin(lt*63)
        sw=-.55*ss(.0,.22,lt)+.75*spring(lt-.22,2.6,.35)
        fr,A=puppet(None,'throw',(x,y),sc,lt+1,i,s,pop=0,pins={'hand':(sw*.45,0,0)},blink=blinkf(lt,(1.15,)))
        if lt<1.02:
            m=pad(); hp=A@np.array([1010,2330,1]); 
            if lt<.26: px,py,rot,S0=hp[0]-10,hp[1]-20,-.4+sw*.6,.62
            else: v=(lt-.26)/.72; px=hp[0]*(1-v)+V(140,230)*v; py=hp[1]*(1-v)+V(500,300)*v-V(420,330)*math.sin(math.pi*v)*.7; rot=-.4-15*v; S0=.62+1.3*v
            for b in (0,.5) if lt>.26 else (0,): fr=place(fr,m,px,py,S0*V(1,1.),rot-b*.5)
        else:
            q=lt-1.02; cx,cy=V(140,230),V(500,300)
            def d(c):
                rg=np.random.default_rng(4)
                for j in range(11): a=j/11*6.283+rg.uniform(-.2,.2); L=rg.uniform(130,420); p=skia.Path(); p.moveTo(cx,cy); p.lineTo(cx+L*.5*math.cos(a+.12),cy+L*.5*math.sin(a+.12)); p.lineTo(cx+L*math.cos(a),cy+L*math.sin(a)); c.drawPath(p,paint((235,244,255),1,6))
                for j in range(9): a=rg.uniform(0,6.28); v=rg.uniform(400,1100); x=cx+v*q*math.cos(a); y=cy+v*q*math.sin(a)+1500*q*q; c.save(); c.translate(x,y); c.rotate(j*40+q*700); c.drawRect(skia.Rect.MakeWH(rg.uniform(20,46),rg.uniform(14,30)),paint((58,60,72))); c.drawRect(skia.Rect.MakeWH(30,18),paint((16,14,18),1,5)); c.restore()
            layer(fr,d); r=max(0,1-q/.1); fr=(fr*(1-r*.7)+255*r*.7).astype(np.uint8); dy=int(16*math.exp(-9*q)*math.sin(q*90)); fr=np.roll(fr,dy,0)
    elif n in('whisper','sticky'):
        w=n=='whisper'; z=(1 if w else 1.22)+.05*u; rl=.09 if w else -.10; fr=bg(V(860,840),V(360,360),V(320,900)/(1+.5*(z-1)),rl,None,0,.8)
        fr,_=puppet(fr,'whisper',(V(520,1060 if w else 1000)+hx,V(830,540)+hy),V(1090,930)*z,lt,i,s,roll=rl,pins={'hand':(.05*math.sin(lt*8),0,.012*math.sin(lt*11))},ha=.04*math.sin(lt*2.4)-.03,blink=blinkf(lt,(.5,) if w else (.2,.95,1.15)))
        q=spring(lt-.58,2.6,.28) if w else 1
        if w and lt>.58 or not w:
            st=0 if w else .08*math.sin(lt*16)
            layer(fr,lambda c:pickle(c,V(230,360),V(2050,1500)-V(620,760)*q,V(1.15,1.5),-16+5*math.sin(lt*9),(.09*math.sin((lt)*22)*math.exp(-3*(lt-.58)) if w else st),1))
            if not w:
                def d(c):
                    for j in range(4):
                        x0,y0=V(290,520)+j*V(8,6),V(1290,840)+j*V(62,34); x1,y1=V(690,1090)+j*6,V(1180,880)+j*V(40,26); sag=V(110,60)+22*math.sin(lt*9+j); p=skia.Path(); p.moveTo(x0,y0); p.quadTo((x0+x1)/2,(y0+y1)/2+sag,x1,y1)
                        c.drawPath(p,paint((40,104,34),1,26-3*j)); c.drawPath(p,paint((150,226,100),1,15-2*j))
                layer(fr,d)
    elif n=='rage':
        z=1+.16*u; k=10*(.3+env[i]*4); 
        fr,_=puppet(None,'rage',(V(540,960)+k*math.sin(lt*91),V(860,V(0,330))+k*math.sin(lt*73)),V(1560,1800)*z,lt+1,i,s,pop=0)
        if u>0: pass
    elif n=='board': fr=board(lt)
    elif n=='mom' and lt<1.12:   # behind him: the leaderboard is still on the screen
        fr=back(lt,i,s,(V(1330,1240)-40*lt,V(750,740)),V(850,2200)/(1+.05*lt),board_tex())
    elif n=='deadpan' and lt<1.42: fr=pov(lt)
    elif n in('mom','mom2'):
        w=n=='mom'; z=(1 if w else 1.75)+.07*u if not w else 1.12+.07*u; _z=(1 if w else 1.75)+.07*u; k=14*math.exp(-9*(lt%.12))*(lt<.26 and w); fr=bg(V(640,640),330,V(330,950)/(1+.4*(z-1)),0,None,0,.85)
        lk=(-.2,.1) if lt<.35 and w else ((.85,-.05) if w else (.0,.0)); lt2=lt
        if w and lt>1.35: lk=(.85+.08*math.sin(lt*40),-.05)
        mm=(lerp(SMALL,SCREAM*[1,1,.62+.05*math.sin(lt*31),1,1,1,1],spring(lt-1.35,4,.5)) if w else SCREAM*[1,1,.85+.06*math.sin(lt*37),1,1,1,1])
        fr,_=puppet(fr,'scared',(V(520,900)+hx+k,V(800,500)+hy+k*.6),V(860,700)*z,lt,i,s,look=lk,m=mm,blink=blinkf(lt,(.30,1.18) if w else (.55,.75)),ha=.05*spring(lt-.35,2,.4) if w else .05,pop=0 if w else 1,hd=(0,0) if w else (.004*math.sin(lt*70),0))
        def d(c):
            for j in range(2):
                hh=V(860,700)*z; q=(lt*.5+j*.45+(0 if w else .2))%1; x=V(520,900)+hx+(-.285,.275)[j]*hh; y=V(800,500)+hy+(-.10+.42*q)*hh; r=V(17,17)*z*min(1,q*5); p=skia.Path(); p.moveTo(x,y-2*r); p.cubicTo(x+r*1.4,y,x+r,y+r*1.2,x,y+r*1.2); p.cubicTo(x-r,y+r*1.2,x-r*1.4,y,x,y-2*r); c.drawPath(p,paint((206,236,255))); c.drawPath(p,paint((22,30,44),1,5))
        layer(fr,d)
    elif n=='deadpan':
        z=1+.05*ss(0,3,lt); up_=1; y=V(780,V(0,500))-V(420,1000)*(1-up_) 
        fr,_=puppet(None,'phone',(V(540,960),y),V(1190,1420)*z,lt*.45+2,i,s,pop=0,blink=blinkf(lt,(1.75,4.3)),ha=-.02)
    else: fr=end(lt)
    sub(fr,s,lt)
    if n in('title',) and lt<.07: pass
    if s is SH[-2] and lt>s['d']-.26: cape(fr,(lt-(s['d']-.26))/.62)
    return fr
_g={}
def game():
    if 'g' not in _g:
        D=cv2.imread('p_desk.png'); q=np.float32([(127,291),(379,319),(381,491),(131,526)])*4; w,h=1500,1240
        M=cv2.getPerspectiveTransform(q,np.float32([(0,0),(w,0),(w,h),(0,h)])); g=cv2.warpPerspective(D,M,(w,h),flags=cv2.INTER_AREA); _g['g']=g[10:-60,8:-8]
    return _g['g']
def pad():
    if 'p' not in _g:
        D=cv2.imread('P_desk.png'); x0,y0,x1,y1=845,295,1010,445; a=D[y0*4:y1*4,x0*4:x1*4]; m=np.zeros(a.shape[:2],np.uint8)
        cv2.fillPoly(m,[np.array([(55,270),(85,190),(165,62),(240,36),(285,42),(350,72),(530,142),(600,158),(608,190),(590,340),(578,480),(572,530),(545,572),(508,570),(482,480),(472,388),(395,365),(300,320),(235,310),(160,375),(100,396),(50,370)]).astype(np.int32)],255); sk_=(a[...,2].astype(int)>a[...,0].astype(int)+38)&(a[...,2]>95); sk_=cv2.dilate(cv2.morphologyEx(sk_.astype(np.uint8),cv2.MORPH_OPEN,np.ones((9,9))),np.ones((13,13)))>0; a=a.copy(); a[sk_]=(66,58,56); cv2.polylines(a,[c_ for c_ in cv2.findContours((m>0).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]][0:1],True,(18,14,16),9,cv2.LINE_AA); _g['p']=np.dstack([a,cv2.GaussianBlur(m,(0,0),1.5)])
    return _g['p']
def board(lt):
    fr=np.zeros((H,W,3),np.uint8); g=np.linspace(0,1,H)[:,None,None]; fr[:]=(np.array([70,26,34])*(1-g)+np.array([34,12,16])*g).astype(np.uint8)
    def d(c):
        for x in range(0,W,90): c.drawRect(skia.Rect.MakeXYWH(x,0,2,H),paint2((120,130,255),22))
        for y in range(0,H,90): c.drawRect(skia.Rect.MakeXYWH(0,y,W,2),paint2((120,130,255),22))
        text(c,'טבלת המנצחים',W/2,V(430,170),V(104,104),(255,221,64),(26,10,30),18)
        q=spring(lt-.70,3,.33); rw=V(960,1240)*(1+.06*(q-1) if lt>.7 else .97); y=V(640,300); h=V(330,300); x=W/2-rw/2
        R=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x,y,rw,h),34,34); c.drawRRect(R,paint((255,196,58) if lt>.7 else (70,64,120))); c.drawRRect(R,paint((22,12,26),1,12))
        ax,ay=x+rw-V(150,170),y+h/2; c.drawCircle(ax,ay,V(105,112),paint((120,205,235))); 
        if lt>.55:
            c.save(); c.translate(ax,ay+8); b=V(1,1.06); c.scale(b,b); o=(22,12,26)
            c.drawCircle(0,-72,30,paint((205,205,214))); c.drawCircle(0,-72,30,paint(o,1,7)); c.drawOval(skia.Rect.MakeLTRB(-72,-66,72,62),paint((205,205,214))); c.drawOval(skia.Rect.MakeLTRB(-72,-66,72,62),paint(o,1,7))
            c.drawOval(skia.Rect.MakeLTRB(-54,-38,54,74),paint((248,196,162))); c.drawOval(skia.Rect.MakeLTRB(-54,-38,54,74),paint(o,1,7))
            if lt<1.3:
                for e in(-24,24): c.drawCircle(e,4,20,paint((255,255,255))); c.drawCircle(e,4,20,paint((150,60,170),1,6)); c.drawCircle(e+3,5,6,paint(o))
            else:
                c.drawRect(skia.Rect.MakeLTRB(-50,-12,50,4),paint((16,14,18))); c.drawRect(skia.Rect.MakeLTRB(-44,2,-8,20),paint((16,14,18))); c.drawRect(skia.Rect.MakeLTRB(8,2,44,20),paint((16,14,18)))
            p=skia.Path(); p.moveTo(-20,42); p.quadTo(4,58,24,36); c.drawPath(p,paint(o,1,6)); c.restore()
        else: text(c,'?',ax,ay+44,130,(255,255,255))
        full='סבתא_רחל_1948'; k=int(np.clip(lt/.045,0,14)); nm=full if k>=len(full) else full[:k]
        sz=V(82,112); tx=x+rw-V(285,320); 
        text(c,nm,tx,y+h*.46,sz,(38,16,34) if lt>.7 else (255,255,255),align='r'); 
        if lt>.8: text(c,'9,999 ניצחונות',tx,y+h*.80,V(56,64),(120,50,30),align='r')
        y2=y+h+V(70,60); h2=V(210,190); s2=spring(lt-1.15,3,.4)
        if lt>1.15:
            c.save(); c.translate((1-s2)*900,0); R=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(W/2-V(960,1240)/2,y2,V(960,1240),h2),30,30); c.drawRRect(R,paint((62,54,104))); c.drawRRect(R,paint((22,12,26),1,10))
            text(c,'מלך הגיימינג: 0 ניצחונות',W/2,y2+h2*.62,V(66,80),(214,206,240)); c.restore()
    layer(fr,d)
    if lt>.7:
        def cf(c):
            rg=np.random.default_rng(9)
            for j in range(46):
                a=rg.uniform(-2.6,-.5); v=rg.uniform(500,1500); q=lt-.7; x=W/2+v*q*math.cos(a)*.9; y=V(700,420)+v*q*math.sin(a)+900*q*q; c.save(); c.translate(x,y); c.rotate(rg.uniform(0,360)+q*rg.uniform(-500,500)); col=[(255,90,80),(90,220,255),(255,221,64),(150,240,120)][j%4]; c.drawRect(skia.Rect.MakeWH(26,14),paint(col)); c.restore()
        layer(fr,cf); f=math.exp(-12*(lt-.7))*.6; fr=(fr*(1-f)+255*f).astype(np.uint8)
    z=1.0+.03*lt; fr=cv2.warpAffine(fr,aff((W/2,H/2),(W/2,H/2),z)[:2],(W,H)); glare(fr); return fr
def cape(fr,q,full=False):
    q=min(1,q); X=W*(1.25-1.6*q) if not full else -400
    def d(c):
        p=skia.Path(); p.moveTo(W+80,-60); p.lineTo(X+120*math.sin(1+q*4),-60)
        for j in range(1,9): y=H*j/8; p.quadTo(X+V(90,130)*math.sin(j*1.9+q*5),y-H/16,X+70*math.sin(j*1.3+q*4),y+(60 if j==8 else 0))
        p.lineTo(W+80,H+60); p.close(); c.drawPath(p,paint((200,38,40))); c.save(); c.clipPath(p,skia.ClipOp.kIntersect,True)
        for j in range(9): x=X+W*(.10+.16*j); f=skia.Path(); f.moveTo(x,-60); f.cubicTo(x+90,H*.3,x-90,H*.6,x+60,H+60); f.lineTo(x+130,H+60); f.cubicTo(x+10,H*.6,x+170,H*.3,x+70,-60); f.close(); c.drawPath(f,paint((158,26,34) if j%2 else (226,62,54)))
        c.restore(); c.drawPath(p,paint((22,10,12),1,16))
    layer(fr,d)
def end(lt):
    fr=np.zeros((H,W,3),np.uint8); fr[:]=(40,38,200)
    if lt<.36: fr=scene(SH[-2]['f1']-1); cape(fr,(lt+.26)/.62)
    else: cape(fr,1,True)
    if lt>=.36:
        q=spring(lt-.40,2.8,.33); fr=place(fr,art('logo'),W/2,H*V(.42,.40)+8*math.sin(lt*4),V(1.75,1.55)*q,-.02+.03*math.sin(lt*5)+(1-q)*.3)
        if lt>.72: r=spring(lt-.72,3,.36); layer(fr,lambda c:text(c,'מלך הגיימינג (כמעט)',W/2,H*V(.62,.80),V(96,104)*min(r,1.1),(255,221,64),(48,8,14),20))
    return fr
if __name__=='__main__':
    m=sys.argv[2]
    if m=='sheet':
        fs=[int(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else [s['f0']+int((s['f1']-s['f0'])*q) for s in SH for q in(.35,.85)]
        im=[cv2.resize(scene(f),V((270,480),(640,360)),interpolation=cv2.INTER_AREA) for f in fs]; n=V(11,5)
        while len(im)%n: im.append(im[0]*0)
        cv2.imwrite(f'sheet_{sys.argv[1]}.png',np.vstack([np.hstack(im[j:j+n]) for j in range(0,len(im),n)]))
    elif m=='still': cv2.imwrite(sys.argv[4],scene(int(sys.argv[3])))
    else:
        import subprocess
        a,b,o=int(sys.argv[3]),int(sys.argv[4]),sys.argv[5]
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-threads','1',o],stdin=subprocess.PIPE)
        for i in range(a,b): p.stdin.write(scene(i).tobytes())
        p.stdin.close(); p.wait()
