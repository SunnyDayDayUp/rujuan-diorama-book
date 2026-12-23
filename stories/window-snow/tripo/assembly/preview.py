"""Render a low-noise reference camera sample from the actual assembled GLB."""
import argparse
from pathlib import Path
import sys
import bpy
from mathutils import Vector, Matrix

BASE=Path(__file__).resolve().parent.parent
parser=argparse.ArgumentParser()
parser.add_argument('output',type=Path)
parser.add_argument('keys',nargs='+')
parser.add_argument('--library',type=Path,default=BASE/'library')
parser.add_argument('--frame',type=int)
parser.add_argument('--width',type=int,default=640)
parser.add_argument('--samples',type=int,default=3)
parser.add_argument('--skip-fresh',action='store_true')
parser.add_argument('--orbit',action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
args.output.mkdir(parents=True,exist_ok=True)


def soft(sc,p,where,size,power,color=(1,.85,.68)):
    d=bpy.data.lights.new('Softbox','AREA')
    d.shape='DISK'
    d.size=size
    d.energy=power
    d.color=color
    o=bpy.data.objects.new('Area',d)
    sc.collection.objects.link(o)
    o.location=p
    o.rotation_euler=(Vector(where)-Vector(p)).to_track_quat('-Z','Y').to_euler()


def preview(key):
    model = args.library/(key+'.glb')
    path = args.output/(key+('-side' if args.orbit else '')+'.jpg')
    if args.skip_fresh and path.exists() and path.stat().st_mtime_ns>=max(
            model.stat().st_mtime_ns,Path(__file__).stat().st_mtime_ns):
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(model),merge_vertices=False)
    cam=next(o for o in sc.objects if o.type=='CAMERA' and o.name==('Camera.001' if key=='p05b5' else 'Camera'))
    sc.camera=cam
    if args.frame is not None:
        sc.frame_set(args.frame)
    city=key in ('p01b','p06a','p05a')
    night=key.startswith('p05') or key in ('p06a','p06b1','p06b3')
    sc.world=bpy.data.worlds.new('Sky')
    sc.world.color=(.21,.26,.4) if night else (.67,.68,.72)
    if city:
        soft(sc,(-3,-4,6),(-1,0,1),5,540 if night else 1120, (.68,.77,1) if night else (1,.91,.84))
        soft(sc,(4,-2,5),(2,0,1),4,390 if night else 710)
        soft(sc,(2,5,9),(1,9,1),7,630 if night else 750,(.44,.69,1))
        if key=='p05a':
            soft(sc,(3,.01,1.42),(2,-1,.21),1.5,146,(1,.54,.22))
            soft(sc,(3.3,1,2.54),(3,-1,1.7),2,95,(1,.52,.24))
    else:
        eye=cam.matrix_world.translation
        look=cam.matrix_world.to_quaternion()@Vector((0,0,-1))
        near=eye+look*1.5
        soft(sc,near+Vector((-1,.01,1.6)),eye+look*5,4,230)
        soft(sc,near+Vector((1.3,.01,1.1)),eye+look*5,3,115,(.67,.76,1))
        soft(sc,(.1,-.68,4),(.5,.7,1.4),4,174)
    if args.orbit:
        target=cam.matrix_world@Vector((0,0,-(15 if city else 6)))
        cam.matrix_world=Matrix.Translation(target)@Matrix.Rotation(.24,4,'Z')@Matrix.Translation(-target)@cam.matrix_world
    sc.render.engine='CYCLES'
    sc.cycles.samples=args.samples
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=2
    sc.cycles.diffuse_bounces=1
    sc.render.resolution_x=args.width
    sc.render.resolution_y=round(args.width/1.6)
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='JPEG'
    sc.render.image_settings.quality=93
    sc.view_settings.view_transform='Khronos PBR Neutral'
    sc.view_settings.exposure=-.32
    sc.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)


keys = sorted(p.stem for p in args.library.glob('p[0-9]*.glb')) if args.keys==['all'] else args.keys
for key in keys:
    preview(key)
