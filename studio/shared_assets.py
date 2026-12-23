"""Offline materials and objects. Each book receives its own editable directory."""
import hashlib
import json
import os
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote

MAX_FILE = 32 * 1024 * 1024
SLUG = re.compile(r'[a-z0-9][a-z0-9_-]{0,63}')
FILE = re.compile(r'[a-zA-Z0-9_-]{1,100}\.(jpg|png|webp|glb|blend)')
TYPES = {'jpg':'image/jpeg', 'png':'image/png', 'webp':'image/webp',
         'glb':'model/gltf-binary', 'blend':'application/octet-stream'}
FELT = 'felt-needle'


def check(ok, message='素材路径无效'):
    if not ok:
        raise ValueError(message)


def child(parent, name):
    check(SLUG.fullmatch(name))
    path = parent/name
    check(not path.is_symlink())
    return path


def library(stories):
    return child(child(stories.parent, 'shared-assets'), 'items')


def local(stories, book):
    folder = child(stories, book)
    check((folder/'book.json').is_file() and not (folder/'book.json').is_symlink(), '找不到这本书')
    return child(folder, 'shared')


def item(folder):
    path = folder/'item.json'
    check(path.is_file() and not path.is_symlink(), '素材信息缺失')
    data = json.loads(path.read_text(encoding='utf-8'))
    check(data['kind'] in ('material','hand','model','texture') and data['files'])
    names = set(data['files'])
    if data.get('preview'):
        names.add(data['preview'])
    for name in names:
        check(FILE.fullmatch(name) and not (folder/name).is_symlink() and (folder/name).is_file(),
              '素材文件缺失或格式错误')
    return data


def felt_enabled(stories, book):
    folder = child(local(stories, book), FELT)
    flag = folder/'studio-finish.json'
    check(not flag.is_symlink())
    return flag.is_file() and flag.stat().st_size == 5 and flag.read_bytes() == b'true\n'


def set_felt(stories, book, enabled):
    """Only the book's shared copy carries the switch. Keep the GLBs intact."""
    check(type(enabled) is bool, '请选择应用或恢复材质')
    if enabled:
        take(stories, book, FELT)
        check('wool.png' in item(child(local(stories, book), FELT))['files'], '书内副本缺少羊毛毡纹理')
    if felt_enabled(stories, book) != enabled:
        folder = child(local(stories, book), FELT)
        with TemporaryDirectory(dir=folder, prefix='.finish-') as tmp:
            flag = Path(tmp)/'studio-finish.json'
            flag.write_bytes(b'true\n' if enabled else b'false\n')
            os.replace(flag, folder/flag.name)
    return dict(id=FELT, book=book, enabled=enabled)


def catalog(stories):
    items, warnings = [], []
    books = [p.parent for p in stories.glob('*/book.json') if SLUG.fullmatch(p.parent.name)
             and not p.parent.is_symlink() and not p.is_symlink() and not (p.parent/'shared').is_symlink()]
    for folder in library(stories).glob('*'):
        if not SLUG.fullmatch(folder.name) or folder.is_symlink() or not folder.is_dir():
            continue
        try:
            data = item(folder)
            copies = []
            for book in books:
                copy = book/'shared'/folder.name
                if not copy.is_symlink() and (copy/'item.json').is_file():
                    copies.append(book.name)
            if folder.name == FELT:
                data['activeBooks'] = [book for book in copies if felt_enabled(stories, book)]
            items.append(dict(data, id=folder.name, books=copies))
        except (OSError, ValueError, KeyError, TypeError):
            warnings.append(folder.name)
    return dict(items=sorted(items, key=lambda a:(a.get('rank',99), a['title'])), warnings=warnings)


def file(stories, parts):
    check(len(parts) in (2,3))
    folder = child(local(stories,parts[0]) if len(parts)==3 else library(stories), parts[-2])
    name = parts[-1]
    data = item(folder)
    check(name in data['files'] or name == data.get('preview'))
    return (folder/name).read_bytes(), TYPES[name.split('.')[-1]]


def take(stories, book, slug):
    src = child(library(stories), slug)
    data = item(src)
    dest = child(local(stories, book), slug)
    if dest.exists():
        item(dest)  # Never replace edits to a book's copy.
        return dict(id=slug, added=False)
    dest.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=dest.parent, prefix='.copy-') as tmp:
        for name in {'item.json', *data['files'], data.get('preview')} - {None}:
            shutil.copyfile(src/name, Path(tmp)/name)
        os.rename(tmp, dest)
    return dict(id=slug, added=True)


def store(stories, label, raw):
    info = json.loads(unquote(label))
    title = info['title'].strip()
    credit = info['credit'].strip() or '本地导入 · 来源待补充'
    ext = info['ext'].lower()
    check(0 < len(title) <= 50 and len(credit) <= 180, '请检查名称和来源长度')
    check(0 < len(raw) <= MAX_FILE, '单个文件不能超过 32 MB')
    # Store as an opaque file. Do not open imported Blender scenes or run scripts.
    formats = {
        'png':raw.startswith(b'\x89PNG\r\n\x1a\n'),
        'jpg':raw.startswith(b'\xff\xd8\xff'),
        'webp':raw[:4]==b'RIFF' and raw[8:12]==b'WEBP',
        'blend':raw.startswith((b'BLENDER',b'\x28\xb5\x2f\xfd',b'\x1f\x8b')),
        'glb':raw[:8]==b'glTF\x02\0\0\0' and int.from_bytes(raw[8:12],'little')==len(raw),
    }
    check(formats.get(ext), '文件头与所选类型不符，请检查文件')
    kind = ('texture' if ext in ('jpg','png','webp') else
            'material' if info['kind']=='material' and ext=='blend' else 'model')
    slug = 'local-'+hashlib.sha256(raw).hexdigest()[:32]
    dest = child(library(stories), slug)
    if dest.exists():
        item(dest)
        return dict(id=slug, added=False)
    name = slug+'.'+ext
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent, prefix='.import-') as tmp:
        data = dict(title=title, kind=kind, files=[name], credit=credit,
                    preview=name if kind=='texture' else '', note='本地导入 · '+ext.upper())
        (Path(tmp)/name).write_bytes(raw)
        (Path(tmp)/'item.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        os.rename(tmp, dest)
    return dict(id=slug, added=True)
