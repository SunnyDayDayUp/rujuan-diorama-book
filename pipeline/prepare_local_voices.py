"""Restore missing rehearsal tracks for a new checkout using local macOS voices."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
STORIES = ROOT / 'stories'


def snow(temp):
    # Run the existing generators in isolation. Some replace previous recordings
    # and the workshop script also regenerates Foley, which is already in Git.
    src = STORIES / 'window-snow'
    work = temp / 'stories/window-snow'
    script = next(ROOT.glob('一扇窗*分镜剧本.md'))
    shutil.copy(script, temp)
    for name in ('book.json', 'voices.py', 'snow-reader/score.py',
                 'snow-reader/voice.py', 'workshop/sound.py'):
        (work / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src / name, work / name)
    (work / 'workshop/assets').mkdir()
    for generator, *args in [('voices.py',), ('snow-reader/voice.py', 'voice'),
                             ('workshop/sound.py',)]:
        path = work / generator
        subprocess.run([sys.executable, '-B', path, *args], cwd=path.parent, check=True)
    for pattern in ('voice/*.wav', 'snow-reader/voice/*.wav', 'workshop/assets/v[0-5].wav'):
        yield from work.glob(pattern)


def paper_boat(temp):
    from prepare_book import render_voice
    src = STORIES / 'paper-boat'
    dest = temp / 'stories/paper-boat/reader/narration'
    dest.mkdir(parents=True)
    book = json.loads((src / 'book.json').read_text())
    for page in book['pages']:
        render_voice(page, dest, {})
        yield dest / (page['id'] + '.m4a')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--book', choices=['paper-boat', 'window-snow'])
    args = parser.parse_args()
    if not all(shutil.which(tool) for tool in ('say', 'afconvert')):
        parser.error('请在装有 say 和 afconvert 的 macOS 上生成排演配音。')
    with TemporaryDirectory() as folder:
        temp = Path(folder)
        for slug, generate in [('paper-boat', paper_boat), ('window-snow', snow)]:
            if args.book and args.book != slug:
                continue
            count = 0
            for track in generate(temp):
                target = ROOT / track.relative_to(temp)
                if not target.exists():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(track, target)
                    count += 1
            print(f'{slug} 新增 {count} 段排演配音，保留已有录音。')


if __name__ == '__main__':
    main()
