from prep1 import *
d=cv2.imread('../src/desk.jpg'); H,W=d.shape[:2]
m=(seg(d)>.2).astype(np.uint8)
def poly(p): cv2.fillPoly(m,[np.array(p)],1)
poly([(545,210),(700,205),(840,240),(900,262),(985,262),(1055,300),(1065,450),(1050,560),(985,620),(985,690),(1040,756),(570,756),(600,660),(575,620),(545,560),(540,470),(600,460)])
poly([(290,130),(400,60),(560,20),(740,10),(1010,60),(1035,240),(700,235),(330,262)])
poly([(25,30),(215,10),(228,150),(60,170),(25,110)])
poly([(300,685),(1045,685),(1045,740),(300,740)])
m=cv2.dilate(m,np.ones((9,9)))
lama=torch.jit.load('big-lama.pt',map_location='cpu').eval()
def inpaint(im,m):
    h,w=im.shape[:2];ph=-h%8;pw=-w%8
    a=cv2.copyMakeBorder(im,0,ph,0,pw,cv2.BORDER_REFLECT);b=cv2.copyMakeBorder(m,0,ph,0,pw,cv2.BORDER_REFLECT)
    with torch.inference_mode(): o=lama(torch.from_numpy(a[:,:,::-1].copy()).permute(2,0,1)[None].float()/255,torch.from_numpy(b)[None,None].float())
    return (o[0].permute(1,2,0).numpy()[:h,:w,::-1].clip(0,1)*255).astype(np.uint8)
if __name__=='__main__':
    p=inpaint(d,m); cv2.imwrite('plate_lo.png',p); cv2.imwrite('plate_mask.png',m*255)
    row=[]
    for n in ['talk','phones','scared','whisper','sign','hero']:
        i=cv2.imread(f'p_{n}.png'); s=seg(i)[...,None]; o=(i*s+np.array([0,255,0])*(1-s)).astype(np.uint8); row.append(cv2.resize(o,(340,600)))
    for n in ['desk','shock']:
        i=cv2.imread(f'../src/{n}.jpg'); s=seg(i)[...,None]; o=(i*s+np.array([0,255,0])*(1-s)).astype(np.uint8); row.append(cv2.resize(o,(1000,600)))
    cv2.imwrite('chk.png',np.vstack([np.hstack(row[:6]),np.hstack(row[6:]+[np.zeros((600,40,3),np.uint8)])]))
