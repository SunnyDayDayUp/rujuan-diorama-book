"""Check the variant shelf, per-book assets, narration and animation clocks in an APK."""
import argparse
import json
from pathlib import Path
import struct
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def model_info(archive, path):
    with archive.open('assets/' + path) as glb:
        magic, version, length, size, chunk = struct.unpack('<4sIII4s', glb.read(20))
        assert (magic, version, chunk) == (b'glTF', 2, b'JSON'), path
        assert length == archive.getinfo('assets/' + path).file_size, path
        data = json.loads(glb.read(size))
    assert data['meshes'], path
    for part in data.get('buffers', []) + data.get('images', []):
        assert 'uri' not in part or part['uri'].startswith('data:'), path
    return data


def check_spread(archive, path, seconds, strict_animation):
    data = model_info(archive, path)
    for mesh in data['meshes']:
        for primitive in mesh['primitives']:
            col = primitive['attributes'].get('COLOR_0')
            if col is not None:
                assert data['accessors'][col]['componentType'] == 5126, path
    clips = data.get('animations', [])
    if strict_animation:
        assert len(clips) == 1, path
    if clips:
        assert len(clips) == 1 or any(c.get('name') == 'Scene' for c in clips), path
        clip = next((c for c in clips if c.get('name') == 'Scene'), clips[0])
        assert clip['channels'], path
        duration = max(data['accessors'][s['input']]['max'][0] for s in clip['samplers'])
        assert duration > 0, path
        if seconds is not None:
            assert abs(duration-seconds) < .05, (path, duration, seconds)


def verify_book(archive, edition):
    slug = edition['id']
    classic = slug == 'sangetsuki-long'
    source = ROOT/'stories'/slug
    book = json.loads((source/'book.json').read_text())
    assert edition['title'] == book['title']
    prefix = 'books/' + slug + '/'
    for name in ('cover', 'back', 'spine'):
        model_info(archive, prefix + name + '.glb')
    pages = json.loads(archive.read('assets/'+prefix+'book.json'))['pages']
    timeline = json.loads(archive.read('assets/'+prefix+'narration/timeline.json'))
    expected = ROOT/'studio/web/reading.json' if classic else source/'reader/narration/timeline.json'
    assert timeline == json.loads(expected.read_text())
    assert len(pages) == len(book['pages']) == len(timeline) > 0
    if classic:
        assert len(pages) == 12
    for p, src in zip(pages, book['pages']):
        key = p['id']
        assert key == src['id'] and p['text'] == src['text'] and p['seconds'] == src['seconds']
        lines = timeline[key]
        assert ''.join(c['text'] for c in lines) == ''.join(
            s.split('｜', 1)[-1] for s in src['voice'].splitlines() if s.strip())
        end = 0
        for c in lines:
            assert end <= c['start'] < c['end'] and 0 < len(c['text']) <= 18, c
            end = c['end']
        assert end <= 1000 * src['seconds'] + 300, key
        if lines:
            assert archive.getinfo('assets/'+prefix+'narration/'+key+'.m4a').file_size > (8000 if classic else 0)
        has_pano = bool(src['panorama'].strip())
        assert ('panorama' in p) == has_pano
        if classic:
            assert has_pano == (key == 'look-back') == (not lines)
        for kind in ('model', 'panorama'):
            if kind not in p:
                continue
            path = p[kind]
            assert path.startswith(prefix+'pages/'+key+'/'), path
            if kind == 'panorama':
                assert len(p['eye']) == 3
            # The classic epilogue ends on a still miniature after its timed panorama.
            still = classic and has_pano and kind == 'model'
            check_spread(archive, path, None if still else p['seconds'], classic or slug == 'paper-boat')
    print(slug, len(pages), 'pages,', sum(map(len, timeline.values())), 'cues')


def verify(apk, variant=None):
    modes = json.loads((ROOT/'library.json').read_text())
    variant = variant or ('debug' if 'debug' in Path(apk).name else 'release')
    expected = {slug for slug, mode in modes.items() if mode == 'release' or variant == 'debug'}
    with ZipFile(apk) as archive:
        editions = json.loads(archive.read('assets/library.json'))
        assert len(editions) == len(expected) and {e['id'] for e in editions} == expected
        assert {n.split('/')[2] for n in archive.namelist() if n.startswith('assets/books/')} == expected
        assert not any(n.startswith(('assets/narration/', 'assets/sangetsuki-')) for n in archive.namelist())
        model_info(archive, 'cabinet.glb')
        for edition in editions:
            verify_book(archive, edition)
        assert archive.testzip() is None
    print(variant, 'OK')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('apk')
    parser.add_argument('--variant', choices=['debug','release'])
    args = parser.parse_args()
    verify(args.apk, args.variant)
