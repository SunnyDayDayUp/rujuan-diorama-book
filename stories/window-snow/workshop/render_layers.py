"""Cycles proof sheets for the exported models. Run with Blender in background."""
import bpy
from pathlib import Path
from math import radians, tan
from mathutils import Vector, Matrix
import sys, os

here=Path(__file__).resolve().parent
out=Path(os.getenv('WORKSHOP_OUT',str(here/'proofs')))
out.mkdir(exist_ok=True)
# Horizontal framing for the director's stills. The wearable has its own field of view.
shots={'shell':(84,.01),'furniture':(83,.0),'village':(78,.036),
       'desk':(73,-.071),'mix':(73,-.025),'sky':(81,.113),
       'mirror':(75,-.02),'dressed':(75,-.02),'star':(50,-.03),
       'rear':(93,.0),'side':(88,.0),'wide':(107,.0),'ring':(90,.06)}

def coord(x,y,z):return Vector((x,-z,y))
def lamp(pos,power,radius,color=(1,.49,.21),sun=False):
    bpy.ops.object.light_add(type='SUN' if sun else 'POINT',location=coord(*pos))
    o=bpy.context.object
    o.data.energy=power
    o.data.color=color
    if sun:
        o.data.angle=radius
        o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler()
    else:o.data.shadow_soft_size=radius

def read(name,scale=1,dy=0,right=False,hidden=()):
    bpy.ops.import_scene.gltf(filepath=str(here/'assets'/(name+'.glb')))
    for ob in bpy.context.selected_objects:
        if ob.parent is None:
            ob.matrix_world=Matrix.Translation((0,-.40 if right else 0,dy))@Matrix.Rotation(radians(-90 if right else 0),4,'Z')@Matrix.Scale(scale,4)@ob.matrix_world
        if ob.name.startswith(hidden):ob.hide_render=True
        if name=='clouds':
            ob.visible_shadow=False
            ob.visible_diffuse=False

def frame(shot,edit=False):
    fov,pitch=shots[shot]
    if not edit:bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.cycles.samples=int(os.getenv('SAMPLES','6'))
    sc.cycles.max_bounces=4
    sc.cycles.use_denoising=True
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.render.resolution_x=int(os.getenv('WIDTH','960'))
    sc.render.resolution_y=sc.render.resolution_x*9//16
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='JPEG'
    sc.render.image_settings.quality=94
    sc.world=bpy.data.worlds.new('Arctic')
    sc.world.color=(.085,.165,.375)
    outdoor=shot in ('village','ring')
    read('clouds')
    if shot!='shell':read('village_ring',1 if outdoor else 1.88,0 if outdoor else -.36)
    lamp((-1,3,1),1.62,.23,(.60,.74,1.),True)
    lamp((1,1,-1),1.45,.62,(.54,.71,1.),True)
    if outdoor:
        if shot=='village':
            read('village')
            lamp((1.31,-.36,-3.172),48,.21)
            lamp((1.45,.45,-3.39),38,.21)
            lamp((-.91,.23,-2.42),58,.47,(1,.68,.43))
            lamp((-.64,.75,-3.96),43,.27)
            lamp((-1.55,-.54,-2.56),6,.09)
    else:
        read('room')
        if shot!='shell':
            read('furniture')
            read('workbench')
        if shot not in ('star','shell','furniture'):
            read('mirror',right=True,hidden=('WS_base_','WS_rack_') if shot=='dressed' else ('WS_wear_',))
        if shot in ('desk','mix','sky','wide','side','star'):
            read('desk' if shot in ('wide','side') else shot,right=shot=='star',hidden=('WS_drops','WS_ice'))
        lamp((-.615,.315,-1.76),43,.14)
        for s in (-1,1):
            lamp((s*1.41,.81,-2.9),26,.13)
            for z in (-1.863,-3.517):lamp((s*1.307,.04,z),7,.07)
            lamp((s*1.10,.32,2.),42,.24)
        lamp((0,.83,.48),95,.49)
        lamp((0,.093,-2.755),36,.74,(.18,.48,1))
        lamp((-2.45,.75,-.034),57,.37,(.32,.51,1))
        lamp((-1.09,.15,2.217),38,.33)
        lamp((1.32,.61,.07),68,.41,(1,.67,.42))
        lamp((1.36,-.27,-.17),15,.32)
        lamp((2.37,.55,.23),12,.32)
        if shot=='mix':lamp((.553,.055,-1.444),.73,.057)
        if shot=='sky':lamp((0,.96,-2.79),56,.42,(.35,.67,1))
    bpy.ops.object.camera_add()
    cam=sc.camera=bpy.context.object
    if shot in ('mirror','dressed','star'):cam.location.y=-.40
    cam.data.clip_end=140
    cam.data.clip_start=.022
    cam.data.lens=18/tan(radians(fov*.5))
    aim={'mirror':(1,0),'dressed':(1,0),'star':(1,.008),'rear':(-.12,-1),'wide':(.73,1),'side':(-1,.3)}.get(shot,(0,1))
    cam.rotation_euler=Vector((aim[0],aim[1],pitch)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=str(out/(shot+'.jpg'))
    if not edit:bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    for name in (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else shots):
        frame(name)
