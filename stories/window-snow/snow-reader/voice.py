"""Optional local rehearsal voices. Never fetch or upload the manuscript."""
from pathlib import Path
import subprocess, tempfile, wave, json, shutil, sys
from score import BRANCH, timeline
import numpy as np

ROLES = {'同学':'Rocko','孩子':'Flo','妈妈':'Tingting','成人':'Eddy','夜班同事':'Reed'}
RATE=22050
def synth(output,role,text,seconds):
    with tempfile.TemporaryDirectory() as work:
        src=Path(work)/'voice.aiff'
        wav=Path(work)/'voice.wav'
        name=ROLES[role]
        if name!='Tingting': name+=' (中文（中国大陆）)'
        speed=170
        for i in range(3):
            subprocess.run(['say','-v',name,'-r',str(speed),'-o',str(src),text],check=True)
            if wav.exists():wav.unlink()
            subprocess.run(['afconvert','-f','WAVE','-d','LEI16@22050',src,wav],check=True)
            with wave.open(str(wav)) as io:
                assert io.getnchannels()==1
                data=np.frombuffer(io.readframes(io.getnframes()),'<i2')
            spoken=np.flatnonzero(np.abs(data)>50)
            assert len(spoken)>900,(text,'empty')
            data=data[max(0,spoken[0]-350):spoken[-1]+1500]
            if len(data)/RATE<seconds-.035:break
            speed=min(330,round(speed*(len(data)/RATE)/(seconds-.055))+8)
        if len(data)/RATE>=seconds:
            data=np.interp(np.linspace(0,len(data)-1,int((seconds-.045)*RATE)),np.arange(len(data)),data).astype('<i2')
        with wave.open(str(output),'wb') as io:
            io.setparams((1,2,RATE,0,'NONE','not compressed'))
            io.writeframes(data.tobytes())
        print(output.name,role,text,round(len(data)/RATE,2),flush=True)

def make(dest):
    dest.mkdir(exist_ok=True,parents=True)
    for page,cues in timeline():
        for cue in cues:
            synth(dest/f"{page}-{cue['start']}.wav",cue['speaker'],cue['text'],(cue['end']-cue['start'])/1000)
    for key,text in BRANCH.items(): synth(dest/(key+'.wav'),'孩子',text,2.77)
if __name__=='__main__':make(Path(sys.argv[1]))

