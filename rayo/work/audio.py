"""Dialogue + synthesized music and SFX on the shared timeline -> out.wav, env.npy"""
import numpy as np,subprocess
from scipy.signal import butter,sosfilt
from timeline import *
from f0 import load
SR=48000; N=int(NF/FPS*SR); rng=np.random.default_rng(7)
def filt(x,lo=None,hi=None):
    if lo: x=sosfilt(butter(2,lo,'hp',fs=SR,output='sos'),x)
    if hi: x=sosfilt(butter(2,hi,'lp',fs=SR,output='sos'),x)
    return x
A={1:load('a1.mp3',af='rubberband=pitch=1.26'),2:load('a2.mp3',af='rubberband=pitch=1.2'),3:load('a3.mp3')}
vo=np.zeros(N+SR*4); kid=np.zeros(N+SR*4); fx=np.zeros(N+SR*4); mu=np.zeros(N+SR*4)
def put(b,x,t,g=1.): i=int(t*SR); b[i:i+len(x)]+=x[:max(0,len(b)-i)]*g
for s in SH:
    if not s['c']: continue
    k,a,b=s['c']; x=A[k][int(a*SR):int(b*SR)].astype(float).copy(); f=int(.012*SR); x[:f]*=np.linspace(0,1,f); x[-f:]*=np.linspace(1,0,f)
    x/=np.sqrt((x**2).mean())/.12
    g={'whisper':.85,'sticky':.85,'deadpan':.75,'lag':1.1,'rage':1.1}.get(s['n'],1.)
    if k==3: # mom through the door
        x=filt(x,250,2600); e=np.zeros(len(x)+SR//2); e[:len(x)]+=x
        for d,q in((.031,.4),(.063,.3),(.11,.2),(.19,.12)): i=int(d*SR); e[i:i+len(x)]+=x*q
        put(vo,e,s['t0']+s['pre'],1.0)
    else: put(kid,x,s['t0']+s['pre'],g)
kid=np.tanh(kid*1.5)/1.5; vo+=kid
env=np.array([np.sqrt((kid[int(i*SR/FPS):int((i+1.3)*SR/FPS)]**2).mean()) for i in range(NF)]); np.save('env.npy',env)
t_=lambda d:np.arange(int(d*SR))/SR
def tone(f,d,dec=6,kind='sq'):
    t=t_(d); p=np.cumsum(np.broadcast_to(f,t.shape))/SR; w=np.sign(np.sin(2*np.pi*p))*.5 if kind=='sq' else np.sin(2*np.pi*p) if kind=='sin' else 2*(p%1)-1; return w*np.exp(-dec*t)*np.minimum(1,t/.004)
def noise(d,dec,lo=None,hi=None): t=t_(d); return filt(rng.standard_normal(len(t)),lo,hi)*np.exp(-dec*t)
def kick(): t=t_(.25); return np.sin(2*np.pi*(48*t+9*(1-np.exp(-28*t))))*np.exp(-13*t)
def whoosh(d=.28): t=t_(d); return filt(rng.standard_normal(len(t)),500,5000)*np.sin(np.pi*t/d)**2
def boom(): t=t_(1.1); return np.sin(2*np.pi*(38*t+14*(1-np.exp(-14*t))))*np.exp(-4*t)+noise(1.1,7,None,900)*.7
def pop(f=500): t=t_(.12); return np.sin(2*np.pi*(f*t+f*3*t*t))*np.exp(-26*t)
# music: cocky little chiptune groove until the loss, a tense drone after, crickets for the deadpan
def groove(t0,t1,bpm=112,g=1.):
    b=60/bpm/2; bass=[45,0,45,48,0,45,43,40]; lead=[69,0,72,0,76,74,0,72,69,0,67,69,0,0,64,0]; i=0
    while t0+i*b<t1:
        T0=t0+i*b
        if i%4==0: put(mu,kick(),T0,.55*g)
        if i%4==2: put(mu,noise(.16,24,1500,9000),T0,.16*g)
        put(mu,noise(.04,80,7000),T0,.06*g); n=bass[i%8]
        if n: put(mu,filt(tone(440*2**((n-69)/12),b*.95,5,'saw'),None,700),T0,.32*g)
        n=lead[i%16]
        if n: put(mu,filt(tone(440*2**((n-69)/12),b*.9,9),None,3500),T0,.075*g)
        i+=1
hit=T['game']['t0']+1.15
groove(0,hit); mu[int(hit*SR):]=0
# scratch stop
t=t_(.4); put(fx,filt(rng.standard_normal(len(t)),700,4000)*np.sin(2*np.pi*(14*t-13*t*t))*np.exp(-5*t),hit,.5)
for s in SH:
    if s['n'] in('finger','smug','three','talk','phones','throw','sticky','mom2'): put(fx,whoosh(.2),max(0,s['t0']-.08),.10)
a=T['hi']['t0']; put(fx,pop(520),a+.64,.35)
a=T['title']['t0']; q=a+.94; put(fx,boom(),q,.55); [put(fx,tone(440*2**((n-69)/12),.7,4),q+i*.05,.09) for i,n in enumerate((69,73,76,81))]
a=T['hero']['t0']; [put(fx,tone(440*2**((n-69)/12),1.2,2.2,'sin'),a+.05+i*.07,.10) for i,n in enumerate((60,64,67,72,76))]
a=T['smug']['t0']; put(fx,pop(260),a+.02,.3); t=t_(.5); put(fx,np.sin(2*np.pi*(700*t-520*t*t))*np.sin(np.pi*t/.5),a+.0,.10)
a=T['sign']['t0']; put(fx,noise(.12,30,300,3000),a+.08,.3); put(fx,tone(1318,.9,5,'sin'),a+.95,.14); put(fx,tone(1760,.9,5,'sin'),a+1.02,.10)
a=T['phones']['t0']; put(fx,noise(.05,70,900),a+.12,.35); put(fx,kick(),a+.12,.4)
a=T['ots']['t0']; [put(fx,noise(.02,160,1500,6000),a+.03+i*.065,.22) for i in range(9)]; put(fx,whoosh(.45),a+.5,.35)
a=T['deadpan']['t0']; [put(fx,pop(f),a+q,.3) for f,q in((620,.25),(700,.85))]
a=T['game']['t0']
for i in range(7): put(fx,noise(.13,30,300,6000),a+.12+i*.105,.35)
put(fx,boom(),hit,.95); put(fx,noise(1.2,4,200,5000),hit,.4)
for i,n in enumerate((62,61,60,59)): 
    d=.24 if i<3 else .8; t=t_(d); f=440*2**((n-69-0)/12)*(1+.012*np.sin(2*np.pi*6*t)*(i==3)); put(fx,filt(tone(f,d,2.2 if i<3 else 1.6,'saw'),None,1500),hit+.35+i*.25,.30)
a=T['shock']['t0']; [put(fx,kick(),a+.05+i*.34,.5) for i in range(3)]; put(fx,boom(),a+.75,.35)
for n in('lag','throw','rage'): put(fx,boom(),T[n]['t0'],.45)
a=T['throw']['t0']; t=t_(.5); put(fx,np.sin(2*np.pi*(900*t-700*t*t))*np.sin(np.pi*t/.5),a+.25,.10); put(fx,noise(.5,12,900,8000),a+.95,.45); put(fx,noise(.3,20,2500),a+1.05,.3)
a=T['whisper']['t0']; put(fx,pop(420),a+.62,.35); 
for i in range(3): t=t_(.1); put(fx,np.sin(2*np.pi*(180+90*np.sin(40*t))*t)*np.sin(np.pi*t/.1),T['sticky']['t0']+.55+i*.25,.16)
a=T['board']['t0']; 
for i in range(14): put(fx,noise(.03,90,800,4000),a+i*.045,.28)
put(fx,boom(),a+.72,.7); [put(fx,tone(440*2**((n-69)/12),1.3,2.4,'saw'),a+.72,.09) for n in(57,60,63,66)]
a=T['mom']['t0']; [put(fx,noise(.09,40,80,700),a+.02+i*.12,.9) for i in range(2)]
a=T['deadpan']['t0']  # crickets
for i in range(9):
    for j in range(3): t=t_(.028); put(fx,np.sin(2*np.pi*4300*t)*np.sin(np.pi*t/.028),a+.12+i*.43+j*.045,.05)
a=T['shock']['t0']+.7; b=T['board']['t0']; t=t_(b-a); d=filt((2*((55*t)%1)-1)+(2*((55.6*t)%1)-1)+.6*(2*((82.4*t)%1)-1),None,420)*np.minimum(1,t/.3)*(.75+.25*np.sin(2*np.pi*4*t)); put(mu,d,a,.12)
a=T['rage']['t0']; t=t_(T['board']['t0']-a); put(fx,filt(rng.standard_normal(len(t)),400,4000)*(t/t[-1])**2,a,.09)
a=T['end']['t0']; put(fx,whoosh(.45),a-.12,.4); put(fx,boom(),a+.42,.5)
groove(a+.42,a+1.9,112,1.15); put(fx,tone(440,1.2,2.2),a+1.35,.0)
k=np.abs(vo); du=np.convolve(np.where(k>.02,1.,0.),np.ones(int(.12*SR))/int(.12*SR),'same'); du=1-.45*np.clip(du*2,0,1)
mix=(vo*1.0+fx*.75+mu*.62*du)[:N]; f=int(.25*SR); mix[-f:]*=np.linspace(1,0,f)
mix=np.tanh(mix*1.1)
import wave
w=wave.open('mix.wav','wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix.clip(-1,1)*32000).astype('<i2').tobytes());w.close()
subprocess.run(['ffmpeg','-v','error','-y','-i','mix.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000','-ac','2','out.wav'],check=True)
