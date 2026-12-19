"""Import the exact review GLB and pack a portable Blender file at 24 fps."""
import bpy
import sys
from pathlib import Path
from math import radians

sys.path.insert(0,str(Path(__file__).resolve().parent))
from open_assets import ROOT
from hilltop import STEM, BEATS, STAND, EYE, PITCH, FOV, END
from os import environ

folder = Path(environ.get('RUJUAN_OUT',ROOT/'build'))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 24
scene.frame_start = 0
scene.frame_end = END*24
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'
assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(folder/(STEM+'.glb')))
armature = next(o for o in scene.objects if o.type=='ARMATURE' and '虎啸_下颌' in o.pose.bones)
assert bpy.data.objects.get('山君') or '山君' in armature.pose.bones
world = bpy.data.worlds.new('夜色')
world.color = (.057,.092,.153)
scene.world = world
from mathutils import Vector
for name,direction,color,energy in [('月光',(9,18,13),(.31,.59,1.),2.32),
                                    ('天光',(-2,-8,5),(.23,.41,1.),.58)]:
    light = bpy.data.lights.new(name,'SUN')
    light.color = color
    light.energy = energy
    lamp = bpy.data.objects.new(name,light)
    scene.collection.objects.link(lamp)
    lamp.rotation_euler = (-Vector(direction)).to_track_quat('-Z','Y').to_euler()
cam = bpy.data.cameras.new('袁傪视点')
cam.sensor_fit = 'VERTICAL'
cam.angle_y = radians(FOV)
cam.clip_end = 220
eye = bpy.data.objects.new('袁傪视点',cam)
scene.collection.objects.link(eye)
eye.location = (EYE[0],-EYE[2],EYE[1])
eye.rotation_euler = (radians(90+PITCH),0,0)
scene.camera = eye
for t,action,label,_ in BEATS:
    scene.timeline_markers.new('丘上' if t==0 else label,frame=round(t*24))
scene.frame_set(round((STAND+.6)*24))
assert armature.pose.bones['虎啸_下颌'].matrix_basis.to_quaternion().angle > .4
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(folder/(STEM+'.blend')),compress=True)
