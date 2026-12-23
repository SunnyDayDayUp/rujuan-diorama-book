"""Rebuild the original two-page fixture into an EMPTY directory, never over a manuscript.
blender -b --factory-startup --python-exit-code 1 -P stories/paper-boat/make_sample.py -- /tmp/boat
"""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'pipeline'))
from paper import Batch, stock
from reader_binding import board

out = Path(sys.argv[-1])
out.mkdir(parents=True, exist_ok=False)
(out/'media').mkdir()


def store(path):
    name = 'media/' + sha256(path.read_bytes()).hexdigest() + path.suffix
    path.rename(out/name)
    return name


def spread(n):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end, scene.render.fps = 1, 241, 24
    stock_mat = stock()
    # Pigment is visible on both sides of each cutout.
    stock_mat.use_backface_culling = False
    b = Batch('River')
    board(b, (0,0,-1.3), (50,32,1.5), '18463f')
    for sign in [-1, 1]:
        board(b, (12.45*sign,0,-.56), (24.6,31,.96), 'ecd39e')
        board(b, (12.4*sign,0,0), (23.8,30,.14), '31536b' if n else '4e8786')
    for layer, tint in enumerate(['7faba0','407975','1c4b55']):
        for i in range(5):
            x, y = i*9-18+2*math.sin(i+layer), 14-layer*3.2
            h = 6+2*math.sin(8*i+layer+n)+6-layer*3
            b.face([(x-6,y,.1),(x+6,y,.1),(x+2,y,h*.74),(x,y,h),(x-1.8,y,h*.93)],tint)
            b.face([(x-1.8,y-.01,h*.93),(x,y-.01,h),(x+2,y-.01,h*.74),(x+1,y-.01,h*.8)],'edd8ad')
    x=12 if n else -11
    b.face([(x+3.6*math.cos(i*.1),12,13+3.6*math.sin(i*.1)) for i in range(63)],'fff2b3' if n else 'ff9659')
    for i in range(43):
        y=(i*7%21)-13+i*.12
        x=(i*13%42)-21
        board(b,(x,y,.11),(1.2+i%4,.11,.05),'f7d593' if i%3 else '95c8b7')
    for x in (-19,19):
        for j in range(8):
            y=-9+(j*3)%14
            a=x+(j*5)%7-3
            b.rod([(a,y,.1),(a+.4,y,2+j*.44),(a+1.4,y,3+j*.57)],[.11,.065,.02],'c09954')
            b.rod([(a+1.4,y,3+j*.57),(a+1.9,y,4+j*.57)],[.25,.07],'ffe2aa')
    if n:
        for i in range(4):
            x=-14+i*4
            board(b,(x,6,1.4),(3.4,3,2.8),'dfb079')
            b.face([(x-2,4.3,2.7),(x+2,4.3,2.7),(x,4.3,4.5)],'b53e26')
            board(b,(x,4.4,1.55),(1,.32,1.1),'fff19a')
    b.bake(stock_mat)
    boat = Batch('Folded letter')
    for s in (-1,1):
        boat.face([(-4,0,2),(0,1.5*s,1.2),(4,0,2),(2,0,.15),(-2,0,.15)],'f7d5a1' if s<0 else 'e3ae65')
        boat.face([(-2.2,0,1),(0,0,4.55),(2.2,0,1)],'f5edca')
    boat.face([(0,-.04,1),(0,-.04,4.55),(2.2,-.04,1)],'d87547')
    ob=boat.bake(stock_mat)
    for i in range(41):
        t=i/40
        ob.location=((.095 if n else -.095)+.065*math.sin(2*math.pi*t),-.035,.002+.003*math.sin(8*math.pi*t))
        ob.rotation_euler.y=.065*math.sin(8*math.pi*t)
        for prop in ['location','rotation_euler']:
            ob.keyframe_insert(data_path=prop,frame=1+6*i)
    glb=out/'page.glb'
    bpy.ops.export_scene.gltf(filepath=str(glb), export_format='GLB', export_vertex_color='ACTIVE',
                              export_yup=True, export_animation_mode='SCENE')
    scene.frame_set(1)
    bpy.ops.object.camera_add(location=(.08,-.72,.44))
    camera=scene.camera=bpy.context.object
    camera.rotation_euler=(Vector((0,0,.04))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type='ORTHO'
    camera.data.ortho_scale=.60
    scene.world=bpy.data.worlds.new('Twilight')
    scene.world.color=(.12,.17,.19)
    bpy.ops.object.light_add(type='AREA',location=(-.25,-.36,.65))
    light=bpy.context.object
    light.data.energy=11
    light.data.size=.45
    light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler()
    scene.render.engine='CYCLES'
    scene.cycles.samples=6
    scene.render.resolution_x,scene.render.resolution_y=880,550
    scene.render.resolution_percentage=100
    scene.render.filepath=str(out/'page.png')
    bpy.ops.render.render(write_still=True)
    return dict(image=store(out/'page.png'), model=store(glb), approved=True)


pages=[]
assets={}
for i,(pid,title,text,setting) in enumerate([
        ('launch','放舟','我把晚霞折成小船，放进河里。','落日下，纸舟在芦苇间轻轻起伏。'),
        ('home','抵岸','等它靠岸，外婆的窗子就亮了。','月亮升起，对岸亮起四盏灯。')]):
    pages.append(dict(id=pid,title=title,text=text,voice='旁白｜'+text,seconds=10,
                      scene=setting,sound='',panorama='',note=''))
    assets[pid+'-mini']=spread(i)
style='青绿纸雕，暖金色水纹，折纸小船随波轻摇。'
ref=assets['launch-mini']['image']
book=dict(title='纸舟',edition='两页测试版',source='原创短篇 · 多书流程验证',style=style,
          pages=pages,checked=[p['id'] for p in pages],assets=assets,approved=True,
          samples={'ref-paper':dict(image=ref,title='青绿纸雕')},
          artChoice=dict(key='ref-paper',image=ref,brief=style))
(out/'book.json').write_text(json.dumps(book,ensure_ascii=False,indent=2)+'\n')
