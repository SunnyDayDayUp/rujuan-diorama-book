"""Build the shared PICO bookshelf lock. Run in background Blender with factory settings."""
from pathlib import Path
import bpy
from math import cos, sin, pi

bpy.ops.wm.read_factory_settings(use_empty=True)
destination = Path(__file__).resolve().parents[1]/'pico/app/src/main/assets/shelf-lock.glb'


def grey(name, value, metal=0.12):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    surface=m.node_tree.nodes.get('Principled BSDF')
    surface.inputs['Base Color'].default_value=(value,value,value,1)
    surface.inputs['Roughness'].default_value=.49
    surface.inputs['Metallic'].default_value=metal
    return m


def finish(name, mat, radius=0):
    ob=bpy.context.object
    ob.name=name
    ob.data.materials.append(mat)
    if radius:
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        bevel=ob.modifiers.new('Rounded edges','BEVEL')
        bevel.segments=4
        bevel.width=radius
        bevel.harden_normals=True
        bpy.ops.object.modifier_apply(modifier=bevel.name)


def body(name,mat,width,depth,height,y,z,bevel):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,y,z))
    bpy.context.object.dimensions=(width,depth,height)
    finish(name,mat,bevel)


rim=grey('Graphite',.073)
silver=grey('Pewter',.46,.26)
light=grey('Brushed nickel',.62,.22)
ink=grey('Recess',.014,0)
# Author in millimetres, Y toward the back of the shelf, Z up.
body('Dark rim',rim,42,11,31,0,-9,4.2)
body('Grey lock',silver,39,10,28,-2.2,-9,3.5)
body('Key slot',ink,4.4,1.3,8,-7.2,-12.6,.48)
bpy.ops.mesh.primitive_cylinder_add(vertices=28,radius=4.3,depth=1.3,
    rotation=(pi/2,0,0),location=(0,-7.2,-6.7))
finish('Keyhole',ink,.25)
# Continuous shackle with a clear opening above the lock body.
curve=bpy.data.curves.new('Shackle','CURVE')
curve.dimensions='3D'
curve.bevel_depth=3.35
curve.bevel_resolution=3
points=[(11.9,0,0)]+[(11.9*cos(i*pi/24),0,11+11.9*sin(i*pi/24)) for i in range(25)]+[(-11.9,0,0)]
spline=curve.splines.new('POLY')
spline.points.add(len(points)-1)
for point,xyz in zip(spline.points,points):
    point.co=(*xyz,1)
hook=bpy.data.objects.new('Silver shackle',curve)
bpy.context.collection.objects.link(hook)
hook.data.materials.append(light)
bpy.ops.object.select_all(action='DESELECT')
hook.select_set(True)
bpy.context.view_layer.objects.active=hook
bpy.ops.object.convert(target='MESH')
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.join()
ob=bpy.context.object
ob.name='ShelfLock'
ob.scale=(.001,)*3
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bpy.ops.export_scene.gltf(filepath=str(destination),export_format='GLB',export_animations=False,export_yup=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(destination))
size=bpy.context.scene.objects['ShelfLock'].dimensions
assert .041 < size.x < .043 and .048 < size.z < .051, tuple(size)
print('Lock (metres)',tuple(size))
