"""Smooth the sleeves over the bent arms, retaining UVs and all skin weights.
Rebind in the posed rest frame. Corrections are local to this one instance.
"""
import numpy as np
from copy import deepcopy
from mesh import Model, Source
from guest_poses import unit, swing, rotation

def smooth(t):
    u=np.clip(t,0,1)
    return u*u*(3-2*u)

def tailor(rig,key):
    pool=rig.stage.pool
    reader=object.__new__(Source)
    reader.g,reader.bin=pool.doc,pool.bin
    out=Model()
    out.g=pool.doc
    out.b=pool.bin
    ids=[i for i in rig.parents if 'skin' in pool.nodes[i]]
    skin=pool.doc['skins'][pool.nodes[ids[0]]['skin']]
    labels=[pool.nodes[i]['name'].split(':')[-1] for i in skin['joints']]
    old=np.stack([rig.rest[k] for k in labels])
    now=np.stack([rig.frame(i) for i in skin['joints']])
    deform=now@np.linalg.inv(old)
    neutral=np.linalg.inv(rig.frame(rig.root))
    ib=np.linalg.inv(neutral@now)
    skin['inverseBindMatrices']=pool.add('accessors',dict(type='MAT4',count=len(ib),componentType=5126,
        bufferView=out.view(ib.transpose(0,2,1).astype('<f4').tobytes())))
    for i in ids:
        n=pool.nodes[i]
        mesh=deepcopy(pool.doc['meshes'][n['mesh']])
        n['mesh']=pool.add('meshes',mesh)
        for prim in mesh['primitives']:
            attr=prim['attributes']
            positions,normals,weights,joints=[reader.attr(attr[x]).copy() for x in ('POSITION','NORMAL','WEIGHTS_0','JOINTS_0')]
            # Preserve bind-space direction and surface detail on the mitten.
            stretch=np.einsum('ij,ijmn->imn',weights,deform[joints])
            src=positions@old_space(rig).T+rig.frame(rig.root)[:3,3]
            norm=normals@rig.base.T
            pts=np.einsum('ijk,ik->ij',stretch,np.column_stack((src,np.ones(len(src)))))[:,:3]
            axis=np.einsum('ijk,ik->ij',stretch[:,:3,:3],norm)
            for side in ('Left','Right'):
                names=[side+c for c in ('Arm','ForeArm','Hand')]
                mask=np.array([label.startswith(tuple(names)) for label in labels])[joints]
                power=(weights*mask).sum(axis=1)
                if not np.any(power>.05):continue
                a,b,c=(rig.rest[k][:3,3] for k in names)
                A,B,C=(rig.at(k) for k in names)
                # Use the sleeve's axial distance to interpolate the two
                # spans. A cuff remains round even in a tightly folded elbow.
                v1,v2=b-a,c-b
                u1,u2=B-A,C-B
                t1=((src-a)@unit(v1))/np.linalg.norm(v1)
                t2=((src-b)@unit(v2))/np.linalg.norm(v2)
                q1=swing(v1,u1)
                q2=swing(v2,u2)
                delta=deform[labels.index(side+'Hand')]
                p1=A+np.outer(t1,u1)+(src-a-np.outer(t1,v1))@q1.T
                p2=B+np.outer(t2,u2)+(src-b-np.outer(t2,v2))@q2.T
                p3=(src-c)@delta[:3,:3].T+C
                k1=smooth(.5+(src-b)@unit(unit(v1)+unit(v2))/(.056*rig.s))[:,None]
                k2=smooth(.51+(src-c)@unit(v2)/(.029*rig.s))[:,None]
                corrected=(p1*(1-k1)+p2*k1)*(1-k2)+p3*k2
                light=((norm@q1.T)*(1-k1)+(norm@q2.T)*k1)*(1-k2)+(norm@delta[:3,:3].T)*k2
                blend=smooth((power-.01)/.95)[:,None]
                pts+=(corrected-pts)*blend
                axis+=(light-axis)*blend
            if key=='mother' and rig.stage.key=='p03c-write':
                # Leave a flat writing surface immediately underneath the letter.
                plane=unit(np.array([-.145,.986,-.337]))
                center=np.array([-.15,1.874,.51])
                distance=(pts-center)@plane
                # Draw the back up to the lettering plane, feather the edges
                # smoothly into the flared hem and the shoulder blades.
                x,y,z=pts.T
                f=smooth((.79-np.abs(x+.105))/.245)*smooth((1.49-z)/.42)*smooth((z+.36)/.29)
                f*=smooth((y-1.13)/.36)*smooth((src[:,1]-1.04)/.3)*smooth((2.77-src[:,1])/.38)
                pts+=(f*np.clip(-.064-distance,-.15,.255))[:,None]*plane
                axis+=(plane-axis)*f[:,None]*.74
            pts=pts@neutral[:3,:3].T+neutral[:3,3]
            axis=axis@neutral[:3,:3].T
            axis/=np.maximum(1.e-9,np.linalg.norm(axis,axis=1)[:,None])
            assert np.isfinite(pts).all() and np.max(np.abs(pts))<2
            attr['POSITION']=out.field(pts.astype('<f4'),'POSITION')
            attr['NORMAL']=out.field(axis.astype('<f4'),'NORMAL')
            # A very deep bend can fold triangles back onto the coat.
            # Keep the authored *outer* normal facing the lit surface.
            if key in ('mother','deskmate'):
                faces=reader.attr(prim['indices']).reshape(-1,3).copy()
                a,b,c=pts[faces].transpose(1,0,2)
                dot=np.einsum('ij,ij->i',np.cross(b-a,c-a),axis[faces].mean(axis=1))
                flipped=dot < -1e-11
                if flipped.any():
                    faces[flipped]=faces[flipped,::-1]
                    prim['indices']=out.field(faces.ravel(),'I')
            attr.pop('TANGENT',None)

def old_space(rig):
    return rig.frame(rig.root)[:3,:3]
