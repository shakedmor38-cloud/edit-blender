from prep1 import *
import sys
def sq(im):
    h,w=im.shape[:2];s=max(h,w);a=cv2.copyMakeBorder(im,0,s-h,(s-w)//2,s-w-(s-w)//2,cv2.BORDER_REPLICATE)
    return seg(a)[:h,(s-w)//2:(s-w)//2+w]
row=[]
for n in ['talk','smug','finger','three','phones','scared','whisper','sign','hero']:
    i=cv2.imread(f'p_{n}.png'); i=cv2.resize(i,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    # blur-dimmed bg helps little; combine full + upper-body crop
    a=sq(i); b=np.zeros_like(a); h,w=a.shape; y=int(h*.2); b[y:]=sq(i[y:]); c=np.zeros_like(a); y=int(h*.3);c[y:int(h*.85)]=sq(i[y:int(h*.85)])
    s=np.median([a,b,c],0) if n not in('hero','sign','phones') else np.max([a,b,c],0)
    gm=np.full(s.shape,cv2.GC_PR_BGD,np.uint8); gm[s>.35]=cv2.GC_PR_FGD; gm[s>.85]=cv2.GC_FGD; gm[s<.03]=cv2.GC_BGD
    cv2.grabCut(i,gm,None,np.zeros((1,65)),np.zeros((1,65)),3,cv2.GC_INIT_WITH_MASK)
    g=((gm==1)|(gm==3)).astype(np.uint8)
    k,l,st,_=cv2.connectedComponentsWithStats(g); g=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
    g=cv2.morphologyEx(g,cv2.MORPH_CLOSE,np.ones((5,5))); np.save(f'm_{n}.npy',g)
    G=np.array([0,255,0]); row.append(cv2.resize(np.vstack([i*s[...,None]+G*(1-s[...,None]),np.where(g[...,None],i,G)]).astype(np.uint8),(220,840)))
cv2.imwrite('chk.png',np.hstack(row))
