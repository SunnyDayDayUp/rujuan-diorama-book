"""Blender assembly for S01A. X across the classroom, Z up, desktop at Z=0."""
import bpy, bmesh, math, random, sys, json
from math import sin, cos, pi, tau
from mathutils import Matrix, Vector, Euler
from pathlib import Path

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene
assert 'Back row' in s.objects, 'Start with classroom/original.blend'
s.render.engine='CYCLES'
s.camera.data.lens=56
s.render.resolution_percentage=100
s.render.use_persistent_data=True
s.cycles.use_denoising=True
s.cycles.use_animated_seed=False
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
bpy.context.preferences.filepaths.save_version=0
rng=random.Random(602)
def layer(name):
    col=bpy.data.collections.new(name)
    s.collection.children.link(col)
    return col
room=layer('01 · 教室和窗廊')
furniture=layer('02 · 桌椅和书包')
stage=layer('03 · 窗边两个孩子')
rig=layer('04 · 机位和灯')
def move(o,col):
    for src in list(o.users_collection):src.objects.unlink(o)
    col.objects.link(o)

for o in [obj for obj in s.objects if not obj.parent]:
    if o.name.startswith('Back row') or o.type=='MESH':
        for child in reversed(o.children_recursive):bpy.data.objects.remove(child,do_unlink=True)
        bpy.data.objects.remove(o,do_unlink=True)
        continue
    col=rig if o.type in ('LIGHT','CAMERA') else (room if o.name=='Edit_Blackboard' else
        furniture if o.name.startswith(('Edit_Desk.','Edit_Chair')) or o.name=='Edit_Desk' else stage)
    for p in (o,*o.children_recursive):move(p,col)

# Batches retain rounded edges and put the dye on each corner. Each repeated
# chair and each repeated desk has one linked mesh, including the foot rails.
def linear(c):
    return tuple(((int(c[j:j+2],16)/255+.055)/1.055)**2.4 for j in (0,2,4))+(1.0,)
def pigment(name,glow=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    tree=m.node_tree
    dye=tree.nodes.new('ShaderNodeVertexColor');dye.layer_name='Dye'
    shader=tree.nodes.get('Principled BSDF')
    tree.links.new(dye.outputs['Color'],shader.inputs['Base Color'])
    shader.inputs['Roughness'].default_value=.716
    if glow:
        tree.links.new(dye.outputs['Color'],shader.inputs['Emission Color'])
        shader.inputs['Emission Strength'].default_value=glow
    return m
solid=pigment('Wax and felt')
light=pigment('Afternoon panes',3.25)
built=[]
class Shapes:
    def __init__(self):
        self.bm=bmesh.new()
        self.dye=self.bm.loops.layers.float_color.new('Dye')
    def primitive(self,op,c,pos,dim,rot,**kw):
        R=rot if isinstance(rot,Matrix) else Euler(rot).to_matrix().to_4x4()
        M=Matrix.Translation(Vector(pos)) @ R @ Matrix.Diagonal((*dim,1))
        verts=op(self.bm,matrix=M,**kw)['verts']
        color=linear(c)
        for v in verts:
            for l in v.link_loops:l[self.dye]=color
        return verts
    def box(self,c,p,d,r=(0,0,0)):
        self.primitive(bmesh.ops.create_cube,c,p,d,r,size=1)
    def ball(self,c,p,d,r=(0,0,0)):
        for v in self.primitive(bmesh.ops.create_uvsphere,c,p,d,r,u_segments=12,v_segments=8,radius=1):
            for f in v.link_faces:f.smooth=True
    def rod(self,c,a,b,w,r=None):
        v=Vector(b)-Vector(a)
        R=v.to_track_quat('Z','Y').to_matrix().to_4x4()
        self.primitive(bmesh.ops.create_cone,c,(Vector(a)+Vector(b))/2,(1,1,1),R,cap_ends=True,
                       segments=12,radius1=w,radius2=w if r is None else r,depth=v.length)
    def bake(self,name,bevel=.012,mat=solid):
        mesh=bpy.data.meshes.new(name)
        if bevel:
            bmesh.ops.bevel(self.bm,geom=list(self.bm.edges),offset=bevel,segments=2,affect='EDGES',clamp_overlap=True)
        self.bm.to_mesh(mesh);self.bm.free()
        mesh.update()
        mesh.materials.append(mat)
        mesh.color_attributes.active_color=mesh.color_attributes['Dye']
        return mesh
def put(mesh,name,loc=(0,0,0),rot=0,col=room,parent=None):
    ob=bpy.data.objects.new(name,mesh)
    col.objects.link(ob)
    ob.parent=parent
    ob.location=loc;ob.rotation_euler.z=rot
    built.append(ob)
    return ob

floor=Shapes()
for j in range(33):
    y=-6.45+j*.63
    x=-20.78
    while x<3.48:
        end=min(3.51,x+rng.uniform(3.9,6.52))
        floor.box(rng.choice(('845138','70422d','885738','804d33','67402b')),((x+end)/2,y,-1.795),(end-x-.009,.624,.135))
        x=end
floor.box('452919',(-8.62,3.61,-1.956),(24.46,20.85,.201))
floor.box('bd8751',(-8.62,-6.806,-1.89),(24.36,.062,.093))
put(floor.bake('Walnut boards',.009),'Edit_Floor')

walls=Shapes()
for x in (-20.69,3.464):
    walls.box('355949',(x,3.654,-.436),(.166,20.88,2.6))
    for y in range(41):
        walls.box('466659',(x,-6.558+.511*y,-.424),(.22,.481,2.482))
    walls.box('62402b',(x-.077 if x>0 else x,3.661,.866),(.535 if x>0 else .421,20.91,.142))
    walls.box('523327',(x,3.661,-1.57),(.273,20.91,.249))
walls.box('603d29',(-8.6,13.886,2.253),(24.329,.206,8.031))
walls.box('416758',(-8.6,13.732,-.371),(24.329,.21,2.727))
for z in (-1.588,.908,5.854):walls.box('6c4029',(-8.6,13.596,z),(24.4,.234,.226))
for x in (-20.28,-16.71,-9.52,-.807,3.25):walls.box('693e24',(x,13.591,3.423),(.188,.142,4.847))
# Low cutaway on the aisle side, with the full height wall along the windows.
for y in (-6.55,-1.61,3.359,8.326,13.504):
    walls.box('553625',(3.407,y,2.305),(.29,.239,7.93))
walls.box('855937',(3.487,3.66,5.253),(.194,20.85,1.856))
walls.box('50331e',(3.352,3.67,5.885),(.28,20.89,.29))
put(walls.bake('Painted wainscot',.015),'Edit_Walls')
windows=Shapes();glass=Shapes()
for k in range(13):
    y=-6.73+k*1.584
    windows.box('51311d',(3.383,y,2.68),(.19,.115,3.594))
    glass.box('f3bb89',(3.51,y+.797,2.682),(.028,1.559,3.542))
    if k%3==1:
        windows.rod('ba8c4c',(3.258,y,2.223),(3.258,y,2.501),.021)
        windows.ball('996536',(3.243,y,2.462),(.052,.051,.049))
for z in (.984,2.782,4.367):windows.box('513622',(3.37,3.639,z),(.225,20.853,.108))
mullions=put(windows.bake('Oak mullions',.013),'Edit_WindowLine')
put(glass.bake('Sunlight',0,light),'Daylight',parent=mullions)
board=s.objects['Edit_Blackboard']
board.location=(-3.638,13.35,1.034)
board.scale=(1.51,)*3

# Coat hooks, a round clock, and the class display board fill the far wall.
wall=Shapes()
wall.box('5e3826',(-14.052,13.448,2.886),(9.036,.264,3.584))
wall.box('b58a5b',(-14.052,13.295,2.886),(8.731,.115,3.339))
for j in range(6):
    x=-17.61+j*1.398
    z=2.98+rng.uniform(-.21,.23)
    wall.box('ede0be',(x,13.197,z),(1.21,.038,1.87),(0,.109*sin(j*3.55),0))
    wall.ball('bd3c2f',(x,13.133,z+.824),(.052,.036,.053))
    if j%3==1:
        for k in range(3):
            wall.ball('d3e1db',(x,13.06,z-.47+.439*k),(.388-k*.06,.091,.381-.051*k))
        wall.box('a33325',(x,12.957,z+.166),(.588,.021,.083))
        for d in (-1,1):wall.ball('281713',(x+.109*d,12.945,z+.444),(.032,)*3)
        continue
    wall.box('9c673a',(x,13.161,z-.434),(.132,.022,.434))
    for k in range(3):
        wall.rod(('285b4c','467a62','67835c')[k],(x,13.121,z-.39+.293*k),(x,13.121,z+.134+.293*k),.451-.082*k,.02)
    wall.ball('df9e40',(x,13.047,z+.627),(.102,.035,.102))
wall.rod('42271b',(-3.74,13.635,4.861),(-3.74,13.287,4.861),.78)
wall.rod('f4dbaa',(-3.74,13.282,4.861),(-3.74,13.241,4.861),.675)
for j in range(12):
    a=j*tau/12
    wall.rod('563423',(-3.74+.55*sin(a),13.209,4.861+.55*cos(a)),(-3.74+.609*sin(a),13.209,4.861+.609*cos(a)),.018)
for a,r in ((1.892,.327),(3.77,.531)):
    wall.rod('361e19',(-3.74,13.128,4.861),(-3.74+r*sin(a),13.128,4.861+r*cos(a)),.028)
wall.box('523521',(-14.261,13.12,.21),(10.05,.175,.213))
for i in range(10):
    x=-18.72+i
    wall.rod('bf8841',(x,13.026,.21),(x,12.85,.314),.038)
    wall.ball('ae7532',(x,12.85,.314),(.062,)*3)
put(wall.bake('Bulletin and clock',.005),'Edit_WallClock')
plants=Shapes()
for j,y in enumerate((-5.43,7.722,12.448)):
    plants.box('62402b',(3.007,y,.844),(.82,1.193,.196))
    plants.rod('a3442f',(3.004,y,.942),(3.004,y,1.437),.24,.35)
    plants.rod('ba5d38',(3.004,y,1.391),(3.004,y,1.48),.366)
    plants.rod('3a291d',(3.004,y,1.48),(3.004,y,1.49),.298)
    for k in range(15):
        a=k*2.38
        p=(3.004+.26*cos(a),y+.271*sin(a),1.672+rng.random()*.448)
        plants.rod('324835',(3.004,y,1.49),p,.018)
        plants.ball(('3d6842','729049','284f34')[k%3],p,(.119,.044,.267),(.1,.69+.04*k,a))
put(plants.bake('Sill geraniums',0),'Edit_Plants')
# The teacher's desk is below the lens, leaving the children's silhouettes clear.
teacher=Shapes()
teacher.box('694128',(-9.86,-5.1,-.75),(5.55,1.445,1.927))
teacher.box('865339',(-9.86,-5.1,.276),(5.78,1.741,.196))
teacher.box('ac7442',(-9.86,-5.851,-.69),(5.115,.071,1.361))
for j in range(6):teacher.box('efe0b6',(-11.414,-5.048,.414+.099*j),(1.047,.817,.096),(0,0,.054*j))
put(teacher.bake('Lectern',.024),'Edit_Lectern')

def still(name,eye=None,aim=None,width=800,samples=7):
    cam=s.camera
    if eye:
        cam=cam.copy();cam.data=cam.data.copy();rig.objects.link(cam)
        cam.name=name
        cam.location=eye
        cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.dof.use_dof=False
        cam.data.lens=38
    before=s.camera;s.camera=cam
    s.cycles.samples=samples;s.render.resolution_x=width;s.render.resolution_y=round(width*.625)
    s.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    s.camera=before
    if eye:bpy.data.objects.remove(cam,do_unlink=True)

def fill(name,position,power,size,at):
    sun=bpy.data.lights.new(name,'AREA');sun.energy=power;sun.shape='DISK';sun.size=size
    sun.color=(1,.788,.576)
    ob=bpy.data.objects.new(name,sun);rig.objects.link(ob)
    ob.location=position;ob.rotation_euler=(Vector(at)-ob.location).to_track_quat('-Z','Y').to_euler()
fill('Aisle bounce',(-12.4,1.63,9.46),492,10,(-11,1.7,0))
fill('Back window bounce',(-5,11.4,8.66),112,6,(-6,9,0))
wide=((-22.13,-26.48,22.35),(-8.41,3.61,.37))
stage.hide_render=True
furniture.hide_render=True
if 'check' in sys.argv:still('01-room',*wide)


furniture.hide_render=False
# Shared prototype for every secondary pupil. In the front pair, preserve
# the hand-worn tabletops and the exact original forearm and pencil contacts.
desk=Shapes()
desk.box('553424',(0,0,-.086),(3.351,2.65,.172))
desk.box('3e5045',(0,0,-.311),(3.15,2.453,.329))
desk.box('402f20',(0,-1.265,-.333),(3.201,.084,.306))
desk.box('60361f',(0,1.184,-.464),(3.171,.136,.064))
desk.box('342219',(0,1.231,-.288),(2.931,.037,.266))
desk.box('aa7744',(0,-1.319,-.144),(3.23,.021,.014))
for a in (-1,1):
    desk.box('684029',(1.412*a,0,-1.281),(.131,2.215,.118))
    for d in (-1,1):
        desk.box('41443a',(1.412*a,d*1.089,-1.045),(.164,.167,1.315))
        desk.box('342822',(1.412*a,d*1.089,-1.689),(.176,.178,.075))
        desk.rod('b58750',(1.473*a,d*1.184,.002),(1.473*a,d*1.184,.009),.034)
    desk.rod('c99358',(1.388*a,-1.318,-.3),(1.388*a,-1.346,-.3),.031)
for i in range(27):
    desk.box(rng.choice(['986944','754324','925632']),(rng.uniform(-1.439,1.439),rng.uniform(-1.25,1.25),0),
             (rng.uniform(.064,.348),rng.uniform(.003,.012),.005))
seat=Shapes()
seat.box('89512f',(0,0,0),(1.678,1.245,.173))
for d in (-1,1):
    seat.box('6f4123',(.658*d,-.474,-.511),(.134,.127,1.028))
    seat.box('714223',(.658*d,.468,.207),(.131,.14,2.448),(-.081,0,0))
    seat.box('543320',(.658*d,.015,-.638),(.082,1.041,.083))
    seat.rod('d0a16a',(.648*d,.414,1.202),(.648*d,.667,1.202),.037)
seat.box('9a572d',(0,.54,1.182),(1.704,.181,.566),(-.081,0,0))
seat.box('87512f',(0,.52,.891),(1.648,.132,.062))
seat.box('63371e',(0,-.442,-.527),(1.34,.109,.09))
deskmesh=desk.bake('S01A · Linked desk',.024)
seatmesh=seat.bake('S01A · Linked chair',.026)
# Scuffed boards and legs have deliberately different grain directions.
bookmesh=[]
for c in ('276452','a8392c','426685','cca641'):
    notebook=Shapes()
    notebook.box(c,(0,0,.012),(.923,1.209,.026))
    notebook.box('e4d0a6',(0,0,.082),(.887,1.181,.134))
    notebook.box(c,(0,0,.156),(.923,1.209,.021))
    notebook.box(c,(.452,0,.082),(.056,1.204,.152))
    notebook.box('e4c99f',(0,-.162,.169),(.604,.322,.01))
    for j in (0,1):notebook.box('997054',(0,-.21+.108*j,.176),(.441,.011,.008))
    bookmesh.append(notebook.bake('Notebook '+c,.007))
bags=[]
for c in ('6e3027','31546c','ad7430'):
    bag=Shapes()
    bag.box(c,(0,0,0),(1.12,.441,1.029))
    bag.box(c,(0,.267,.211),(1.134,.23,.594))
    for d in (-1,1):
        bag.box('4d3123',(.32*d,.358,-.056),(.123,.091,.59))
        bag.box('bc9258',(.32*d,.412,-.13),(.151,.047,.128))
        bag.rod(c,(.31*d,-.151,.403),(.31*d,-.53,.782),.046)
    bags.append(bag.bake('Satchel '+c,.037))
for row in range(3):
    for bank in range(3):
        if not row and not bank:continue
        label=str(row+1)+str(bank+1)
        group=put(None,'Edit_Pair_'+label,(-8.046*bank,4.892*row,0),col=furniture)
        for side,x in enumerate((-2.012,1.464)):
            key=label+('L' if not side else 'R')
            table=put(deskmesh,'Edit_Table_'+key,(x,-.961,0),col=furniture,parent=group)
            turn=rng.uniform(-.113,.115)
            chair=put(seatmesh,'Edit_Seat_'+key,(x+rng.uniform(-.151,.141),1.228+rng.uniform(-.153,.172),-.704),turn,furniture,group)
            if rng.random()<.42:
                put(rng.choice(bags),'Bag '+key,(0,.917,.463),col=furniture,parent=chair)
            if bank==0 and row==1 or rng.random()<.82:
                bx=x+rng.uniform(-.72,.63)
                if not bank and row==1:bx=x-.22
                for i in range(1+(rng.random()<.34)):
                    volume=put(bookmesh[0] if not bank and row==1 else rng.choice(bookmesh),'Book '+key,
                        (bx-x,.072,.018+.176*i),rng.uniform(-.312,.34),furniture,table)
                    if not bank and row==1:volume.scale=(1.32,1,.86)
# Correct the feet of the two original chairs, whose rear posts used to stop above the floor.
for ob in (s.objects['Edit_Chair'],s.objects['Edit_Chair.001']):
    foot=Shapes()
    for d in (-1,1):
        for y in (-.474,.37):foot.box('422c20',(.658*d,y,-.982),(.146,.156,.086))
    put(foot.bake('Chair ferrules',.006),'Ferrules '+ob.name,col=furniture,parent=ob)
if 'check' in sys.argv:still('02-desks',*wide,width=1056)


stage.hide_render=False
if 'check' in sys.argv:
    still('03-blocking',width=832,samples=9)
    still('04-angle',(-5.838,-7.41,3.96),(-.16,.008,.79),width=944)
import acting
s.frame_set(9)
if 'check' in sys.argv:
    still('05-whisper',width=704,samples=9)
    s.frame_set(25)
    still('06-listening',width=704,samples=9)
    still('07-room',*wide,width=1232,samples=11)


# 49 is the duplicate endpoint for continuous sampling. It is never displayed twice.
keys=['Leaning in','Raglan.001','Hand_steady_R','Classmate','Little one','Edit_Scarf','Checked pyjamas']
keys.extend(c.name for c in s.objects['Little one'].children if c.name.startswith(('Lacquered bead','Window reflection','Hand rolled brow')))
def pose(obj):
    t,q,k=obj.matrix_local.decompose()
    return dict(translation=[t.x,t.z,-t.y],rotation=[q.x,q.z,-q.y,q.w],scale=[k.x,k.z,k.y])
samples={key:[] for key in keys}
pinned=['Hand_rest_L','Hand_rest_L.001','Edit_Pen','Edit_Exercise','Edit_Desk','Edit_Desk.001','Edit_Chair','Edit_Chair.001','Hand_write_R']
for frame in range(1,50):
    s.frame_set(frame)
    if frame==1:fixed={n:s.objects[n].matrix_world.copy() for n in pinned}
    assert all(s.objects[n].matrix_world==fixed[n] for n in pinned)
    for key in keys:
        samples[key].append(pose(s.objects[key]))
for k,v in samples.items():
    assert v[0]==v[-1],k
layout={key:pose(s.objects[key]) for key in ['Edit_Blackboard']}
(out/'keys.json').write_text(json.dumps(dict(layout=layout,animation=samples)))
print('48 unique poses, closed loop, anchored hands and pen',flush=True)
s.frame_set(9)
s.render.resolution_x=1440;s.render.resolution_y=900;s.cycles.samples=32
s.render.filepath='//render/S01A-'
if 'export' in sys.argv:
    for name,(eye,aim) in [('全教室',wide),('斜侧近景',((-5.838,-7.41,3.96),(-.16,.008,.79)))]:
        cam=s.camera.copy();cam.data=s.camera.data.copy();rig.objects.link(cam)
        cam.name=name;cam.data.dof.use_dof=False
        cam.location=eye
        cam.rotation_euler=(Vector(aim)-cam.location).to_track_quat('-Z','Y').to_euler()
        if name=='全教室':
            cam.data.lens=32
        else:
            cam.data.lens=43
            cam.data.dof.use_dof=True
            cam.data.dof.focus_object=None
            cam.data.dof.focus_distance=(Vector((-.23,.57,1.321))-cam.location).length
            cam.data.dof.aperture_fstop=.19
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'40.blend'),compress=True)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in built:ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out/'room.glb'),export_format='GLB',export_yup=True,use_selection=True,
                              export_animations=False,export_vertex_color='ACTIVE',export_cameras=False)
if 'render' in sys.argv:
    still('hero',width=1440,samples=28)
    for i in [0,15,24,8,36,47]+[x for x in range(48) if x not in (0,15,24,8,36,47)]:
        s.frame_set(i+1)
        still(f'f{i:02}',width=1088,samples=16)

