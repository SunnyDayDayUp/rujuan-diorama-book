"""Render Mandarin dialogue in phrases. Subtitle wraps never trigger another take."""
from array import array
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile
import wave

root = Path(__file__).resolve().parents[1]
source = root / 'stories/sangetsuki-long/book.json'
output = root / 'pico/app/src/main/assets/narration'
cache = root / 'pico/build/speech'
rate = 22050
voices = {'旁白': ('Tingting', 182), '李徵': ('Reed', 192), '草中人': ('Reed', 158),
          '袁傪': ('Eddy', 187), '少年袁傪': ('Eddy', 205), '旧日同年': ('Rocko', 176),
          '驿吏': ('Grandpa', 184), '远声': ('Flo', 148)}
# Target onsets in the animated cut. Long lines are recorded in breath groups.
beats = {
    'night-road': [0, 9, 17],
    'rustle': [2, 12],
    'old-friend': [0, 3, 7, 13, 16, 19, 25],
    'golden-years': [0, 8, 12, 15.5, 19.1, 23.5, 40],
    'unsent': [0, 9, 17, 30.3],
    'eastbound': [0, 12, 16.6, 26, 28.1],
    'riverside': [0, 1.5, 3, 9.3, 10.75, 14.6],
    'night-eyes': [0, 4, 13, 19, 21, 27, 31.6],
    'dictation': [0, 1, 2, 9, 16, 20, 27, 34, 41, 48],
    'pearl': [0, 11, 27, 42, 53, 61, 63],
    'farewell': [0, 12, 18, 21, 27, 34, 35, 40, 43, 49],
    'look-back': [],
}


# Within a line, let the actors wait for the gesture rather than filling silence.
gestures = {
    'golden-years': {'多少年': 3, '李徵！咱们': 13.2, '每天回家': 27, '手举得': 35.5},
    'unsent': {'我连腰': 4, '总以为': 11.5, '信都写好了': 22, '写到末尾': 23.6, '“请指正”': 25},
    'eastbound': {'为了妻儿': 5, '补一个': 9, '如今': 21.3},
    'riverside': {'门外没人': 7.3, '我竟没再': 17.6},
}


def captions(line):
    while len(line) > 18:
        stops = [m.end() for m in re.finditer(r'[。？！…，、；：—][。？！…—”]*', line) if m.end() <= 18]
        end = max(stops, default=18)
        while line[end] in '。，、？！”…—':
            end -= 1
        yield line[:end]
        line = line[end:]
    if line:
        yield line


def speak(who, text, speed):
    voice = voices[who][0]
    if voice != 'Tingting':
        voice += ' (中文（中国大陆）)'
    speech = text.replace('李徵', '李征').replace('袁傪', '袁参').replace('商於', '商乌')
    speech = speech.replace('长啸', '常啸').replace('都中了', '都众了')
    path = cache / (sha256(f'{voice}:{speed}:{speech}'.encode()).hexdigest()+'.wav')
    if not path.exists():
        subprocess.run(['say', '-v', voice, '-r', str(speed), '--data-format=LEI16@22050',
                        '-o', str(path), speech], check=True)
    with wave.open(str(path), 'rb') as wav:
        assert (wav.getnchannels(), wav.getframerate(), wav.getsampwidth()) == (1, rate, 2)
        pcm = array('h', wav.readframes(wav.getnframes()))
    # Remove the synthesizer's fixed trailing pause before inserting narrative pauses.
    last = next((i for i in range(len(pcm)-1, -1, -1) if abs(pcm[i]) > 100), -1)
    if last < 500:
        path.unlink()
        raise ValueError(f'Empty voice {voice}')
    pcm = pcm[:last+round(.055*rate)]
    gain = min(2, (19500 if who == '远声' else 27500) / max(map(abs, pcm)))
    return array('h', (round(sample*gain) for sample in pcm))


def weight(text):
    return sum(1.55 if c in '。？！' else .74 if c in '，…—' else 1 for c in text)


def imported_voice(page, temp):
    folder = source.parent/'audio/voice/lizheng/v0.1'
    if not folder.is_dir():
        return {}, None
    lines = json.loads((folder/'voice-preset.json').read_text())['lines']
    takes = {int(k.split('-L')[1]):v for k,v in lines.items() if v['page']==page['id']}
    if not takes:
        return {}, None
    target = temp/(page['id']+'-lizheng.wav')
    subprocess.run(['afconvert','-f','WAVE','-d',f'LEI16@{rate}','-c','1',
                    str(folder/'pages'/(page['id']+'.wav')),str(target)],check=True)
    with wave.open(str(target),'rb') as f:
        pcm = array('h',f.readframes(f.getnframes()))
    return takes,pcm


def build_page(page, temp):
    lines = [v.split('｜', 1) for v in page['voice'].splitlines() if v]
    starts = beats[page['id']]
    assert len(lines) == len(starts)
    timeline = []
    if not lines:
        return timeline
    takes_by_line,recording = imported_voice(page,temp)
    mix = array('h')
    for i, (who, phrase) in enumerate(lines):
        target = round(starts[i]*rate)
        if target > len(mix):
            mix.extend(array('h',[0])*(target-len(mix)))
        stop = starts[i+1] if i+1 < len(lines) else page['seconds']
        if recording is not None and who in ('李徵','草中人'):
            spec = takes_by_line[i+1]
            assert (spec['speaker'],spec['text'],spec['start_ms']) == (who,phrase,round(starts[i]*1000))
            assert len(mix)==target, (page['id'],i,len(mix)-target)
            # The supplied page stem contains room for all the other roles.
            # Insert only this take, keeping the original dialogue clock.
            data = recording[target:round(stop*rate)]
            assert max(map(abs,data))>500 and max(map(abs,data[-round(.06*rate):]))<200
            mix.extend(data)
            groups=spec['groups']
            assert ''.join(g['text'] for g in groups)==phrase
            starts_ms=[round(g['gesture_target_ms']+25 if g['gesture_target_ms'] is not None
                             else g['page_start_ms']) for g in groups]
            for n,g in enumerate(groups):
                start=starts_ms[n]
                end=min(round(g['page_end_ms']),starts_ms[n+1] if n+1<len(groups) else round(stop*1000))
                assert start<end, (page['id'],i,n)
                parts=list(captions(g['text']))
                total=sum(map(weight,parts))
                offset=0
                for text in parts:
                    left=round(start+(end-start)*offset/total)
                    offset+=weight(text)
                    right=round(start+(end-start)*offset/total)
                    timeline.append(dict(speaker=who,text=text,start=left,end=right))
            continue
        speed = voices[who][1]
        # Do not split an ellipsis or a question mid-utterance for the vertical display.
        groups = re.findall(r'.+?(?:[。？！]+[”]?|$)', phrase)
        marks = gestures.get(page['id'], {})
        for prefix in marks:
            groups = [chunk for part in groups for chunk in re.split('(?='+re.escape(prefix)+')',part) if chunk]
        if page['id']=='golden-years' and i==2:
            groups = ['李徵！', '李徵！咱们都中了！']
        assert ''.join(groups) == phrase
        def takes():
            return [speak(who, part, speed) for part in groups]
        parts = takes()
        gap = .29 if who == '李徵' else .23
        available = max(.5, stop-len(mix)/rate-.16-gap*(len(groups)-1))
        spoken = sum(map(len,parts))/rate
        if spoken > available+.08 and len(phrase)>6:
            speed = min(226, round(speed*spoken/available))
            parts = takes()
        for j,(sentence, data) in enumerate(zip(groups,parts)):
            if j:
                mix.extend(array('h',[0])*round(gap*rate))
            at = next((v for prefix,v in marks.items() if sentence.startswith(prefix)),0)
            mix.extend(array('h',[0])*max(0,round(at*rate)-len(mix)))
            offset = 0
            for text in captions(sentence):
                start = round(1000*(len(mix)+offset)/rate)
                offset += len(data)*weight(text)/weight(sentence)
                timeline.append(dict(speaker=who,text=text,start=start,
                                     end=round(1000*(len(mix)+offset)/rate)+300))
            mix.extend(data)
        if len(mix)/rate>stop+.1:
            print(page['id'], i, 'overrun', round(len(mix)/rate-stop,2), flush=True)
        mix.extend(array('h',[0])*round(.17*rate))
    for a,b in zip(timeline,timeline[1:]):
        a['end'] = min(b['start'],max(a['start']+1300,a['end']))
    target = page['seconds']*rate
    mix.extend(array('h',[0])*max(0,target-len(mix)))
    print(page['id'], len(timeline), round(len(mix)/rate,2),flush=True)
    with wave.open(str(temp/'page.wav'),'wb') as wav:
        wav.setparams((1,2,rate,0,'NONE','NONE'))
        wav.writeframes(mix.tobytes())
    subprocess.run(['afconvert','-f','m4af','-d','aac','-b','64000',
                    str(temp/'page.wav'),str(temp/(page['id']+'.m4a'))],check=True)
    return timeline


if __name__ == '__main__':
    output.mkdir(parents=True,exist_ok=True)
    cache.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        result = {p['id']:build_page(p,temp) for p in json.loads(source.read_text())['pages']}
        for file in temp.glob('*.m4a'):
            (output/file.name).write_bytes(file.read_bytes())
        timeline = json.dumps(result,ensure_ascii=False,indent=2)+'\n'
        (output/'timeline.json').write_text(timeline)
        (root/'studio/web/reading.json').write_text(timeline)
