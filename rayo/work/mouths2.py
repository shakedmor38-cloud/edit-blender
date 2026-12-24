import cv2,numpy as np,math
from engine import P,sprite
out=[]
for n in ['talk','finger','ragehs','desk','throw']:
    im,k,_=sprite(n); z=np.load(f'C_{n}.npz'); r0=z['r']; x0,y0,x1,y1=r0; c=im[y0:y1,x0:x1,:3].astype(np.float32); d=P[n]; cx,top,bot,hw,an,ch=d['warp']; cy=(top+bot)/2
    Y,X=np.mgrid[:c.shape[0],:c.shape[1]]; X=(X+x0)/k-cx;Y=(Y+y0)/k-cy; r=math.radians(an); u=X*math.cos(r)+Y*math.sin(r); v=-X*math.sin(r)+Y*math.cos(r)
    q=(np.abs(u)/(hw*1.15))**3+(np.abs(v)/((bot-top)/2*1.38))**3; hole=q<1
    skin=(c[...,2]>150)&(c[...,2]>c[...,0]*1.25)&(c[...,1]>85)&(c[...,1]<205)&(~hole)&(cv2.erode((c[...,2]>150).astype(np.uint8),np.ones((5,5)))>0)
    acc=np.zeros_like(c);W=np.zeros(c.shape[:2],np.float32); s=hw*k*.09
    for i in range(6):
        w=cv2.GaussianBlur(skin.astype(np.float32),(0,0),s); a=cv2.GaussianBlur(c*skin[...,None],(0,0),s); g=np.clip(w/.05,0,1)*(1-W); acc+=a/np.maximum(w,1e-4)[...,None]*g[...,None]; W+=g; s*=1.7
    fill=acc/np.maximum(W,1e-3)[...,None]
    M=cv2.GaussianBlur((hole).astype(np.float32),(0,0),2)[...,None]; dark=(c.sum(2)<230)&(q>.9)&(u>hw*.6)&(v>0); M=M*(1-cv2.GaussianBlur(dark.astype(np.float32),(0,0),1))[...,None]
    res=(c*(1-M)+fill*M).clip(0,255).astype(np.uint8); np.savez(f'C_{n}.npz',r=r0,pt=res); out.append(cv2.resize(res,(400,400)))
cv2.imwrite('chk.png',np.hstack(out))
