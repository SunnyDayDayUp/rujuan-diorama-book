"""Place an approved Tripo mesh at the authored prop anchor without moving the set."""
import hashlib
import math
from pathlib import Path
import json

import os
os.environ.setdefault('VECLIB_MAXIMUM_THREADS','2')
os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
import numpy as np

from core import Prop, box, read, RAW, HERE
from adapt import ADAPT, AFTER, Mesh


def rotations(xyz):
    result=np.eye(3)
    for i,degrees in enumerate(xyz):
        angle=math.radians(degrees)
        s,c=math.sin(angle),math.cos(angle)
        j,k=(i+1)%3,(i+2)%3
        axis=np.eye(3)
        axis[j,j]=axis[k,k]=c
        axis[k,j]=s
        axis[j,k]=-s
        result=axis@result
    return result


def replace(native,path,options):
    """Euler degrees in GLB order. Fit bounding box, bottom center or a named axis."""
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=options['sha256']:
        raise ValueError(f'{path} has changed. Review the replacement before publication.')
    p=Prop(native.key,native.item)
    p.meta=dict(native.meta)
    src=p.load(path)
    if not src.get('images') or src.get('skins') or src.get('animations'):
        raise ValueError('Expected a textured static Tripo GLB')
    tr=rotations(options.get('rotation',[0,-90,0]))
    custom=options.get('adapt')
    if custom:
        mesh=Mesh(p,tr)
        tr=np.eye(3)
    t=np.eye(4)
    t[:3,:3]=tr
    body=p.node(0,p.item['title']+' · Tripo',matrix=t.T.ravel().tolist())
    if custom:
        ADAPT[custom](mesh,body)
    else:
        for j in src['scenes'][src.get('scene',0)]['nodes']:
            p.branch(body,j,skip=False)
    raw=box(p.g,p.bin)
    target=np.array(p.meta['sourceBounds'])
    ratios=np.ptp(target,axis=0)/np.ptp(raw,axis=0).clip(1e-8)
    mode=options.get('fit','box')
    if mode=='box':
        scale=ratios
    elif mode=='local':
        scale=np.ones(3)
    elif mode=='contain':
        scale=np.ones(3)*min(ratios)
    elif mode in 'xyz' and len(mode)==1:
        scale=np.ones(3)*ratios['xyz'.index(mode)]
    else:
        raise ValueError(mode)
    scale*=np.asarray(options.get('scale',[1,1,1]))
    if scale.min()<=0:
        raise ValueError('Empty target axis')
    anchor=options.get('anchor','base')
    start=raw.mean(axis=0)
    end=target.mean(axis=0)
    if mode=='local':
        start=end=np.zeros(3)
    elif anchor=='base':
        start[1]=raw[0,1]
        end[1]=target[0,1]
    elif anchor!='center':
        raise ValueError(anchor)
    t[:3,:3]=scale[:,None]*tr
    t[:3,3]=end-start*scale+np.asarray(options.get('offset',[0,0,0]))
    p.nodes[body]['matrix']=np.round(t.T.ravel(),10).tolist()
    after=options.get('after',custom)
    if after in AFTER:
        AFTER[after](p)
    p.meta.update(mode='tripo',raw='tripo/raw/'+path.name,rawSha256=digest,
                  fitting=options,scale=np.round(scale,6).tolist())
    return p


if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description='Inspect scale ratios of available raw Tripo assets')
    ap.add_argument('keys',nargs='*')
    args=ap.parse_args()
    catalog=json.loads((HERE/'catalog.json').read_text())
    for path in sorted(RAW.glob('prop-*.glb')):
        if args.keys and path.stem not in args.keys and path.stem[5:] not in args.keys:
            continue
        raw=Prop(path.stem,dict(title='Raw',node='Raw',model=str(path)))
        src=raw.load(path)
        t=np.eye(4)
        t[:3,:3]=rotations([0,-90,0])
        raw.nodes[0]['matrix']=t.T.ravel().tolist()
        for j in src['scenes'][src.get('scene',0)]['nodes']:
            raw.branch(0,j,skip=False)
        dims=np.ptp(box(raw.g,raw.bin),axis=0)
        target=np.ptp(catalog[path.stem]['sourceBounds'],axis=0)
        ratios=target/dims.clip(1.e-7)
        print(path.stem,'source',dims.round(2),'target',target.round(2),
              'distortion',round(max(ratios)/max(1.e-8,min(ratios)),3))
