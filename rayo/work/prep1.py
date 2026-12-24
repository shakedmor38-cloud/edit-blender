import cv2,numpy as np,onnxruntime as ort,torch,torch.nn as nn,torch.nn.functional as F
import os; torch.set_num_threads(int(os.environ.get("NT","4")))
class RDB(nn.Module):
    def __init__(s,n=64,g=32):
        super().__init__()
        for i in range(5): setattr(s,f'conv{i+1}',nn.Conv2d(n+i*g,g if i<4 else n,3,1,1))
    def forward(s,x):
        xs=[x]
        for i in range(4): xs.append(F.leaky_relu(getattr(s,f'conv{i+1}')(torch.cat(xs,1)),.2))
        return s.conv5(torch.cat(xs,1))*.2+x
class RR(nn.Module):
    def __init__(s): super().__init__(); s.rdb1=RDB();s.rdb2=RDB();s.rdb3=RDB()
    def forward(s,x): return s.rdb3(s.rdb2(s.rdb1(x)))*.2+x
class Net(nn.Module):
    def __init__(s):
        super().__init__(); c=lambda a,b:nn.Conv2d(a,b,3,1,1)
        s.conv_first=c(3,64); s.body=nn.Sequential(*[RR() for _ in range(6)])
        s.conv_body=c(64,64);s.conv_up1=c(64,64);s.conv_up2=c(64,64);s.conv_hr=c(64,64);s.conv_last=c(64,3)
    def forward(s,x):
        f=s.conv_first(x); f=f+s.conv_body(s.body(f)); l=lambda a:F.leaky_relu(a,.2)
        f=l(s.conv_up1(F.interpolate(f,scale_factor=2))); f=l(s.conv_up2(F.interpolate(f,scale_factor=2)))
        return s.conv_last(l(s.conv_hr(f)))
net=Net(); net.load_state_dict(torch.load('RealESRGAN_x4plus_anime_6B.pth',map_location='cpu')['params_ema']); net.eval()
def up(im,T=256,P=12):
    h,w=im.shape[:2]; out=np.zeros((h*4,w*4,3),np.uint8)
    x=cv2.copyMakeBorder(im,P,P,P,P,cv2.BORDER_REFLECT)
    with torch.inference_mode():
        for y in range(0,h,T):
            for X in range(0,w,T):
                a=x[y:min(y+T,h)+2*P,X:min(X+T,w)+2*P]
                o=net(torch.from_numpy(a[:,:,::-1].copy()).permute(2,0,1)[None].float()/255)[0].permute(1,2,0).numpy()[:,:,::-1]
                o=(o.clip(0,1)*255).round().astype(np.uint8)[P*4:-P*4,P*4:-P*4]
                out[y*4:y*4+o.shape[0],X*4:X*4+o.shape[1]]=o
    return out
_s=ort.InferenceSession('isnet-anime.onnx')
def seg(im):
    a=cv2.resize(im,(1024,1024),interpolation=cv2.INTER_AREA)[:,:,::-1].astype(np.float32)/255
    a=(a-np.array([.485,.456,.406],np.float32)).transpose(2,0,1)[None]
    m=_s.run(None,{_s.get_inputs()[0].name:a.astype(np.float32)})[0][0,0]
    m=(m-m.min())/(m.max()-m.min()); return cv2.resize(m,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_CUBIC).clip(0,1)
