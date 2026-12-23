r"""Separate fused sleeves of the 6-year-old model and retune its 65-joint puppet rig.

Invoke in a fresh background Blender, on the 41-part unmodified combined Tripo
GLB and a copy of the child lighting template. Outputs go to a new directory.
Jacket/arm and wrist cuts follow the original part labels. UV patches use
sampled clear areas of this child's original 4096 atlas. The model is
shaped for the book's mitten grip. Pose wrists, not individual fingers.

From tripo/child-06, use two separate background processes in sequence.
The first utility belongs to the tripo-studio-web skill. Both output paths
must be new. Existing files in library/ are read as a template only.

    blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 2 \
        -P "$HOME/.codex/skills/tripo-studio-web/scripts/combine_glb.py" \
        -- source.glb parts.glb rig.glb merged.glb --turn -90 --labels labels.json
    blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 2 \
        -P refine_child.py -- merged.glb ../library/child.blend new_version
"""
from pathlib import Path
import argparse
import sys
import math
from collections import defaultdict, Counter

import bpy
import numpy as np
from mathutils import Matrix, Vector
from math import radians

parser=argparse.ArgumentParser()
parser.add_argument('source', type=Path)
parser.add_argument('studio', type=Path)
parser.add_argument('target', type=Path)
parser.add_argument('--draft', action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
assert bpy.app.background and args.source.is_file() and args.studio.is_file()
target=args.target.resolve()
target.mkdir(exist_ok=False)
bpy.ops.wm.open_mainfile(filepath=str(args.studio.resolve()),load_ui=False)
sc=bpy.context.scene
old=next(o for o in sc.objects if o.type=='ARMATURE')
collections={int(o.name.split(' · ')[-1]):(o.users_collection[0],o.name) for o in sc.objects if o.type=='MESH' and o.find_armature()==old}
rig_collection=old.users_collection[0]
rig_name=old.name
for obj in list(sc.objects):
    if obj.type=='MESH' and obj.find_armature()==old:
        bpy.data.objects.remove(obj,do_unlink=True)
bpy.data.objects.remove(old, do_unlink=True)
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.import_scene.gltf(filepath=str(args.source.resolve()),merge_vertices=True,bone_heuristic='BLENDER',guess_original_bind_pose=True)
arm=next(o for o in sc.objects if o.type=='ARMATURE')
pieces={int(o.name.split(' · ')[-1]):o for o in sc.objects if o.type=='MESH' and o.find_armature()==arm}
assert len(pieces)==41 and len(arm.data.bones)==65
assert sum(len(o.data.polygons) for o in pieces.values())==199688
for bone in arm.pose.bones:bone.custom_shape=None
for obj in list(sc.objects):
    if obj.type=='MESH' and obj not in pieces.values() and obj.name.startswith('Icosphere'):
        bpy.data.objects.remove(obj,do_unlink=True)

def move(ob,c,name):
    for col in list(ob.users_collection):col.objects.unlink(ob)
    c.objects.link(ob)
    ob.name=name
move(arm,rig_collection,rig_name)
arm.data.name='六岁的我 · Mixamo'
arm.data.display_type='STICK'
for key,o in pieces.items():move(o,*collections[key])

SIDE = {'L': (4, 24), 'R': (15, 27, 28, 6, 35, 36)}


def collect(idx):
    """Find oriented boundaries after welding by position across material seams."""
    counts = Counter()
    directed = {}
    for j in idx:
        ob = pieces[j]
        vertices = ob.data.vertices
        for p in ob.data.polygons:
            a, b, c = p.vertices
            for i, k in ((a,b), (b,c), (c,a)):
                x, y = tuple(vertices[i].co), tuple(vertices[k].co)
                counts[tuple(sorted((x, y)))] += 1
                directed[(x, y)] = j
    following = {a:b for a,b in directed if counts[tuple(sorted((a,b)))] % 2}
    paths = []
    while following:
        a = next(iter(following))
        v = a
        chain = []
        while v in following:
            n = following.pop(v)
            chain.append((v, directed[v,n]))
            v = n
        assert v == a, ('Broken ring',len(chain),a,v)
        paths.append(chain)
    return paths


def curve(lo,hi,x):
    t=min(1.,max(0., (x-lo)/(hi-lo)))
    return t*t*(3-2*t)

def puppet_weights(j,co):
    x,y,z=co
    left=j in SIDE['L']
    if left or j in SIDE['R']:
        s='Left' if left else 'Right'
        if left:
            wrist=1-curve(.285,.337,z)
            elbow=1-curve(.339,.433,z)
            shoulder=curve(.451,.504,z)
        else:
            along=-.49*(x+.18)-.54*(y+.079)-.69*(z-.393)
            wrist=1-curve(-.187,-.124,y)
            elbow=curve(-.056,.044,along)
            shoulder=curve(.463,.514,z)
        r={s+'Shoulder':shoulder,s+'Arm':(1-shoulder)*(1-elbow),
           s+'ForeArm':(1-shoulder)*elbow*(1-wrist),s+'Hand':(1-shoulder)*elbow*wrist}
    elif z<.185:
        # The green pant legs start beneath the lower edge of the checked jacket.
        s='Left' if x>.020 else 'Right'
        hip=max(curve(.084,.155,z), 1-curve(.005,.051,abs(x-.021)))
        shin=1-curve(.069,.099,z)
        shoe=1-curve(.048,.081,z)
        toe=1-curve(-.098,-.047,y)
        r={'Hips':hip,s+'UpLeg':(1-hip)*(1-shin),s+'Leg':(1-hip)*shin*(1-shoe),
           s+'Foot':(1-hip)*shin*shoe*(1-toe),s+'ToeBase':(1-hip)*shin*shoe*toe}
    else:
        # Shared coordinates use the same influences even when the UVs split.
        r={}
        amount=1.
        for key,a,b in [('Head',.496,.554),('Neck',.433,.527),('Spine2',.324,.425),
                        ('Spine1',.228,.336),('Spine',.185,.255)]:
            r[key]=amount*curve(a,b,z)
            amount-=r[key]
        r['Hips']=amount
    keep=sorted(((v,k) for k,v in r.items() if v>.0001),reverse=True)[:4]
    total=sum(v for v,_ in keep)
    return [('mixamorig:'+k,v/total) for v,k in keep]

def relocate_wrist():
    # Tripo placed the right wrist in the fingertips on the receiving hand.
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bones=arm.data.edit_bones
    hand=bones['mixamorig:RightHand']
    wrist=Vector((-.177,-.133,.395))
    offset=wrist-hand.head
    selected=[b for b in bones if b.name.startswith('mixamorig:RightHand')]
    coords=[(b,b.head.copy()+offset,b.tail.copy()+offset) for b in selected]
    for b,h,t in coords:b.head=h;b.tail=t
    bones['mixamorig:RightForeArm'].tail=wrist
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()


def lintriangles(a,b):
    """Bridge unequal concentric rings using their ordered angles."""
    i=j=0
    while i<len(a) or j<len(b):
        next_a=a[i+1] if i+1<len(a) else (2*math.pi if i<len(a) else math.inf)
        next_b=b[j+1] if j+1<len(b) else (2*math.pi if j<len(b) else math.inf)
        if next_a<next_b:
            yield (i%len(a), (i+1)%len(a),len(a)+j%len(b))
            i+=1
        else:
            yield (i%len(a),len(a)+(j+1)%len(b),len(a)+j%len(b))
            j+=1

def dome(path,sign,is_arm):
    """Regularize a non-planar seam with a harmonic disk and a soft convex flank."""
    boundary=np.array([q for q,k in path])
    distances=np.linalg.norm(np.roll(boundary,-1,axis=0)-boundary,axis=1)
    fractions=np.r_[0,np.cumsum(distances)[:-1]]/distances.sum()
    phases=2*math.pi*fractions
    arc=(distances+np.roll(distances,1))*.5
    big=len(path)>100
    direction=sign*(-1 if is_arm else 1)
    lift=(.029 if big else .0065)*direction
    if len(path)<10:lift*=.08
    surface=list(boundary)
    uv_plane=[(math.cos(a),math.sin(a)) for a in phases]
    faces=[]
    n=max(1,int(round(distances.sum()/.044)))
    prev=phases
    for step in range(1,n):
        r=1.-step/n
        count=max(6,int(round(distances.sum()*r/.0055)))
        angles=np.arange(count)*2*math.pi/count
        kernel=arc[None,:]/(1+r*r-2*r*np.cos(angles[:,None]-phases[None,:]))
        xyz=(kernel/kernel.sum(1,keepdims=True))@boundary
        xyz[:,0]+=lift*(1-r*r)
        if is_arm and sign<0:xyz[:,1]+=.023*(1-r*r)
        start=len(surface)-len(prev)
        faces.extend(tuple(start+i for i in tri) for tri in lintriangles(prev,angles))
        surface.extend(xyz)
        uv_plane.extend((r*math.cos(a),r*math.sin(a)) for a in angles)
        prev=angles
    tip=len(surface)
    end=np.average(boundary,axis=0,weights=arc)
    end[0]+=lift
    if is_arm and sign<0:end[1]+=.023
    surface.append(end)
    uv_plane.append((0.,0.))
    start=tip-len(prev)
    faces.extend((start+i,start+(i+1)%len(prev),tip) for i in range(len(prev)))
    if is_arm:faces=[q[::-1] for q in faces]
    return surface,uv_plane,faces

def patch_data():
    patches=defaultdict(list)
    for side,group in SIDE.items():
        paths=collect(group)
        counts=sorted(len(p) for p in paths)
        print('BOUNDARY',side,counts)
        assert counts==([4,54,335] if side=='L' else [264])
        for path in paths:
            for hand in (True,False):
                xyz,uv,tri=dome(path,1 if side=='L' else -1,hand)
                for indices in tri:
                    z=sum(xyz[i][2] for i in indices)/3
                    if not hand:id=0
                    elif side=='R':id=15
                    elif z<.312:id=24
                    else:id=4
                    # Map to unmarked areas of the original 4096 textile atlas.
                    if id==24:cx,cy,r=750,113,18
                    elif id in (4,15):cx,cy,r=131,322,19
                    else:cx,cy,r=145,168,(48 if len(path)>100 else 9)
                    pos=[tuple(float(q) for q in xyz[i]) for i in indices]
                    uvs=[((cx+uv[i][0]*r)/1024,(cy+uv[i][1]*r)/1024) for i in indices]
                    patches[id].append((pos,uvs))
    return patches

def ambient_at_side(mesh, mask, positions):
    # Apply contact shade at the underarm without baking over original 4K texels.
    c=mesh.color_attributes.new(name='Contact',type='FLOAT_COLOR',domain='CORNER')
    raw=np.ones((len(mesh.loops),4),dtype='float32')
    for i,face in enumerate(mesh.polygons):
        if not mask[i]:continue
        for li in face.loop_indices:
            x,y,z=positions[mesh.loops[li].vertex_index]
            w=curve(.035,.084,abs(y))
            bottom=1-curve(.224,.268,z)
            deep=curve(.318,.427,z)
            s=.61-.101*bottom-.116*deep-.083*w
            raw[li,:3]=(s*1.065,s,s*.946)
    c.data.foreach_set('color',raw.ravel())
    mesh.color_attributes.active_color=c
    m=mesh.materials[0].copy()
    mesh.materials[0]=m
    m.name='睡衣 · 腋下接触阴影'
    tree=m.node_tree
    src=next(a for a in tree.nodes if a.type=='TEX_IMAGE')
    dst=next(a for a in tree.nodes if a.type=='BSDF_PRINCIPLED')
    src.location=(-820,250)
    vert=tree.nodes.new('ShaderNodeVertexColor')
    vert.layer_name=c.name
    vert.location=(-820,-140)
    mix=tree.nodes.new('ShaderNodeMixRGB')
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=1.
    mix.location=(-360,270)
    tree.links.new(src.outputs['Color'],mix.inputs[1])
    tree.links.new(vert.outputs['Color'],mix.inputs[2])
    tree.links.new(mix.outputs[0],dst.inputs['Base Color'])
def cloth_surface(co):
    x,y,z=co
    sgn=1 if x>.02 else -1
    lo=curve(.197,.251,z)
    hi=1-curve(.402,.479,z)
    edge=1-curve(.056,.095,abs(y+.005))
    amount=lo*hi*edge*curve(.069,.111,abs(x-.021))
    if amount < .0001:return tuple(co),None
    def surface(y,z):
        w=.175-.047*curve(.263,.445,z)
        d=.148-.033*curve(.302,.490,z)
        return .021 + .166*y + sgn*w*math.sqrt(max(.006,1-((y+.012)/d)**2))
    sx=surface(y,z)
    dy=(surface(y+.0005,z)-surface(y-.0005,z))*1000
    dz=(surface(y,z+.0005)-surface(y,z-.0005))*1000
    n=Vector((sgn,-sgn*dy,-sgn*dz)).normalized()
    return (x+(sx-x)*amount,y,z),(amount,n)

def side_uv(co):
    x,y,z=co
    # Uninterrupted soft checked wool from the rear panel of the same garment.
    u=.86*(z-.331)-.51*y
    v=.51*(z-.331)+.86*y
    return ((145+u*329)/1024,(168+v*335)/1024)

def repair_side(topo, positions, tex, normals):
    mask=[]
    mapped=[cloth_surface(a) for a in positions]
    for pi,f in enumerate(topo):
        p,q,r=(positions[i] for i in f)
        center=(Vector(p)+Vector(q)+Vector(r))/3.
        replace=(abs(center.x-.021)>.09 and -.076<center.y<.078 and .225<center.z<.429)
        mask.append(replace)
        for j,i in enumerate(f):
            li=pi*3+j
            if replace:tex[li]=side_uv(positions[i])
            value=mapped[i][1]
            if value:
                a,d=value
                normals[li]=tuple(Vector(normals[li]).lerp(d,a).normalized())
    return mask
def patch_mesh(o,triangles):
    old=o.data
    co=[tuple(q.co) for q in old.vertices]
    f=[tuple(p.vertices) for p in old.polygons]
    ids={v:i for i,v in enumerate(co)}
    uv=[tuple(v.uv) for v in old.uv_layers.active.data]
    normal=[tuple(n.vector) for n in old.corner_normals]
    for vs,uvs in triangles:
        for v in vs:
            if v not in ids:
                ids[v]=len(co)
                co.append(v)
        f.append(tuple(ids[v] for v in vs))
        uv.extend(uvs)
    mesh=bpy.data.meshes.new(o.name)
    orig_co=co
    if o==pieces[0]:
        shared={tuple(v.co) for k in (5,17,18,26,31,32,33) for v in pieces[k].data.vertices}
        co=[p if p in shared else cloth_surface(p)[0] for p in co]
    mesh.from_pydata(co,[],f)
    mesh.materials.append(old.materials[0])
    normal.extend(tuple(loop.vector) for loop in mesh.corner_normals[len(normal):])
    if o==pieces[0]:mask=repair_side(f,orig_co,uv,normal)
    tex=mesh.uv_layers.new(name='UVMap')
    tex.data.foreach_set('uv',[x for xy in uv for x in xy])
    for p in mesh.polygons:p.use_smooth=True
    mesh.update()
    mesh.normals_split_custom_set(normal)
    if o==pieces[0]:ambient_at_side(mesh,mask,co)
    o.data=mesh
    bpy.data.meshes.remove(old)

def skin(j,o):
    o.vertex_groups.clear()
    g={b.name:o.vertex_groups.new(name=b.name) for b in arm.data.bones}
    for v in o.data.vertices:
        for bone,weight in puppet_weights(j,v.co):
            g[bone].add([v.index],weight,'REPLACE')

def pose(name,axis,deg):
    bone=arm.pose.bones['mixamorig:'+name]
    bone.matrix=Matrix.Translation(bone.head)@Matrix.Rotation(radians(deg),4,axis)@Matrix.Translation(-bone.head)@bone.matrix
    bpy.context.view_layer.update()

def preview(name,w,h):
    sc.render.filepath=str(target/(name+'.png'))
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.camera.data.ortho_scale=1.18
    if args.draft:
        sc.render.resolution_percentage=74
        sc.cycles.samples=4
    bpy.ops.render.render(write_still=True)

def output():
    for img in bpy.data.images:
        if img.source=='FILE' and img.size[0]>0 and not img.packed_file:img.pack()
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
    bpy.context.view_layer.update()
    for ob in pieces.values():ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(target/'child.glb'),use_selection=True,export_format='GLB',export_animations=False,export_image_format='AUTO',export_vertex_color='ACTIVE',export_all_vertex_colors=False)
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target/'child.blend'),compress=True)
    for ob in sc.objects:ob.hide_set(False)
    arm.rotation_mode='XYZ'
    if not args.draft:
        arm.rotation_euler.z=radians(15)
        preview('child',650,708)
    arm.rotation_euler.z=radians(-12)
    pose('RightForeArm','X',-17)
    pose('LeftArm','Y',-18)
    pose('Head','Z',-6)
    preview('binding-preview',780,850)
    pose('LeftArm','Y',-42)
    pose('RightArm','Y',30)
    pose('LeftForeArm','X',-22)
    pose('RightForeArm','X',-14)
    pose('LeftUpLeg','X',-26)
    arm.rotation_euler.z=radians(-23)
    preview('stress',820,770)

def main():
    patches=patch_data()
    relocate_wrist()
    for j,t in patches.items():
        print('PATCH',j,len(t))
        patch_mesh(pieces[j],t)
    for j,o in pieces.items():skin(j,o)
    for side,group in SIDE.items():
        paths=collect(group)
        print('SEALED',side,[len(p) for p in paths])
        assert not paths
    output()

if __name__=='__main__':
    main()

