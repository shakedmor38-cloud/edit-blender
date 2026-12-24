import subprocess,numpy as np,sys
def load(f,sr=48000,af=None):
    c=['ffmpeg','-v','error','-i',f]+(['-af',af] if af else [])+['-ac','1','-ar',str(sr),'-f','f32le','-']
    return np.frombuffer(subprocess.run(c,capture_output=True).stdout,np.float32).copy()
if __name__=='__main__':
    for f in ['a1.mp3','a2.mp3','a3.mp3','../ref/a.wav']:
        x=load(f,16000);F=[]
        for i in range(0,len(x)-1024,400):
            w=x[i:i+1024]*np.hanning(1024)
            if np.sqrt((w**2).mean())<.03: continue
            a=np.fft.irfft(np.abs(np.fft.rfft(w,4096))**2)[:400];k=32+np.argmax(a[32:230])
            if a[k]>.45*a[0]:F.append(16000/k)
        print(f,len(x)/16000,np.percentile(F,[10,50,90]).round())
        e=np.sqrt(np.convolve(x**2,np.ones(800)/800,'same'))[::800]; v=e>.012
        s=np.flatnonzero(np.diff(np.r_[0,v,0]));print([ (round(a*.05,2),round(b*.05,2)) for a,b in s.reshape(-1,2)] if '/' not in f else '')
