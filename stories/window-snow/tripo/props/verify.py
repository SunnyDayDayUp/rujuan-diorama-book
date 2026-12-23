"""Check both prop indexes against the artifact graph, hashes and actual vertices."""
import hashlib
import json
import argparse
import os
from collections import Counter

for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','VECLIB_MAXIMUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='2'

import numpy as np

from core import assets, matrix, array, box, read, HERE, LIB, RAW


def verify(name,meta,proof=False):
    path=LIB/(name+'.glb')
    g,b=read(path)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==meta['sha256']
    if meta['mode']=='tripo':
        raw=RAW/path.name
        assert hashlib.sha256(raw.read_bytes()).hexdigest()==meta['rawSha256']
        assert len(g.get('images',[]))>0
    if proof:
        preview=path.with_suffix('.jpg')
        data=preview.read_bytes()
        assert data[:2]==b'\xff\xd8' and data[-2:]==b'\xff\xd9' and len(data)>1500
        assert preview.stat().st_mtime_ns>=path.stat().st_mtime_ns,'outdated preview'
    assert len(b)==g['buffers'][0]['byteLength']
    assert g['scenes'][g['scene']]['nodes']==[0]
    assert g['nodes'][0]['name']==meta['node']
    assert g['nodes'][0]['extras']['assetKey']==name
    assert np.array_equal(matrix(g['nodes'][0]),np.eye(4))
    assert not any(n['name'].startswith('Edit_') for n in g['nodes'][1:])
    assert len(g['nodes'])==meta['nodes']
    queue=[0]
    visited=set()
    while queue:
        i=queue.pop()
        assert i not in visited
        n=g['nodes'][i]
        visited.add(i)
        queue.extend(n.get('children',[]))
        if 'mesh' in n:assert n['mesh']<len(g['meshes'])
        assert np.isfinite(matrix(n)).all()
        if 'rotation' in n:assert abs(np.linalg.norm(n['rotation'])-1)<1.e-4
    assert len(visited)==len(g['nodes'])
    for item in g.get('images',[]):
        assert item.get('mimeType') in ('image/jpeg','image/png','image/webp')
        assert 'uri' not in item and item['bufferView']<len(g['bufferViews'])
    for v in g['bufferViews']:
        assert 0<v['byteLength']<=len(b)-v.get('byteOffset',0)
    for t in g.get('textures',[]):
        assert t['source']<len(g['images'])
    for a in range(len(g['accessors'])):
        arr=array(g,b,a)
        assert np.isfinite(arr).all()
    triangles=0
    for mesh in g['meshes']:
        for prim in mesh['primitives']:
            mat=g['materials'][prim['material']]
            attrs=prim['attributes']
            n=g['accessors'][attrs['POSITION']]['count']
            assert n>2 and all(g['accessors'][v]['count']==n for v in attrs.values())
            if 'normalTexture' in mat or 'baseColorTexture' in mat['pbrMetallicRoughness']:
                assert 'TEXCOORD_0' in attrs
            if 'NORMAL' in attrs:
                lengths=np.linalg.norm(array(g,b,attrs['NORMAL']),axis=1)
                assert np.all(np.abs(lengths-1)<.002),(mesh['name'],lengths.min(),lengths.max())
            ids=array(g,b,prim['indices'])
            assert ids.min()>=0 and ids.max()<n and ids.size%3==0
            triangles+=ids.size//3
    bounds=box(g,b)
    assert np.allclose(bounds,meta['bounds'],atol=1.e-5)
    assert triangles>0 and np.count_nonzero(np.ptp(bounds,axis=0)>0)>=2
    texts=[n.get('extras',{}).get('inscription','') for n in g['nodes']]
    check={
        'prop-card':list(range(11)),
        'prop-openmail':[10],
        'prop-curledwish':[0,11],
        'prop-wish':[0,11,12,13],
        'prop-contract':list(range(15,21))
    }
    if name in check:
        lines=json.loads((HERE/'inscriptions.json').read_text())
        assert [s for s in texts if s]==[lines[i] for i in check[name]]
    return triangles


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--proofs',action='store_true',help='also require up-to-date JPEG proofs')
    opts=ap.parse_args()
    catalog=json.loads((HERE/'catalog.json').read_text())
    assert catalog.keys()==assets().keys()
    assert {p.stem for p in LIB.glob('prop-*.glb')}==catalog.keys()
    triangles,failed=0,0
    for name,meta in catalog.items():
        try:
            triangles+=verify(name,meta,opts.proofs)
        except Exception as e:
            failed+=1
            import traceback
            print(name,traceback.extract_tb(e.__traceback__)[-1].lineno,repr(e))
    if failed:raise SystemExit(f'{failed} invalid model(s)')
    size=sum(p.stat().st_size for p in LIB.glob('prop-*.glb'))
    print(len(catalog),'verified,',triangles,'triangles,',round(size/1048576,1),'MiB')
    print(dict(Counter(m['mode'] for m in catalog.values())))


if __name__=='__main__':
    main()
