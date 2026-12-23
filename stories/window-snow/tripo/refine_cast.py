"""Repair the sleeve and mitten seams of the two small Tripo rigs.

Run in tripo/ with Blender 5.3 and a new output directory.
    blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 2 -P refine_cast.py -- . test-rig

The cast's original 4K atlases and rigs come from raw/. Existing scenes in
library/ supply their lighting only. Each result has a single skinned mesh.
The original mittens rotate with each Hand bone. The extra PNGs show the raised sleeve on both sides.
"""
import bpy,sys,math
import numpy as np
from mathutils import Vector, Matrix
from math import radians
from pathlib import Path
root = Path(sys.argv[sys.argv.index('--')+1]).resolve()
out = Path(sys.argv[sys.argv.index('--')+2]).resolve()
out.mkdir(exist_ok=False)
def turn(arm,b,ax,degrees):
    p=arm.pose.bones['mixamorig:'+b]
    p.matrix=Matrix.Translation(p.head)@Matrix.Rotation(radians(degrees),4,ax)@Matrix.Translation(-p.head)@p.matrix
    bpy.context.view_layer.update()

def scene(role):
    bpy.ops.wm.open_mainfile(filepath=str(root/'library'/(role+'.blend')),load_ui=False)
    sc=bpy.context.scene
    arm=next(o for o in sc.objects if o.type=='ARMATURE')
    ob=next(o for o in sc.objects if o.type=='MESH' and o.find_armature()==arm)
    # Reuse the library's camera and lighting, then start with the untouched Tripo rig.
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.objects.remove(arm,do_unlink=True)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.import_scene.gltf(filepath=str(root/'raw'/(role+'-rig.glb')),merge_vertices=True,bone_heuristic='BLENDER')
    arm=next(o for o in sc.objects if o.type=='ARMATURE')
    ob=next(o for o in sc.objects if o.type=='MESH' and o.find_armature()==arm)
    assert len(arm.data.bones)==65 and arm.matrix_world==Matrix.Identity(4)
    arm.data.display_type='STICK'
    for pb in arm.pose.bones:
        pb.custom_shape=None
        pb.matrix_basis=Matrix.Identity(4)
    for o in list(sc.objects):
        if o!=ob and o.name.startswith('Icosphere'):
            bpy.data.objects.remove(o,do_unlink=True)
    rot=Matrix.Rotation(radians(-90),4,'Z')
    arm.data.transform(rot)
    arm.name='Mixamo · '+role
    arm.rotation_mode='XYZ'
    ob.data.transform(rot@ob.matrix_world)
    ob.rotation_mode='XYZ'
    ob.matrix_world=Matrix.Identity(4)
    ob.name=role
    bpy.context.view_layer.update()
    return sc,arm,ob

def divide(role, points, faces, rgb):
    x,y,z=(points[faces].mean(1)*1000).T
    if role=="mother":
        cut=np.interp(z,[268,284,304,330,367,438,474,495,510],[251,173,151,148,144,138,131,155,224])
        cut+=.083*(y+35)+.00055*(y+35)**2
        score=np.abs(x)-cut
        skin=rgb[:,1]>.451*rgb[:,0]
        score=np.where((z<334)&(np.abs(x)>123)&(z>272),np.where(skin|((np.abs(x)>181)&(z>283)),30.,-30.),score)
    else:
        cut=np.interp(z,[194,215,241,257,286,340,410,470,513],[235,195,188,186,176,169,164,153,225])
        cut+=.294*(y+47)+.0014*(y+47)**2
        score=np.abs(x)-cut
        skin=rgb[:,2]>.177*rgb[:,0]
        score=np.where((z<269)&(np.abs(x)>146),np.where(skin|((np.abs(x)>197)&(z>254)),30.,-30.),score)
    score=np.minimum(np.minimum(score,521-z),z-195)
    labels=(score>0)
    incident=np.bincount(faces.ravel(),minlength=len(points))
    for _ in range(5):
        k=np.bincount(faces[labels].ravel(),minlength=len(points))
        prop=(k/np.maximum(incident,1))[faces].mean(1)
        labels=prop+.09*np.clip(score/11,-1,1)>.50
    # Resolve isolated flecks and ambiguous cuts at coarse vertices.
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

def dome(path,sign,is_arm,flat=False):
    """Regularize a non-planar seam with a harmonic disk and a soft convex flank."""
    boundary=np.array([q for q,k in path])
    distances=np.linalg.norm(np.roll(boundary,-1,axis=0)-boundary,axis=1)
    fractions=np.r_[0,np.cumsum(distances)[:-1]]/distances.sum()
    phases=2*math.pi*fractions
    arc=(distances+np.roll(distances,1))*.5
    big=len(path)>70
    direction=sign*(-1 if is_arm else 1)
    lift=(.036 if is_arm else .019)*direction
    if len(path)<10:lift*=.08
    if flat:lift=0.
    surface=list(boundary)
    uv_plane=[(math.cos(a),math.sin(a)) for a in phases]
    faces=[]
    n=max(1,int(round(distances.sum()/(.050 if flat else .081))))
    prev=phases
    for step in range(1,n):
        r=1.-step/n
        count=max(6,int(round(distances.sum()*r/(.0075 if flat else .0105))))
        angles=np.arange(count)*2*math.pi/count
        kernel=arc[None,:]/(1+r*r-2*r*np.cos(angles[:,None]-phases[None,:]))
        xyz=(kernel/kernel.sum(1,keepdims=True))@boundary
        xyz[:,0]+=lift*(1-r*r)
        start=len(surface)-len(prev)
        faces.extend(tuple(start+i for i in tri) for tri in lintriangles(prev,angles))
        surface.extend(xyz)
        uv_plane.extend((r*math.cos(a),r*math.sin(a)) for a in angles)
        prev=angles
    tip=len(surface)
    end=np.average(boundary,axis=0,weights=arc)
    end[0]+=lift
    surface.append(end)
    uv_plane.append((0.,0.))
    start=tip-len(prev)
    faces.extend((start+i,start+(i+1)%len(prev),tip) for i in range(len(prev)))
    if is_arm:faces=[q[::-1] for q in faces]
    return surface,uv_plane,faces


def finish_panels(role, points, sleeve, normals, faces, tex, first):
    mother=role=='mother'
    def trunk(y,z):
        if mother:
            t=curve(.312,.517,z)
            r=.167-.038*t+.008*curve(.309,.268,z)
            d=.156-.034*t
            oy=.037
            relative=abs((y+oy)/d)
            return r*max(.07,1-relative**2.06)**(1/2.12)
        t=curve(.382,.542,z)
        low=1-curve(.202,.259,z)
        r=.183-.026*t-.049*low
        d=.136-.018*t-.028*low
        relative=abs((y+.012)/d)
        return r*max(.07,1-relative**2.13)**(1/2.25)
    # Even the old folds and finger imprints out before projecting to the new side.
    f=np.array(faces,dtype=np.int32)
    p=np.array(points)
    neighbors=f[:,[1,2,0]].ravel()
    rows=f.ravel()
    counts=np.maximum(1,np.bincount(rows,minlength=len(p)))[:,None]
    x,y,z=p.T
    arm_mask=np.zeros(len(p),dtype=bool)
    arm_mask[list(sleeve)]=True
    allowed=(abs(x)>.111)&(abs(y+.030)<.092)&(z>(.276 if mother else .206))&(z<.467)&(~arm_mask)
    ratio=np.zeros(len(p))
    ratio[allowed]=.65
    ratio[(np.arange(len(p))>=first)&arm_mask]=.11
    ratio[(abs(x)<(.172 if mother else .19))&arm_mask]=.18
    ratio*=np.clip((.454-z)/.048,0,1)
    ratio=ratio[:,None]
    for rep in range(26):
        avg=np.column_stack([np.bincount(rows,p[neighbors,j],minlength=len(p)) for j in range(3)])/counts
        p+=ratio*(avg-p)
    # Round off the residual narrow strip beneath each mitten.
    x,y,z=p.T
    low,high=(.318,.354) if mother else (.245,.282)
    hand_side=np.abs(x)
    near=np.clip((high-z)/(high-low),0,1)
    at_wrist=np.minimum(1,np.maximum(0,(.205-hand_side)/.025))*near
    at_wrist[~arm_mask]=0
    y0=-.042 if mother else -.071
    d=np.sqrt(((y-y0)/(.057 if mother else .046))**2+((z-(.319 if mother else .262))/.059)**2)
    radius=(.19 if mother else .216)-.041*np.sqrt(np.maximum(.14,1-d*d))
    p[:,0]+=np.sign(x)*np.clip(radius-hand_side,0,.023)*at_wrist
    upper=np.clip((z-.379)/.078,0,1)
    p[:,0]-=np.sign(x)*.003*upper*arm_mask
    p[:,2]+=.003*upper*arm_mask
    points[:]=list(p)
    mapped={}
    for i,(x,y,z) in enumerate(points):
        if i in sleeve:continue
        side=1 if x>0 else -1
        if mother:
            influence=curve(.261,.284,z)*(1-curve(.396,.451,z))*curve(.089,.131,abs(x))
            influence*=1-curve(.071,.107,abs(y+.035))
        else:
            influence=curve(.184,.210,z)*(1-curve(.393,.455,z))*curve(.108,.139,abs(x))
            influence*=1-curve(.070,.094,abs(y+.034))
        if influence<.0001:continue
        correction=trunk(y,z)
        new_x=x+influence*(side*correction-x)
        points[i]=(new_x,y,z)
        ny=(trunk(y-.0005,z)-trunk(y+.0005,z))*1000
        nz=(trunk(y,z-.0005)-trunk(y,z+.0005))*1000
        mapped[i]=(influence,Vector((side,ny,nz)).normalized())
    for k,tri in enumerate(faces):
        if not any(i in mapped for i in tri):continue
        a,b,c=tri
        x,y,z=[sum(p)/3 for p in zip(points[a],points[b],points[c])]
        for j,i in enumerate(tri):
            li=3*k+j
            if not (i in mapped):continue
            rate,d=mapped[i]
            normals[li]=tuple(Vector(normals[li]).lerp(d,rate).normalized())

def panel_mask(role,points,faces,sleeve):
    x,y,z=(points[faces].mean(1)*1000).T
    if role=='mother':
        target=(z>280)&(z<452)&(y>-129)&(y<60)&(abs(x)>99)
    else:
        target=(z>209)&(z<449)&(y>-117)&(y<64)&(abs(x)>116)
    eligible=~sleeve[faces[:,0]]
    labels=eligible&target
    incident=np.bincount(faces.ravel(),minlength=len(points))
    for _ in range(5):
        k=np.bincount(faces[labels].ravel(),minlength=len(points))
        prop=(k/np.maximum(incident,1))[faces].mean(1)
        labels=prop>.50
    # Resolve isolated flecks and ambiguous cuts at coarse vertices.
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


def replace_panels(role,points,sleeve,normals,faces,tex,first):
    """Retopologize the old thumb impressions as two fresh, coherent UV islands."""
    p=np.array(points)
    arm_mask=np.zeros(len(p),dtype=bool)
    arm_mask[list(sleeve)]=True
    f=np.array(faces)
    removed=panel_mask(role,p,f,arm_mask)
    assert not np.any(arm_mask[f[removed]])
    borders=boundary(f[removed])
    print('BORDERS',role,[len(b) for b in borders],flush=True)
    assert len(borders)==2
    kept=np.flatnonzero(~removed)
    face_count=len(kept)
    faces=[tuple(f[k]) for k in kept]
    tex=[tex[int(k)*3+i] for k in kept for i in range(3)]
    normals=[normals[int(k)*3+i] for k in kept for i in range(3)]
    cleanup=set()
    for path in borders:
        sign=1 if p[path[0],0]>0 else -1
        center=p[path].copy()
        for _ in range(6):
            center=.48*center+.26*(np.roll(center,1,0)+np.roll(center,-1,0))
        for i,q in zip(path,center):
            points[i]=tuple(q)
        edge=[(q,0) for q in center]
        surf,chart,tri=dome(edge,sign,False,flat=True)
        ids=list(path)
        for i in range(len(path),len(surf)):
            x,y,z=surf[i]
            if role=='mother':
                t=curve(.312,.517,z)
                radius=.167-.038*t+.008*curve(.309,.268,z)
                depth=.156-.034*t
                target=radius*max(.07,1-abs((y+.037)/depth)**2.06)**(1/2.12)
            else:
                t=curve(.382,.542,z)
                low=1-curve(.197,.258,z)
                radius=.182-.026*t-.073*low
                depth=.136-.018*t-.028*low
                target=radius*max(.07,1-abs((y+.012)/depth)**2.13)**(1/2.25)
            influence=1-curve(.61,1.,math.hypot(*chart[i]))
            ids.append(len(points))
            points.append((x+influence*(sign*target-x),y,z))
        cleanup.update(ids)
        for fi in tri:
            t=tuple(ids[i] for i in fi)
            faces.append(t)
            for i in t:
                _,y,z=points[i]
                def mirror(q,r):
                    return r-abs((q+r)%(4*r)-2*r)
                a=y+.026+.37*(z-.357)+.006*math.sin(37*z+33*y)
                b=(z-.35)-.37*(y+.021)+.006*math.cos(43*y-15*z)
                if role=='mother':
                    tx,ty=103+mirror(862*a,26),974+mirror(857*b,28)
                else:
                    tx,ty=462+mirror(826*a,29),572+mirror(808*b,29)
                tex.append((tx/1024,ty/1024))
                normals.append((sign,0.,0.))
    # Smooth the attachment across two additional rings. Keep the original front relief.
    fa=np.array(faces)
    p=np.array(points)
    region=np.zeros(len(p))
    exposed=set(cleanup)
    for k in range(3):
        rim={i for tri in faces if any(v in exposed for v in tri) for i in tri}-exposed
        region[list(rim)]=(.48,.34,.18)[k]
        exposed.update(rim)
    region[list(cleanup)]=.32
    cleanup=exposed
    rows=fa.ravel()
    neighbors=fa[:,[1,2,0]].ravel()
    count=np.maximum(1,np.bincount(rows,minlength=len(p)))[:,None]
    for _ in range(5 if role=='mother' else 0):
        avg=np.column_stack([np.bincount(rows,p[neighbors,k],minlength=len(p)) for k in range(3)])/count
        p+=region[:,None]*(avg-p)
    if role=='deskmate':
        # Knit hem follows the rounded waist. Ease over the first three border rings.
        for i in cleanup:
            x,y,z=p[i]
            if z>.31 or z<.175:continue
            u=curve(.175,.205,z)*(1-curve(.245,.291,z))*curve(.079,.129,abs(x))
            target=.180-.078*(1-curve(.18,.245,z))
            xfit=target*math.sqrt(max(.11,1-((y+.013)/(.142-.027*(1-curve(.18,.246,z))))**2))
            p[i,0]=x+u*(math.copysign(xfit,x)-x)
    points[:]=list(p)
    indices=sorted(set(i for tri in faces for i in tri))
    compact={i:k for k,i in enumerate(indices)}
    points=[points[k] for k in indices]
    faces=[tuple(compact[i] for i in tri) for tri in faces]
    sleeve={compact[i] for i in sleeve if i in compact}
    cleanup={compact[i] for i in cleanup}
    assert not boundary(faces)
    xyz=np.array(points)
    aa,bb,cc=xyz[np.array(faces[face_count:])].transpose(1,0,2)
    orientation=np.cross(bb-aa,cc-aa)[:,0]*aa[:,0]
    assert np.all(orientation>0),role
    print('INVERTED',role,int((orientation<=0).sum()),len(orientation))
    return points,faces,tex,normals,sleeve,cleanup

def remesh(role, ob):
    old=ob.data
    source=np.array([tuple(v.co) for v in old.vertices])
    idx=np.empty(len(old.loops),dtype=np.int32)
    old.loops.foreach_get("vertex_index",idx)
    faces=idx.reshape((-1,3))
    assert not boundary(faces)
    uv=np.empty((len(old.loops),2),dtype=np.float32)
    old.uv_layers.active.data.foreach_get("uv",uv.ravel())
    im=next(i for i in bpy.data.images if i.source=="FILE")
    w,h=im.size
    assert w==h==4096
    raw=np.empty((h,w,4),dtype=np.float32)
    im.pixels.foreach_get(raw.ravel())
    rgb=raw[((uv[:,1]*h)%h).astype(int),((uv[:,0]*w)%w).astype(int),:3]
    arms=divide(role, source, faces, rgb.reshape((-1,3,3)).mean(1))
    del raw
    arm_idx=set(faces[arms].ravel())
    body_idx=set(faces[~arms].ravel())
    paths=boundary(faces[arms])
    print('LOOPS',role,[len(p) for p in paths])
    assert len(paths)==2 and all(len(path)>71 for path in paths)
    # The torso and the mitts retain matching positions at rest but do not share deforming vertices.
    points=list(source)
    split={j:len(points)+i for i,j in enumerate(sorted(arm_idx & body_idx))}
    points.extend(source[sorted(split)])
    new_faces=[tuple(split.get(j,j) for j in f) if arm else tuple(f) for arm,f in zip(arms, faces)]
    sleeve=(arm_idx-body_idx)|set(split.values())
    normals=[tuple(n.vector) for n in old.corner_normals]
    tex=list(uv)
    for path in paths:
        sign=1 if source[path[0],0]>0 else -1
        ring=[(source[j],0) for j in path]
        for is_arm in (False,True):
            pos,chart,tri=dome(ring,sign,is_arm)
            mapping=[split[j] if is_arm else j for j in path]
            for q in pos[len(path):]:
                if is_arm:sleeve.add(len(points))
                mapping.append(len(points))
                points.append(q)
            for a,b,c in tri:
                new_faces.append(tuple(mapping[j] for j in (a,b,c)))
                z=(pos[a][2]+pos[b][2]+pos[c][2])/3
                if role=='mother':
                    u,v,r=(781,323,17) if is_arm and z<.344 else (103,974,34)
                else:
                    u,v,r=(935,237,16) if is_arm and z<.278 else (462,572,30)
                tex.extend(((u+chart[j][0]*r)/1024,(v+chart[j][1]*r)/1024) for j in (a,b,c))
    assert not boundary(new_faces)
    m=bpy.data.meshes.new(role)
    m.from_pydata(points,[],new_faces)
    m.materials.append(old.materials[0])
    for p in m.polygons:p.use_smooth=True
    m.update()
    normals.extend(tuple(n.vector) for n in m.corner_normals[len(normals):])
    finish_panels(role, points, sleeve, normals, new_faces, tex, len(source))
    points,new_faces,tex,normals,sleeve,cleanup=replace_panels(role,points,sleeve,normals,new_faces,tex,len(source))
    m.clear_geometry()
    m.from_pydata(points,[],new_faces)
    for p in m.polygons:p.use_smooth=True
    m.update()
    tex_layer=m.uv_layers.new(name='UVMap')
    tex_layer.data.foreach_set('uv',np.array(tex,dtype=np.float32).ravel())
    m.update()
    for li,q in enumerate(m.corner_normals):
        if m.loops[li].vertex_index in cleanup or m.loops[li].vertex_index in sleeve:
            normals[li]=tuple(q.vector)
    m.normals_split_custom_set(normals)
    ob.data=m
    bpy.data.meshes.remove(old)
    return sleeve

def curve(lo,hi,x):
    t=min(1.,max(0., (x-lo)/(hi-lo)))
    return t*t*(3-2*t)

def skin(role,arm,ob,sleeve):
    ob.vertex_groups.clear()
    groups={b.name.split(':')[-1]:ob.vertex_groups.new(name=b.name) for b in arm.data.bones}
    mother=role=='mother'
    for q in ob.data.vertices:
        x,y,z=q.co
        side='Left' if x>.0019 else 'Right'
        if q.index in sleeve:
            shoulder=curve(.445,.508,z)
            elbow=1-curve(.375,.446,z) if mother else 1-curve(.347,.425,z)
            wrist=1-curve(.318,.37,z) if mother else 1-curve(.25,.319,z)
            weights={side+'Shoulder':shoulder,side+'Arm':(1-shoulder)*(1-elbow),
                     side+'ForeArm':elbow*(1-wrist),side+'Hand':elbow*wrist}
        elif z<(.269 if mother else .218):
            hip=curve(.167,.256,z) if mother else curve(.158,.217,z)
            hip=max(hip,(1-curve(.006,.047,abs(x-.002)))*curve(.132,.195,z))
            knee=1-curve(.09,.17,z) if mother else 1-curve(.083,.158,z)
            shoe=1-curve(.051,.088,z) if mother else 1-curve(.047,.076,z)
            toe=1-curve(-.115,-.067,y)
            weights={'Hips':hip,side+'UpLeg':(1-hip)*(1-knee),side+'Leg':(1-hip)*knee*(1-shoe),
                     side+'Foot':(1-hip)*knee*shoe*(1-toe),side+'ToeBase':(1-hip)*knee*shoe*toe}
        else:
            spine=[('Head',.564,.638),('Neck',.515,.593),('Spine2',.415,.503),
                   ('Spine1',.331,.423),('Spine',.275,.351)] if mother else [
                   ('Head',.512,.594),('Neck',.458,.527),('Spine2',.372,.457),
                   ('Spine1',.269,.382),('Spine',.226,.278)]
            weights={}
            remain=1.
            for bone,lo,hi in spine:
                weights[bone]=remain*curve(lo,hi,z)
                remain-=weights[bone]
            weights['Hips']=remain
        active=sorted(((w,b) for b,w in weights.items() if w>.0001),reverse=True)[:4]
        total=sum(w for w,b in active)
        for w,b in active:groups[b].add([q.index],w/total,'REPLACE')

def side_detail(sc,arm,role):
    cam=sc.camera
    for ob in sc.objects:ob.hide_set(False)
    turn(arm,'LeftArm','Y',-55)
    turn(arm,'RightArm','Y',55)
    sc.cycles.samples=4
    sc.render.resolution_x,sc.render.resolution_y=690,565
    cam.data.ortho_scale=.404
    for side,name in [(-1,'R'),(1,'L')]:
        eye=Vector((.88*side,-.74,.03))
        cam.location=Vector((.105*side,-.033,.35))+eye
        cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=str(out/(role+name+'.png'))
        bpy.ops.render.render(write_still=True)

def publish(role,sc,arm,ob):
    for im in bpy.data.images:
        if im.source=='FILE' and im.size[0]>0 and not im.packed_file:im.pack()
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
    ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out/(role+'.glb')),use_selection=True,export_format='GLB',
                              export_animations=False,export_image_format='AUTO')
    ob.select_set(False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(role+'.blend')),compress=True)
    for obj in sc.objects:obj.hide_set(False)
    arm.rotation_euler.z=radians(12)
    sc.render.resolution_x=sc.render.resolution_y=610
    sc.camera.data.ortho_scale=1.17
    sc.render.image_settings.file_format='JPEG'
    sc.render.image_settings.quality=93
    sc.render.filepath=str(out/(role+'.jpg'))
    bpy.ops.render.render(write_still=True)
    arm.rotation_euler.z=0
    sc.render.image_settings.file_format='PNG'

def main():
    assert bpy.app.background
    for role in ('mother','deskmate'):
        sc,arm,ob=scene(role)
        sleeve=remesh(role,ob)
        skin(role,arm,ob,sleeve)
        bpy.context.view_layer.update()
        publish(role,sc,arm,ob)
        arm.rotation_euler.z=0
        sc.render.image_settings.file_format='PNG'
        side_detail(sc,arm,role)

if __name__=='__main__':
    main()
