"""Make the three hinged reader parts and the open leaves in centimetres.
Run in Blender. The hinge, book height, board thickness and front (+Z in GLB)
match pipeline/reader_binding.py and the PICO bookshelf.
"""
from pathlib import Path
import random, sys, math
import bpy
from math import pi,tau,sin,cos
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'pipeline'))
import reader_binding as rb
from paper import stock, Batch
from reader_binding import board, circle, trim

pine='123b33'
jade='196459'
night='102838'
gold='d8a75b'
lemon='ffdf99'
ivory='f9e4bb'
cream='fff5df'
scarlet='ab2c31'
out=Path(sys.argv[-1])
out.mkdir(exist_ok=True,parents=True)

def start(name):
    global b
    bpy.ops.wm.read_factory_settings(use_empty=True)
    b=Batch(name)

def frame(cx,cy,w,h,z,line,col):
    x,y=w/2,h/2
    trim(b,[(cx+i*x,cy+j*y,z) for i,j in ((-1,-1),(-1,1),(1,1),(1,-1),(-1,-1))],line,col)

def disc(x,y,r,z,col,n=24):
    b.face(circle(x,y,r,z,n)[:-1],col)

def star(x,y,z,size,c=lemon):
    b.face([(x+r*sin(a),y+r*cos(a),z) for j in reversed(range(10))
            for a,r in [(pi*j/5+.09,size*(.424 if j%2 else .76 if j==8 else 1))]],c)

def flake(x,y,z,size,c=cream):
    for j in range(6):
        a=tau*j/6
        def p(i,k=0):return x+size*(i*sin(a)+k*cos(a)),y+size*(i*cos(a)-k*sin(a)),z
        b.rod([p(0),p(.97)],[.045*size,.023*size],c)
        for h in (.43,.66):
            for d in (-1,1):b.rod([p(h),p(h+.18,d*.17)],[.039*size,.021*size],c)

def text(msg,x,y,z,size,c,space=1.04,vertical=False,flip=False):
    font=bpy.data.fonts.get('Song')
    if not font:
        font=bpy.data.fonts.load(rb.font);font.name='Song'
    mat=bpy.data.materials.new('Hot foil')
    mat.diffuse_color=(*rb.tone(c),1)
    mat.metallic=.32;mat.roughness=.42
    mat.use_nodes=True
    bsdf=mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value=(*rb.tone(c),1)
    bsdf.inputs['Metallic'].default_value=.16 if c==scarlet else .31
    bsdf.inputs['Roughness'].default_value=.45
    for j,glyph in enumerate(msg):
        data=bpy.data.curves.new('Type','FONT')
        data.body=glyph;data.font=font;data.size=size*.01;data.align_x=data.align_y='CENTER'
        data.extrude=.00023;data.bevel_depth=.000055;data.resolution_u=4
        obj=bpy.data.objects.new('Foil '+glyph,data)
        bpy.context.collection.objects.link(obj)
        data.materials.append(mat)
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True)
        bpy.ops.object.convert(target='MESH')
        obj=bpy.context.active_object
        bpy.context.view_layer.update()
        off=size*space*(j-(len(msg)-1)/2)
        obj.location=((x+(-1 if flip else 1)*(0 if vertical else off))*.01,(y-(off if vertical else 0))*.01,z*.01)
        if flip:obj.rotation_euler.y=pi
        bpy.ops.object.select_all(action='DESELECT')

def panel(front):
    sign=1 if front else -1
    start('cover' if front else 'back')
    board(b,(12.5,0,sign*2.24),(25,32,.52),pine,.24)
    for j in range(11):
        board(b,(12.39,0,sign*(j+.5)*.18),(23.84-(j%3)*.052,30.96,.18),('ecdbba','cfb28c','f8e5b9')[j%3],.064)
    board(b,(.56,0,sign*1.165),(1.12,31.96,2.33),'0e2926',.39)
    for x in (.54,1.23):board(b,(x,0,sign*2.526),(.125,31.54,.071),gold if x<1 else jade)
    for w,line,c in [(22.1,.071,gold),(21.56,.033,lemon)]:
        frame(13,0,w,w+7.55,2.535*sign,line,c)
    for d in (-1,1):
        for x in (2.92,23.08):star(x,13.95*d,2.557*sign,.33)
    if not front:
        flake(13,2.04,-2.612,3.06,gold)
        for size in (3.57,3.69):trim(b,circle(13,2.04,size,-2.57),.039,gold)
        text('收到了',13,-3.85,-2.58,1.41,ivory,1.1,flip=True)
        text('入卷',13,-12.47,-2.58,.92,gold,1.19,flip=True)
        return
    text('一扇窗的雪',13,10.85,2.62,3.63,lemon,.982)
    text('圣诞特别篇',13,7.78,2.61,1.05,ivory,1.42)
    for x in (6.74,19.26):board(b,(x,7.78,2.55),(3.84,.064,.042),gold)
    # A tiny landscape behind the mullions, with a single illuminated window.
    board(b,(13,-2.18,2.59),(16.86,14.9,.17),gold)
    board(b,(13,-2.18,2.71),(16.52,14.55,.17),jade)
    board(b,(13,-2.18,2.81),(15.27,13.26,.14),night)
    disc(16.67,1.66,1.38,2.91,lemon,56)
    rng=random.Random(1225)
    for i in range(105):
        x,y=rng.uniform(5.6,20.4),rng.uniform(-6.68,4.2)
        disc(x,y,rng.uniform(.022,.10),2.934,'d9e8eb',9)
    for j in range(6):
        x=6.94+2.46*j
        z=2.97
        h=[3.81,4.91,3.13,3.814,5.27,4.63][j]
        board(b,(x,-8.3+h/2,z),(2.36,h,.065),('375663','243e53','3c6371')[j%3])
        for i in range(3):
            for d in (-1,1):
                if rng.random()>.33:
                    board(b,(x+.54*d,h-9.16-i*1.12,z+.056),(.47,.715,.048),lemon if j==4 else 'b88c54')
        board(b,(x,-8.3+h,z+.078),(2.42,.166,.08),cream,.038)
    for x in (5.61,13,20.39):board(b,(x,-2.18,3.114),(.41,13.69,.234),jade)
    for y in (-8.78,-.492,4.26):board(b,(13,y,3.137),(15.32,.389,.248),jade)
    board(b,(13,-9.305,3.12),(17.58,.782,.667),'10534b')
    board(b,(13,-8.978,3.481),(17.444,.306,.161),cream)
    flake(9.55,1.165,3.384,2.236)
    flake(17.477,-3.28,3.34,1.288)
    for j in range(46):
        a=j*.3192
        disc(5.23+j*.346,-8.89+.127*sin(a*4),.145+.08*sin(a*7)**2,3.59,cream,12)
    text('入卷',13,-12.333,2.638,1.077,gold,1.28)
    # Red wool passes through the tag. Keep a wide margin at the hinge.
    pts=[(1.18+23.658*i/52,-6.29-.74*sin(pi*i/52),3.752) for i in range(53)]
    b.rod(pts,[.104]*len(pts),scarlet,10,edge='e26946')
    for d in (-1,1):
        pts=[(17.32+d*1.48*sin(t/2),-6.93+.47*sin(t)+.17*sin(t/2),3.938) for t in [tau*i/28 for i in range(29)]]
        b.rod(pts,[.098]*len(pts),scarlet,9)
    board(b,(16.1,-8.421,3.877),(8.52,1.938,.135),ivory,.08)
    text('下雪的时候再拆',16.1,-8.435,4.006,1.088,scarlet,1.057)
    star(17.32,-6.91,4.07,.473)

def spine():
    start('spine')
    board(b,(0,0,0),(5.18,32,.8),pine,.39)
    for x in (-2.17,2.17):board(b,(x,0,.439),(.087,31.39,.054),gold)
    for y in (-14.77,-14.42,14.42,14.77):board(b,(0,y,.452),(4.4,.111,.072),gold)
    flake(0,11.157,.524,1.466)
    star(0,-9.059,.509,.667)
    text('一扇窗的雪',0,1.019,.544,2.55,lemon,1.189,True)
    text('入卷',0,-12.328,.548,1.1,ivory,1.18)

def leaves():
    start('Leaves')
    board(b,(0,0,-1.93),(50,32,.54),pine,.22)
    for side in (-1,1):
        x=side*12.32
        for i in range(8):
            board(b,(x,0,-1.58+i*.196),(24.21-.067*(i%2),30.99,.196),
                  ('ead0a6','b49360','efd9ac')[i%3],.092)
        board(b,(x,0,-.029),(24.19,30.94,.119),ivory,.048)
        frame(x,0,23.29,30.08,.035,.048,gold)
        frame(x,0,22.99,29.82,.039,.032,gold)
    for y in (-13,-7,0,7,13):
        b.rod([(-.61,y,.082),(0,y,.143),(.61,y,.082)],[.046]*3,'a56141')
    # A scalloped forest and stars set into the forward margins.
    for s in (-1,1):
        for j in range(4):
            x=s*(22.67-1.93*j)
            y=-13.95+.19*(j%2)
            h=(3.73,2.53,3.01,1.77)[j]
            for k in range(3):
                w=1.164-.201*k
                b.face([(x-w,y+.23*k*h,.062),(x+w,y+.23*k*h,.062),(x,y+(.54+.231*k)*h,.062)],
                       ('2c6459','487f6d','679886')[k])
            star(x,y+h+.201,.08,.247,gold)
        for j in range(5):star(s*(6.461+j*1.775),-12.67+.439*sin(1.6*j),.072,.247 if j%2 else .163,gold)
    board(b,(0,-4.781,.073),(1.139,21.451,.081),scarlet,.034)
    board(b,(0,-12.596,.164),(6.136,2.414,.192),pine,.089)
    frame(0,-12.596,5.827,2.133,.279,.054,gold)
    for x in (-2.194,2.194):star(x,-12.596,.308,.334)
    
for task in ['cover','spine','back','leaves']:
    if task=='leaves':leaves()
    elif task=='spine':spine()
    else:panel(task=='cover')
    mat=stock()
    mat.use_backface_culling=False
    b.bake(mat)
    if task=='cover':
        b=Batch('Rising frost')
        flake(0,0,0,1.23)
        crystal=b.bake(mat)
        scene=bpy.context.scene
        scene.render.fps=12
        scene.frame_start=0
        scene.frame_end=120
        for tick in range(121):
            u=tick/120
            crystal.location=(.129+.016*sin(2*pi*u),-.062+.124*u,.043)
            crystal.rotation_euler.z=pi*1.17*u
            crystal.scale=(min(1,.001+u*7,.001+(1-u)*7),)*3
            for field in ('location','rotation_euler','scale'):
                crystal.keyframe_insert(data_path=field,frame=tick)
        scene.frame_set(0)
    bpy.ops.export_scene.gltf(filepath=str(out/(task+'.glb')),export_format='GLB',export_vertex_color='ACTIVE',
                              export_yup=True, export_animations=task=='cover',export_cameras=False,export_lights=False)

