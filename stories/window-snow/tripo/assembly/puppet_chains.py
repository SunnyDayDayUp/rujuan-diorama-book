"""Build short, live skin chains from split pieces of the child's library rig.

The original page controls stay above each chain. A sleeve under an authored
shoulder can therefore be adjusted independently without shifting the pen.
"""
from stage import np, matrix, transform
from mesh import Model, Source


def world(asset,i):
    m=np.eye(4)
    while i is not None:
        m=matrix(asset.nodes[i])@m
        i=asset.parents.get(i)
    return m


def chain(asset,part,ids,kind):
    if 16 in ids:
        names=['Neck','Head','HeadTop_End']
    elif 0 in ids:
        names=['Hips','Spine','Spine1','Spine2','LeftShoulder','RightShoulder']
    elif 4 in ids:
        names=['LeftArm','LeftForeArm']
    elif 6 in ids or 24 in ids:
        side='Right' if 6 in ids else 'Left'
        hand=side+'Hand'
        names=[hand]+[n['name'].split(':')[-1] for n in asset.nodes if
                     n['name'].split(':')[-1].startswith(hand) and n['name'].split(':')[-1]!=hand]
    elif 12 in ids or 25 in ids:
        side='Right' if 12 in ids else 'Left'
        names=[side+'Foot',side+'ToeBase',side+'Toe_End']
    elif 17 in ids or 18 in ids:
        side='Right' if 18 in ids else 'Left'
        names=[side+'UpLeg',side+'Leg']
    else:
        return
    skin=asset.doc['skins'][0]
    old=skin['joints']
    table={asset.nodes[j]['name'].split(':')[-1]:j for j in old}
    joints=[table[n] for n in names if n in table]
    remap=[]
    for j in old:
        p=j
        while p is not None and p not in joints:
            p=asset.parents.get(p)
        remap.append(joints.index(p) if p is not None else 0)
    remap=np.array(remap,dtype=np.uint8)
    g=Model()
    g.g,g.b=part.doc,bytearray(part.bin)
    src=object.__new__(Source)
    src.g,src.bin=asset.doc,asset.bin
    for j in part.roots:
        n=part.nodes[j]
        n['skin']=0
        model=part.doc['meshes'][n['mesh']]
        for p,orig in zip(model['primitives'],asset.doc['meshes'][n['mesh']]['primitives']):
            q=orig['attributes']
            weights=src.attr(q['WEIGHTS_0']).astype(float)
            labels=remap[src.attr(q['JOINTS_0'])]
            # Collapse weights outside this component to its nearest parent.
            for i in range(4):
                for l in range(i+1,4):
                    same=labels[:,l]==labels[:,i]
                    weights[same,i]+=weights[same,l]
                    weights[same,l]=0
            weights/=np.maximum(1.e-12,weights.sum(axis=1,keepdims=True))
            labels[weights==0]=0
            p['attributes']['JOINTS_0']=g.field(labels,'JOINTS_0')
            p['attributes']['WEIGHTS_0']=g.field(weights.astype('<f4'),'WEIGHTS_0')
            if 4 in ids:
                # Trim the neutral cuff inside the authored rolled cuff.
                pts=src.attr(q['POSITION'])
                f=src.attr(orig['indices']).copy().reshape(-1,3)
                keep=pts[f][:,:,1].mean(axis=1)>.395
                p['indices']=g.field(f[keep].ravel(),'I')
    for j in joints:
        node=part.nodes[j]
        children=[c for c in node.get('children',[]) if c in joints]
        if children:
            node['children']=children
        else:
            node.pop('children',None)
        if kind=='right-sleeve' or kind in ('left-palm','left-rest'):
            node['name']=node['name'].replace('Left','Right') if kind=='right-sleeve' else node['name'].replace('Right','Left')
    if kind=='right-sleeve':
        for n in part.roots:
            part.nodes[n]['name']=part.nodes[n]['name'].replace('左臂','右臂')
    if kind in ('left-palm','left-rest'):
        for n in part.roots:
            part.nodes[n]['name']=part.nodes[n]['name'].replace('右手','左手')
    root=joints[0]
    for t in ('translation','rotation','scale'):
        part.nodes[root].pop(t,None)
    part.nodes[root]['matrix']=transform(world(asset,root))
    part.roots.append(root)
    a=asset.doc['accessors'][skin['inverseBindMatrices']]
    buf=asset.view(a['bufferView'])
    src_bind=np.frombuffer(buf,dtype='<f4',offset=a.get('byteOffset',0),count=len(old)*16).reshape(-1,16)
    data=src_bind[[old.index(j) for j in joints]].tobytes()
    ib=len(g.g['accessors'])
    g.g['accessors'].append(dict(bufferView=g.view(data),componentType=5126,count=len(joints),type='MAT4'))
    g.g['skins']=[dict(name='六岁 · '+part.nodes[root]['name'].split(':')[-1],skeleton=root,joints=joints,inverseBindMatrices=ib)]
    part.bin=g.b
