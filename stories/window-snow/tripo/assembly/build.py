"""Rebuild only the separate, editable studio scenes. Never update the book or reader."""
import argparse
from collections import Counter
import json
import os
import time
from pathlib import Path

for setting in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):
    os.environ[setting]='1'
from layout_rules import Assembly, cut_variants, stable_write, VARIANTS, variant_name, RING
from stage import BOOK, HERE, LIBRARY, Asset, digest, matrix, np


def check(path, original, info):
    result = Asset(path)
    doc = result.doc
    active = [i for root in result.roots for i in result.under(root)]
    assert len(set(active)) == len(active) == len(result.nodes), path
    assert set(result.edits) == set(original.edits)
    for name,i in original.edits.items():
        assert np.allclose(matrix(result.nodes[result.edits[name]]),matrix(original.nodes[i])), name
    assert doc.get('cameras') == original.doc.get('cameras')
    assert all('uri' not in im for im in doc.get('images',[]))
    assert all(v.get('byteOffset',0)+v['byteLength']<=len(result.bin) for v in doc['bufferViews'])
    for n in result.nodes:
        if 'mesh' in n:
            assert doc['meshes'][n['mesh']]['primitives']
    for skin in doc.get('skins',[]):
        assert all(j in active for j in skin['joints'])
    for name in ['Cloud ','Cottage ']:
        group = [n['mesh'] for n in result.nodes if 'mesh' in n and n.get('name','').startswith(name)]
        if info['villages'] or group:
            assert len(group)>3 and len(set(group))==3, (path,name,group)
    def tracks(asset):
        for clip in asset.doc.get('animations',[]):
            for ch in clip['channels']:
                target=ch['target']
                sampler=clip['samplers'][ch['sampler']]
                data=[digest(asset.view(asset.doc['accessors'][sampler[k]]['bufferView']))
                      for k in ('input','output')]
                yield (clip['name'],asset.nodes[target['node']]['name'],target['path'],*data)
    assert not (Counter(tracks(original))-Counter(tracks(result))),path
    info['sourceChannels'] = len(list(tracks(original)))
    info.update(bytes=path.stat().st_size,meshCount=len(doc['meshes']),animationChannels=len(list(tracks(result))),
                sha256=digest(path.read_bytes()))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('keys',nargs='*',help='p05a, p01a etc.; default all 27 scenes')
    ap.add_argument('--changed', action='store_true', help='Skip scenes whose inputs and outputs are unchanged')
    ap.add_argument('--output',type=Path,default=LIBRARY)
    args = ap.parse_args()
    scenes = {k:o for k,o in json.loads((BOOK/'spread-assets.json').read_text())['items'].items()
              if o['kind']=='scene'}
    bad = set(args.keys)-scenes.keys()
    if bad:
        ap.error(f'无这些镜头 {sorted(bad)}')
    catalog = json.loads((HERE.parent/'props/catalog.json').read_text())
    adjustments = json.loads((HERE/'adjustments.json').read_text())
    cut_variants(scenes)
    journal = HERE/'assembly.json' if args.output==LIBRARY else args.output/'assembly.json'
    info = json.loads(journal.read_text()) if (args.keys or args.changed) and journal.exists() else {}
    hashes = {}
    def hash_file(path):
        if path not in hashes:
            hashes[path] = digest(path.read_bytes()) if path.exists() else None
        return hashes[path]
    logic = {p.name:hash_file(p) for p in sorted(HERE.glob('*.py'))
             if p.name not in ('verify.py','preview.py')}
    def inputs(scene, watched):
        f = {key: [hash_file(LIBRARY/(key+'.glb')),catalog.get(key)] for key in watched}
        files = {file:hash_file(HERE/'variants'/(file+'.glb')) for part_id in VARIANTS.get(scene,{})
                 for file in [variant_name(scene,part_id)]}
        data = [logic,adjustments.get(scene,{}),hash_file(BOOK/scenes[scene]['model']),f,files]
        if scene.startswith('p05') or scene=='p04c':
            data.append(hash_file(RING))
        return digest(json.dumps(data,sort_keys=True).encode())
    for key in args.keys or scenes.keys():
        before = time.monotonic()
        prev = info.get(key,{})
        output = args.output/(key+'.glb')
        if args.changed and prev.get('inputs')==inputs(key,prev.get('watched',[])) and prev.get('sha256')==hash_file(output):
            continue
        assembly = Assembly(key,scenes[key],catalog,adjustments)
        data,report = assembly.build()
        report['inputs']=inputs(key,report['watched'])
        stable_write(output,data,lambda path:check(path,assembly.src,report))
        info[key] = report
        print(key,'anchors',report['anchors'],'mounts',len(report['mounts']),
              'village',report['villages'],'MB',round(len(data)/1.e6,2),
              'sec',round(time.monotonic()-before,2),flush=True)
    stable_write(journal,(json.dumps(info,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode())


if __name__=='__main__':
    main()
