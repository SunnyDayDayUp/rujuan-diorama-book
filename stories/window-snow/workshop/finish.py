"""Bake soft cavity shading per movable unit, never across a removable prop."""
from math import pi, sin, cos, sqrt, tau
import numpy as np
from mesh import F, merge

def cavities(chunks):
    # Orthographic point splats along a spherical Fibonacci lattice. Large flat
    # triangles contribute an extra four interior samples to the depth maps.
    p,n,t,_,_=merge([(p,n,t,None,None) for _,(p,n,t,*_) in chunks])
    if len(p)<80:return np.ones(len(p),F)
    width=np.ptp(p,axis=0).max()
    res=min(288,max(50,int(len(p)**.45*1.45)))
    pts=(p-(p.min(0)+p.max(0))*.5)*(res*.54/max(.044,width))
    a,b,c=pts[t].transpose(1,0,2)
    big=((a-b)**2+(a-c)**2).sum(1)>7
    a,b,c=a[big],b[big],c[big]
    centre=(a+b+c)/3
    samples=np.vstack([pts,centre,(a+centre)*.5,(b+centre)*.5,(c+centre)*.5])
    accum=np.zeros(len(p),F)
    count=32
    for j in range(count):
        y=(j+.5)*2/count-1
        r=sqrt(1-y*y)
        angle=j*pi*(3-sqrt(5))
        u,v=cos(angle),sin(angle)
        view=np.array([[v,0,-u],[-u*y,r,-v*y],[u*r,y,v*r]],F)
        x,y,z=(samples@view.T).T
        pixel=(x+res*.5).astype('i4')+res*(y+res*.5).astype('i4')
        depth=np.full(res*res,-res,F)
        np.maximum.at(depth,pixel,z)
        radius=depth[pixel[:len(p)]]-z[:len(p)]
        visible=n@view[-1]
        accum+=np.clip((radius-.88)*.79,0,1)*np.clip(visible,0,1)
    shade=np.clip(1-accum*2.97/count,.44,1)
    # Share a little light across neighbouring samples to suppress stippling.
    for _ in range(2):
        shade=(.45*shade+.55*np.bincount(t.ravel(),np.repeat(shade[t].mean(1),3),minlength=len(p))/
               np.maximum(np.bincount(t.ravel(),minlength=len(p)),1)).astype(F)
    return shade

def contact(m,parent,spots):
    """Layered ellipses on the stationary table. Alpha is zero at the rim."""
    shapes=[]
    a=np.arange(33)*tau/32
    for x,y,z,w,d in spots:
        ring=np.stack([w*np.cos(a),a*0,d*np.sin(a)],axis=1)
        pts=np.vstack([[0,0,0],ring*.52,ring])+[x,y,z]
        col=np.ones((67,4),F)
        col[:,3]=[.72]+[.42]*33+[0]*33
        tri=np.array([s for i in range(1,33) for s in ([0,i+1,i],[i,i+1,i+33],[i+33,i+1,i+34])])
        shapes.append((pts,np.tile([0,1,0],(67,1)),tri,None,col))
    ink=m.material(dict(name='Contact',alphaMode='BLEND',doubleSided=True,
        pbrMetallicRoughness=dict(baseColorFactor=[.027,.012,.015,.87],metallicFactor=0,roughnessFactor=1)))
    m.mesh(m.node(parent,'Contact'),[m.primitive(ink,*merge(shapes))])

def brushed_wool(m):
    """A seamless albedo swatch to complement the original fibre normal maps."""
    from night import png
    fabrics={p["material"] for mesh in m.g["meshes"] for p in mesh["primitives"]
             if "TEXCOORD_0" in p["attributes"] and m.g["materials"][p["material"]]["name"]
             in ("Little / wool","Little / snow hair","Little / teal","Little / flannel")}
    fabrics-={p["material"] for mesh in m.g["meshes"] for p in mesh["primitives"]
              if "TEXCOORD_0" not in p["attributes"]}
    if not fabrics:return
    rng=np.random.default_rng(1905)
    size=320
    grain=rng.normal(0,4.8,(size,size))
    for spread,amp in ((2,5.),(7,6.),(22,3.7)):
        field=rng.normal(size=grain.shape)
        for d in (1,2,spread):
            field=(field+np.roll(field,d,0)+np.roll(field,-d,0)+np.roll(field,d,1)+np.roll(field,-d,1))/5
        grain+=field*amp/field.std()
    count=13400
    x,y=rng.uniform(0,size,(2,count))
    direction=rng.uniform(0,tau,count)
    curvature=rng.normal(.08,.17,count)
    contrast=rng.normal(-1.7,8,count)
    for j in range(12):
        x+=np.cos(direction)
        y+=np.sin(direction)
        direction+=curvature
        np.add.at(grain,(y.astype(int)%size,x.astype(int)%size),contrast*sin(j*pi/12))
    pixels=np.repeat(np.clip(grain+237,151,255).astype('u1')[:,:,None],3,axis=2)
    i=len(m.g['textures'])
    m.g['textures'].append(dict(source=len(m.g['images'])))
    m.g['images'].append(dict(mimeType='image/png',bufferView=m.view(png(pixels))))
    for j in fabrics:
        mat=m.g['materials'][j]
        pbr=mat['pbrMetallicRoughness']
        pbr.setdefault('baseColorTexture',dict(index=i))
        pbr['baseColorFactor'][:3]=[min(1,v*1.156) for v in pbr['baseColorFactor'][:3]]
        pbr['roughnessFactor']=.91
        if 'normalTexture' in mat:mat['normalTexture']['scale']=1.29
