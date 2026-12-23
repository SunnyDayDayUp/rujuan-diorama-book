"""Small local motions for the unrigged cast and retargeted whisper cues.
The original 12 Hz takes are kept, with neutral first and last samples.
"""
import numpy as np
from stage import LIBRARY, glb, matrix
from mesh import Model, Source
from guest_poses import rotation, set_trs

# Role, pivot in the source GLB's Y-up units, neck interval, target Euler angles.
CUES={
    'courier':([0,.548,-.04],(.49,.673),(7,4,-1)),
    'cyclist':([0,.57,.04],(.52,.70),(-5,-11,2)),
    'reindeer':([0,.51,.16],(.49,.66),(-5,8,1)),
}

def reader(m):
    src=object.__new__(Source)
    src.g,src.bin=m.g,m.b
    return src

def channel(m,clip,target,path,times,data):
    sampler=dict(input=m.field(np.asarray(times,'<f4')),output=m.field(np.asarray(data,'<f4')),interpolation='LINEAR')
    clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=target,path=path)))
    clip['samplers'].append(sampler)

def whisper(m,rig):
    """Only drive the free arm. The desk hand has its own fixed wrist pin."""
    clip=next(c for c in m.g['animations'] if c['name']=='Whisper')
    src=reader(m)
    for label,bone in [('Classmate','Head'),('Hand_steady_R','RightArm')]:
        fields={}
        for ch in clip['channels']:
            target=ch['target']
            base=rig.nodes[target['node']]
            if base['name']==label:
                sample=clip['samplers'][ch['sampler']]
                times=src.attr(sample['input']).copy().ravel()
                fields[target['path']]=src.attr(sample['output']).copy()
                original=base
        poses=[matrix({**original,**{k:v[f] for k,v in fields.items()}}) for f in range(len(times))]
        joint=rig.bones[bone]
        local=np.linalg.inv(rig.frame(rig.parents[joint]))
        rest=np.linalg.inv(poses[0])@rig.frame(joint)
        quats=[]
        shifts=[]
        for pose in poses:
            record={}
            set_trs(record,local@pose@rest)
            q=np.asarray(record['rotation'])
            if quats and q@quats[-1]<0:q=-q
            quats.append(q)
            shifts.append(record['translation'])
        channel(m,clip,joint,'translation',times,shifts)
        channel(m,clip,joint,'rotation',times,quats)

def sculpt(m,idx,key):
    """Single shape target with normals. Keep hooves, wheels and parcels fixed."""
    mesh=m.g['meshes'][idx]
    if mesh.get('extras',{}).get('targetNames')==['Look']:return True
    src=reader(m)
    pivot,(lo,hi),angles=CUES[key]
    rot=rotation(*angles)
    moves=False
    for p in mesh['primitives']:
        pts=src.attr(p['attributes']['POSITION']).copy()
        normals=src.attr(p['attributes']['NORMAL']).copy()
        s=np.clip((pts[:,1:2]-lo)/(hi-lo),0.,1.)
        blend=s*s*(3.-2.*s)
        offset=((pts-pivot)@(rot.T-np.eye(3)))*blend
        normal=normals+(normals@(rot.T-np.eye(3)))*blend
        normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-8)
        if blend.max()>0:moves=True
        if len(mesh['primitives'])==1 and not moves:return False
        assert not p.get('targets')
        p['targets']=[dict(POSITION=m.field(offset.astype('<f4'),'POSITION'),
                           NORMAL=m.field((normal-normals).astype('<f4'),'NORMAL'))]
    mesh['weights']=[0.]
    mesh.setdefault('extras',{})['targetNames']=['Look']
    return moves

def felt(m,items):
    clip=dict(name='FeltIdle',channels=[],samplers=[])
    t=np.arange(73)/12
    for node,key,delay in items:
        if not sculpt(m,m.g['nodes'][node]['mesh'],key):continue
        u=np.clip((t-delay)/{'courier':2.8,'reindeer':3.6,'cyclist':4.8}[key],0,1)
        values=np.sin(np.pi*u)**2
        values[(u==0)|(u==1)]=0
        channel(m,clip,node,'weights',t,values)
    assert clip['channels']
    m.g.setdefault('animations',[]).append(clip)

def apply_idle(stage):
    m=Model()
    m.g,m.b,m.nodes=stage.pool.doc,stage.pool.bin,stage.pool.nodes
    if hasattr(stage,'friend'):whisper(m,stage.friend)
    if stage.key not in ('p05a','p06a'):return
    items=[]
    head=0
    for n in m.nodes:
        key=n.get('extras',{}).get('template')
        if key not in CUES:continue
        for idx in n['children']:
            node=m.nodes[idx]
            if 'mesh' not in node:continue
            delay={'courier':1.36,'reindeer':.25,'cyclist':.6}[key]
            if node['name']=='送礼人 · 绒帽与卷发':
                delay=(.13,2.97)[head]
                head+=1
            items.append((idx,key,delay))
    felt(m,items)

def install(path,key):
    m=Model(path)
    if any(a['name']=='FeltIdle' for a in m.g.get('animations',[])):return
    felt(m,[(i,key,.55) for i,n in enumerate(m.nodes) if 'mesh' in n])
    tmp=path.with_suffix('.idle.tmp')
    tmp.write_bytes(glb(m.g,m.b))
    tmp.replace(path)

if __name__=='__main__':
    for key in CUES:install(LIBRARY/(key+'.glb'),key)
