"""Needle-felt miniature sets. One local fibre field per shape, independent
of the shot RNG. The meshes are reusable in Cycles, GLB and the scene editor.
"""
import bpy
import numpy as np
from math import pi, tau

# Gilt hardware, illuminated windows and the silvered mirror keep their optics.
HARD = {'e3a24e','221628','616976','6c8191','ffbe63','7fa0b6','f47f43','497daf','143057','456e91','e1c6a4','dec4a3'}
DENSE = {'955034','65352a','824432','aa6242','8c482b','a77956','c58d5d','87544a','744544'}
CLOUD = 'fff4db'
LOFT = {CLOUD,'fff5de','ffeac1','fd883d','bf2927','812023','135349','248266','10473f','32adb6'}

def fibre(c):
    return not c.startswith(('!', '@')) and c not in HARD

def normalize(v):
    return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-8)


class FeltSet:
    def __init__(self,child):
        self.child=child
        self.lint={}
        self.threads={}
        self.maps={}

    def texture(self,pack,channel):
        # Share the packed files already used by the cast.
        if channel=='disp' and pack in self.child.nap:return self.child.nap[pack]
        key=(pack,channel)
        if key not in self.maps:
            path=self.child.root/'textures'/f'{pack}_{channel}_1k.jpg'
            image=bpy.data.images.load(str(path),check_existing=True)
            image.colorspace_settings.name='Non-Color'
            if channel=='disp':
                if not image.packed_file:image.pack()
                self.child.nap[pack]=image
            self.maps[key]=image
        return self.maps[key]

    def cloth(self,m,c):
        tree=m.node_tree; link=tree.links.new
        def new(kind,x,y):
            node=tree.nodes.new('ShaderNode'+kind);node.location=(x,y)
            return node
        p=tree.nodes.get('Principled BSDF').inputs
        p['Roughness'].default_value=.93
        p['Specular IOR Level'].default_value=.13
        p['Sheen Weight'].default_value=.21 if c in DENSE else .31
        p['Sheen Tint'].default_value=tuple(v**.47 for v in m.diffuse_color[:3])+(1,)
        p['Sheen Roughness'].default_value=.7
        uv=new('TexCoord',-1260,0).outputs['UV']
        pile=new('TexImage',-1030,246)
        pile.image=self.texture('wool_boucle','disp')
        link(uv,pile.inputs['Vector'])
        cloud=new('TexNoise',-982,-112)
        cloud.inputs['Scale'].default_value=10.5
        cloud.inputs['Detail'].default_value=5
        cloud.inputs['Roughness'].default_value=.69
        link(uv,cloud.inputs['Vector'])
        # Independently vary the dye and the micro-normal, keeping the palette.
        pigment=new('Math',-685,245);pigment.operation='MULTIPLY_ADD'
        pigment.inputs[1].default_value=1.64 if c in DENSE else 2.21
        pigment.inputs[2].default_value=.36-.45*pigment.inputs[1].default_value
        link(pile.outputs[0],pigment.inputs[0])
        shade=new('Math',-484,241);shade.operation='MULTIPLY_ADD'
        shade.inputs[1].default_value=1.26
        link(cloud.outputs[0],shade.inputs[0]);link(pigment.outputs[0],shade.inputs[2])
        dye=new('MixRGB',-252,320);dye.blend_type='MULTIPLY'
        dye.inputs[0].default_value=1;dye.inputs[1].default_value=m.diffuse_color
        link(shade.outputs[0],dye.inputs[2]);link(dye.outputs[0],p['Base Color'])
        soft=new('Bump',-551,-160)
        soft.inputs['Strength'].default_value=.49
        soft.inputs['Distance'].default_value=.027
        link(cloud.outputs[0],soft.inputs['Height'])
        nap=new('Bump',-237,-95)
        nap.inputs['Strength'].default_value=.64
        nap.inputs['Distance'].default_value=.046
        link(pile.outputs[0],nap.inputs['Height']);link(soft.outputs[0],nap.inputs['Normal'])
        link(nap.outputs[0],p['Normal'])

    def unwrap(self,mesh,kind,c,scale):
        # Continuous around the barrel, split on the end caps. A smaller
        # miniature needs finer yarn than the full-size workshop table.
        n=len(mesh.loops)
        pos=np.empty((len(mesh.vertices),3),np.float32)
        vi=np.empty(n,np.int32);counts=np.empty(len(mesh.polygons),np.int32)
        normal=np.empty((len(mesh.polygons),3),np.float32)
        mesh.vertices.foreach_get('co',pos.ravel())
        mesh.loops.foreach_get('vertex_index',vi)
        mesh.polygons.foreach_get('loop_total',counts)
        mesh.polygons.foreach_get('normal',normal.ravel())
        xyz=pos[vi]*scale
        x,y,z=xyz.T
        size=np.ptp(xyz,axis=0)
        pitch=np.clip(.38/max(.1,max(size))**.55,.21,1.42)
        if kind in ('disc','bud','ball'):
            angle=np.arctan2(pos[vi,1],pos[vi,0])/tau+.5
            starts=np.cumsum(counts)-counts
            seam=np.maximum.reduceat(angle,starts)-np.minimum.reduceat(angle,starts)>.5
            angle+=np.repeat(seam,counts)*(angle<.5)
            # Integer repeats avoid a visible join on the cylinder.
            u=angle*max(1,round(pi*(size[0]+size[1])*.5*pitch))
            if kind=='disc':
                ends=np.repeat(np.abs(normal[:,2])>.9,counts)
                u=np.where(ends,x*pitch,u)
                v=np.where(ends,y,z)*pitch
            else:
                v=np.arcsin(np.clip(pos[vi,2],-1,1))*(size[2]*pitch*.52)
        else:
            side=np.repeat(np.argmax(np.abs(normal),axis=1),counts)
            u=np.where(side==0,y,x)*pitch
            v=np.where(side==2,y,z)*pitch
            if c in DENSE:u*=.63
        uv=mesh.uv_layers.new(name='Cut felt')
        uv.data.foreach_set('uv',np.column_stack((u,v)).astype(np.float32).ravel())

    def fluff(self,surface,c):
        if c in ('73452c','942624','fff0ce','e1c6a4','dec4a3'):return
        # Sample the actual triangles by area, including the bevels. Keep fibres
        # attached to the individual piece so they follow edits and export.
        mesh=surface.data
        if mesh not in self.lint:self.lint[mesh]=self.strands(mesh,c,surface.scale)
        data=self.lint[mesh]
        if data is None:return
        obj=bpy.data.objects.new('Felt pile',data)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent=surface

    def strands(self,mesh,c,scale):
        points=np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',points.ravel())
        points*=scale
        size=np.ptp(points,axis=0)
        if max(size)>6.5 or max(size)<.115 or sorted(size)[1]<.073:return
        triangles=np.empty((len(mesh.loop_triangles),3),np.int32)
        mesh.loop_triangles.foreach_get('vertices',triangles.ravel())
        a,b,d=points[triangles].transpose(1,0,2)
        e=b-a;h=d-a
        n=np.cross(e,h);area=np.linalg.norm(n,axis=1)*.5
        total=float(area.sum())
        if total<.047:return
        loose=c in LOFT
        count=min(int(total*(1280 if loose else 620)),3100 if loose else 1040)
        if c==CLOUD:count=min(int(total*3100),5200)
        if count<36:return
        rng=np.random.default_rng(int(c,16)+len(points))
        idx=rng.choice(len(a),count,p=area/area.sum())
        u=rng.random((count,1))**.5;v=rng.random((count,1))
        start=a[idx]+u*(e[idx]*(1-v)+h[idx]*v)
        ns=normalize(n[idx])
        side=normalize(np.cross(ns,rng.normal(size=ns.shape)))
        along=np.cross(side,ns)
        length=np.clip(max(size)**.65,.29,1.3)*(.044 if loose else .025)
        if c==CLOUD:length*=1.9
        if c=='fff5dd':length*=.45  # Compressed crafting sheets.
        height=rng.uniform(.34,1,(count,1))*length
        end=start+(ns*rng.uniform(.28,.85,(count,1))+along)*height
        width=side*(length*.062)
        data=bpy.data.meshes.new('Loose wool')
        verts=np.stack([start-width-ns*.0006,start+width-ns*.0006,end],axis=1)/np.asarray(scale)
        data.from_pydata(verts.reshape((-1,3)).tolist(),[],np.arange(count*3).reshape((-1,3)).tolist())
        if c not in self.threads:
            mat=bpy.data.materials.new('Nap / '+c);mat.use_nodes=True
            p=mat.node_tree.nodes.get('Principled BSDF').inputs
            p['Base Color'].default_value=tuple(min(1,v*1.37+.021) for v in mesh.materials[0].diffuse_color[:3])+(1,)
            p['Roughness'].default_value=1
            self.threads[c]=mat
        data.materials.append(self.threads[c])
        return data

    def export(self,m,c):
        if m.get('miniature'):return
        tree=m.node_tree
        for node in list(tree.nodes):
            if node.type not in ('OUTPUT_MATERIAL','BSDF_PRINCIPLED'):tree.nodes.remove(node)
        p=tree.nodes.get('Principled BSDF').inputs
        p['Sheen Tint'].default_value=tuple(.16*v for v in m.diffuse_color[:3])+(1,)
        tex=tree.nodes.new('ShaderNodeTexImage');tex.image=self.texture('wool_boucle','nor_gl')
        bump=tree.nodes.new('ShaderNodeNormalMap')
        bump.inputs['Strength'].default_value=.65 if c in DENSE else .88
        tree.links.new(tex.outputs[0],bump.inputs['Color'])
        tree.links.new(bump.outputs[0],p['Normal'])

    def trim(self):
        # A deterministic subset survives at reading distance in the GLB.
        for data in self.lint.values():
            if data is None:continue
            p=np.empty((len(data.vertices),3),np.float32)
            data.vertices.foreach_get('co',p.ravel())
            verts=p.reshape((-1,3,3))[::10].reshape((-1,3))
            data.clear_geometry()
            data.from_pydata(verts.tolist(),[],np.arange(len(verts)).reshape((-1,3)).tolist())
            data.update()

