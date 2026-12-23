"""Structural regression tests on the assembled files and the reusable kit."""
from collections import Counter
import json
import numpy as np
from build import OUT, KIT, GEAR, SCENES
from mesh import Model, TYPES, matrix

def attr(model,index):
    a=model.g['accessors'][index]
    v=model.g['bufferViews'][a['bufferView']]
    size={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    return np.frombuffer(model.b,TYPES[a['componentType']],size*a['count'],v['byteOffset']).reshape(-1,size)

def vertices(m,key=''):
    def get(j,previous,matched):
        node=m.nodes[j]
        pose=previous@matrix(node)
        matched=matched or node['name']==key
        if matched and 'mesh' in node:
            for pr in m.g['meshes'][node['mesh']]['primitives']:
                p=attr(m,pr['attributes']['POSITION'])
                yield p@pose[:3,:3].T+pose[:3,3]
        for k in node.get('children',[]):
            yield from get(k,pose,matched)
    return np.vstack([p for j in m.g['scenes'][0]['nodes'] for p in get(j,np.eye(4),not key)])

def verify():
    expected=set(SCENES.values())|{'room','workbench','furniture','village_ring','clouds','page','props'}
    samples={f'{k}_{i}' for k in ['house','cloud'] for i in range(1,4)}
    samples.update('bundle shelf parcel pendant lantern clock rug bench'.split())
    assert {p.stem for p in OUT.glob('*.glb')}==expected
    assert {p.stem for p in KIT.glob('*.glb')}==samples
    layout=json.loads((OUT/'layout.json').read_text())
    for ref in json.loads((KIT/'references.json').read_text()).values():
        for path in ref.values():assert (KIT.parents[1]/path).is_file()
    stats={}
    for folder in (OUT,KIT):
        for file in sorted(folder.glob('*.glb')):
            m=Model(file)
            tris=[]
            for mesh in m.g['meshes']:
                n=0
                for pr in mesh['primitives']:
                    a=pr['attributes']
                    p=attr(m,a['POSITION'])
                    t=attr(m,pr['indices'])
                    assert len(t)%3==0 and 0<=t.min()<=t.max()<len(p),file
                    assert all(len(attr(m,j))==len(p) and np.isfinite(attr(m,j)).all() for j in a.values()),file
                    n+=len(t)//3
                tris.append(n)
            names=[node.get('name') for node in m.nodes if 'mesh' in node]
            for key in layout.get(file.stem,{}):assert names.count('WS_'+key)==1,(file,key)
            stats[file.stem]=sum(tris[node['mesh']] for node in m.nodes if 'mesh' in node)
    ring=Model(OUT/'village_ring.glb')
    for prefix in ('Cloud ','Cottage '):
        uses=Counter(o['mesh'] for o in ring.nodes if o['name'].startswith(prefix) and 'mesh'in o)
        assert len(uses)==3 and min(uses.values())>=2
        print(prefix,'instance counts',sorted(uses.values()))
    desk=vertices(Model(OUT/'workbench.glb'))
    top=desk[:,1].max()
    assert abs(top+.266)<.001
    for name,keys in [('desk',['stack'+str(i) for i in range(5)]+['wish','book','mug']),
                      ('mix',['plate0','plate1','plate2','platform'])]:
        for key in keys:
            q=layout[name][key]
            assert abs(q[1]-q[4]/2-top)<.012,(key,q)
    hands=Model(OUT/'sky.glb')
    for hand in ('WS_hand0','WS_hand1'):
        p=vertices(hands,hand)
        # Both hands bob by 8 mm at the desk. Test the lowest point in that cycle.
        gap=p[p[:,2]<=-.665,1].min()-.008-top
        assert gap>0,(hand,gap)
        print(hand,'min clearance at sampled vertices (mm)',round(1000*gap,2))
    mirror=layout['mirror']
    for item in GEAR:
        assert 'rack_'+item in mirror and 'wear_'+item in mirror
    print('Checked',len(expected),'runtime GLBs and',len(samples),'samples.')
    print('Expanded triangle counts including hidden alternatives',stats)

if __name__=='__main__':
    verify()
