"""Measure the cat against the awning in the final assembled GLB."""

import numpy as np

from core import LIB, read, matrix, array


def mesh(g,b,name):
    xyz,faces=[],[]
    def visit(i,world,active=False):
        n=g['nodes'][i]
        world=world@matrix(n)
        active=active or n.get('extras',{}).get('template')=='prop-'+name
        if active and 'mesh' in n:
            for surface in g['meshes'][n['mesh']]['primitives']:
                idx=array(g,b,surface['indices']).reshape(-1,3).astype(int)
                faces.append(idx+sum(map(len,xyz)))
                xyz.append(array(g,b,surface['attributes']['POSITION'])@world[:3,:3].T+world[:3,3])
        for c in n.get('children',[]):
            visit(c,world,active)
    for i in g['scenes'][g.get('scene',0)]['nodes']:
        visit(i,np.eye(4))
    return np.concatenate(xyz),np.concatenate(faces)


def gaps(scene):
    source,b=read(LIB/(scene+'.glb'))
    cat,_=mesh(source,b,'cat')
    vertices,faces=mesh(source,b,'repairshop')
    triangles=vertices[faces]
    triangles=triangles[(triangles.max(axis=1)[:,1]>cat[:,1].min()-.21)&
                        (triangles.min(axis=1)[:,0]<cat[:,0].max())&
                        (triangles.max(axis=1)[:,0]>cat[:,0].min())]
    height=np.full(len(cat),-np.inf)
    # Cast a vertical ray at each cat vertex and use the first roof hit.
    for a,b,c in triangles:
        u,v=b-a,c-a
        det=u[0]*v[2]-u[2]*v[0]
        if abs(det)<1.e-12:continue
        x,z=cat[:,0]-a[0],cat[:,2]-a[2]
        p=(x*v[2]-z*v[0])/det
        q=(z*u[0]-x*u[2])/det
        inside=(p>=0)&(q>=0)&(p+q<=1)
        candidate=a[1]+p[inside]*u[1]+q[inside]*v[1]
        height[inside]=np.maximum(height[inside],candidate)
    return cat[:,1]-height


if __name__=='__main__':
    for scene in ['p01b','p06a']:
        dist=gaps(scene)
        print(scene,'min distance',round(float(min(dist)),6),
              'contact count',int((dist<.006).sum()),'of',len(dist))
        assert -.026<min(dist)<.006
