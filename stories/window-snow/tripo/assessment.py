"""Reproducible offline comparison. Never writes the source book or APK.
Run after publishing the local Tripo gallery. Only magnitudes are compared:
a draft shot, an assembled page and an on-device frame have different lifetimes.
"""
import hashlib, json, struct, sys, zipfile
from collections import Counter
from pathlib import Path
from statistics import median
import tempfile
import numpy as np

HERE=Path(__file__).resolve().parent
BOOK=HERE.parent
ROOT=BOOK.parents[1]
sys.path[:0]=[str(HERE/'assembly'),str(ROOT/'pipeline')]
from stage import LIBRARY, glb
from idle import reader
from mesh import Model
from reader_poses import bake

APK=ROOT/'pico/app/build/outputs/apk/snow/rujuan-window-snow.apk'
MIB=1024**2

def dimensions(b):
    if b[:8]==b'\x89PNG\r\n\x1a\n':return struct.unpack_from('>2I',b,16)
    if b[:2]==b'\xff\xd8':
        i=2
        while i<len(b)-4:
            while b[i]==255:i+=1
            tag=b[i]
            if tag in (192,193,194,195,197,198,199,201,202,203,205,206,207):
                h,w=struct.unpack_from('>2H',b,i+4)
                return w,h
            i+=1+int.from_bytes(b[i+1:i+3],'big')
    raise ValueError(bytes(b[:24]))

def metrics(data,store=None):
    magic,v,size,n,k=struct.unpack_from('<5I',data)
    assert (magic,v,size,k)==(0x46546c67,2,len(data),0x4e4f534a)
    d=json.loads(data[20:20+n])
    scene=d['scenes'][d.get('scene',0)]
    def walk(i):
        yield i
        for j in d['nodes'][i].get('children',[]):yield from walk(j)
    nodes=[d['nodes'][i] for root in scene['nodes'] for i in walk(root)]
    drawn=[obj['mesh'] for obj in nodes if 'mesh' in obj]
    tris=prims=0
    bymesh={}
    images={}
    for i in set(drawn):
        parts=d['meshes'][i]['primitives']
        total=0
        for p in parts:
            assert p.get('mode',4)==4
            total+=d['accessors'][p.get('indices',p['attributes']['POSITION'])]['count']//3
        bymesh[i]=total
    for i in drawn:
        tris+=bymesh[i]
        prims+=len(d['meshes'][i]['primitives'])
    for image in d.get('images',[]):
        view=d['bufferViews'][image['bufferView']]
        a=28+n+view.get('byteOffset',0)
        b=memoryview(data)[a:a+view['byteLength']]
        images[hashlib.sha256(b).digest()]=dimensions(b)
    if store is not None:store.update(images)
    def texture(cap):
        return round(sum(w*h*min(1,cap/max(w,h))**2*4 for w,h in images.values())/MIB,2)
    tracks=Counter(ch['target']['path'] for c in d.get('animations',[]) for ch in c['channels'])
    return dict(bytes=size,MiB=round(size/MIB,2),nodes=len(nodes),primitives=prims,
                triangles=tris,uniqueTriangles=sum(bymesh.values()),images=len(images),
                rgbaMiB=texture(1e9),capped2048MiB=texture(2048),capped1024MiB=texture(1024),
                images4K=sum(max(w,h)>=4096 for w,h in images.values()),
                skinnedNodes=sum('skin' in n for n in nodes),
                clips=[c.get('name') for c in d.get('animations',[])],channels=tracks,
                sha256=hashlib.sha256(data).hexdigest())

def probe(key,folder,steps=6):
    """Test the actual Sangetsuki pose converter on a disposable copy. Each
    moving mesh has its own absolute-delta storage as the converter writes in place.
    Quantise the continuous pulse to equally spaced poses, preserving normals.
    """
    path=folder/(key+'.glb')
    m=Model(LIBRARY/path.name)
    src=reader(m)
    clip,=m.g['animations']
    assert clip['name'] in ('FeltIdle','Whisper')
    from copy import deepcopy
    curves=[]
    for i,ch in enumerate(clip['channels']):
        target=ch['target']
        if target['path']!='weights':continue
        node=m.nodes[target['node']]
        sample=clip['samplers'][ch['sampler']]
        values=src.attr(sample['output']).copy().ravel()
        times=src.attr(sample['input']).copy().ravel()
        mesh=deepcopy(m.g['meshes'][node['mesh']])
        node['mesh']=len(m.g['meshes'])
        m.g['meshes'].append(mesh)
        node['name']='Pose_'+str(i)+'_'
        p,=mesh['primitives']
        targets=p['targets']
        # A raised brow can overlap a blink. Use one pose for each distinct
        # combination instead of dropping the weaker of the two.
        frame=np.rint(values.reshape(len(times),len(targets))*steps).astype(int)
        states,selected=np.unique(frame,axis=0,return_inverse=True)
        selected=selected.ravel()
        assert np.all(states[0]==0)
        sample['output']=m.field((selected[:,None]==np.arange(1,len(states))).astype('<f4').ravel())
        rest=src.attr(p['attributes']['NORMAL']).copy()
        delta=[src.attr(t['POSITION']).copy() for t in targets]
        ndelta=[src.attr(t['NORMAL']).copy() if 'NORMAL' in t else np.zeros_like(rest) for t in targets]
        p['targets']=[]
        norms=[]
        for pose in states[1:]:
            m.arrays.clear()
            pos=sum(v*(n/steps) for v,n in zip(delta,pose))
            p['targets'].append(dict(POSITION=m.field(pos.astype('<f4'),'POSITION')))
            blended=rest+sum(v*(n/steps) for v,n in zip(ndelta,pose))
            blended/=np.maximum(np.linalg.norm(blended,axis=1,keepdims=True),1e-8)
            norms.append(m.field(blended.astype('<f4'),'NORMAL'))
        curves.append((target['node'],times,selected,norms))
    # Clear obsolete morph data on original meshes which are no longer referenced.
    referenced={n['mesh'] for n in m.nodes if 'mesh' in n}
    for mid,mesh in enumerate(m.g['meshes']):
        for p in mesh['primitives']:
            if mid not in referenced and p.get('targets'):
                p.pop('targets')
                mesh.pop('weights',None)
                mesh.pop('extras',None)
    path.write_bytes(glb(m.g,m.b))
    bake(path)
    out=Model(path)
    src=reader(out)
    c,=out.g['animations']
    states={}
    for ch in c['channels']:
        assert ch['target']['path'] in ('translation','rotation','scale')
        if ch['target']['node']<len(m.nodes):continue
        assert ch['target']['path']=='scale'
        s=c['samplers'][ch['sampler']]
        states[ch['target']['node']]=(src.attr(s['input']).copy().ravel(),src.attr(s['output'])[:,0].copy())
    for node,times,expected,norms in curves:
        actual=np.zeros((len(norms)+1,len(times)),dtype=bool)
        skin=out.nodes[node].pop('skin',None)
        for child in out.nodes[node]['children']:
            if child not in states:continue
            leaf=out.nodes[child]
            if skin is not None:leaf['skin']=skin
            i=int(leaf['name'].split('pose')[-1])
            if i:
                p,=out.g['meshes'][leaf['mesh']]['primitives']
                p['attributes']['NORMAL']=norms[i-1]
            actual[i]=np.interp(times,*states[child])>.0001
        assert np.all(actual.sum(axis=0)==1) and np.array_equal(actual.argmax(axis=0),expected)
    data=glb(out.g,out.b)
    assert all(not p.get('targets') for m in out.g['meshes'] for p in m['primitives'])
    return dict(curves=len(curves),steps=len(norms)+1,samples=len(times),scaleTracks=len(states),
                MiB=round(len(data)/MIB,2),allFramesMatched=True)

def summarize(group):
    return {metric:dict(median=median(x[metric] for x in group.values()),
                         peak=max(x[metric] for x in group.values()),
                         at=max(group,key=lambda k:group[k][metric]))
            for metric in ['MiB','primitives','triangles','uniqueTriangles','rgbaMiB','capped2048MiB','capped1024MiB']}

def main():
    edition=json.loads((BOOK/'edition.json').read_text())['items']
    pages={a['slot'].replace('-mini',''):list(dict.fromkeys(c['source'] for c in a['cuts']))
           for a in edition if a['slot'].endswith('-mini') or a['slot']=='tree-extra'}
    report=json.loads((HERE/'assembly/assembly.json').read_text())
    assert set(report)==set(sum(pages.values(),[])) and len(report)==27
    spatial=ROOT/'pico/spatial'
    tiger={p.stem:metrics(p.read_bytes()) for p in sorted((spatial/'reader').glob('*.glb'))}
    assert len(tiger)==11
    assert not any(r['poses'] for r in report.values()),'尚有旧版人物'
    refs={key:{} for key in report}
    group={key:metrics((LIBRARY/(key+'.glb')).read_bytes(),refs[key]) for key in report}
    cast={}
    names=['child','adult','santa','mother','deskmate','courier','reindeer','cyclist']
    for name in names:
        images={}
        metrics((LIBRARY/(name+'.glb')).read_bytes(),images)
        cast[name]={h for h,size in images.items() if max(size)>=4096}
        assert cast[name]
    gallery={k:sorted(name for name,ids in cast.items() if ids & set(img)) for k,img in refs.items()}
    def atlas(shots):
        unique={h:size for k in shots for h,size in refs[k].items()}
        result={}
        for cap in [8192,2048,1024,512]:
            size=sum(w*h*min(1,cap/max(w,h))**2*4 for w,h in unique.values())
            result[str(cap)]=round(size/MIB,2)
        return result
    perPage={k:atlas(keys) for k,keys in pages.items()}
    assert all(row['sha256']==report[k]['sha256'] for k,row in group.items())
    with zipfile.ZipFile(APK) as apk:
        used={}
        packaged={k:metrics(apk.read('assets/books/window-snow/'+k+'.glb'),used) for k in pages}
        matched=[name for name,ids in cast.items() if ids & set(used)]
        abi=sorted({x.split('/')[1] for x in apk.namelist() if x.startswith('lib/') and x.endswith('.so')})
    with tempfile.TemporaryDirectory() as tmp:
        probes={key:probe(key,Path(tmp)) for key,x in group.items() if x['channels'].get('weights')}
    assert set(probes)=={'p01a','p05a','p06a'}
    groups=dict(sangetsuki=tiger,snowAPK=packaged,newShots=group)
    data=dict(summary={k:summarize(v) for k,v in groups.items()},**groups,pages=pages,
              castInShot=gallery,combinedRgbaMiB=perPage,castInPackagedSpreads=matched,
              hilltop=metrics((spatial/'hilltop.glb').read_bytes()),morphProbe=probes,
              apk=dict(abi=abi,bytes=APK.stat().st_size,sha256=hashlib.sha256(APK.read_bytes()).hexdigest()))
    (HERE/'设备评测.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(data['summary'],ensure_ascii=False))
    print(probes)

if __name__=='__main__':main()
