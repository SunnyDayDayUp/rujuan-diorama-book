"""Local scratch voices and Foley for the playable review. No network services."""
from pathlib import Path
import numpy as np
import subprocess, tempfile, wave
OUT = Path(__file__).parent/'assets'
SR = 22050
LINES = ['天上比我想的暖和。','难怪要招人。','亲爱的圣诞老人，我想看一次真的雪。',
         '一场雪，得放哪三样？','这一步，我好像会。','妈，你撕的那种……也能下。']
def write(name,a):
    with wave.open(str(OUT/(name+'.wav')),'wb') as f:
        f.setparams((1,2,SR,0,'NONE','not compressed'))
        f.writeframes((a*22500/max(abs(a))).astype('<i2').tobytes())

def ring(name,notes,noise=0):
    a=np.zeros(int(SR*(max(n[0]+n[2] for n in notes)+.05)))
    gen=np.random.default_rng(5)
    for start,freq,d in notes:
        t=np.arange(int(d*SR))/SR
        phase=t*freq*2*np.pi
        x=np.sin(phase)+.24*np.sin(phase*2.01)+.09*np.sin(phase*4.22)
        if noise:
            x=x*.1+np.convolve(gen.standard_normal(len(t)),np.ones(noise)/noise,'same')
        off=int(start*SR)
        a[off:off+len(t)]+=x*np.exp(-t*4/d)*np.minimum(1,t*350)*np.minimum(1,(d-t)*80)
    write(name,a)

def narrate():
    with tempfile.TemporaryDirectory() as tmp:
        for i,line in enumerate(LINES):
            path=Path(tmp)/'line.aiff'
            voice='Flo' if i==2 else 'Eddy'
            subprocess.run(['say','-v',voice+' (中文（中国大陆）)','-r','165','-o',str(path),line],check=True)
            out=OUT/f'v{i}.wav'
            if out.exists():out.unlink()
            subprocess.run(['afconvert','-f','WAVE','-d','LEI16@22050',str(path),str(out)],check=True)
            with wave.open(str(out)) as f:
                assert f.getnframes()>SR
                print(i,round(f.getnframes()/SR,2))

if __name__=='__main__':
    ring('bell',[(0,1046,.6),(.38,1318,1)])
    ring('whistle',[(0,1046,1.25),(.01,1318,1.15),(.05,1567,.95)])
    ring('clip',[(0,690,.055),(.078,450,.09)],3)
    ring('ice',[(0,1900,.3),(.16,2350,.28),(.37,1820,.25)])
    ring('tear',[(0,220,.24),(.28,260,.31)],2)
    ring('rain',[(i*.042,560+(i*381)%400,.14) for i in range(30)],8)
    ring('open',[(i*.13,f,.95) for i,f in enumerate([524,659,784,1046,1318,1568])])
    ring('wind',[(i*.14,41+i*4,1.4) for i in range(9)],88)
    ring('dress',[(0,587,.59)])
    narrate()
