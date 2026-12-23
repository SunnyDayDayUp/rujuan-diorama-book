"""Blender proof views of exported GLBs, never the source scene or a painted plane."""
from pathlib import Path
import sys
import math
import argparse

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
LIB=HERE.parent/'library'
RAW=HERE.parent/'raw'
PAPER=set('letter paper exercise wish invitation openmail card contract seal postmark curledwish clip crayons key track book desk pencilcase letters'.split())
PALE=PAPER | set('rack_beard rack_wig rack_glasses cloud snow cutout mist wind fire mirror flurry goldenpath'.split())


def render(key,source,dest,opts):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    sc=bpy.context.scene
    parts=[o for o in sc.objects if o.type=='MESH']
    if not parts:raise ValueError(source)
    bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(p) for o in parts for p in o.bound_box]
    lo=Vector(min(p[i] for p in pts) for i in range(3))
    hi=Vector(max(p[i] for p in pts) for i in range(3))
    center=(hi+lo)*.5
    r=max(hi-lo)
    camera=bpy.data.cameras.new('样品镜头')
    camera.type='ORTHO'
    camera.clip_start=.00001
    camera.clip_end=max(500.,100*r)
    cam=bpy.data.objects.new('Camera',camera)
    sc.collection.objects.link(cam)
    sc.camera=cam
    delta=(.9,-3,1.16)
    if key in PAPER:delta=(.18,-1.22,3.4)
    if key in ('card','contract','wish','postmark','letter'):delta=(.06,-.38,3.8)
    if key in ('glove','stool','lamp','sofa','lodge','chair','ladder'):delta=(1.65,-3,1.16)
    if key in ('cloud','rack_wig','snow','cutout','mist','frame','house','mirror','rack_glasses'):delta=(.62,-3,.72)
    if key in ('treeline','goldenpath','roadster'):delta=(3,-1.7,1.54)
    if opts.raw or opts.side=='right':delta=(3,-.15,.84)
    if opts.side=='back':delta=(.05,.36,-3.1) if key in PAPER else (-1.23,3,.86)
    if opts.side=='straight':delta=(0,-3,.71)
    if opts.side=='above':delta=(.05,-.11,3)
    delta=Vector(delta)
    cam.location=center+delta*r
    cam.rotation_euler=(-delta).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    # Use the actual vertices for fit; rotated bounding boxes overestimate height.
    inv=cam.matrix_world.inverted()
    import numpy as np
    uv=[]
    for ob in parts:
        m=np.array(inv@ob.matrix_world)
        points=np.empty(len(ob.data.vertices)*3,dtype=np.float32)
        ob.data.vertices.foreach_get('co',points)
        uv.append(points.reshape(-1,3)@m[:2,:3].T+m[:2,3])
    uv=np.vstack(uv)
    low,high=uv.min(0),uv.max(0)
    cx,cy=(low+high)/2
    cam.location+=cam.rotation_euler.to_matrix()@Vector((cx,cy,0))
    width,height=opts.width,int(opts.width*.75)
    camera.ortho_scale=max(high[0]-low[0],(high[1]-low[1])*width/height)*1.18
    def area(d,power,color):
        loc=Vector(d)
        data=bpy.data.lights.new('柔光','AREA')
        data.shape='DISK'
        data.energy=power*r*r
        data.size=1.91*r
        data.color=color
        ob=bpy.data.objects.new('柔光',data)
        sc.collection.objects.link(ob)
        ob.location=center+loc*r
        ob.rotation_euler=(-loc).to_track_quat('-Z','Y').to_euler()
    area((-1.43,-1.87,2.63),94,(1,.91,.79))
    area((1.93,-1,.95),43,(.79,.90,1))
    area((-.21,1.05,1.79),46,(1,.8,.62))
    dark=key in PALE
    if not opts.side=='back' or key not in PAPER:
        bpy.ops.mesh.primitive_plane_add(size=200*r,location=(center.x,center.y,lo.z-.005*r))
        m=bpy.data.materials.new('样品纸')
        m.diffuse_color=(.054,.143,.158,1) if dark else (.71,.583,.423,1)
        m.use_nodes=True
        shader=m.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value=m.diffuse_color
        shader.inputs['Roughness'].default_value=.91
        bpy.context.object.data.materials.append(m)
    else:
        area((0,-1,-2.3),65,(1,.96,.94))
    sc.world=bpy.data.worlds.new('天光')
    sc.world.color=(.48,.475,.46)
    sc.render.engine='CYCLES'
    sc.cycles.device='CPU'
    sc.cycles.samples=opts.samples
    sc.cycles.max_bounces=4
    sc.cycles.use_denoising=True
    sc.render.threads_mode='FIXED'
    sc.render.threads=2
    sc.view_settings.view_transform='Khronos PBR Neutral'
    sc.view_settings.exposure=-.38
    sc.render.resolution_x=width
    sc.render.resolution_y=height
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='JPEG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.quality=94
    sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)
    print('VIEW',key,dest.name,flush=True)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('keys',nargs='*')
    ap.add_argument('--raw',action='store_true')
    ap.add_argument('--side',default='front',choices=['front','right','back','straight','above'])
    ap.add_argument('--width',default=640,type=int)
    ap.add_argument('--samples',default=6,type=int)
    opts=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    folder=RAW if opts.raw else LIB
    paths=[folder/('prop-'+key.removeprefix('prop-')+'.glb') for key in opts.keys] or sorted(folder.glob('prop-*.glb'))
    for path in paths:
        if opts.raw or opts.side!='front':
            dest=HERE/('raw-' if opts.raw else 'check-')
            dest=dest.parent/(dest.name+path.stem+'-'+opts.side+'.jpg')
        else:dest=path.with_suffix('.jpg')
        render(path.stem[5:],path,dest,opts)


if __name__=='__main__':main()
