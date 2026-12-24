import cv2,numpy as np,glob
for f in glob.glob('A_*.png'):
    a=cv2.imread(f,0); n=f[2:-4]
    h,w=a.shape
    if n in('talk','smug'):
        a[790*2:, :93*4]=0; a[790*2:445*4,:150*4]=0
    if n=='shock': cv2.fillPoly(a,[np.int32([(0,1300),(1740,1300),(1800,1900),(2060,2060),(2080,2280),(0,2280)])],0)
    inv=(a<128).astype(np.uint8); k,l,st,_=cv2.connectedComponentsWithStats(inv)
    lim=60000 if n=='desk' else 3000
    for i in range(1,k):
        if st[i,4]<lim and st[i,0]>0 and st[i,1]>0 and st[i,0]+st[i,2]<w:
            m=cv2.dilate((l[st[i,1]:st[i,1]+st[i,3],st[i,0]:st[i,0]+st[i,2]]==i).astype(np.uint8),np.ones((9,9))); s=a[st[i,1]:st[i,1]+st[i,3],st[i,0]:st[i,0]+st[i,2]]; s[m>0]=255
    # fill residual partial pixels inside
    a=np.where(cv2.erode((a>200).astype(np.uint8),np.ones((5,5)))>0,255,a).astype(np.uint8)
    cv2.imwrite('F_'+n+'.png',a)
