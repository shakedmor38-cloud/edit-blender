from plate import *
g=cv2.imread('../dl/ang.png')[390:768,694:1376]; p=cv2.imread('p_ots.png'); h,w=p.shape[:2]; half=cv2.resize(p,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
q=lambda pts:(np.array(pts)*2).astype(np.int32)
gm=np.full(half.shape[:2],cv2.GC_BGD,np.uint8)
out=[(246,195),(244,120),(290,75),(330,48),(400,62),(445,110),(446,220),(425,245),(425,262),(470,300),(476,264),(538,266),(540,305),(505,350),(470,378),(225,378),(205,345),(194,270),(250,266),(256,300),(290,262),(268,235)]
cv2.fillPoly(gm,[q(out)],cv2.GC_PR_FGD)
for f in ([(268,190),(275,130),(310,95),(375,95),(415,130),(424,190),(400,245),(295,245)],[(305,262),(395,262),(430,378),(275,378)],[(205,285),(240,280),(245,320),(262,350),(235,365)],[(490,280),(525,275),(525,300),(470,350),(440,345)]): cv2.fillPoly(gm,[q(f)],cv2.GC_FGD)
cv2.grabCut(half,gm,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK); m=((gm==1)|(gm==3)).astype(np.uint8)
m=cv2.morphologyEx(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((7,7))),cv2.MORPH_OPEN,cv2.getStructuringElement(2,(5,5))); k,l,st,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
cv2.imwrite('F_ots.png',cv2.GaussianBlur(cv2.resize(m*255,(w,h),interpolation=cv2.INTER_CUBIC),(0,0),1.8))
mm=cv2.dilate((cv2.resize(m.astype(np.float32),(g.shape[1],g.shape[0]))>.02).astype(np.uint8),np.ones((9,9))); b=inpaint(g,mm); cv2.imwrite('B_ots.png',up(b))
def fix(n,ex,inc=(),op=0):
    a=cv2.imread(f'F_{n}.png',0); 
    if op: a=np.minimum(a,cv2.GaussianBlur(cv2.dilate(cv2.morphologyEx(a,cv2.MORPH_OPEN,cv2.getStructuringElement(2,(op,op))),np.ones((5,5))),(0,0),1))
    z=np.zeros_like(a)
    for e in ex: cv2.fillPoly(z,[(np.array(e)*4).astype(np.int32)],255)
    a=np.minimum(a,255-z); 
    for e in inc: cv2.fillPoly(a,[np.array(e,np.int32)],255,cv2.LINE_AA)
    cv2.imwrite(f'F_{n}.png',a)
fix('side',[[(0,0),(146,0),(146,378),(0,378)]],[[(1420,960),(1450,962),(1465,956),(1485,954),(1505,960),(1517,976),(1512,996),(1495,1008),(1470,1006),(1448,992),(1420,985)]])
fix('low',[[(446,212),(490,237),(515,272),(528,308),(620,308),(620,150),(446,150)],[(0,340),(257,340),(253,378),(0,378)],[(313,348),(366,348),(370,378),(309,378)],[(422,340),(682,340),(682,378),(425,378)]])
fix('high',[],[],23)
v=[]
for n in('side','low','high','ots'):
    i=cv2.imread(f'p_{n}.png'); a=cv2.imread(f'F_{n}.png',0)[...,None]/255.; v.append(cv2.resize((i*a+np.array([0,255,0])*(1-a)).astype(np.uint8),(980,543)))
v+=[cv2.resize(cv2.imread('B_ots.png'),(980,543)),v[0]*0]
cv2.imwrite('chk.png',np.vstack([np.hstack(v[j:j+2]) for j in(0,2,4)]))
