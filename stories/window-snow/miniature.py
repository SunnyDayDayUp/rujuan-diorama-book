"""Tactile finishes for the photographed miniature, baked in the object's UVs.
Run by Blender as part of spreads.py. No external texture paths in the GLB.
"""
import bpy
import numpy as np
from math import tau


def field(seed, size):
    rng=np.random.default_rng(seed)
    a=np.arange(size,dtype=np.float32)/size
    x,y=np.meshgrid(a,a)
    def noise(w,h):
        g=rng.standard_normal((h,w),dtype=np.float32)
        ax,ay=x*w,y*h
        i,j=ax.astype(np.int32),ay.astype(np.int32)
        u,v=ax-i,ay-j
        u=u*u*(3-2*u);v=v*v*(3-2*v)
        return (g[j,i]*(1-u)+g[j,(i+1)%w]*u)*(1-v)+(g[(j+1)%h,i]*(1-u)+g[(j+1)%h,(i+1)%w]*u)*v
    return rng,x,y,noise


def swatch(kind,n):
    rng,x,y,noise=field(38,n)
    grit=rng.standard_normal((n,n),dtype=np.float32)
    if kind=='waxed oak':
        grain=y+.004*noise(4,8)+.0012*noise(11,18)+.005*np.cos(tau*(x+2*y))
        grain+=.026*np.exp(-68*((x-.413)**2+2*(y-.28)**2))
        long=np.sin(tau*(33*grain+.17*noise(3,26)))
        annual=np.cos(tau*(78*grain+.03*noise(9,102)))
        pores=np.maximum(0,noise(63,320)-.85)
        scratch=np.zeros_like(x)
        for _ in range(138):
            u,v=rng.uniform(.01,.99,2)
            d=rng.uniform(.005,.158)
            slope=rng.uniform(-.21,.21)
            i,j=int(u*n),int(v*n)
            l=np.arange(i,min(n,i+int(n*d)))
            h=(j+(l-i)*slope).astype(int)
            scratch[h%n,l]=rng.uniform(-.29,.46)*(rng.random(len(l))>.35)
        dye=.81+.109*noise(3,27)+.041*noise(13,38)+.035*noise(25,250)+.052*long+.031*annual-.136*pores+.024*grit+scratch
        height=.26*long+.31*annual-.32*pores+.063*grit+scratch
    elif kind=='enamel':
        pits=noise(13,14)+.36*noise(45,46)+.23*noise(101,105)+.127*grit
        chip=np.clip((pits-1.73)*5.2,0,1)
        dye=.84+.049*noise(6,6)+.023*grit-.49*chip+.39*np.exp(-((pits-1.65)*9)**2)
        height=.35*noise(18,19)-chip+.059*grit
    else:
        fleck=noise(156,193)
        dye=.947+.017*noise(4,7)+.021*fleck+.017*grit
        height=.13*noise(63,23)+.071*grit+.112*fleck
    nx=(np.roll(height,1,1)-np.roll(height,-1,1))
    ny=(np.roll(height,1,0)-np.roll(height,-1,0))
    up=np.ones_like(nx)
    normal=np.stack((nx,ny,up),axis=2)
    normal*=.5/np.linalg.norm(normal,axis=2,keepdims=True)
    return np.clip(dye,.04,1.6),normal+.5


def packed(label,values,raw):
    image=bpy.data.images.new(label,width=values.shape[1],height=values.shape[0],alpha=False)
    if raw:image.colorspace_settings.name='Non-Color'
    rgba=np.ones((*values.shape[:2],4),np.float32)
    rgba[:,:,:3]=np.clip(values,0,1)
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    return image


def finish(mat,kind,color,rough,metal=0):
    """Packed colour and tangent normals, shared across both renderers."""
    if mat.get('miniature'):return
    mat['miniature']=kind
    tree=mat.node_tree
    for shader in list(tree.nodes):
        if shader.type not in ('BSDF_PRINCIPLED','OUTPUT_MATERIAL'):tree.nodes.remove(shader)
    p=tree.nodes.get('Principled BSDF').inputs
    p['Metallic'].default_value=metal
    p['Roughness'].default_value=rough
    p['Sheen Weight'].default_value=0
    p['Specular IOR Level'].default_value=.318
    if kind!='paper':
        p['Coat Weight'].default_value=.162
        p['Coat Roughness'].default_value=.34
    image=bpy.data.images.get(kind+' normal')
    dye=bpy.data.images.get(kind+' colour')
    if image is None:
        field,normal=swatch(kind,768 if kind=='waxed oak' else 512)
        dye=packed(kind+' colour',field[:,:,None]*np.array(color),False)
        image=packed(kind+' normal',normal,True)
    for im,is_normal in [(dye,False),(image,True)]:
        tex=tree.nodes.new('ShaderNodeTexImage')
        tex.image=im;tex.location=(-650,-230 if is_normal else 115)
        if is_normal:
            bump=tree.nodes.new('ShaderNodeNormalMap')
            bump.location=(-360,-219)
            bump.inputs['Strength'].default_value=.36 if kind=='paper' else .34
            tree.links.new(tex.outputs['Color'],bump.inputs['Color'])
            tree.links.new(bump.outputs[0],p['Normal'])
        else:tree.links.new(tex.outputs['Color'],p['Base Color'])


def stock(S,name='Deckled paper',thickness=.035):
    """Double-sided postcard. Corners and torn edge remain visible on a turn."""
    c='fff0ce'
    mat=S.mat(c)
    finish(mat,'paper',S.rgb('f4e4c7'),.843)
    rng=np.random.default_rng(7149)
    v=[];f=[]
    half=thickness/2
    for x,y,dx,dy in [(-1,-1.441,2,0),(1,-1.441,0,2.882),(1,1.441,-2,0),(-1,1.441,0,-2.882)]:
        m=int(max(abs(dx),abs(dy))*134)
        for j in range(m):
            u=j/m;h=(.0032*rng.normal()+.0022*np.sin(u*90)) if j else 0
            a,b=x+u*dx+dy*h,y+u*dy-dx*h
            # A regular inner loop keeps the fibres at a ragged edge from
            # turning into inverted triangles stretching across the face.
            u0,v0=(x+u*dx)*.957,(y+u*dy)*.957
            v.extend([(a,b,-half),(a,b,half),(u0,v0,-half),(u0,v0,half)])
    n=len(v)
    v.extend([(0,0,-half),(0,0,half)])
    for i in range(0,n,4):
        k=(i+4)%n
        f.extend([(i,k,k+1,i+1),(i+1,k+1,k+3,i+3),(k,i,i+2,k+2),
                  (i+3,k+3,n+1),(k+2,i+2,n)])
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v,[],f)
    mesh.materials.append(mat)
    S.kit.unwrap(mesh,'block',c,(1,1,1))
    return S.put(mesh,name,(0,0,0))

