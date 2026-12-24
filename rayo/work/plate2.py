from plate import *
# cleaner plate: bigger holes, LED strip continues, window pasted, subtitle erased from the kid
M=m.copy()
def P(a,p): cv2.fillPoly(a,[np.array(p,np.int32)],1)
P(M,[(280,95),(330,10),(560,0),(760,0),(1042,55),(1060,275),(900,285),(700,250),(320,275),(318,220)])
P(M,[(418,160),(445,160),(445,325),(418,325)])
P(M,[(600,480),(720,480),(720,756),(590,756),(590,560)]); P(M,[(985,60),(1035,60),(1035,110),(985,110)])
P(M,[(1000,200),(1028,150),(1035,190),(1000,265)])
p=inpaint(d,M)
p[:]=np.where(M[...,None]>0,cv2.bilateralFilter(p,9,30,9),p)
t=cv2.imread('../src/throw.jpg')
w=t[300:612,0:132].copy(); w=cv2.warpAffine(w,np.float32([[1,0,0],[-.10,1,6]]),(132,300),borderMode=cv2.BORDER_REPLICATE)
w=np.hstack([w[:,::-1],w]); w=cv2.resize(w,(270,330),interpolation=cv2.INTER_AREA); y,x=150,640
al=np.zeros(w.shape[:2],np.float32); al[2:-2,2:-2]=1; al=cv2.GaussianBlur(al,(3,3),0)[...,None]
p[y:y+330,x:x+270]=(p[y:y+330,x:x+270]*(1-al)+w*al).astype(np.uint8)
cv2.imwrite('plate2.png',p)
s=np.zeros(d.shape[:2],np.uint8); s[686:738,305:1040]=1
b=d[686:738,305:1040].astype(int); 
k=inpaint(d,s); cv2.imwrite('desk_nosub.png',k)
s=np.zeros(t.shape[:2],np.uint8); P(s,[(120,540),(120,500),(178,440),(212,440),(238,478),(235,575),(200,575),(175,563),(130,558)])
t2=inpaint(t,s); cv2.imwrite('throw_noph.png',t2)

if __name__=='__main__':
    P4=up(p); cv2.imwrite('P_plate.png',P4)
    D=cv2.imread('p_desk.png'); u=up(k[670:756]); D[680*4:]=u[40:]; cv2.imwrite('P_desk.png',D)
    T=cv2.imread('p_throw.png'); u=up(t2[420:600,100:260]); T[430*4:590*4,110*4:250*4]=u[40:680,40:600]; cv2.imwrite('P_throw.png',T)
