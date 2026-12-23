"""Publish local library/<book asset id>.glb models to the optional Studio edition.

Run with python3 tripo/publish.py. Same-name .jpg or .png stills are optional.
Only library files matching the book's original records are published. The source
indices, saved author edits, and older content-addressed media are left intact.
"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def inspect_model(path):
    with path.open('rb') as fh:
        magic, version, length, n, chunk = struct.unpack('<4sIII4s', fh.read(20))
        if (magic, version, length, chunk) != (b'glTF', 2, path.stat().st_size, b'JSON') or n > length - 20:
            raise ValueError(f'{path} 不是完整的 GLB 2 文件')
        data = json.loads(fh.read(n))
    if any('uri' in ref and not ref['uri'].startswith('data:')
           for key in ['buffers', 'images'] for ref in data.get(key, [])):
        raise ValueError(f'{path} 引用了外部资源')
    nodes = data['nodes']
    queue = list(data['scenes'][data.get('scene', 0)]['nodes'])
    visited, joints = set(), set()
    meshes = 0
    while queue:
        i = queue.pop()
        if i in visited:
            continue
        visited.add(i)
        node = nodes[i]
        queue.extend(node.get('children', []))
        if 'mesh' in node:
            primitives = data['meshes'][node['mesh']]['primitives']
            if not primitives:
                raise ValueError(f'{path} 缺少几何数据')
            meshes += 1
            if 'skin' in node:
                if any(not {'JOINTS_0', 'WEIGHTS_0'} <= p['attributes'].keys() for p in primitives):
                    raise ValueError(f'{path} 缺少关节或蒙皮权重')
                joints.update(data['skins'][node['skin']]['joints'])
    if not meshes:
        raise ValueError(f'{path} 场景中没有网格')
    return {'meshes': meshes, 'joints': len(joints)}


def digest(path):
    sha = hashlib.sha256()
    with path.open('rb') as src:
        for block in iter(lambda: src.read(1024*1024), b''):
            sha.update(block)
    return sha.hexdigest()


def media(folder, path):
    name = digest(path)
    target = folder/'media'/(name + path.suffix)
    if target.is_symlink():
        raise ValueError(f'拒绝覆写链接 {target}')
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=target.parent) as work:
            # APFS clones save space but stay independent when either file is edited.
            tmp = Path(work) / 'copy'
            if (sys.platform != 'darwin' or path.stat().st_size < 1024 * 1024 or
                    subprocess.run(['/bin/cp', '-c', path, tmp], stderr=subprocess.DEVNULL).returncode):
                shutil.copyfile(path, tmp)
            if digest(tmp) != name:
                raise ValueError(f'发布时文件发生变化 {path}')
            os.replace(tmp, target)
    elif digest(target) != name:
        raise ValueError(f'素材库校验失败 {target}')
    return 'media/' + target.name


def publish(folder):
    root, library = folder/'tripo', folder/'tripo'/'library'
    if any(p.is_symlink() for p in (root, library, folder/'media')) or not library.is_dir():
        raise ValueError('缺少本书的 tripo/library 或素材目录无效')
    items = {**read(folder/'studio-assets.json'), **read(folder/'spread-assets.json')['items']}
    plan = read(root/'plan.json') if (root/'plan.json').is_file() else {}
    index = {}
    models = {p.stem: p for p in library.glob('*.glb')}
    if not models or models.keys() - items.keys():
        raise ValueError(f'缺少模型或有未登记的素材 ID {sorted(models.keys() - items.keys())}')
    for key, item in items.items():
        tier = plan.get(key, {}).get('tier')
        row = {'tier': tier} if tier else {}
        if key in models:
            path = models[key]
            row.update(inspect_model(path))
            row['model'] = media(folder, path)
            for ext in ('.jpg', '.png'):
                still = path.with_suffix(ext)
                if still.is_file():
                    row['image'] = media(folder, still)
                    break
            if path.with_suffix('.blend').is_file() and not path.with_suffix('.blend').is_symlink():
                row['blend'] = True
        if row:
            index[key] = row
    target = root/'index.json'
    content = json.dumps(index, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
    if not target.is_file() or target.read_text(encoding='utf-8') != content:
        with tempfile.NamedTemporaryFile(mode='w', dir=root, encoding='utf-8', delete=False) as tmp:
            tmp.write(content)
        os.replace(tmp.name, target)
    return Counter(index[k].get('tier', items[k]['kind']) for k in models)


if __name__ == '__main__':
    counts = publish(Path(__file__).resolve().parents[1])
    print('工作台已收录', sum(counts.values()), '件模型', dict(counts))
