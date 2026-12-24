from plate import *
import sys
def P(a,p): cv2.fillPoly(a,[np.array(p,np.int32)],1)
w=sys.argv[1]
if w=='room':
    t=cv2.imread('throw_noph.png'); m=(seg(t)>.2).astype(np.uint8)
    P(m,[(225,540),(300,540),(360,520),(470,495),(560,540),(560,690),(660,870),(660,920),(560,900),(600,1180),(590,1215),(310,1220),(330,1100),(255,1000),(330,760),(230,620)])
    P(m,[(28,700),(60,620),(120,600),(180,605),(225,660),(260,760),(250,850),(330,980),(330,1180),(60,1185),(60,1090),(45,960)])
    m=cv2.dilate(m,np.ones((11,11))); r=inpaint(t,m); cv2.imwrite('room_lo.png',r); cv2.imwrite('Q_room.png',up(r))
elif w=='back':
    g=cv2.imread('../src/grid.jpg'); i=g[15:318,14:188]; a=up(i); cv2.imwrite('p_back.png',a)
    b=cv2.resize(up(a[:, :]),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); cv2.imwrite('q_back.png',b)
