"""Scene-local, revision-checked camera bookmarks, independent of editorial approval."""
import json
import math
import os
import re
import tempfile
from pathlib import Path

import book_library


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


def scene_model(folder, scene, published=False):
    if folder.name != 'window-snow' or folder.is_symlink() or not isinstance(scene,str):
        raise ValueError('此场景未开启取景')
    if published:
        root = folder/'tripo'
        if scene not in book_library.NEW_SCENES or root.is_symlink() or (folder/'media').is_symlink():
            raise ValueError('此场景未开启新版取景')
        source = book_library.read(folder, 'spread-assets.json', {}).get('items',{}).get(scene,{})
        if source.get('kind') != 'scene':
            raise ValueError('找不到本书的场景')
        # Match the desk, including a reassembled scene or a whole-shot upload.
        models = book_library.published_models(folder, {scene:source}, {})
        if scene not in models:
            raise ValueError('未找到该场景的新版模型')
        edits = book_library.read(root, 'edits.json', {})
        posted = book_library.with_assemblies(folder, models, edits)[scene]
        model = edits.get(scene,{}).get('model',posted['model'])
        if (not isinstance(model,str) or not book_library.MEDIA.fullmatch(model)
                or not model.endswith('.glb') or (folder/model).is_symlink() or not (folder/model).is_file()):
            raise ValueError('未找到当前场景模型')
        return model
    if scene != 'p01a':
        raise ValueError('此场景未开启取景')
    source = book_library.read(folder,'spread-assets.json',{})['items'][scene]
    model = source['model']
    if not re.fullmatch(r'media/[a-f0-9]{64}\.glb', model) or not source.get('whisper'):
        raise ValueError('场景版本不支持取景')
    return model


def views(folder, scene, digest, update=None, version=None, published=False):
    if published and update is not None:
        # Re-read the current GLB under the same lock as a replacement/rebuild.
        with book_library.write_lock():
            return _views(folder,scene,digest,update,version,True)
    return _views(folder,scene,digest,update,version,published)


def _views(folder, scene, digest, update, version, published):
    # Both the library and rehearsal run in their own Electron profiles.
    # Store just the pose in this book and bind it to the source GLB revision.
    model = scene_model(folder, scene, published)
    directory = (folder/'tripo' if published else folder)/'camera-views'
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

    def revision(data):
        return digest(['published',scene,data] if published else data)

    if update is None:
        data = read()
        return dict(data, version=revision(data))
    if (not isinstance(update,dict) or set(update)!={'slot','model','pose'}
            or update['slot'] not in ('A', 'B', 'C') or update['model'] != model):
        raise ValueError('机位或场景版本不一致')
    check_pose(update['pose'])
    directory.mkdir(exist_ok=True)
    # Desktop bridge requests may come from different processes.
    with (directory/'.lock').open('a') as lock:
        if os.name == 'posix':
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        data = read()
        if version != revision(data):
            return None
        data['slots'][update['slot']] = update['pose']
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=directory, delete=False) as tmp:
            json.dump(data, tmp, ensure_ascii=False, indent=2, allow_nan=False)
            tmp.write('\n')
        Path(tmp.name).replace(path)
    return dict(data, version=revision(data))
