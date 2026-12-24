import time; from prep1 import *
g=cv2.imread('../src/grid.jpg')
# columns/rows in grid px (from 2x crop with y offset 320)
cols=[(14,188),(198,373),(383,557),(568,742)]; rows=[(330,665),(678,981),(995,1329)]
names=[['hero','smug','talk','finger'],['three','phones','scared','ragehs'],['arms','sign','whisper','point']]
t=time.time()
for r,(y0,y1) in enumerate(rows):
    for c,(x0,x1) in enumerate(cols):
        im=up(g[y0:y1,x0:x1]); cv2.imwrite(f'p_{names[r][c]}.png',im)
print(time.time()-t)
for n in ['desk','shock','throw','rage','phone']:
    cv2.imwrite(f'p_{n}.png',up(cv2.imread(f'../src/{n}.jpg'))); print(n,time.time()-t,flush=True)
