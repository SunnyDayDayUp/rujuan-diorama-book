"""Scene-local, revision-checked camera bookmarks, independent of editorial approval."""
import json
import math
import os
import re
import tempfile
from pathlib import Path


def check_pose(pose):
    def number(n):
        return type(n) in (float, int) and -500 <= n <= 500

    if not isinstance(pose, dict) or set(pose) != {'eye', 'look', 'lens'}:
        raise ValueError('机位信息不完整')
    for key in ('eye', 'look'):
        xyz = pose[key]
        if not isinstance(xyz, list) or len(xyz) != 3 or not all(map(number, xyz)):
            raise ValueError('机位坐标无效')
    if not number(pose['lens']) or not 18 <= pose['lens'] <= 120:
        raise ValueError('焦距超出范围')
    if not .47 <= math.dist(pose['eye'], pose['look']) <= 120:
        raise ValueError('请拉开相机和取景目标的距离')


def scene_model(folder, scene):
    if folder.name != 'window-snow' or scene != 'p01a':
        raise ValueError('此场景未开启取景')
    source = json.loads((folder/'spread-assets.json').read_text(encoding='utf-8'))['items'][scene]
    model = source['model']
    if not re.fullmatch(r'media/[a-f0-9]{64}\.glb', model) or not source.get('whisper'):
        raise ValueError('场景版本不支持取景')
    return model


def views(folder, scene, digest, update=None, version=None):
    # Both the library and rehearsal run in their own Electron profiles.
    # Store just the pose in this book and bind it to the source GLB revision.
    model = scene_model(folder, scene)
    directory = folder/'camera-views'
    path = directory/f'{scene}-{Path(model).stem}.json'
    if directory.is_symlink() or path.is_symlink() or (directory/'.lock').is_symlink():
        raise ValueError('机位文件路径错误')

    def read():
        data = json.loads(path.read_text(encoding='utf-8')) if path.exists() else dict(model=model, slots={})
        if data['model'] != model or not isinstance(data['slots'], dict) or set(data['slots']) - set('ABC'):
            raise ValueError('机位与模型版本不一致')
        for pose in data['slots'].values():
            check_pose(pose)
        return data

    if update is None:
        data = read()
        return dict(data, version=digest(data))
    if update['slot'] not in ('A', 'B', 'C') or update['model'] != model:
        raise ValueError('机位或场景版本不一致')
    check_pose(update['pose'])
    directory.mkdir(exist_ok=True)
    # Desktop bridge requests may come from different processes.
    with (directory/'.lock').open('a') as lock:
        if os.name == 'posix':
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        data = read()
        if version != digest(data):
            return None
        data['slots'][update['slot']] = update['pose']
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=directory, delete=False) as tmp:
            json.dump(data, tmp, ensure_ascii=False, indent=2, allow_nan=False)
            tmp.write('\n')
        Path(tmp.name).replace(path)
    return dict(data, version=digest(data))
