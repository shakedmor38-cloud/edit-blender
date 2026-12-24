"""Hebrew lip sync: every spoken word -> phonemes -> mouth shapes with co-articulation. All times in clip seconds."""
import numpy as np,math
from timeline import W1,W2
#        width  up   down  teeth lower tongue round
V=dict(X=(.80,.00,.00,0.,0.,0.,.2),M=(.74,.00,.00,0.,0.,0.,.2),A=(.96,.20,.98,1.,0.,.8,.35),E=(1.04,.16,.60,1.,0.,.6,.25),I=(1.12,.12,.36,1.,.3,.2,.1),
 O=(.60,.26,.74,.25,0.,.5,1.),U=(.42,.18,.40,0.,0.,.2,1.),F=(.84,.06,.20,1.,0.,0.,.1),L=(.92,.15,.50,1.,0.,1.,.25),S=(1.0,.10,.28,1.,1.,0.,.1),K=(.90,.13,.44,.8,0.,.5,.3))
C=dict(B='M',P='M',M='M',F='F',V='F',L='L',N='L',T='S',D='L',S='S',Z='S',K='K',G='K',R='K',Y='I',A='A',E='E',I='I',O='O',U='U')
R1='MA KORE KAMUTSIM KAN RAYO MELEK AGEYMING AKI ATEM MISTAKLIM AL ASAKAN AKI TOF BAARETS ULAY BAOLAM BABINYAN BATUAK ANI MITAMEN SMONE SAOT BAYOM TESA IM YES MIVKAN TIRU VETILMEDU'.split()
R2='MAAAAA ZE LAG ZE ASALAT AKALTI MELAFEFON GUMI AETSBAOT SELI DVIKOT MI ZE BIKLAL NITSEAK OTI TAGIDI LA SEANI BASIURIM'.split()
assert len(R1)==len(W1) and len(R2)==len(W2)
def segs(W,R):
    o=[]
    for (w,a,b),r in zip(W,R):
        wt=np.array([1.7 if c in 'AEIOU' else 1. if c in 'BPM' else .7 for c in r]); 
        if len(r)>1 and r[-1] in 'AEIOU': wt[-1]*=1.3
        e=a+np.cumsum(np.r_[0,wt])/wt.sum()*(b-a)
        for c,p,q in zip(r,e[:-1],e[1:]):
            if c in 'BPM' and q-p<.075: m=(p+q)/2; p,q=m-.0375,m+.0375
            o.append((p,q,C[c]))
    return o
SG={1:segs(W1,R1),2:segs(W2,R2)}
_t=np.linspace(-1,1,17); _k=1+np.cos(np.pi*_t)
def shape(k,at,lead=.035,wid=.042):
    """smooth mouth pose at clip time `at`; the mouth leads the sound by about one frame"""
    acc=np.zeros(7); S=SG[k]; ws=0
    for d,w in zip(_t*wid,_k):
        t=at+lead+d; v='X'
        for p,q,c in S:
            if p<=t<q: v=c
        acc+=np.array(V[v])*w; ws+=w
    return acc/ws
REST=np.array(V['X'])
