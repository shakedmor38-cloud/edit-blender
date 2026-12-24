from plate import *
import sys
g=cv2.imread('../dl/ang.png'); B=dict(side=(0,0,682,378),low=(694,0,1376,378),high=(0,390,682,768),ots=(694,390,1376,768))
for n in sys.argv[1:]:
    x0,y0,x1,y1=B[n]; i=g[y0:y1,x0:x1]; p=cv2.imread(f'p_{n}.png'); h,w=p.shape[:2]
    def S(im):
        a=cv2.copyMakeBorder(im,0,im.shape[1]-im.shape[0],0,0,cv2.BORDER_REPLICATE) if im.shape[1]>im.shape[0] else im
        return seg(a)[:im.shape[0]]
    half=cv2.resize(p,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); s=S(half)
    cx=dict(side=290,low=340,high=350,ots=355)[n]*2; c=half[:,max(0,cx-378):cx+378]; s2=np.zeros_like(s); s2[:,max(0,cx-378):cx+378]=S(c); s=np.maximum(s,s2) if n!='high' else s2
    gm=np.full(s.shape,cv2.GC_PR_BGD,np.uint8); gm[s>.4]=cv2.GC_PR_FGD; gm[s>.9]=cv2.GC_FGD; gm[s<.03]=cv2.GC_BGD
    cv2.grabCut(half,gm,None,np.zeros((1,65)),np.zeros((1,65)),2,cv2.GC_INIT_WITH_MASK); m=((gm==1)|(gm==3)).astype(np.uint8)
    k,l,st,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(st[1:,4])).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5)))
    a=cv2.GaussianBlur(cv2.resize(m*255,(w,h),interpolation=cv2.INTER_CUBIC),(0,0),1.8); cv2.imwrite(f'F_{n}.png',a)
    mm=cv2.dilate(cv2.resize(m,(i.shape[1],i.shape[0]),interpolation=cv2.INTER_AREA),np.ones((9,9))); mm=cv2.dilate((cv2.resize(m.astype(np.float32),(i.shape[1],i.shape[0]))>.02).astype(np.uint8),np.ones((9,9)))
    b=inpaint(i,mm); cv2.imwrite(f'B_{n}.png',up(b))
    v=np.vstack([half*(m[...,None])+np.uint8([0,255,0])*(1-m[...,None]),cv2.resize(b,(half.shape[1],half.shape[0]))]); cv2.imwrite(f'chk_{n}.png',cv2.resize(v,(900,998)))
