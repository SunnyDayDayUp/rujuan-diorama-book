"""Fit the child's detachable puppet parts to the authored acting pivots.

The library stays in its neutral pose. The little actor's actions target these
existing page pivots, so the writing hand, pen tip and head remain coordinated.
"""
from copy import copy,deepcopy
from functools import lru_cache
from stage import np, matrix, quat
from mesh import Model,Source
from puppet_chains import chain

KEYS={'p01a','p01c','p02a','p02b','p03a','p03b','p03c','p03c-write','p06b2','p06b3','p06c1'}


def component(n):
    return int(n['name'].split(' · ')[-1])


def soft(t):
    t=t.clip(0,1)
    return t*t*(3-2*t)


def expression(pts,kind):
    # The lids and lips share their boundary vertices with the skin.
    # Deform both sides of those seams together instead of drawing decals.
    x,y,z=pts.T
    result=pts.copy()
    if kind=='closed':
        for cx,cy in ((.112,.682),(-.063,.682)):
            dx=(x-cx)/.017
            dy=(y-cy)/.018
            mask=soft((2.12-np.hypot(dx,dy))/.97)*soft((z-.125)/.025)
            result[:,1] += mask*(-.84*(y-cy)+.008-.0085*dx**2)
    if kind in ('closed','calm','laugh'):
        dx=(x-.025)/.020
        dy=(y-.604)/.017
        mask=soft((1.96-np.hypot(dx,dy))/.80)*soft((z-.113)/.03)
        amount,smile,width = {'closed':(.31,.013,1.34),'calm':(.19,.001,.87),
                              'laugh':(.86,.014,1.39)}[kind]
        result[:,1] += mask*((amount-1)*(y-.604)+smile*dx**2-.001)
        result[:,0] += mask*(width-1)*(x-.025)
    return result


def side_seam(pts,normals):
    # This part of the jacket had originally been fused with the hanging
    # arm. Continue the curved side of the jacket beneath the raised sleeve.
    x,y,z=pts.T
    mask=soft((-.06-x)/.045)*soft((y-.31)/.055)*soft((.48-y)/.045)*soft((z-.01)/.045)
    dx=x-.02
    dz=z-.012
    rx=np.interp(y,[.29,.36,.42,.49],[.175,.157,.139,.15])
    rz=np.interp(y,[.29,.36,.42,.49],[.142,.13,.112,.087])
    r=np.maximum(.4,np.hypot(dx/rx,dz/rz))
    q=pts.copy()
    q[:,0]+=dx*(1/r-1)*mask
    q[:,2]+=dz*(1/r-1)*mask
    normal=np.stack([dx/rx,.27+0*y,dz/rz],axis=1)
    v=normals+(normal-normals)*mask[:,None]
    return q,v


def refine(obj,asset,kind):
    base=Model(asset.path)
    data=object.__new__(Source)
    data.g,data.bin=base.g,base.b
    for j in obj.roots:
        node=obj.nodes[j]
        if component(node) not in (0,16,20,37,38):
            continue
        for prim in obj.doc['meshes'][node['mesh']]['primitives']:
            attrs=prim['attributes']
            points=data.attr(attrs['POSITION']).astype(float)
            normals=data.attr(attrs['NORMAL']).astype(float)
            if kind=='postal':
                q,v=side_seam(points,normals)
                # The exposed underarm has a separate UV island formerly
                # painted as the light rim of a fold. Restore its seam shade.
                u,t=data.attr(attrs['TEXCOORD_0']).T
                x,y,z=points.T
                shade=soft((-.063-x)/.035)*soft((y-.335)/.032)*soft((.49-y)/.045)*soft(z/.039)
                shade*=((u>.08)&(u<.145)&(t>.762)&(t<.862))
                colors=data.attr(attrs['COLOR_0']).astype(float)
                colors[:,:3]*=1-shade[:,None]*[.64,.62,.56]
                attrs['COLOR_0']=base.field(colors.astype('<f4'),'COLOR_0')
            else:
                q=expression(points,kind)
                ds=np.eye(3)*1.e-5
                jac=np.stack([(expression(points+d,kind)-expression(points-d,kind))*5.e4 for d in ds],axis=1)
                v=np.linalg.solve(jac,normals[...,None])[...,0]
            v/=np.maximum(1.e-7,np.linalg.norm(v,axis=1,keepdims=True))
            attrs['POSITION']=base.field(q.astype('<f4'),'POSITION')
            attrs['NORMAL']=base.field(v.astype('<f4'),'NORMAL')
    for k in ('accessors','bufferViews'):
        obj.doc[k]=base.g[k]
    obj.bin=base.b


@lru_cache(maxsize=16)
def cut(asset,ids,kind):
    obj=copy(asset)
    obj.nodes=[dict(n) for n in asset.nodes]
    obj.doc=dict(asset.doc,nodes=obj.nodes)
    obj.mesh_boxes={}
    obj.bounds={}
    obj.roots=[]
    for i,n in enumerate(obj.nodes):
        if 'mesh' not in n or component(n) not in ids:
            continue
        n.pop('skin',None)
        obj.roots.append(i)
        mesh=deepcopy(asset.doc['meshes'][n['mesh']])
        if obj.doc['meshes'] is asset.doc['meshes']:
            obj.doc['meshes']=list(asset.doc['meshes'])
        obj.doc['meshes'][n['mesh']]=mesh
        for p in mesh['primitives']:
            p['attributes'].pop('JOINTS_0',None)
            p['attributes'].pop('WEIGHTS_0',None)
    assert obj.roots
    if kind in ('closed','calm','laugh','postal'):
        refine(obj,asset,kind)
    obj.doc['accessors']=list(obj.doc['accessors'])
    obj.doc['bufferViews']=list(obj.doc['bufferViews'])
    chain(asset,obj,ids,kind)
    if kind in ('write','left-rest','right-rest'):
        from writing import curl
        curl(obj.nodes,kind)
    if 6 in ids:
        obj.doc['materials']=deepcopy(obj.doc['materials'])
        for mat in obj.doc['materials']:
            mat['pbrMetallicRoughness']['baseColorFactor']=[.77,1,1,1]
            mat['emissiveFactor']=[.034,.042,.037]
    if 0 in ids or 4 in ids:
        # Match the blue flannel of the rolled cuffs, including the gesture
        # where the child has pulled his red stocking over one sleeve.
        obj.doc['materials']=deepcopy(obj.doc['materials'])
        for mat in obj.doc['materials']:
            mat['pbrMetallicRoughness']['baseColorFactor']=[.54,.77,1,1]
    return obj


def apply(stage,i,j,name,actor,who):
    if stage.key not in KEYS:
        return False
    src=stage.src
    def named(n):
        return src.nodes[n]['name'].split('.')[0]
    def find(token):
        return next(k for k in src.under(i) if named(k)==token)
    def attach(slot,ids,fields,tag='contact',kind=''):
        stage.place_at(slot,cut(who,tuple(sorted(ids)),kind),actor,dict(fields),tag)
    # Align the cheeks, ear line and crown to the rotating head, independently
    # from the chest. At S01A the two eye controls also carry animation.
    face=find('Little one')
    body=find('Checked pyjamas')
    h=matrix(dict(rotation=quat('y',5.5)))@np.diag([4.31,4.32,4.14,1])
    h[:3,3]=-h[:3,:3]@np.array([.025,.718,.003])
    head_fields=dict(translation=h[:3,3].tolist(),rotation=quat('y',5.5),scale=[4.31,4.32,4.14])
    parts={2,3,7,8,9,10,11,13,14,21,22,23,29,16,19,20,34,37,38,39,40,41}
    if stage.key=='p01a':
        for n in src.nodes[face]['children']:
            label=named(n)
            if label=='Lacquered bead':
                eye=38 if src.box(n).mean(0)[0]<0 else 37
                attach(n,{eye},head_fields)
                parts.remove(eye)
            elif label=='Window reflection':
                stage.force_keep.add(n)
            elif label=='Hand rolled brow' and src.box(n).mean(0)[0]>0:
                attach(n,{39},head_fields)
                parts.remove(39)
    emotion={'p02b':'closed','p03c':'closed','p06b3':'laugh',
             'p03c-write':'calm','p06b2':'calm'}.get(stage.key,'')
    attach(face,parts,head_fields,'person',emotion)
    clothes={0,31,32,33,5,26,30}
    if stage.key in ('p01a','p03c','p03c-write'):
        clothes-={5,26,30}
    stitch='postal' if stage.key in ('p03c','p03c-write') else ''
    attach(body,clothes,dict(translation=[-.083,-1.54,-.022],scale=[4.18,4.28,3.84]),kind=stitch)
    def fitted(slot,ids,bounds=None,signs=(1,1,1),kind='',tilt=0,yaw=0):
        if bounds is None:
            bounds=src.box(slot)
        box=cut(who,tuple(sorted(ids)),kind).box()
        scale=np.ptp(bounds,0)/np.ptp(box,0)*signs
        rotation=quat('y',yaw) if yaw else quat('x',tilt)
        R=matrix(dict(rotation=rotation))[:3,:3]
        origin=bounds.mean(0)-R@(box.mean(0)*scale)
        attach(slot,ids,dict(scale=scale.tolist(),translation=origin.tolist(),rotation=rotation),kind=kind)
    def lower_limbs(root,held):
        shoes=[k for k in src.nodes[root]['children'] if named(k)=='ball']
        pants=[k for k in src.nodes[root]['children'] if named(k)=='Trousers']
        for leg in range(2):
            a=shoes[leg*2+int(held)]
            fitted(a,{25 if leg else 12})
            b=shoes[leg*2] if held else pants[leg]
            fitted(b,{17 if leg else 18})
        for n in src.nodes[root]['children']:
            if named(n)=='Bent knee':
                stage.force_keep.add(n)
    if stage.key in ('p03c','p03c-write'):
        lower_limbs(i,stage.key=='p03c')
    if stage.key=='p01a':
        lower_limbs(find('Seated'),False)
    for n in src.nodes[i].get('children',[]):
        label=named(n)
        if label=='Gathered sleeve':
            lower,upper=src.box(n).copy()
            upper[1]*=.829
            s=(upper-lower)/[.159,.113,.180]
            for l in src.nodes[n]['children']:
                if named(l)!='Sleeve':
                    stage.force_keep.add(l)
            center=(upper+lower)/2
            # The left sleeve is straight, the right one is folded in the
            # neutral illustration. Use the straight one twice under the
            # original shoulder-to-wrist controls.
            turn=quat('x',180)
            origin=center-s*np.array([.190,-.454,0])
            side='right-sleeve' if not src.nodes[n]['name'].endswith('.001') else 'left-sleeve'
            attach(n,{4},dict(scale=s.tolist(),translation=origin.tolist(),rotation=turn),kind=side)
        elif label=='Hand_receive_L':
            # The new open palm is the right hand in the source. Reflect it
            # to match the raised left palm in the window shots.
            bounds=src.box(n).copy()
            # Keep the proximal cut inside the turned cuff. Its oblique
            # inner face is below the palm at night, beside it by day.
            window=stage.key=='p01c'
            bounds[0,2]-=.027 if window else .08
            bounds[:,1]-=.012 if window else .046
            if window:
                bounds[:,0]+=.039
                bounds[:,2]+=.038
            fitted(n,{6,35,36},bounds,(-1,1,1),'left-palm',0 if window else -16,-25 if window else 0)
        elif label=='Hand_write_R':
            from writing import hold
            attach(n,{6,35,36},hold(stage,n),kind='write')
        elif label.startswith('Hand_rest'):
            bounds=src.box(n).copy()
            bounds[0,2]-=.05
            left=label.endswith('_L')
            tilt=0
            if stage.key=='p06b2':
                tilt=23 if left else 13
                bounds[:,1]+=.12 if left else .025
                if left:
                    bounds[0,2]-=.11
            elif stage.key=='p03c':
                bounds[:,1]+=.036
            elif stage.key=='p02a':
                tilt=11
                bounds[:,1]+=.048
            elif stage.key=='p01a':
                tilt=6
                bounds[:,1]+=.034
            fitted(n,{6,35,36},bounds,(1 if left else -1,-1,1),'left-rest' if left else 'right-rest',tilt)
        elif label.startswith('Hand_') or label in (
                'Bare foot','Bed socks','Heel','Crouched knee','bud','Child scarf'):
            stage.force_keep.add(n)
    stage.contacts.append(dict(actor=actor,head=src.nodes[face]['name'],
                               chest=src.nodes[body]['name'],expression=emotion or 'open',
                               hands=[named(n) for n in src.nodes[i]['children'] if named(n).startswith('Hand_')],
                               retained=sorted({named(n) for n in stage.force_keep if n in src.under(i)})))
    return True

def whisper_face(stage):
    """Close the skin boundaries while the two original eyes and brow move."""
    from idle import reader,channel
    model=Model()
    model.g,model.b,model.nodes=stage.pool.doc,stage.pool.bin,stage.pool.nodes
    data=reader(model)
    clip=next(c for c in model.g['animations'] if c['name']=='Whisper')
    face=next(i for i,n in enumerate(model.nodes) if n.get('name')=='脸部 · 16')
    mesh=model.g['meshes'][model.nodes[face]['mesh']]
    for ch in clip['channels']:
        label=model.nodes[ch['target']['node']]['name']
        if label not in ('Lacquered bead.002','Hand rolled brow.003'):
            continue
        sample=clip['samplers'][ch['sampler']]
        times=data.attr(sample['input']).ravel().copy()
        values=data.attr(sample['output']).copy()
        if label.startswith('Hand'):
            rise=values
        elif ch['target']['path']=='scale':
            blink=values
        else:
            move=values
    mesh['weights']=[0.,0.]
    mesh.setdefault('extras',{})['targetNames']=['Blink','Listen']
    for p in mesh['primitives']:
        pts=data.attr(p['attributes']['POSITION']).astype(float)
        x,y,z=pts.T
        edge=np.minimum(abs(x-.112),abs(x+.063))
        front=soft((z-.125)/.025)
        lids=soft((.032-np.hypot(edge,y-.683))/.010)*front
        brows=soft((.056-edge)/.021)*soft((.041-abs(y-.748))/.022)*front
        blink_delta=(pts-[.025,.718,.003])*(blink[blink[:,1].argmin()]-1)
        blink_delta+=move[move[:,1].argmin()]/[4.31,4.32,4.14]
        listen_delta=rise[rise[:,1].argmax()]/[4.31,4.32,4.14]
        p['targets']=[dict(POSITION=model.field((delta*mask[:,None]).astype('<f4'),'POSITION'))
                      for delta,mask in ((blink_delta,lids),(listen_delta,brows))]
    weights=np.stack([(1-blink[:,1])/(1-blink[:,1].min()),rise[:,1]/rise[:,1].max()],axis=1)
    # Tiny negative offsets in the source brow transform are not inverse poses.
    channel(model,clip,face,'weights',times,np.clip(weights.ravel(),0.,1.))
