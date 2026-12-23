"""Render the four additional cast sheets from the same production meshes."""
import bpy
import sys
from pathlib import Path
from math import pi
from mathutils import Vector

src,dst=map(Path,sys.argv[sys.argv.index('--')+1:])
dst.mkdir(parents=True,exist_ok=True)
for n,name in [(34,'Edit_Deskmate'),(35,'Edit_Reindeer'),(36,'Edit_Courier'),(37,'Down the street')]:
    bpy.ops.wm.open_mainfile(filepath=str(src/f'{n}.blend'),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    root=scene.objects[name]
    root.location.x=-3.167
    for i in (1,2):
        angle=bpy.data.objects.new('Turntable',None)
        scene.collection.objects.link(angle)
        angle.location.x=(i-1)*3.167
        angle.rotation_euler.z=i*pi/2
        for ob in root.children_recursive:
            if ob.type not in ('MESH','LIGHT'):continue
            item=ob.copy()
            scene.collection.objects.link(item)
            item.parent=angle
            item.matrix_basis=root.matrix_world.inverted()@ob.matrix_world
            item.matrix_parent_inverse.identity()
    # Match the side elevation on the rider as well.
    if n in (35,37):root.rotation_euler.z=0
    cam=scene.camera
    cam.location=(0,-12,2.436)
    cam.rotation_euler=(Vector((0,0,1.882))-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=9.864;cam.data.dof.use_dof=False
    scene.render.resolution_x=1440
    scene.render.resolution_y=702
    scene.render.filepath=str(dst/f'cast-{n}.jpg')
    scene.cycles.samples=10
    bpy.ops.render.render(write_still=True)
