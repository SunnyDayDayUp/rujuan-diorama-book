"""Freeze a saved shot and compile the book into a separate, atomic edition.

All inputs live within the active book. Only the checkout's own compiler runs.
A reader in another window sees either the previous manifest or the entire new one.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import book_library as library
from book_library import check
from camera_views import check_pose

COMPILER = Path(__file__).resolve().parents[1]/'stories/window-snow/edition/confirmed.py'


def manifest(folder):
    path=folder/'tripo/confirmed.json'
    check(not path.is_symlink() and not path.parent.is_symlink(),'无效的确认记录')
    return json.loads(path.read_text()) if path.is_file() else {'scenes':{}}


def edition(folder):
    return manifest(folder).get('edition') or json.loads((folder/'edition.json').read_text())


def screening(folder):
    data=dict(library.screening(folder))
    data.pop('confirmed',None)
    shots=manifest(folder)['scenes']
    if shots:
        data['confirmed']=[dict(id=key,**shots[key]) for key in sorted(shots)]
    return data


def _item(catalog,key):
    item=next((r for r in catalog['items'] if r['id']==key and r.get('published')),None)
    check(item and item['kind']=='scene','找不到这镜的新版模型')
    return item


def _fingerprint(catalog,key,digest):
    shot=_item(catalog,key)
    dependencies={v['asset'] for v in shot.get('instances',[]) if 'asset' in v}
    # Capture linked edits even when the base file itself did not change.
    def visual(item):
        # Reverse links and captions elsewhere in the book do not change a shot.
        return {k:item[k] for k in ('id','model','colors','transforms','hiddenParts','replaced') if k in item}
    refs=[visual(i) for i in catalog['items'] if i['kind']!='scene' and i.get('published') and (
        i['id'] in dependencies or key in i.get('instances',{}) or key in i.get('refs',[]))]
    own={k:shot[k] for k in ('title','code','eye','look','lens','camera','instances','assembled') if k in shot}
    return digest([visual(shot),own,sorted(refs,key=lambda i:i['id'])])


def _status(previous,key,catalog,digest):
    row=previous['scenes'].get(key)
    return dict(confirmed=bool(row),count=len(previous['scenes']),
                current=bool(row and row['revision']==_fingerprint(catalog,key,digest)),
                version=digest(previous),scene=row)


def _asset(folder,path,model=True):
    check(isinstance(path,str) and library.MEDIA.fullmatch(path) and path.endswith('.glb')==model,
          '无效的确认素材')
    file=folder/path
    check(not file.is_symlink() and not file.parent.is_symlink() and file.is_file(),'缺少用于同步的素材')
    check(hashlib.sha256(file.read_bytes()).hexdigest()==file.stem,'同步素材与保存的版本不一致')
    return file


def _compile(folder,scenes,work):
    snapshot=work/'requested.json'
    snapshot.write_text(json.dumps({'scenes':scenes},ensure_ascii=False))
    output=work/'build'
    output.mkdir()
    try:
        cmd=[sys.executable,'-B',str(COMPILER),'--book',str(folder),'--output',str(output),'--manifest',str(snapshot)]
        result=subprocess.run(cmd,capture_output=True,text=True,timeout=480)
    except subprocess.TimeoutExpired as exc:
        raise ValueError('本次书页生成超时。已保留上次确认结果。') from exc
    if result.returncode:
        detail=(result.stderr.strip() or result.stdout.strip()).splitlines()
        reason=detail[-1][:190] if detail else ''
        raise ValueError('未能生成书页，已保留上次确认结果。'+reason)
    compiled=json.loads((output/'edition.json').read_text())
    original=json.loads((folder/'edition.json').read_text())
    check([v['slot'] for v in compiled['items']]==[v['slot'] for v in original['items']],'书页不完整')
    for old,new in zip(original['items'],compiled['items']):
        check(old.get('cuts')==new.get('cuts'),'书页时间轴不一致')
        if old['model']==new['model']:continue
        path=new['model']
        check(isinstance(path,str) and library.MEDIA.fullmatch(path),'无效的书页路径')
        dest=folder/path
        check(not dest.is_symlink() and not dest.parent.is_symlink(),'无效的输出文件')
        if dest.exists():
            # Unchanged pages reuse media from the last confirmed edition.
            _asset(folder,path)
        else:
            os.replace(_asset(output,path),dest)
    if 'p01a' in scenes:
        room=next(s for s in compiled['items'] if s['slot']=='roof-mini')['classroom']
        row=scenes['p01a']
        room.update({k:row[k] for k in ('model','eye','look','lens')},plates=[],confirmed=True)
    return compiled


def release(folder,key,digest,change=None,expected=None):
    check(folder.name=='window-snow' and key in library.NEW_SCENES,'本镜头不支持同步')
    root=folder/'tripo'
    check(root.is_dir() and not root.is_symlink(),'未安装新版模型')
    def current():
        return library.catalog(folder,json.loads((folder/'book.json').read_text()),digest)
    catalog=current()
    before=manifest(folder)
    if change is None:
        return _status(before,key,catalog,digest)
    check(isinstance(change,dict),'无效的同步请求')
    if expected!=catalog['version'] or change.get('version')!=digest(before):
        return None
    scenes=before['scenes'].copy()
    if change.get('withdraw') is True:
        check(key in scenes,'此镜头尚未同步')
        del scenes[key]
    else:
        shot=_item(catalog,key)
        model=change.get('model')
        _asset(folder,model)
        _asset(folder,change.get('poster'),False)
        camera=shot.get('camera') or {k:shot[k] for k in ('eye','look','lens')}
        check_pose(camera)
        scenes[key]=dict(model=model,poster=change['poster'],title=shot['title'],code=shot['code'],
                         revision=_fingerprint(catalog,key,digest),**camera)
    with tempfile.TemporaryDirectory(dir=root,prefix='.scene-') as tmp:
        work=Path(tmp)
        next_version={'scenes':scenes}
        if scenes:
            next_version['edition']=_compile(folder,scenes,work)
        tmpfile=work/'confirmed.json'
        tmpfile.write_text(json.dumps(next_version,indent=2,ensure_ascii=False)+'\n')
        with library.write_lock():
            if current()['version']!=expected or digest(manifest(folder))!=digest(before):
                return None
            os.replace(tmpfile,root/'confirmed.json')
    return _status(next_version,key,catalog,digest)
