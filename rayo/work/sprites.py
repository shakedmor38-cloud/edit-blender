import os; os.environ['NT']='2'
from prep1 import *
def sq(im):
    h,w=im.shape[:2];s=max(h,w);a=cv2.copyMakeBorder(im,0,s-h,(s-w)//2,s-w-(s-w)//2,cv2.BORDER_REPLICATE)
    return seg(a)[:h,(s-w)//2:(s-w)//2+w]
def poly(sh,p,k=1): m=np.zeros(sh,np.uint8); cv2.fillPoly(m,[(np.array(p)*k).astype(np.int32)],1); return m
def grab(i,fg,pr,bg):
    gm=np.full(i.shape[:2],cv2.GC_BGD,np.uint8); gm[pr]=cv2.GC_PR_FGD; gm[fg]=cv2.GC_FGD; gm[bg]=cv2.GC_BGD
    cv2.grabCut(i,gm,None,np.zeros((1,65)),np.zeros((1,65)),2,cv2.GC_INIT_WITH_MASK); g=((gm==1)|(gm==3)).astype(np.uint8)
    k,l,st,_=cv2.connectedComponentsWithStats(g); return (l==1+np.argmax(st[1:,4])).astype(np.uint8)
def soft(g,size):
    g=cv2.erode(g,np.ones((3,3))).astype(np.float32); a=cv2.resize(cv2.GaussianBlur(g,(0,0),1.6),size,interpolation=cv2.INTER_CUBIC)
    return (((a-.5)*2.2+.5).clip(0,1)*255).astype(np.uint8)
masks={}
chair=None
for n in ['talk','smug','finger','three','phones','scared','whisper','sign','hero']:
    i=cv2.resize(cv2.imread(f'p_{n}.png'),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); h,w=i.shape[:2]
    a=sq(i); b=np.zeros_like(a); y=int(h*.2); b[y:]=sq(i[y:]); c=np.zeros_like(a);y=int(h*.3);c[y:int(h*.85)]=sq(i[y:int(h*.85)])
    s=np.median([a,b,c],0)
    if n in('talk','smug','finger'): g=(s>.5).astype(np.uint8)
    if n=='talk':
        g[:, :int(w*.27)][int(h*.2):int(h*.55)]&=(s[:, :int(w*.27)][int(h*.2):int(h*.55)]>.7)
        chair=g.copy(); chair[:, :int(w*.6)]=0
    if n in('three','phones','sign'):
        g=np.load(f'm_{n}.npy') if n!='phones' else (s>.6).astype(np.uint8)
        if n!='sign':
            T=cv2.resize(cv2.imread('p_talk.png'),(chair.shape[1],chair.shape[0]),interpolation=cv2.INTER_AREA)
            ys,xs=np.nonzero(chair); X0,X1,Y0,Y1=int(w*.72),min(xs.max()+1,w),ys.min(),ys.min()+230
            t=T[Y0:Y1,X0:X1]; tm=chair[Y0:Y1,X0:X1]
            I=cv2.copyMakeBorder(i,0,0,20,20,cv2.BORDER_REPLICATE)
            r=cv2.matchTemplate(I[:, X0:],t,cv2.TM_SQDIFF,mask=tm); _,_,loc,_=cv2.minMaxLoc(r); dx,dy=loc[0]-20,loc[1]-Y0; print(n,dx,dy)
            g|=cv2.warpAffine(chair,np.float32([[1,0,dx],[0,1,dy]]),(w,h))
    if n in('scared','whisper'): g=(s>.55).astype(np.uint8)
    if n=='hero': g=np.load('m_hero.npy')
    k,l,st,_=cv2.connectedComponentsWithStats(g); g=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
    cv2.imwrite(f'A_{n}.png',soft(g,(w*4,h*4))); masks[n]=np.where(g[...,None]>0,i,np.uint8([0,255,0]))
# desk
i=cv2.resize(cv2.imread('P_desk.png'),(2016,1134),interpolation=cv2.INTER_AREA);k=1.5
s=cv2.resize(sq(cv2.imread('desk_nosub.png')),(2016,1134))
body=poly(s.shape,[(575,756),(600,640),(578,620),(590,600),(700,590),(850,440),(848,330),(862,290),(892,268),(960,266),(992,283),(1006,330),(1008,400),(1046,430),(1052,500),(1035,570),(1000,620),(1018,650),(1012,756)],k)
g=grab(i,(s>.8)|(cv2.erode(body,np.ones((25,25)))>0),(s>.2)|(body>0),(s<.05)&(body==0))
cv2.imwrite('A_desk.png',soft(g,(5376,3024))); masks['desk']=np.where(g[...,None]>0,i,np.uint8([0,255,0]))[150:,750:1650]
i=cv2.imread('../src/shock.jpg'); s=sq(i); ch=poly(s.shape,[(880,95),(940,90),(989,130),(989,569),(870,569)])
g=grab(i,s>.8,(s>.3)|(ch>0),(s<.03)&(ch==0)); g[553:]=0
cv2.imwrite('A_shock.png',soft(cv2.resize(g,None,fx=2,fy=2,interpolation=cv2.INTER_LINEAR),(3960,2280))); masks['shock']=np.where(g[...,None]>0,i,np.uint8([0,255,0]))
r1=np.hstack([cv2.resize(masks[n],(280,540)) for n in list(masks)[:9]])
r2=np.hstack([cv2.resize(masks['desk'],None,fx=.9,fy=.9),cv2.resize(masks['shock'],None,fx=1.4,fy=1.4)[:885]]) if 0 else np.hstack([cv2.resize(masks['desk'],(900,984)),cv2.resize(masks['shock'],(1620,984))])
cv2.imwrite('chk.png',np.vstack([r1,r2]))
