"""Prepare a studio manuscript for Gradle. macOS speech and Blender run locally."""
import argparse
from array import array
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

from reader_voice import captions, rate

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'studio'))
import server


def render_voice(page, output, voices):
    cues = []
    samples = array('h')
    for line in page['voice'].splitlines():
        if not line.strip():
            continue
        who, sep, text = line.partition('｜')
        if not sep:
            who, text = '旁白', line
        if not text.strip():
            raise ValueError('空对白 ' + page['id'])
        for part in captions(text):
            take = output / 'take.wav'
            subprocess.run(['say', '-v', voices.get(who, 'Tingting'), '-r', '182',
                            '--data-format=LEI16@22050', '-o', str(take)], input=part,
                           text=True, check=True)
            with wave.open(str(take)) as wav:
                if wav.getparams()[:3] != (1, 2, rate):
                    raise ValueError('配音采样格式错误')
                pcm = array('h', wav.readframes(wav.getnframes()))
            take.unlink()
            if max(map(abs, pcm), default=0) < 100:
                raise ValueError('配音为空，请检查系统语音')
            start = round(len(samples)*1000/rate)
            samples.extend(pcm)
            cues.append(dict(speaker=who, text=part, start=start, end=round(len(samples)*1000/rate)))
    if not cues:
        return []
    if cues[-1]['end'] > page['seconds']*1000:
        raise ValueError(f"{page['id']} 配音超过书页时长，需要至少 {cues[-1]['end']/1000:.1f} 秒")
    track = output / 'page.wav'
    with wave.open(str(track), 'wb') as wav:
        wav.setparams((1, 2, rate, 0, 'NONE', 'NONE'))
        wav.writeframes(samples.tobytes())
    subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '64000', str(track),
                    str(output / (page['id']+'.m4a'))], check=True)
    track.unlink()
    return cues


def prepare(slug):
    if not server.IDENT.fullmatch(slug) or slug == 'sangetsuki-long':
        raise ValueError('请选择独立新书。《山月记》长版使用 prepare_spatial.py。')
    folder = ROOT / 'stories' / slug
    book = json.loads((folder / 'book.json').read_text())
    server.normalize(book, final=True)
    if server.stage(book) != 5:
        raise ValueError('请先完成工作台的分页、美术、概念图确认和所有正式 GLB 导入。')
    for key in server.slots(book):
        model = book['assets'][key]['model']
        if not server.MEDIA.fullmatch(model) or not model.endswith('.glb') or not (folder/model).is_file():
            raise ValueError('缺少正式 GLB ' + key)
    config = folder / 'reader-config.json'
    options = json.loads(config.read_text()) if config.exists() else {}
    color = options.get('color', '205851')
    if not re.fullmatch('[a-fA-F0-9]{6}', color):
        raise ValueError('装帧颜色请使用六位十六进制色值')
    target = folder / 'reader'
    with TemporaryDirectory(dir=folder) as work:
        temp = Path(work)
        audio = temp / 'narration'
        audio.mkdir()
        lines = {p['id']: render_voice(p, audio, options.get('voices', {})) for p in book['pages']}
        (audio/'timeline.json').write_text(json.dumps(lines, ensure_ascii=False, indent=2)+'\n')
        binding = (folder/'edition/binding.py' if slug == 'window-snow'
                   else ROOT/'pipeline/reader_binding.py')
        arguments = [] if slug == 'window-snow' else [book['title'], color]
        subprocess.run(['blender', '-b', '--factory-startup', '--python-exit-code', '1',
                        '-P', str(binding), '--', str(temp), *arguments], check=True)
        (temp/'title.txt').write_text(book['title'])
        for name in ['cover.glb', 'back.glb', 'spine.glb']:
            if not (temp/name).is_file():
                raise ValueError('缺少装帧文件 ' + name)
        # Only replace generated files after every page and binding has succeeded.
        for src in temp.rglob('*'):
            if src.is_file():
                dest = target / src.relative_to(temp)
                dest.parent.mkdir(exist_ok=True, parents=True)
                src.replace(dest)
    print('PICO 资源已准备', target)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('slug')
    prepare(parser.parse_args().slug)
