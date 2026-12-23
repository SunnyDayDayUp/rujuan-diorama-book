"""Build the offline rehearsal track from the numbered lines in script 04."""
from pathlib import Path
import json, re, subprocess, tempfile, wave
root = Path(__file__).resolve().parent
script = next(root.parents[1].glob('一扇窗*分镜剧本.md')).read_text()
roles = {'同学':('Rocko',185),'孩子':('Flo',165),'妈妈':('Tingting',185),
         '成人':('Eddy',160),'夜班同事':('Reed',185)}
def dialogue():
    lines = {}
    for code,row in re.findall(r'V(\d\d[A-D]?)　(.+)',script):
        who = next((r for r in roles if row.startswith(r)), '孩子')
        parts = re.findall('“(.*?)”',row)
        if code=='31':
            lines['31a']=[who,parts[0]]
            lines['31b']=[who,parts[1]]
        else:
            lines[code]=[who,''.join(parts)]
    return lines

if __name__=='__main__':
    audio=root/'voice'
    audio.mkdir(exist_ok=True)
    tracks=dialogue()
    # The current reading uses one narration cue in place of 17A–C.
    # Keep dialogue() intact for assembling the original script-04 index.
    tracks['17']=['成人','第二天，我打算去寄封信……']
    with tempfile.TemporaryDirectory() as tmp:
        for code,(who,line) in tracks.items():
            voice,rate=roles[who]
            file=audio/(code+'.wav')
            if file.exists() and file.stat().st_size>8192: continue
            for v in (voice+' (中文（中国大陆）)' if voice!='Tingting' else voice,'Tingting'):
                src=Path(tmp)/'test.aiff'
                status=subprocess.run(['say','-v',v,'-r',str(110 if code=='45' else rate),'-o',src,line])
                if status.returncode==0 and src.stat().st_size>8192:break
            print(code,who,v,line,flush=True)
            subprocess.run(['afconvert','-f','WAVE','-d','LEI16@22050',src,file],check=True)
            with wave.open(str(file)) as wav:assert wav.getnframes()>5000
