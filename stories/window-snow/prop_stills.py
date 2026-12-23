"""Render book prop thumbnails from named groups in authored Blender scenes."""
import sys
from pathlib import Path
from mathutils import Vector
import bpy

dest=Path(sys.argv[sys.argv.index('--')+1])
dest.mkdir(parents=True,exist_ok=True)
shots={0:'Bow Book Cup Stocking',1:'Ladder Light Cat Mailbox Plant Bike House',
       2:'Pen Letter Frame Eraser',4:'Computer Carton Meal Key',5:'Cloud Letters Train',
       6:'Fire Plate Wind Paper',7:'Snow',9:'Stool',10:'Glove',
       24:'Mirror Rack_hat Rack_beard Rack_glasses Rack_gloves Rack_coat Rack_pants Rack_boots Rack_wig'}
root=Path(__file__).resolve().parent
sources=root/'source'
if '--spreads' in sys.argv:
    sys.path.insert(0,str(root))
    from spread_index import stills
    shots=stills()
    sources=Path(sys.argv[sys.argv.index('--spreads')+1])
for shot,names in shots.items():
    path=sources/f'{shot:02}.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.world.color=(.32,.27,.22)
    for ob in list(scene.objects):ob.hide_render=True
    cam=scene.camera
    cam.data.type='ORTHO'
    cam.data.dof.use_dof=False
    cam.data.clip_start=.0005
    cam.data.clip_end=500
    scene.render.resolution_x,scene.render.resolution_y=480,360
    scene.cycles.samples=6
    lamps=[]
    for delta,power,color in [((-1,-1.7,1.9),110,(1,.82,.67)),((1.6,-1,.7),49,(.84,.9,1)),((.5,1.2,2),87,(1,.9,.74))]:
        data=bpy.data.lights.new('Studio','AREA')
        data.color=color
        ob=bpy.data.objects.new('Studio',data)
        scene.collection.objects.link(ob)
        lamps.append((ob,Vector(delta),power))
    bpy.ops.mesh.primitive_plane_add()
    plane=bpy.context.object
    bg=bpy.data.materials.new('Paper')
    bg.use_nodes=True
    plane.data.materials.append(bg)
    for key in names.split():
        root=scene.objects['Edit_'+key]
        pale=key in ('Cutout','Flurry','Mist','Exercise','Wish','CurledWish','Contract','Card','OpenMail','Invitation','Snow','Cloud','Paper','Rack_beard','Rack_wig','Letter','Letters','Mirror','Rack_glasses')
        bg.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.042,.11,.149,1) if pale else (.62,.524,.421,1)
        scene.cycles.samples=16 if pale else 8
        parts=[o for o in root.children_recursive if o.type=='MESH']
        points=[o.matrix_world@Vector(p) for o in parts for p in o.bound_box]
        lo=Vector(min(p[i] for p in points) for i in range(3))
        hi=Vector(max(p[i] for p in points) for i in range(3))
        center=(lo+hi)*.5
        r=max(hi-lo)
        for o in parts:o.hide_render=False
        plane.location=(center.x,center.y,lo.z-.008*r)
        plane.scale=(30*r,30*r,1)
        cam.location=center+Vector((.61,-3,.43) if key=='Rack_wig' else (.85,-3,1.14))*r
        if key in ('Card','Exercise','CurledWish','Wish','Seal','Invitation','Postmark','OpenMail','Crayons','Track'):
            cam.location=center+Vector((.18,-1.56,3))*r
        if key in ('Lamp','GlobeLamp','Chair','Cyclist','BluePen','SteelDoor','Clip','Bell','SockWish','Lodge','Sofa','Desk'):
            cam.location=center+Vector((1.34,-3,1.37))*r
        cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=1.76*r if key in ('Card','Contract','Lamp','Chair','Desk','BluePen','Clip','Bell','SteelDoor','GlobeLamp','SockWish','Exercise','Mirror','House','Stool','Meal','Ladder','Rack_pants') else 1.57*r
        for ob,delta,power in lamps:
            ob.location=center+delta*r
            ob.rotation_euler=(-delta).to_track_quat('-Z','Y').to_euler()
            ob.data.energy=power*r*r*(.67 if pale else .85)
            ob.data.size=1.54*r
        scene.render.filepath=str(dest/(key+'.jpg'))
        bpy.ops.render.render(write_still=True)
        for o in parts:o.hide_render=True

