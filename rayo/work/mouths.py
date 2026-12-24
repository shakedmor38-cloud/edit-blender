import torch,cv2,numpy as np,math
from engine import P,sprite
torch.set_num_threads(4)
lama=torch.jit.load('big-lama.pt',map_location='cpu').eval()
out=[]
for n,d in P.items():
    if 'warp' not in d or n=='rage': continue
    im,k,_=sprite(n); cx,top,bot,hw,an,ch=d['warp']; cy=(top+bot)/2; R=hw*2.6
    x0,y0,x1,y1=[int(v*k) for v in (cx-R,cy-R,cx+R,cy+R)]; x0=max(0,x0);y0=max(0,y0);y1=min(y1,im.shape[0]); x1=min(x1,im.shape[1])
    c=im[y0:y1,x0:x1,:3].copy(); s=448/c.shape[1]; a=cv2.resize(c,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); a=a[:a.shape[0]//8*8]
    Y,X=np.mgrid[:a.shape[0],:a.shape[1]]; X=(X/s+x0)/k-cx;Y=(Y/s+y0)/k-cy; r=math.radians(an); u=X*math.cos(r)+Y*math.sin(r); v=-X*math.sin(r)+Y*math.cos(r)
    m=((np.abs(u)/(hw*1.13))**3+(np.abs(v)/((bot-top)/2*1.22))**3<1).astype(np.float32)
    with torch.inference_mode(): o=lama(torch.from_numpy(a[:,:,::-1].copy()).permute(2,0,1)[None].float()/255,torch.from_numpy(m)[None,None])
    o=(o[0].permute(1,2,0).numpy()[:,:,::-1].clip(0,1)*255).astype(np.uint8)
    h=int(round(a.shape[0]/s)); O=cv2.resize(o,(c.shape[1],h),interpolation=cv2.INTER_CUBIC); M=cv2.GaussianBlur(cv2.resize(m,(c.shape[1],h)),(0,0),1.5)[...,None]
    c=c[:h]; res=(c*(1-M)+O*M).astype(np.uint8); np.savez(f'C_{n}.npz',r=np.array([x0,y0,x0+c.shape[1],y0+h]),pt=res); out.append(cv2.resize(res,(360,360)))
cv2.imwrite('chk.png',np.hstack(out))
