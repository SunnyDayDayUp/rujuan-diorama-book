"""Individually weighted 6-year-old hands. Blender 5.3 in the tripo directory.

    blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 2 -P child-06/finger_rig.py -- . new-output [baseline.blend]

A fresh source for baseline.blend can be built by refine_child.py. Without
an explicit baseline, library/child.blend is used and previously upgraded
hands are retained. Importing this file as a module does not edit the scene.
Call pose(armature,'Right','open'|'curl'|'pencil') on the finished rig.
All trial poses are applied after saving the neutral GLB and Blender scene.
"""
import bpy
import math
import numpy as np
import sys
from mathutils import Matrix,Vector
from pathlib import Path
from collections import Counter

def resolve():
    global sc,arm,pieces
    sc=bpy.context.scene
    arm=next(o for o in sc.objects if o.type=='ARMATURE')
    pieces={int(ob.name.split(' · ')[1]):ob for ob in sc.objects if ob.type=='MESH' and ob.find_armature()==arm}
    assert len(pieces)==41 and len(arm.data.bones)==65

# Measured MCP, PIP, DIP and terminal points, millimetres in Blender rest space.
# The first digit joint of the thumb is at the carpometacarpal joint.
DIGITS={
 'Right': {
    'Thumb': (6, [( -233,-162,397),(-252,-178,407),(-271,-194,416),(-291,-215,420)], (18.7,17.0),(.66,-.72,.43)),
    'Index': (6, [(-246,-207,379),(-251,-234,380),(-253,-254,384),(-254,-273,388)], (17.3,19.6),(0,0,1)),
    'Middle':(35,[(-219,-210,370),(-221,-235,370),(-224,-255,373),(-226,-276,378)],(16.1,18.5),(0,0,1)),
    'Ring':  (6, [(-191,-210,367),(-192,-234,367),(-194,-253,371),(-196,-272,376)],(15.8,17.8),(0,0,1)),
    'Pinky': (36,[(-164,-201,370),(-164,-221,370),(-165,-238,373),(-166,-254,379)],(14.5,16.3),(0,0,1)),
 },
 'Left': {
    'Thumb': (24,[(184,-47,301),(178,-56,287),(174,-61,269),(178,-65,248)],(15.,14.),(-.5,.89,-.06)),
    'Index': (24,[(215,-49,276),(209,-51,255),(203,-51,239),(193,-49,225)],(14.9,19.),(-1,0,0)),
    'Middle':(24,[(229,-26,273),(228,-26,253),(225,-27,236),(216,-28,221)],(15.5,19.),(-1,0,0)),
    'Ring':  (24,[(240,-1,271),(240,-1,255),(238,-1,242),(231,0,229)],(15.0,17.7),(-1,0,0)),
    'Pinky': (24,[(230,25,272),(227,25,253),(223,25,237),(218,26,222)],(15.8,18.),(-1,0,0)),
 },
}

def rig_digits():
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bones=arm.data.edit_bones
    for side,items in DIGITS.items():
        for digit,(_,xyz,_,inside) in items.items():
            joints=[Vector(p)*.001 for p in xyz]
            joints.append(joints[-1]+.003*(joints[-1]-joints[-2]).normalized())
            for ix in range(4):
                b=bones[f'mixamorig:{side}Hand{digit}{ix+1}']
                b.use_connect=False
                b.head=joints[ix]
                b.tail=joints[ix+1]
                b.align_roll(Vector(inside))
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()

def ease(a,b,t):
    u=max(0.,min(1.,(t-a)/(b-a)))
    return u*u*(3.-2.*u)

def finger(side,digit,record,store):
    pos,faces,tex,weights=store
    _,coords,rad,inside=record
    line=[Vector(q) for q in coords]
    xrad,zrad=rad
    length=[0.]
    for a,b in zip(line,line[1:]):length.append(length[-1]+(b-a).length)
    tangent=[(b-a).normalized() for a,b in zip(line,line[1:])]
    def center(t):
        return line[0]+t*tangent[0]+sum(((tangent[i]-tangent[i-1])*max(0,t-length[i]) for i in [1,2]),Vector())
    def joint(t):
        h=side+'Hand'
        blend=[1.,ease(-9,12,t),ease(length[1]-9,length[1]+9,t),
                  ease(length[2]-8,length[2]+8,t),ease(length[3]-4,length[3]+4,t)]
        names=[h]+[h+digit+str(i+1) for i in range(4)]
        return {k:w for k,w in zip(names,[blend[i]-(blend[i+1] if i<4 else 0) for i in range(5)]) if w>.00001}
    N=24
    previous=None
    a0=-.85*xrad
    total=length[-1]
    intervals=[a0]+[a0*math.cos(.5*math.pi*i/6) for i in range(1,7)]
    intervals+=np.linspace(0,total-xrad,13)[1:].tolist()+[total-xrad+xrad*math.sin(.5*math.pi*i/7) for i in range(1,8)]
    for row,t in enumerate(intervals):
        tip=row==len(intervals)-1
        if tip:t=total
        p=.25*center(t-4)+.5*center(t)+.25*center(t+4)
        y=(center(t+5)-center(t-5)).normalized()
        x=y.cross(Vector(inside)).normalized()
        z=x.cross(y).normalized()
        scale=1.043-.118*max(0,t/total)
        if t<0:scale*=math.sqrt(max(0,1-(t/a0)**2))
        if t>total-xrad:scale*=math.sqrt(max(0,1-((t-total+xrad)/xrad)**2))
        cur=[]
        for i in range(1 if tip or row==0 else N):
            theta=2*math.pi*i/N
            off=x*(xrad*math.cos(theta))+z*(zrad*math.sin(theta))
            cur.append(len(pos))
            pos.append(tuple((p+off*scale)*.001))
            weights.append(joint(t))
        if previous:
            for i in range(N):
                j=(i+1)%N
                a,b=previous[i%len(previous)],previous[j%len(previous)]
                c,d=cur[i%len(cur)],cur[j%len(cur)]
                for tri in [(a,c,b),(b,c,d)]:
                    if len(set(tri))==3:
                        faces.append(tri)
                        for idx in tri:
                            v=Vector(pos[idx])*1000-line[0]
                            tex.append(((750+.53*x.dot(v))/1024,(113+.39*tangent[0].dot(v)-11)/1024))
        previous=cur
        last=t


def handcut(j,points,faces):
    x,y,z=(points[faces].mean(1)*1000).T
    if j==6:
        discard=(y<-209.2)|((-x-.14*y+.4*(z-400)>278)&(y<-138))
    else:
        discard=(z<268.2)|((z<281)&(x<190)&(y<-39))
    labels=discard
    incident=np.bincount(faces.ravel(),minlength=len(points))
    for _ in range(4):
        k=np.bincount(faces[labels].ravel(),minlength=len(points))
        prop=(k/np.maximum(incident,1))[faces].mean(1)
        labels=prop>.4999

    for _ in range(32):
        directed=set()
        for a,b,c in faces[labels]:
            for i,j in ((a,b),(b,c),(c,a)):
                if (j,i) in directed:directed.remove((j,i))
                else:directed.add((i,j))
        hit=np.bincount([i for i,j in directed],minlength=len(points))
        if hit.max()<2:break
        conflict=np.flatnonzero(hit>1)[0]
        ring=(faces==conflict).any(1)
        labels[ring]=labels[ring].mean()>.5
    return labels



def boundary(faces):
    directed=set()
    for a,b,c in faces:
        for i,j in ((a,b),(b,c),(c,a)):
            if (j,i) in directed:directed.remove((j,i))
            else:directed.add((i,j))
    assert len(set(a for a,b in directed))==len(directed),('Overlap',len(set(a for a,b in directed)),len(directed))
    connection=dict(sorted(directed))
    paths=[]
    while connection:
        a=min(connection)
        path=[]
        v=a
        while v in connection:
            path.append(v)
            v=connection.pop(v)
        assert v==a
        paths.append(path)
    return paths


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

def dome(path,axis):
    """Regularize a non-planar seam with a harmonic disk and a soft convex flank."""
    boundary=np.array([q for q,k in path])
    distances=np.linalg.norm(np.roll(boundary,-1,axis=0)-boundary,axis=1)
    fractions=np.r_[0,np.cumsum(distances)[:-1]]/distances.sum()
    phases=2*math.pi*fractions
    arc=(distances+np.roll(distances,1))*.5
    lift=np.array(axis)
    surface=list(boundary)
    uv_plane=[(math.cos(a),math.sin(a)) for a in phases]
    faces=[]
    n=max(1,int(round(distances.sum()/.029)))
    prev=phases
    for step in range(1,n):
        r=1.-step/n
        count=max(6,int(round(distances.sum()*r/.004)))
        angles=np.arange(count)*2*math.pi/count
        kernel=arc[None,:]/(1+r*r-2*r*np.cos(angles[:,None]-phases[None,:]))
        xyz=(kernel/kernel.sum(1,keepdims=True))@boundary
        xyz+=lift*(1-r*r)
        start=len(surface)-len(prev)
        faces.extend(tuple(start+i for i in tri) for tri in lintriangles(prev,angles))
        surface.extend(xyz)
        uv_plane.extend((r*math.cos(a),r*math.sin(a)) for a in angles)
        prev=angles
    tip=len(surface)
    end=np.average(boundary,axis=0,weights=arc)
    end+=lift
    surface.append(end)
    uv_plane.append((0.,0.))
    start=tip-len(prev)
    faces.extend((start+i,start+(i+1)%len(prev),tip) for i in range(len(prev)))

    return surface,uv_plane,faces


def build_hand(j,side):
    obj=pieces[j]
    m=obj.data
    pos,faces,tex,weights=[],[],[],[]
    normal=[]
    joint_mask=set()
    if j in (6,24):
        raw=np.array([tuple(v.co) for v in m.vertices])
        points,src,idx=np.unique(raw,axis=0,return_index=True,return_inverse=True)
        f=idx[np.array([p.vertices[:] for p in m.polygons])]
        discard=handcut(j,points,f)
        path=max(boundary(f[discard]),key=len)
        assert len(path)>100
        keep=sorted(set(f[~discard].ravel()))
        ids={v:i for i,v in enumerate(keep)}
        cont=[(points[i],0) for i in path]
        xyz,uvs,tris=dome(cont,(-.005,-.018,0.) if j==6 else (0.,0.,-.014))
        pos.extend(tuple(p) for p in points[keep])
        for k in keep:
            v=m.vertices[int(src[k])]
            weights.append({obj.vertex_groups[g.group].name.split(':')[-1]:g.weight for g in v.groups})
        faces.extend(tuple(ids[i] for i in tri) for tri in f[~discard])
        old_uv=np.array([tuple(t.uv) for t in m.uv_layers.active.data]).reshape(-1,3,2)
        old_n=np.array([tuple(t.vector) for t in m.corner_normals]).reshape(-1,3,3)
        tex.extend(old_uv[~discard].reshape(-1,2))
        normal.extend(old_n[~discard].reshape(-1,3))
        vmap=[ids[k] for k in path]
        for p in xyz[len(path):]:
            vmap.append(len(pos))
            pos.append(tuple(p))
            weights.append({side+'Hand':1.})
        for tri in tris:
            faces.append(tuple(vmap[k] for k in tri))
            tex.extend(((750+uvs[k][0]*15)/1024,(113+uvs[k][1]*14)/1024) for k in tri)
        # Smooth the new palm perimeter together with the first few rows of skin.
        p=np.array(pos)
        fids=np.array(faces)
        adj=[set() for v in p]
        for a,b,c in fids:
            adj[a].update([b,c]);adj[b].update([a,c]);adj[c].update([a,b])
        ring=set([ids[i] for i in path])
        mask=np.zeros(len(p))
        mask[len(keep):]=.16
        visited=set()
        for influence in [.62,.56,.36,.22,.085]:
            mask[list(ring)]=influence
            visited.update(ring)
            ring={n for k in ring for n in adj[k]}-visited
        joint_mask=visited
        cuff={tuple(v.co) for v in pieces[28 if j==6 else 4].data.vertices}
        if j==6:
            extra=np.linalg.norm((p-[-.245,-.201,.398])/[.030,.033,.027],axis=1)
            mask=np.maximum(mask,.64*np.clip((1.2-extra)*3,0,1))
            joint_mask.update(np.flatnonzero(extra<1.2))
        for k in visited:
            if tuple(pos[k]) in cuff:mask[k]=0

        rows=fids.ravel()
        neighbors=fids[:,[1,2,0]].ravel()
        counts=np.bincount(rows)[:,None]
        for rep in range(15):
            avg=np.column_stack([np.bincount(rows,p[neighbors,q]) for q in range(3)])/counts
            p+=mask[:,None]*(avg-p)
        pos[:]=list(p)
        # A continuous swatch under the fingers avoids creating a second material.
        for tri_no,f in enumerate(faces):
            for corner,k in enumerate(f):
                x,y,z=p[k]
                if j==6:
                    u,v=.5*(x+.208),.4*(y+.176)
                else:
                    u,v=.5*(y+.018),.4*(z-.290)
                tex[3*tri_no+corner]=((750+16*math.sin(u*45))/1024,(113+13*math.sin(v*75))/1024)

    for digit,record in DIGITS[side].items():
        if record[0]==j:finger(side,digit,record,(pos,faces,tex,weights))
    mesh_name=m.name
    mesh=bpy.data.meshes.new("digit_work")
    mesh.from_pydata(pos,[],faces)
    mesh.materials.append(m.materials[0])
    for poly in mesh.polygons:poly.use_smooth=True
    mesh.update()
    layer=mesh.uv_layers.new(name='UVMap')
    layer.data.foreach_set('uv',np.array(tex,dtype='float32').ravel())
    normal.extend(tuple(n.vector) for n in mesh.corner_normals[len(normal):])
    for li,t in enumerate(mesh.loops):
        if t.vertex_index in joint_mask:normal[li]=tuple(mesh.corner_normals[li].vector)
    mesh.normals_split_custom_set(normal)
    obj.data=mesh
    bpy.data.meshes.remove(m)
    mesh.name=mesh_name
    obj.vertex_groups.clear()
    for b in arm.data.bones:obj.vertex_groups.new(name=b.name)
    for i,groups in enumerate(weights):
        for name,value in groups.items():obj.vertex_groups['mixamorig:'+name].add([i],value,'REPLACE')

def render(which,eye,extent,title,center=None,w=590,h=520):
    for key,o in pieces.items():
        o.hide_render= key not in ((6,35,36,28,15,27) if which=='R' else (4,24))
    for ob in sc.objects:
        ob.hide_set(False)
        if '无缝背景' in ob.name:ob.hide_render=True
    cam=sc.camera
    sc.cycles.samples=8
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    cam.data.ortho_scale=extent
    if center is None:center= (-.209,-.213,.388) if which=='R' else (.222,-.012,.277)
    cam.location=Vector(center)+Vector(eye)
    cam.rotation_euler=(-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=str(out/(title+'.jpg'))
    bpy.ops.render.render(write_still=True)

def pen_load():
    old=set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=str(root/'library/prop-pen.glb'),merge_vertices=True)
    target=next(o for o in sc.objects if o not in old and o.parent is None)
    return target,[o for o in sc.objects if o not in old and o.type=='MESH']
def fit_pen(target,scale=.155):
    # Local +Z is the tip-to-eraser axis of the imported project pencil.
    direction=Vector((1,.133,0)).normalized()
    orient=Vector((0,0,1)).rotation_difference(direction).to_matrix().to_4x4()
    center=Vector((-.237,-.213351,.411185))
    grip=Vector((-.006,-.002,.388))
    target.matrix_world=Matrix.Translation(center)@orient@Matrix.Scale(scale,4)@Matrix.Translation(-grip)
    bpy.context.view_layer.update()

def measure_grip(rod):
    from mathutils.bvhtree import BVHTree
    dg=bpy.context.evaluated_depsgraph_get()
    trees=[BVHTree.FromObject(o,dg) for o in rod]
    scores={d:[] for d in DIGITS['Right']}
    for j in [6,35,36]:
        obj=pieces[j]
        ob=obj.evaluated_get(dg)
        for v,w in zip(ob.data.vertices,obj.data.vertices):
            b=max(w.groups,key=lambda g:g.weight)
            digit=obj.vertex_groups[b.group].name.split('RightHand')[-1][:-1]
            if digit not in scores:continue
            point=ob.matrix_world@v.co
            hits=[]
            for o,tree in zip(rod,trees):
                local=o.matrix_world.inverted()@point
                nearest,normal,_,d=tree.find_nearest(local)
                hits.append(((o.matrix_world@nearest-point).length*1000,(local-nearest).dot(normal)))
            dist,direction=min(hits)
            scores[digit].append(dist*(1 if direction>=0 else -1))
        poly=[tuple(f.vertices) for f in ob.data.polygons]
        bvh=BVHTree.FromPolygons([ob.matrix_world@v.co for v in ob.data.vertices],poly,all_triangles=True)
        for r in rod:
            test=BVHTree.FromPolygons([r.matrix_world@v.co for v in r.data.vertices],[tuple(f.vertices) for f in r.data.polygons])
            collisions=test.overlap(bvh)
            if collisions:
                from collections import Counter
                def label(face):
                    vv=obj.data.vertices[poly[face][0]]
                    return obj.vertex_groups[max(vv.groups,key=lambda g:g.weight).group].name
                raise AssertionError(('OVERLAP',j,r.name,Counter(label(q[1]) for q in collisions)))
    for key,values in scores.items():
        assert 0 <= min(values) < .8, (key,min(values))
        print('CONTACT',key,round(min(values),3),round(min(abs(q) for q in values),3),sum(v<0 for v in values))

POSITIONS={
 'open':[( -6,-4,-2,-8),(-5,-6,-3,8),(-3,-6,-4,3),(-3,-5,-4,-5),(-2,-6,-6,-12)],
 'curl':[(8,9,6,-8),(35,42,13,1),(36,40,14,0),(37,42,14,0),(40,39,11,-1)],
 'pencil':[(12.76,13.47,8.98,-12.69),(11.77,35.14,15.03,2.95),(27.78,37.75,16.38,1.09),(33.62,39.36,16.05,-.94),(27.90,34.33,13.92,-5.01)],
}
def pose(target,side,name):
    from math import radians
    for key,(m,p,d,s) in zip(DIGITS[side],POSITIONS[name]):
        if side=='Right' and key!='Thumb':s=-s
        for i,angle in enumerate((m,p,d,0)):
            bone=target.pose.bones[f'mixamorig:{side}Hand{key}{i+1}']
            bone.matrix_basis=Matrix.Rotation(radians(s if i==0 else 0),4,'Z')@Matrix.Rotation(radians(angle),4,'X')
    bpy.context.view_layer.update()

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

def test_motion():
    # Independent motion of all digits including middle phalanges.
    def xyz():
        dg=bpy.context.evaluated_depsgraph_get()
        chunks=[]
        for j in [6,35,36,24]:
            ob=pieces[j].evaluated_get(dg)
            v=np.empty(len(ob.data.vertices)*3,dtype=np.float32)
            ob.data.vertices.foreach_get('co',v)
            chunks.append(v.reshape(-1,3))
        return np.vstack(chunks)
    baseline=xyz()
    labels=[]
    for j in [6,35,36,24]:
        ob=pieces[j]
        for v in ob.data.vertices:
            label=ob.vertex_groups[max(v.groups,key=lambda g:g.weight).group].name
            labels.append(label.split(':')[-1])
    for side,items in DIGITS.items():
        for name in items:
            prefix=side+'Hand'+name
            own=np.array([q.startswith(prefix) for q in labels])
            other=np.array(['Hand' in q and q[-1].isdigit() for q in labels])&(~own)
            summary=[]
            for joint in range(1,4):
                b=arm.pose.bones['mixamorig:'+prefix+str(joint)]
                orig=b.matrix_basis.copy()
                b.matrix_basis=Matrix.Rotation(math.radians(20),4,'X')
                bpy.context.view_layer.update()
                d=np.linalg.norm(xyz()-baseline,axis=1)*1000
                assert d[own].max()>2 and d[other].max()<.002,(prefix,joint,d[own].max(),d[other].max())
                summary.append(round(float(d[own].max()),3))
                b.matrix_basis=orig
                bpy.context.view_layer.update()
            print('JOINT',prefix,summary)

def check():
    for side,idx in SIDE.items():
        assert not collect(idx),side+' arm edge loop open'
    test_motion()
    pencil,rod=pen_load()
    fit_pen(pencil)
    pose(arm,'Right','pencil')
    measure_grip(rod)

def export():
    for im in bpy.data.images:
        if im.source=='FILE' and im.size[0] and not im.packed_file:im.pack()
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
    for obj in pieces.values():obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out/'child.glb'),use_selection=True,export_format='GLB',
        export_image_format='AUTO',export_animations=False,export_vertex_color='ACTIVE',
        export_all_vertex_colors=False)
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'child.blend'),compress=True)
    for ob in sc.objects:ob.hide_set(False)
    arm.rotation_euler.z=math.radians(15)
    sc.camera.data.ortho_scale=1.18
    sc.render.resolution_x=650
    sc.render.resolution_y=708
    sc.render.filepath=str(out/'child.png')
    bpy.ops.render.render(write_still=True)
    arm.rotation_euler.z=0
    sc.render.image_settings.file_format='JPEG'
    sc.render.image_settings.quality=94
    # Background for hand details, keeping the studio lighting intact.
    t=sc.world.node_tree
    old=t.nodes.get("Background")
    output=next(n for n in t.nodes if n.type=='OUTPUT_WORLD')
    ray=t.nodes.new('ShaderNodeLightPath')
    card=t.nodes.new('ShaderNodeBackground')
    card.inputs[0].default_value=(.86,.73,.53,1)
    mix=t.nodes.new('ShaderNodeMixShader')
    t.links.new(ray.outputs['Is Camera Ray'],mix.inputs[0])
    t.links.new(old.outputs[0],mix.inputs[1])
    t.links.new(card.outputs[0],mix.inputs[2])
    t.links.new(mix.outputs[0],output.inputs[0])
    for state in ('open','curl'):
        pose(arm,'Right',state)
        pose(arm,'Left',state)
        render('R',(.035,-.44,1),.235,'right-'+state,(-.213,-.20,.399),820,630)
        render('L',(.69,-.80,-.67),.188,'left-'+state,(.214,-.012,.266),820,630)
    pencil,rod=pen_load()
    fit_pen(pencil)
    pose(arm,'Right','pencil')
    measure_grip(rod)
    render('R',(-.65,-.8,.97),.251,'right-pencil',(-.225,-.201,.405),820,630)
    render('R',(.05,-.43,.94),.246,'right-pencil-top',(-.225,-.201,.405),820,630)

def main():
    global root,out
    assert bpy.app.background
    arg=sys.argv[sys.argv.index('--')+1:]
    root=Path(arg[0]).resolve()
    out=Path(arg[1]).resolve()
    out.mkdir(exist_ok=False)
    source=Path(arg[2]).resolve() if len(arg)>2 else root/'library/child.blend'
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    resolve()
    keep={b.name:np.array(b.matrix_local) for b in arm.data.bones if 'Hand' not in b.name or b.name.endswith('Hand')}
    if not arm.data.get('individual_digits'):
        rig_digits()
        for j in (24,6,35,36):build_hand(j,'Left' if j==24 else 'Right')
        arm.data['individual_digits']=True
    bpy.context.view_layer.update()
    drift=max(abs(M-np.array(arm.data.bones[k].matrix_local)).max() for k,M in keep.items())
    print('REST',len(keep),drift)
    assert drift<2e-6
    for side,idx in SIDE.items():assert not collect(idx)
    export()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(out/'child.glb'),merge_vertices=True,bone_heuristic='BLENDER',guess_original_bind_pose=True)
    resolve()
    check()

if __name__=='__main__':
    main()

