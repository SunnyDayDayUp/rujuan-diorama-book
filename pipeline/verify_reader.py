"""Check the Android asset manifest, speech and playback clocks in a built APK."""
import json
from pathlib import Path
import struct
import sys
from zipfile import ZipFile


def verify(apk):
    root = Path(__file__).resolve().parents[1]
    book = json.loads((root/'stories/sangetsuki-long/book.json').read_text())
    with ZipFile(apk) as archive:
        pages = json.loads(archive.read('assets/sangetsuki-long/book.json'))['pages']
        timeline = json.loads(archive.read('assets/narration/timeline.json'))
        assert timeline == json.loads((root/'studio/web/reading.json').read_text())
        assert len(pages) == len(book['pages']) == 12
        for i, (p, src) in enumerate(zip(pages, book['pages'])):
            key = p['id']
            assert key == src['id'] and p['text'] == src['text']
            lines = timeline[key]
            assert ''.join(c['text'] for c in lines) == ''.join(
                s.split('｜')[-1] for s in src['voice'].splitlines())
            end = 0
            for c in lines:
                assert end <= c['start'] < c['end'] and 0 < len(c['text']) <= 18, c
                end = c['end']
            assert end <= 1000 * src['seconds'] + 300, key
            if i < 11:
                assert archive.getinfo('assets/narration/'+key+'.m4a').file_size > 8000
                assert 'panorama' not in p and lines
            else:
                assert 'panorama' in p and not lines
            for path in {p['model'], p.get('panorama', p['model'])}:
                with archive.open('assets/'+path) as glb:
                    magic, version, _, length, chunk = struct.unpack('<4sIII4s',glb.read(20))
                    assert (magic, version, chunk) == (b'glTF', 2, b'JSON')
                    data = json.loads(glb.read(length))
                    for mesh in data['meshes']:
                        for primitive in mesh['primitives']:
                            col = primitive['attributes'].get('COLOR_0')
                            if col is not None:
                                assert data['accessors'][col]['componentType'] == 5126, path
                    clip, = data['animations']
                    assert clip['channels']
                    duration = max(data['accessors'][s['input']]['max'][0] for s in clip['samplers'])
                    if i < 11 or path == p['panorama']:
                        assert abs(duration - src['seconds']) < .05, (path, duration)
            print(key, len(lines), 'cues')
        assert archive.testzip() is None


if __name__ == '__main__':
    verify(sys.argv[1])
