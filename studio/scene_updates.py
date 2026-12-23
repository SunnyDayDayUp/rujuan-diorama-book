"""One-click update of the optional window-snow edition, without touching the reader."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile

import book_library as library
from book_library import check

# These paths are part of Studio's own checkout. Never execute a script
# selected by a request or by an imported book, even if the book ID matches.
SOURCE = Path(__file__).resolve().parent.parent/'stories/window-snow'


def _source(rel):
    path = SOURCE/rel
    check(not path.is_symlink() and path.resolve().is_relative_to(SOURCE.resolve()),
          '装配模块路径无效')
    return path


def _helpers():
    spec = importlib.util.spec_from_file_location('_snow_media', _source('tripo/publish.py'))
    helpers = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helpers)
    return helpers


def _validate(helpers, path):
    try:
        return helpers.inspect_model(path)
    except (ValueError, KeyError, IndexError, TypeError, struct.error, AttributeError) as exc:
        raise ValueError(f'{path.name} 不是可用的独立 GLB 2 模型，已保留当前版本。') from exc


def _assemble(folder, work, assets, shots):
    """Copy only trusted Python modules. Borrow immutable source files read-only."""
    check(shots and all(library.KEY.fullmatch(key) and key.startswith('p') for key in shots),
          '装配场景编号无效')
    stage = work/'tripo/assembly'
    stage.mkdir(parents=True)
    # Mirror the same set of inputs that build.py fingerprints for its journal.
    for item in _source('tripo/assembly').glob('*.py'):
        if item.name not in ('preview.py','verify.py'):
            src = _source('tripo/assembly/'+item.name)
            shutil.copyfile(src, stage/src.name)
    (work/'edition').mkdir()
    for name in ('mesh.py', 'layout.py'):
        shutil.copyfile(_source('edition/'+name), work/'edition'/name)
    for rel in ('book.json', 'spread-assets.json', 'tripo/props/catalog.json',
                'tripo/assembly/adjustments.json', 'workshop/assets/village_ring.glb'):
        src = folder/rel
        check(not src.is_symlink() and src.resolve().is_relative_to(folder.resolve()), '装配输入路径无效')
        (work/rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, work/rel)
    for key, path in assets.items():
        check(library.KEY.fullmatch(key) and not path.is_symlink() and path.is_file() and
              path.resolve().is_relative_to(folder.resolve()), '素材路径无效')
        target = work/'tripo/library'/(key+'.glb')
        target.parent.mkdir(exist_ok=True)
        target.symlink_to(path.absolute())
    (work/'media').mkdir()
    for item in library.read(work, 'spread-assets.json', {})['items'].values():
        if item['kind'] != 'scene':
            continue
        name = item['model']
        check(library.MEDIA.fullmatch(name) and name.endswith('.glb') and
              not (folder/name).is_symlink() and (folder/name).is_file(), '原始场景模型缺失')
        if not (work/name).exists():
            (work/name).symlink_to(folder/name)
    output = work/'built'
    output.mkdir()
    try:
        result = subprocess.run([sys.executable, '-B', stage/'build.py', '--output', output, *sorted(shots)],
                                cwd=work, capture_output=True, timeout=300,
                                env={k:v for k,v in os.environ.items() if k not in ('PYTHONOPTIMIZE','PYTHONPATH')})
    except subprocess.TimeoutExpired as exc:
        raise ValueError('装配超时，当前场景未更改。请检查模型精度和文件大小。') from exc
    if result.returncode:
        if b'No module named' in result.stderr:
            raise ValueError('工作台使用的 Python 缺少装配依赖，请检查 NumPy 和本书装配模块。')
        raise ValueError('关联场景装配失败。请检查新模型的节点、关节和网格是否兼容。已保留当前版本。')
    new = library.read(output, 'assembly.json', {})
    check(set(new)==set(shots), '部分场景未能完成装配，已保留当前版本。')
    return new


def _dependency_keys(row):
    keys = set(row.get('watched', []))
    for _, key, tag in row.get('mounts', []):
        if tag == 'variant':
            key = 'prop-' + key.split('-')[0]
        keys.add(key)
    return keys


def linked_scenes(folder, models, overrides, journal=None):
    """Build the author's replacement GLBs into a reversible layer.

    The published library remains untouched. A second edit to the same
    scene uses all its replacements, not only the most recently saved one.
    """
    assets = {k:row['model'] for k,row in models.items() if row['kind']!='scene'}
    swaps = {k:overrides[k]['model'] for k in assets if overrides.get(k,{}).get('model')
             and overrides[k]['model']!=assets[k]}
    if not swaps:
        return {}
    if journal is None:
        check(not (folder/'tripo/assembly').is_symlink(), '装配目录无效')
        journal = library.read(folder/'tripo/assembly','assembly.json',{})
    linked, pending = {}, set()
    cache = overrides.get('_assemblies',{})
    for key, item in models.items():
        if item['kind']!='scene':
            continue
        candidates = _dependency_keys(journal[key]) if key in journal else swaps.keys()
        sources = {k:swaps[k] for k in swaps.keys() & candidates}
        if not sources:
            continue
        old = cache.get(key,{})
        if (old.get('base')==item['model'] and old.get('sources')==sources and
                library.MEDIA.fullmatch(old.get('model','')) and old['model'].endswith('.glb') and
                not (folder/old['model']).is_symlink() and (folder/old['model']).is_file()):
            linked[key] = old
        else:
            linked[key] = dict(base=item['model'],sources=sources)
            pending.add(key)
    if pending:
        helpers = _helpers()
        paths = {k:folder/name for k,name in {**assets,**swaps}.items()}
        for key in swaps:
            check(library.MEDIA.fullmatch(swaps[key]) and swaps[key].endswith('.glb')
                  and not paths[key].is_symlink(), '替换素材路径无效')
            _validate(helpers, paths[key])
        with tempfile.TemporaryDirectory(prefix='.studio-links-',dir=folder/'tripo') as tmp:
            work = Path(tmp)
            report = _assemble(folder,work,paths,pending)
            for key in pending:
                model = work/'built'/(key+'.glb')
                check(report[key]['sha256']==helpers.digest(model),'关联场景校验失败')
                scene = overrides.get(key,{})
                if not scene.get('model'):
                    library.check_sources(model,scene.get('instances',[]))
                linked[key].update(_validate(helpers,model), model=helpers.media(folder,model))
    return linked


def _write(path, data):
    path.write_text(json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


def _commit(work, moves):
    # The GUI sees exactly one new snapshot when index.json is swapped last.
    # Keep working-file backups on the same filesystem for a fast rollback.
    backups = []
    try:
        for src, dest in moves:
            check(not dest.is_symlink(), '装配目标不可使用链接')
            previous = None
            if dest.exists():
                previous = work/('previous-'+str(len(backups)))
                os.link(dest, previous)
            os.replace(src,dest)
            backups.append((dest,previous))
    except BaseException:
        for dest, previous in reversed(backups):
            if previous is None:
                dest.unlink(missing_ok=True)
            else:
                os.replace(previous,dest)
        raise


def rebuild(folder, digest, expected):
    folder = folder.absolute()
    root = folder/'tripo'
    models = root/'library'
    check(folder.name=='window-snow' and all(p.is_dir() and not p.is_symlink()
          for p in (folder, root, root/'assembly', models, folder/'media')), '本书缺少新版模型或装配目录')

    def current():
        return library.catalog(folder, library.read(folder, 'book.json', {}), digest)

    before = current()
    if before['version'] != expected:
        return None
    index = library.read(root, 'index.json', {})
    journal = library.read(root/'assembly', 'assembly.json', {})
    signature = digest([index,journal])
    entries = {i['id']:i for i in before['items'] if i.get('published')}
    check(entries and all(library.KEY.fullmatch(k) for k in entries), '本书暂无可更新的新版模型')
    paths = {k:models/(k+'.glb') for k in entries}
    for path in paths.values():
        check(path.is_file() and not path.is_symlink(), f'找不到独立文件 {path.name}，已保留当前版本。')

    helpers = _helpers()
    def fingerprint():
        result = {}
        for key, path in paths.items():
            s = path.stat()
            result[key] = (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        return result
    initial = fingerprint()
    updated = {k for k,p in paths.items() if index[k]['model'] != 'media/'+helpers.digest(p)+'.glb'}
    scenes = {k for k,i in entries.items() if i['kind']=='scene'}
    changed = updated-scenes
    pending = {k for k in scenes if changed and
               (k not in journal or changed & _dependency_keys(journal[k]))}
    # A directly edited shot must not be silently replaced by an automatic build.
    for k in pending & updated:
        check(helpers.digest(paths[k])==journal.get(k,{}).get('sha256'),
              f'{k} 和它的素材同时被修改，请先保留手动编辑的场景副本。')
    report = dict(assets=sorted(changed), scenes=sorted((scenes & updated)|pending))
    overrides = library.read(root, 'edits.json', {})
    if not updated and not any(overrides.get(k,{}).get('model') for k in entries.keys()-scenes):
        return dict(before, rebuilt=report)
    with tempfile.TemporaryDirectory(prefix='.studio-', dir=root) as tmp:
        work = Path(tmp)
        for key in updated:
            index[key].update(_validate(helpers,paths[key]))
        moves = []
        if pending:
            assembled = _assemble(folder, work, {k:paths[k] for k in entries.keys()-scenes}, pending)
            for key in sorted(pending):
                new = work/'built'/(key+'.glb')
                index[key].update(_validate(helpers,new))
                check(helpers.digest(new)==assembled[key].get('sha256'), '场景装配校验失败。')
                moves.append((new,paths[key]))
            journal.update(assembled)
            _write(work/'assembly.json',journal)
            moves.append((work/'assembly.json', root/'assembly/assembly.json'))
        for key in sorted(updated|pending):
            path = work/'built'/(key+'.glb') if key in pending else paths[key]
            index[key]['model'] = helpers.media(folder, path)
        models = {k:dict(kind=entry['kind'],model=index[k]['model']) for k,entry in entries.items()}
        links = linked_scenes(folder,models,overrides,journal)
        # Added assets are resolved live. A copied object, however, requires
        # its original anchor to survive a direct edit to the scene file.
        for key in report['scenes']:
            scene = overrides.get(key,{})
            if not scene.get('model'):
                library.check_sources(folder/links.get(key,index[key])['model'],scene.get('instances',[]))
        if links!=overrides.get('_assemblies',{}):
            report['scenes']=sorted(set(report['scenes'])|{k for k,v in links.items()
                                    if v!=overrides.get('_assemblies',{}).get(k)})
            overrides.pop('_assemblies',None)
            if links:
                overrides['_assemblies']=links
            _write(work/'edits.json',overrides)
            moves.append((work/'edits.json',root/'edits.json'))
        _write(work/'index.json',index)
        moves.append((work/'index.json',root/'index.json'))
        with library.write_lock():
            if (initial!=fingerprint() or current()['version']!=expected or
                signature!=digest([library.read(root,'index.json',{}),library.read(root/'assembly','assembly.json',{})])):
                return None
            _commit(work,moves)
            return dict(current(), rebuilt=report)
