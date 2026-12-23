"""Compile confirmed scene snapshots without writing the manuscript or approvals."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path

for variable in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):
    os.environ[variable]='1'

import numpy as np
from mesh import Model, load
from snapshot import apply_shot, compact
from page_maps import downsample

FILENAME=re.compile(r'media/([a-f0-9]{64})\.glb')
VERSION=3


def media(book,name):
    match=FILENAME.fullmatch(name) if isinstance(name,str) else None
    if not match:
        raise ValueError(f'确认模型路径无效 {name!r}')
    path=book/name
    if path.resolve().parent!=(book/'media').resolve() or not path.is_file():
        raise ValueError(f'找不到确认模型 {name}')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=match.group(1):
        raise ValueError(f'确认模型内容与文件名不一致 {name}')
    return path


def camera(source):
    eye,look=[np.asarray(source[k],dtype=float) for k in ('eye','look')]
    lens=float(source['lens'])
    if (eye.shape!=(3,) or look.shape!=(3,) or not np.isfinite([eye,look]).all()
            or not np.isfinite(lens) or lens<=0
            or np.linalg.norm(np.cross(look-eye,[0,1,0]))<1.e-7):
        raise ValueError('不能从该眼位、目标和焦距构成有效镜头')
    return dict(eye=eye.tolist(),look=look.tolist(),lens=lens)


def recipe_key(model,confirmed):
    info=json.dumps([VERSION,model,confirmed],sort_keys=True,ensure_ascii=False)
    return hashlib.sha256(info.encode()).hexdigest()


def compile_book(book,output,manifest,dry_run=False):
    book=book.resolve()
    output=output.resolve()
    if output==book or output in (book/'media',book/'tripo'):
        raise ValueError('请将编译结果写入独立临时目录')
    edition=json.loads((book/'edition.json').read_text())
    pending=json.loads(manifest.read_text())
    approved=pending['scenes']
    if not isinstance(approved,dict):
        raise ValueError('缺少确认场景')
    scenes={}
    for key,scene in approved.items():
        path=media(book,scene.get('model'))
        scenes[key]=dict(model=str(path.relative_to(book)),revision=scene.get('revision'),**camera(scene))
    # Read the currently published edition only as an optional page cache.
    # The editorial source of truth stays the immutable original edition.
    last=book/'tripo'/'confirmed.json'
    old=json.loads(last.read_text()) if last.is_file() else {}
    prior=pending.get('edition') or old.get('edition') or {}
    cache={it['slot']:it for it in prior.get('items',[])}
    jobs=[]
    for item in edition['items']:
        slot=item['slot']
        if not (slot.endswith('-mini') or slot=='tree-extra'):
            continue
        targets={c['source']:c['number'] for c in item['cuts'] if c['source'] in scenes}
        if not targets:
            continue
        key=recipe_key(item['model'],{k:scenes[k] for k in targets})
        previous=cache.get(slot,{})
        reuse=False
        if previous.get('confirmedKey')==key:
            try:
                media(book,previous['model'])
                reuse=True
            except (ValueError,OSError):
                pass
        jobs.append((item,targets,key,previous.get('model') if reuse else None))
    unused=set(scenes)-{k for _,targets,_,_ in jobs for k in targets}
    if unused:
        raise ValueError('未知分镜 '+', '.join(sorted(unused)))
    report=dict(rebuilt=[],reused=[],shots=[],bytes=0)
    if not dry_run:
        (output/'media').mkdir(parents=True,exist_ok=True)
    for item,targets,key,cached in jobs:
        item['confirmedKey']=key
        if 'p01a' in targets:
            record=scenes['p01a']
            item['classroom'].update({k:v for k,v in record.items() if k!='revision'})
        if cached is not None:
            item['model']=cached
            report['reused'].append(item['slot'])
            continue
        report['rebuilt'].append(item['slot'])
        if dry_run:
            report['shots'].extend(targets)
            continue
        model=Model(media(book,item['model']))
        for shot,number in targets.items():
            report['shots'].append(dict(shot=shot,**apply_shot(model,number,book,scenes[shot])))
        downsample(model)
        payload=compact(model)
        name='media/'+hashlib.sha256(payload).hexdigest()+'.glb'
        out=output/name
        out.write_bytes(payload)
        data,_=load(out)
        if (data['animations'][0]['name']!='Scene' or data.get('skins') or
                any('skin' in n for n in data['nodes'])):
            raise ValueError('编译页保留了未烘焙的骨骼或缺失表演')
        item['model']=name
        report['bytes']+=len(payload)
        del data,model,payload,_
    if not dry_run:
        target=output/'edition.json'
        temp=target.with_suffix('.json.tmp')
        temp.write_text(json.dumps(edition,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
        temp.replace(target)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--book',type=Path,required=True)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    print(json.dumps(compile_book(args.book,args.output,args.manifest,args.dry_run),ensure_ascii=False))


if __name__=='__main__':
    main()
