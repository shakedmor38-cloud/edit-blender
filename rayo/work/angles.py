from prep1 import *
import sys
g=cv2.imread('../dl/ang.png')
B=dict(side=(0,0,682,378),low=(694,0,1376,378),high=(0,390,682,768),ots=(694,390,1376,768))
for n in sys.argv[1:]:
    x0,y0,x1,y1=B[n]; cv2.imwrite(f'p_{n}.png',up(g[y0:y1,x0:x1]))
