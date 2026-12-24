from prep1 import *
import os
import sys
I=dict(ragehs=(80,1224),scared=(180,1212),whisper=(220,1336),talk=(420,1180),finger=(420,1180),smug=(420,1180),three=(280,1080),sign=(360,1180),phones=(200,1040),hero=(180,1100)).items()
for n,(a,b) in list(I)[int(sys.argv[1])::2]:
    i=cv2.imread(f'p_{n}.png'); o=cv2.resize(i,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
    u=cv2.resize(up(i[a:b]),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); o[a*2:a*2+u.shape[0]]=u
    cv2.imwrite(f'q_{n}.png',o); print(n,flush=True)
