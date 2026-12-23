"""Validate exported gesture tracks, grounding, prop stability and looping."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'assembly'))
from idle import reader,CUES
from stage import LIBRARY, Asset, np
from mesh import Model

def test(key,path):
    m=Model(path/(key+'.glb'))
    a=reader(m)
    clip,=m.g['animations']
    parents={j:i for i,n in enumerate(m.nodes) for j in n.get('children',[])}
    names=set()
    animated=set()
    for ch in clip['channels']:
        sample=clip['samplers'][ch['sampler']]
        track=ch['target']
        i=track['node']
        node=m.nodes[i]
        t=a.attr(sample['input']).ravel()
        val=a.attr(sample['output'])
        if track['path']=='weights':val=val.reshape(len(t),-1)
        assert np.all(np.diff(t)>0) and np.isfinite(val).all()
        assert np.allclose(val[0],val[-1],atol=1.e-5)
        assert len(t)==len(val)
        assert (i,track['path']) not in animated
        animated.add((i,track['path']))
        names.add(node['name'])
        if key=='p01a':
            assert len(t)==49 and clip['name']=='Whisper' and t[-1]==4
            assert node['name']!='Edit_Pen'
            if track['path']=='weights':
                assert m.g['meshes'][node['mesh']]['extras']['targetNames']==['Blink','Listen']
                assert val.shape==(49,2) and np.all(np.ptp(val,axis=0)>.5)
            continue
        assert clip['name']=='FeltIdle' and t[-1]==6 and len(t)==73 and track['path']=='weights'
        assert val[0,0]==0 and val.max()>.99 and val.min()>=0 and val.max()<=1
        actor=key if key in CUES else m.nodes[parents[i]]['extras']['template']
        _,(low,_),_=CUES[actor]
        p,=m.g['meshes'][node['mesh']]['primitives']
        pts=a.attr(p['attributes']['POSITION'])
        delta=a.attr(p['targets'][0]['POSITION'])
        mag=np.linalg.norm(delta,axis=1)
        assert np.isfinite(mag).all() and .001<mag.max()<.18
        assert np.all(mag[pts[:,1]<=low]==0),key
        assert 'Parcel' not in node['name'] and node['name']!='Roadster'
    if key=='p01a':
        assert len(animated)==25 and {'mixamorig:Head','mixamorig:RightArm'}<=names
    else:
        assert len(animated)==(5 if key=='p05a' else 1)
    print(key,clip['name'],len(animated),'channels',len(t),'samples')

def verify_recast(path):
    # These are the 20 role slots of the prior gallery that still used the
    # first-edition cast. Check the graph, not just an empty fallback list.
    slots={
        'Edit_Child':('child','p01a p01c p02a p02b p03a p03b p03c p03c-write p06b2 p06b3 p06c1'),
        'Edit_Mother':('mother','p01c p03c p03c-write'),
        'Edit_Adult':('adult','p04a p07d'),
        'Edit_Deskmate':('deskmate','p01a'),
        'Edit_Visitor':('santa','p06c1'),
        'Edit_Courier':('courier','p05a'),
        'Edit_Courier.002':('courier','p05a'),
    }
    shots={k for _,keys in slots.values() for k in keys.split()}
    found=0
    for k in sorted(shots):
        a=Asset(path/(k+'.glb'))
        for name,(model,keys) in slots.items():
            if k not in keys.split():continue
            mounted=[i for i in a.under(a.edits[name]) if a.nodes[i].get('extras',{}).get('template')==model]
            part=[a.nodes[j] for i in mounted for j in a.under(i) if 'mesh' in a.nodes[j]]
            assert part and (model=='courier' or any('skin' in p for p in part)),(k,name,model)
            if model=='courier':
                assert any(p['name']=='送礼人 · 绒帽与卷发' for p in part)
            found+=1
    assert len(shots)==14 and found==20
    print('Recast:',found,'slots in',len(shots),'scenes')

if __name__=='__main__':
    verify_recast(Path(sys.argv[1]) if len(sys.argv)>1 else LIBRARY)
    for k in CUES:test(k,LIBRARY)
    for k in ('p01a','p05a','p06a'):test(k,Path(sys.argv[1]) if len(sys.argv)>1 else LIBRARY)
