"""Initial base models only. Refine the mother and deskmate seams with refine_cast.py before publishing. Pass absolute Tripo folder, temporary folder, then role IDs after --."""
import bpy, math, sys, pathlib
from mathutils import Vector, Matrix
from math import cos,sin,pi,radians
P=pathlib.Path(sys.argv[sys.argv.index('--')+1])
out=pathlib.Path(sys.argv[sys.argv.index('--')+2])
test=sys.argv[-1]=='test'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
import json
def make(role):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.name='一扇窗的雪 · '+json.loads((P/'plan.json').read_text())[role]['title']
    rigged=role in ('mother','deskmate')
    idle=role in ('courier','cyclist','reindeer') and (P/'library'/(role+'.glb')).exists() and b'FeltIdle' in (P/'library'/(role+'.glb')).read_bytes()
    already=role in ('adult','santa','child') or idle
    path=P/'library'/(role+'.glb') if already else P/'raw'/(role+('-rig' if rigged else '')+'.glb')
    bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=True,bone_heuristic='BLENDER')
    arm=next((o for o in sc.objects if o.type=='ARMATURE'),None)
    meshes=[o for o in sc.objects if o.type=='MESH' and (not arm or o.find_armature()==arm)]
    if arm:
        arm.data.display_type='STICK'
        for pb in arm.pose.bones:pb.custom_shape=None
        assert len(arm.pose.bones)==65
    for ob in list(sc.objects):
        if ob not in meshes and ob!=arm:bpy.data.objects.remove(ob,do_unlink=True)
    if not already:
        rot=Matrix.Rotation(radians(-90),4,'Z')
        if arm:
            for pb in arm.pose.bones:pb.matrix_basis=Matrix.Identity(4)
            assert arm.matrix_world==Matrix.Identity(4)
            arm.data.transform(rot)
            arm.name='Mixamo · '+role
        for ob in meshes:
            ob.data.transform(rot@ob.matrix_world)
            ob.rotation_mode='XYZ'
            ob.matrix_world=Matrix.Identity(4)
            ob.name=role
            if arm:assert all(any(g.weight>.0001 for g in v.groups) for v in ob.data.vertices)
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action='DESELECT')
        for ob in meshes+([arm] if arm else []):ob.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(P/'library'/(role+'.glb')),use_selection=True,export_animations=False,export_image_format='AUTO')
    item=arm or meshes[0]
    if idle:
        assert item.data.shape_keys and 'Look' in item.data.shape_keys.key_blocks
        sc.frame_start=1
        sc.frame_end=sc.render.fps*6
        sc.frame_set(1)
    item.rotation_mode='XYZ'
    pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
    print('RESULT',role,len(meshes),[list(i.size) for i in bpy.data.images if i.source=='FILE'],[(round(min(a),3),round(max(a),3)) for a in zip(*pts)],flush=True)
    studio=bpy.data.collections.new('展示摄影棚 · 不参与导出')
    sc.collection.children.link(studio)
    def add(name,data,at,look=None):
     obj=bpy.data.objects.new(name,data);studio.objects.link(obj)
     obj.location=at
     if look is not None: obj.rotation_euler=(Vector(look)-Vector(at)).to_track_quat('-Z','Y').to_euler()
     return obj
    def soft(name,at,size,power,tint,look=(0,0,.53)):
     l=bpy.data.lights.new(name,'AREA')
     l.shape='DISK';l.size=size;l.energy=power;l.color=tint
     return add(name,l,at,look)
    sc.world=bpy.data.worlds.new('柔光');sc.world.color=(.46,.46,.46)
    sc.world.use_nodes=True
    sc.world.node_tree.nodes.get("Background").inputs[0].default_value=(.49,.50,.515,1)
    sc.world.node_tree.nodes.get("Background").inputs[1].default_value=.63
    soft('暖窗',(-1.45,-2.2,2.45),2.65,63,(1,.94,.91))
    soft('天光',(1.85,-2.1,1.3),2.4,48,(.81,.9,1))
    soft('发梢',(0.2,1.04,2.25),1.60,26,(1,.9,.74))
    soft('柔光板',(0,-2.76,.65),2.6,17,(1,.93,.9))
    path=[(-6,-.001),(.7,-.001)]+[(.7+.8*sin(i*pi/64),.799-.8*cos(i*pi/64)) for i in range(1,33)]+[(1.5,4)]
    verts=[(x,y,z) for y,z in path for x in (-10,10)]
    quads=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(path)-1)]
    sweep=bpy.data.meshes.new('纸');sweep.from_pydata(verts,[],quads);sweep.update()
    for p in sweep.polygons:p.use_smooth=True
    paper=bpy.data.materials.new('暖白色无缝纸');paper.diffuse_color=(.86,.725,.56,1)
    paper.use_nodes=True
    bs=paper.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(.88,.76,.605,1)
    bs.inputs['Emission Color'].default_value=(1,.80,.55,1)
    bs.inputs['Emission Strength'].default_value=.26
    bs.inputs['Roughness'].default_value=.83
    sweep.materials.append(paper);ground=add('无缝背景',sweep,(0,0,0))
    cam=add('全身 · 平视',bpy.data.cameras.new('正交相机'),(0,-6,.99),(0,0,.5))
    sc.camera=cam;cam.data.type='ORTHO'
    sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=5 if test else 7;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=2
    sc.render.resolution_percentage=100
    sc.view_settings.view_transform='Khronos PBR Neutral'
    sc.view_settings.exposure=-.18
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    def view(width,height,extent,name):
     sc.render.resolution_x=width;sc.render.resolution_y=height;cam.data.ortho_scale=extent
     sc.render.filepath=str((out if test else P)/(name+'.png'))
    def render():bpy.ops.render.render(write_still=True)
    for ob in studio.objects:ob.hide_set(True)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=item
    item.select_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.overlay.show_floor=False
                space.overlay.show_axis_x=False
                space.overlay.show_axis_y=False
                space.overlay.show_cursor=False
                space.overlay.show_relationship_lines=False
                space.shading.type='SOLID'
                space.shading.color_type='TEXTURE'
                space.shading.light='STUDIO'
                space.region_3d.view_distance=1.54
                space.region_3d.view_location=(0,0,.5)
                space.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
                space.region_3d.view_perspective='ORTHO'
    sc.render.filepath='//portrait.png'
    bpy.context.preferences.filepaths.save_version=0
    if not already or idle:
        for im in bpy.data.images:
            if im.source=='FILE' and im.size[0] and not im.packed_file:im.pack()
        bpy.ops.wm.save_as_mainfile(filepath=str(P/'library'/(role+'.blend')),compress=True)
    for ob in studio.objects:ob.hide_set(False)
    if role in ['cyclist','reindeer','courier']:item.rotation_euler.z=radians(-43 if role!='cyclist' else -51)
    else:item.rotation_euler.z=radians(12)
    view(610,610,1.25 if role in ['cyclist','reindeer'] else 1.17,'library/'+role)
    sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=93
    sc.render.filepath=str(P/'library'/(role+'.jpg'))
    render()
for key in sys.argv[sys.argv.index('--')+3:]:
    make(key)
