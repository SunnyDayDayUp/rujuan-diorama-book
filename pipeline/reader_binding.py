"""Build the reader's shelf and two hinged halves in the same paper stock as the spreads.
Run with the pipeline's Blender Python. Dimensions in cm, hinge along the left edge.
"""
from math import cos, sin, tau
from pathlib import Path
import os, sys
import bpy
sys.path.insert(0, str(Path(__file__).resolve().parent))
from paper import Batch, stock, tone

out = Path(__file__).resolve().parents[1] / 'pico/app/src/main/assets'
book_title = '一扇窗的雪'
if __name__ == '__main__' and '--' in sys.argv:
    dest, book_title, pigment = sys.argv[sys.argv.index('--')+1:]
    out = Path(dest)
out.mkdir(parents=True, exist_ok=True)
font = os.environ.get('RUJUAN_SONG', '/System/Library/Fonts/Supplemental/Songti.ttc')
navy, gold, pale = '142c48', 'd2a467', 'ffe5ad'
walnut, edge, smoke = '743e2e', 'ab6746', '392431'


def board(b, center, size, c, r=.18):
    x,y,z = center
    w,d,h = (a/2 for a in size)
    r = min(r, w, d, h)
    def ring(k, height):
        return [(x+a*(w-r)+k*cos(tau*(i+j/4)/4),
                 y+f*(d-r)+k*sin(tau*(i+j/4)/4), z+height)
                for i,(a,f) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]) for j in range(5)]
    rings = [ring(.34*r,-h),ring(r,-h+.66*r),ring(r,h-.66*r),ring(.34*r,h)]
    b.face(rings[0][::-1],tone(c,.76))
    for lo,hi,k in zip(rings,rings[1:],[.7,.91,1.18]):
        b.strip(hi+[hi[0]],lo+[lo[0]],tone(c,k))
    b.face(rings[-1],c)


def circle(x,y,r,z,n=72):
    return [(x+r*cos(tau*i/n),y+r*sin(tau*i/n),z) for i in range(n+1)]


def trim(b, pts, width=.065, color=gold):
    b.ribbon(pts, [width]*len(pts), color, (0,0,1))


def export(b):
    b.bake(stock())
    bpy.ops.export_scene.gltf(filepath=str(out/(b.name+'.glb')), export_format='GLB',
        export_vertex_color='ACTIVE', export_yup=True, export_animations=False, export_cameras=False, export_lights=False)


def shelf():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    b = Batch('cabinet')
    # Local origin is the centre of the book. Open bays flank a moon gate.
    for sign in (-1,1):
        x = 37*sign
        board(b,(x,0,0),(2.4,35,13),walnut,.42)
        board(b,(x,0,6.55),(.27,34,.15),gold)
        for y in (-15,15):
            board(b,(x,y,6.6),(2.5,1.55,.3),gold)
            b.face(circle(x,y,.34,6.77,16)[:-1],smoke)
        # Inset fretwork panels, open to the room behind.
        for a in (19.5,34):
            board(b,(a*sign,0,-5.6),(.88,35,1.2),walnut)
        for y in (-11,11):
            board(b,(26.7*sign,y,-5.6),(14,.82,1.2),walnut)
            for a in (23,30.5):
                board(b,(a*sign,y*1.3,-5.6),(.76,6.3,1),walnut)
        for w,c in [(6,edge),(4.8,gold)]:
            pts=[(sign*(26.75+dx*w),dy*w,-5.64) for dx,dy in [(1,0),(0,1),(-1,0),(0,-1),(1,0)]]
            b.rod(pts,[.38 if w==6 else .12]*5,c)
        board(b,(26.75*sign,0,-5.6),(14,.66,.9),walnut)
        board(b,(26.75*sign,0,-5.6),(.66,22,.9),walnut)
        board(b,(x,-18.8,0),(4,1.8,11),smoke)
        board(b,(x,-19.65,0),(4.4,.35,11.3),gold)
        board(b,(x,19.96,0),(7,1.1,15.9),walnut)
    for y in (-16.9,18.3):
        board(b,(0,y,0),(80,1.8,15),walnut,.44)
        board(b,(0,y,7.5),(78,.17,.14),gold)
        board(b,(0,y+(.96 if y>0 else -.96),0),(82,.5,16),edge)
    for r,width,c in [(17.5,.73,walnut),(16.6,.14,gold),(18.5,.21,edge)]:
        b.rod(circle(0,.6,r,-5.8),[width]*73,c,10)
    export(b)


def title(spine=False):
    face = bpy.data.fonts.load(font)
    mat = bpy.data.materials.new('Moon gold')
    mat.diffuse_color = (*tone('ffe7ad'),1)
    spacing = min(.045 if spine else .062, (.138 if spine else .20)/len(book_title))
    for i,letter in enumerate(book_title):
        shape = bpy.data.curves.new(letter,'FONT')
        shape.font,shape.body = face,letter
        shape.align_x,shape.align_y = 'CENTER','CENTER'
        shape.size,shape.extrude,shape.resolution_u = min(.037 if spine else .062, spacing),.00036,6
        shape.materials.append(mat)
        ob = bpy.data.objects.new(letter,shape)
        bpy.context.collection.objects.link(ob)
        y = (len(book_title)/2 - .5 - i)*spacing
        ob.location = (0,.003+y,.0046) if spine else (.130,.016+y,.026)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.convert(target="MESH")
        bpy.ops.object.select_all(action="DESELECT")
        ob = bpy.context.active_object
        # Centre each glyph by its visible ink, independent of font metrics.
        bpy.context.view_layer.update()
        for axis in (0,1):
            a=[p[axis] for p in ob.bound_box]
            ob.location[axis] -= (min(a)+max(a))/2


def binding(front):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    b=Batch('cover' if front else 'back')
    s=1 if front else -1
    board(b,(12.5,0,2.24*s),(25,32,.52),navy,.25)
    for i in range(11):
        board(b,(12.32,0,s*(i+.5)*.18),(23.96-(i%3)*.05,30.94,.18),
              ('e0c8a4','b49977','f2dcba')[i%3],.065)
    board(b,(.5,0,s*1.17),(1.12,31.94,2.34),'10203a',.48)
    if front:
        for x in (.5,1.4,1.62):
            board(b,(x,0,2.52),(.12,31.74,.08),gold if x==.5 else '415673')
        b.face(circle(19.15,9.45,3.78,2.53)[:-1],pale)
        trim(b,circle(19.15,9.45,4.23,2.54),.045)
        # Foil and cut-paper ridgelines.
        for i,(color,line) in enumerate([
            ('51768a',[(2,-2),(4,1),(7,-3),(10,-5),(14,-8),(18,-2),(20,-4),(23,1),(24,0)]),
            ('305972',[(2,-4),(6,-1),(9,-4),(12,-7),(14,-9),(19,-6),(22,-3),(24,-5)]),
            ('204359',[(2,-6),(4,-5),(8,-8),(12,-10),(16,-8),(21,-6),(24,-3)]),
            ('10283e',[(2,-8),(8,-11),(16,-12),(20,-10),(24,-8)])]):
            z=2.54+.028*i
            pts=[(x,y,z) for x,y in line]
            b.face(pts+[(24,-15,z),(2,-15,z)],color)
            trim(b,[(x,y,z+.012) for x,y,_ in pts],.055)
        for x,y,w in [(6,6,5),(19,5,7),(20,4,3),(6,-5,6),(17,-9,6),(10,-13,8)]:
            trim(b,[(x-w*.5,y,2.68),(x+w*.5,y,2.68)],.055,pale)
        for m in (0,.26):
            x,y,u=2+m,15-m,24-m
            trim(b,[(x,-y,2.7),(u,-y,2.7),(u,y,2.7),(x,y,2.7),(x,-y,2.7)],.07)
        board(b,(16.45,-4.93,2.7),(1.54,2.26,.12),'cc4935')
        for y in (-5.28,-4.58):
            trim(b,[(15.98,y,2.78),(16.9,y,2.78)],.13,pale)
        title()
    export(b)


def spine():
    # The complete piece bridges both leaves when closed. The reader hides
    # it as the hinge opens, exposing the spread's stitched binding instead.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    b = Batch('spine')
    board(b,(0,0,0),(5.18,32,.8),navy,.39)
    for side in (-1,1):
        board(b,(side*2.21,0,.405),(.087,31.36,.035),gold)
        for y in (11.7,12.12,14.6):
            board(b,(0,side*y,.41),(4.4,.12,.06),gold)
    b.face(circle(0,9.2,1.08,.436,42)[:-1],pale)
    trim(b,circle(0,9.2,1.31,.442),.055)
    board(b,(0,-8.7,.44),(1.86,2.18,.09),'ce4b39')
    for y in (-8.37,-9.03):
        trim(b,[(-.59,y,.499),(.59,y,.499)],.14,pale)
    title(spine=True)
    export(b)


if __name__=='__main__':
    if '--' in sys.argv:
        navy = pigment
    else:
        shelf()
    spine()
    binding(True)
    binding(False)
