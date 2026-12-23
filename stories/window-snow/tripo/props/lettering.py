"""Regenerate the vector inscriptions on macOS with Blender 5."""
from pathlib import Path
import json
import bpy
import numpy as np

base=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
font_path=next(Path('/System/Library/AssetsV2').glob('com_apple_MobileAsset_Font*/*/AssetData/Hannotate.ttc'),
               Path('/System/Library/Fonts/Supplemental/Songti.ttc'))
font=bpy.data.fonts.load(str(font_path))
lines=json.loads((base/'inscriptions.json').read_text())
pieces={}
for i,line in enumerate(lines):
    curve=bpy.data.curves.new('Lettering','FONT')
    curve.font=font
    curve.body=line
    curve.size=1.
    curve.resolution_u=4
    ob=bpy.data.objects.new('Ink',curve)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me=ob.to_mesh()
    me.calc_loop_triangles()
    co=np.array([v.co.xy for v in me.vertices])
    faces=np.array([p.vertices for p in me.loop_triangles])
    co[:,0]-=co[:,0].min()
    co[:,1]-=co[:,1].min()
    co/=np.max(co[:,1])
    pieces['p'+str(i)]=co.round(6).astype(np.float32)
    pieces['t'+str(i)]=faces.astype(np.uint16)
    print(i,line,len(co))
    ob.to_mesh_clear()
    bpy.data.objects.remove(ob,do_unlink=True)
np.savez_compressed(base/'ink.npz',**pieces)

