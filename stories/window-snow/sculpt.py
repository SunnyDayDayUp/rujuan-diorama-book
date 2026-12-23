"""Window Snow miniature sets. Run in Blender 5 with -- width output_directory shot_numbers."""
import bpy, bmesh, random, sys, math, json
from math import sin, cos, pi, sqrt, tau
from mathutils import Vector, Euler, Matrix
from pathlib import Path
asset_dir=Path(globals().get('__file__','')).resolve().parent
if not (asset_dir/'child.py').is_file():asset_dir=Path('stories/window-snow').resolve()
sys.path.insert(0,str(asset_dir))
from child import Child
from set_felt import FeltSet, fibre, CLOUD
width, directory, *shots=sys.argv[sys.argv.index('--')+1:]
out=Path(directory)
out.mkdir(exist_ok=True,parents=True)
width=int(width)
V=Vector
r=random.uniform
red='bf2927';wine='812023';forest='135349';jade='248266';gold='e3a24e';cream='ffeac1'
wood='955034';oak='65352a';walnut='402536';night='162744';blue='618da9';aqua='81b5bd'
white='fff5de';skin='ffac76';hair='40242a';ink='221628';pink='f47577';orange='fd883d'
lamp='!ffba61';fire='!ff6914';ice='!9edefe'
def editable(key):
    def wrap(build):
        def placed(*args,**kwargs):
            with node('Edit_'+key):return build(*args,**kwargs)
        return placed
    return wrap

def rgb(col):
    return tuple((int(col[i:i+2],16)/255)**2.2 for i in (0,2,4))
def mat(c):
    if c in mats:return mats[c]
    m=mats[c]=bpy.data.materials.new(c); m.use_nodes=True
    color=(*rgb(c[-6:]),1)
    m.diffuse_color=color
    nt=m.node_tree; bs=nt.nodes.get('Principled BSDF'); p=bs.inputs
    p['Base Color'].default_value=color
    p['Roughness'].default_value=.71
    if c.startswith('!'):
        p['Emission Color'].default_value=color;p['Emission Strength'].default_value=5
    elif c.startswith('@'):
        p['Transmission Weight'].default_value=.96;p['IOR'].default_value=1.04;p['Roughness'].default_value=.08
    elif kit and fibre(c):
        kit.cloth(m,c)
    else:
        if c==gold:p['Metallic'].default_value=.66;p['Roughness'].default_value=.29
        if c in (skin,pink):p['Subsurface Weight'].default_value=.07
        if c in (ink,red):p['Roughness'].default_value=.38
        tex=nt.nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=52
        tex.inputs['Detail'].default_value=3
        bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.021
        bump.inputs['Strength'].default_value=.5
        nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'],tex.inputs['Vector'])
        nt.links.new(tex.outputs['Fac'],bump.inputs['Height'])
        nt.links.new(bump.outputs[0],p['Normal'])
    return m

def put(mesh,name,pos,rot=(0,0,0),s=(1,1,1)):
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    obj.parent=parent
    obj.location=pos; obj.rotation_euler=rot; obj.scale=s
    return obj
def group(name,pos=(0,0,0),rot=(0,0,0),s=1):
    return put(None,name,pos,rot,(s,s,s))
def solid(kind,c,pos,s,rot=(0,0,0),bend=0,name=''):
    # Cache bevels and retain the named components for interactive closeups.
    fabric=kit and fibre(c)
    scale=(1,1,1) if bend else tuple(s)
    # Keep repeated shapes instanced and their fabric scale in the same range.
    size=tuple(round(math.log2(max(.001,float(d)))*2) for d in s) if fabric and not bend else 0
    key=(kind,c,tuple(s) if bend else size,bend)
    if key not in meshes:
        bm=bmesh.new()
        if kind=='block':
            bmesh.ops.create_cube(bm,size=1)
            if bend:
                bmesh.ops.scale(bm,vec=s,verts=bm.verts[:])
                bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(min(s)*.48,bend),segments=4,profile=.5,affect='EDGES')
        elif kind=='disc':
            bmesh.ops.create_cone(bm,cap_ends=True,segments=40,radius1=1,radius2=1,depth=2)
        else:
            n=16 if kind=='bud' else 32
            bmesh.ops.create_uvsphere(bm,u_segments=n,v_segments=n//2,radius=1)
            for v in bm.verts:
                x,y,z=v.co
                v.co*=1+.009*cos(x*5+y*4)*sin(z*5-x*3)
        for f in bm.faces:f.smooth=kind in ('bud','ball') or kind=='disc' and len(f.verts)==4
        m=meshes[key]=bpy.data.meshes.new(kind)
        bm.to_mesh(m);bm.free();m.materials.append(mat(c))
        if fabric:kit.unwrap(m,kind,c,scale)
    ob=put(meshes[key],name or kind,pos,rot,scale)
    if fabric and (bend or kind=='ball' or kind=='disc' and min(s[0],s[2])>.05):kit.fluff(ob,c)
    return ob
def box(c,p,s,b=.045,rot=(0,0,0),name=''):return solid('block',c,p,s,rot,b,name)
def ball(c,p,x,y=None,z=None,rot=(0,0,0),name=''):
    return solid('bud' if max(x,y or x,z or x)<.14 else 'ball',c,p,(x,y or x,z or x),rot,name=name)
def cyl(c,p,x,h,rot=(0,0,0)):return solid('disc',c,p,(x,x,h/2),rot)
def rod(c,p,q,a):
    vec=V(q)-V(p)
    return cyl(c,(V(q)+V(p))/2,a,vec.length,vec.to_track_quat('Z','Y').to_euler())
def cord(c,pts,a):
    for p,q in zip(pts,pts[1:]):rod(c,p,q,a)
    for p in pts:ball(c,p,a)
def ring(c,p,radius,a,vertical=False):
    pts=[V(p)+V((cos(t),0 if vertical else sin(t),sin(t) if vertical else 0))*radius for t in [i*tau/32 for i in range(33)]]
    for p,q in zip(pts,pts[1:]):rod(c,p,q,a)
def star(c,x,y,z,s,tilt=.18):
    # Gold folded star with one short point.
    pts=[]
    for i in range(10):
        a=i*pi/5+tilt;f=s*(.46 if i%2 else .74 if i==8 else 1)
        pts.append((x+sin(a)*f,y,z+cos(a)*f))
    m=bpy.data.meshes.new('star')
    m.from_pydata(pts+[(x,y-s*.32,z),(x,y+s*.28,z)],[],[(10,(i+1)%10,i) for i in range(10)]+[(11,i,(i+1)%10) for i in range(10)])
    m.materials.append(mat(c))
    if kit and fibre(c):kit.unwrap(m,'star',c,(1,1,1))
    return put(m,'Notched star',(0,0,0))
def sew(paths,thread='ecc38b',pitch=.116,radius=.009):
    # A row of raised stitches in one mesh, in the same editable group.
    vertices=[];faces=[]
    for path in paths:
        for p,q in zip(path,path[1:]):
            a,b=V(p),V(q)
            t=b-a;n=max(1,round(t.length/pitch))
            f=t.normalized()
            u=f.cross(V((0,0,1)) if abs(f.z)<.91 else V((0,1,0))).normalized()*radius
            v=f.cross(u)
            for i in range(n):
                mid=a+t*((i+.5)/n)
                half=t*(.312/n)
                j=len(vertices)
                vertices.extend([mid-half,mid+half])
                for end in (-.78,.78):
                    for r0 in range(6):
                        angle=tau*r0/6
                        vertices.append(mid+half*end+u*cos(angle)+v*sin(angle))
                for k in range(6):
                    lo=j+2+k;hi=j+2+(k+1)%6
                    faces.extend([(j,hi,lo),(lo,hi,hi+6,lo+6),(lo+6,hi+6,j+1)])
    mesh=bpy.data.meshes.new('Running stitch')
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(mat(thread))
    for poly in mesh.polygons:poly.use_smooth=True
    if kit and fibre(thread):kit.unwrap(mesh,'stitch',thread,(1,1,1))
    return put(mesh,'Embroidery',(0,0,0))

def hem(x,y,z,width,height,pitch=.118,radius=.009,thread='ecc38b',flat=False):
    corners=[(x+width*u*.5,y+height*v*.5,z) if flat else (x+width*u*.5,y,z+height*v*.5)
             for u,v in [(-1,-1),(-1,1),(1,1),(1,-1),(-1,-1)]]
    return sew([corners],thread,pitch,radius)

def embroidered_ring(x,y,z,r,count,thread='ecc38b',gauge=.008,flat=False):
    pts=[(x+r*cos(i*tau/count),y+r*sin(i*tau/count),z) if flat else
         (x+r*cos(i*tau/count),y,z+r*sin(i*tau/count)) for i in range(count+1)]
    return sew([pts],thread,tau*r/count,gauge)


def flake(x,y,z,s,c=white):
    for i in range(6):
        t=i*pi/3
        def pt(rad,ang=0):return (x+s*rad*sin(t+ang),y,z+s*rad*cos(t+ang))
        cord(c,[pt(0),pt(1)],s*.048)
        for d in (-1,1):
            for f in (.55,.76):cord(c,[pt(f-.19),pt(f+.09,d*.32)],s*.036)
@editable('Glove')
def mitten(x,y,z,s,sign=1):
    star(gold,x,y-.215*s,z+.032*s,.136*s)
    ball(red,(x,y,z),.37*s,.21*s,.51*s,(0,sign*.4,0))
    ball(red,(x+sign*.31*s,y,z),.17*s,.18*s,.27*s,(0,sign*.8,0))
    for i in range(9):ball(white,(x+(.085*i-.51)*s,y-.08*s,z+(-.34-.034*i)*s),.126*s,.185*s,.155*s,(0,sign*.38,0))
@editable('Stocking')
def sock(x,y,z,s):
    ball(red,(x,y,z),.26*s,.16*s,.52*s,(0,.15,0))
    ball(red,(x-.16*s,y,z-.36*s),.415*s,.185*s,.233*s,(0,.13,0))
    ball(cream,(x-.43*s,y-.02*s,z-.33*s),.17*s,.17*s,.193*s)
    sew([[(x+.151*s,y-.127*s,z-.169*s),(x+.185*s,y-.105*s,z+.211*s)]],cream,.069*s,.009*s)
    for i in range(8):ball(cream,(x+s*(i*.078-.21),y,z+s*(.365-i*.009)),.092*s,.184*s,.129*s)
    for i in range(4):ball(white,(x-.145*s,y-.14*s,z-s*(i*.08-.17)),.016*s,.018*s,.025*s)
    cord(red,[(x,y,z+.39*s),(x+.12*s,y,z+.68*s),(x+.23*s,y,z+.44*s)],s*.034)
def bulb(pos,w=32,size=.07):
    ball(lamp,pos,size)
    light(pos,w,'ffae5a',size*2)
def light(pos,w,col,radius=1,target=None):
    l=bpy.data.lights.new('Gel','AREA' if target else 'POINT')
    l.energy=w;l.color=rgb(col)
    if target:l.shape='DISK';l.size=radius
    else:l.shadow_soft_size=radius
    ob=put(l,'Light',pos)
    if target:ob.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
def camera(pos,at,lens=48,fstop=.28,focus=None):
    cam=bpy.data.cameras.new('Diorama')
    cam.lens=lens;cam.clip_start=.02
    cam.dof.use_dof=True;cam.dof.focus_distance=(V(pos)-V(focus or at)).length
    cam.dof.aperture_fstop=fstop;cam.dof.aperture_blades=8
    ob=scene.camera=put(cam,'Camera',pos)
    ob.rotation_euler=(V(at)-V(pos)).to_track_quat('-Z','Y').to_euler()
    (out/f'{num:02}.json').write_text(json.dumps({'eye': [pos[0],pos[2],-pos[1]],'look':[at[0],at[2],-at[1]],'lens':lens}))
def table(w=11,depth=6,z=0):
    for j in range(depth):
        box([wood,'824432','aa6242','8c482b'][j%4],(0,j-depth/2+.5,z-.135),(w,.995,.26),.035)
        for k in range(9):
            x=r(-w/2+.85,w/2-.85)
            ball(oak,(x,j-depth/2+r(.1,.9),z-.002),r(.1,.77),.008,.006)
def skyline(y):
    box('143057',(0,y+1,2),(44,.45,25))
    for i in range(65):
        x=r(-14,14)
        box(random.choice([lamp,ice,lamp,'578bb4']),(x,y,r(-1,8)),(.2,.1,.35))
def petals(x,y,z,s):
    for i in range(5):
        t=i*tau/5
        ball(red,(x+cos(t)*s*.56,y,z+sin(t)*s*.56),s*.46,s*.2,s*.46)
    ball(gold,(x,y-s*.19,z),s*.32)
@editable('Cup')
def mug(x,y,z):
    cyl(white,(x,y,z+.25),.25,.5)
    cyl(night,(x,y,z+.49),.26,.045)
    cyl(oak,(x,y,z+.515),.224,.01)
    ring(white,(x-.24,y,z+.26),.15,.041,True)
    sew([[(x+.25*sin(t),y-.25*cos(t),z+h) for t in [j*tau/25 for j in range(26)]] for h in (.074,.416)],'a37450',.067,.0048)
    for j in range(9):
        t=pi*(.08+.105*j)
        a=x-.24-.15*sin(t);b=z+.26+.15*cos(t)
        ball('e0bb83',(a,y,b),.045,.045,.009,(0,t+pi*.5,0))
    petals(x,y-.247,z+.25,.105)
@editable('Book')
def book(x,y,z,s):
    for d in (0,.29):box(forest,(x,y,z+d*s),(2*s,1.43*s,.073*s))
    for j in range(5):box((cream,'efc78e')[j%2],(x,y,z+s*(.068+j*.04)),(1.92*s,1.36*s,.046*s),.013)
    hem(x,y,z+.328*s,1.856*s,1.292*s,.083*s,.0062*s,'deb371',True)
    box(forest,(x-.97*s,y,z+s*.14),(.13*s,1.43*s,.33*s))
    cord(red,[(x+.4*s,y+.6*s,z+.33*s),(x+.43*s,y-.74*s,z+.33*s),(x+.48*s,y-.8*s,z+.05*s),(x+.7*s,y-.92*s,z+.025*s)],.022*s)
def nightlight():
    light((-3,-3,6),465,'ffe1bd',4,(0,0,1))
    light((4,-2,4),210,'abd5ff',4,(0,0,1))
    light((1,2,5),480,'ffad67',3,(0,0,1))
def cover():
    table(16,12)
    box(forest,(0,0,2.22),(3.65,.57,4.36),.13)
    box(cream,(.07,0,2.23),(3.47,.38,4.26))
    box('10473f',(0,-.28,2.22),(3.65,.16,4.4),.09)
    box(jade,(-1.65,-.31,2.22),(.34,.21,4.4),.12)
    for j in (-1,1):
        for d in (-1,1):
            box(gold,(j*1.55,-.37,2.22+1.99*d),(.34,.063,.3))
            ball(gold,(j*1.54,-.414,2.22+1.98*d),.055)
    hem(.075,-.362,2.216,3.16,4.11,.126,.0095,'d4a85b')
    hem(.1,-.367,2.55,2.43,2.32,.112,.01,'e2bd7c')
    for h in (.62,3.9):box(gold,(.07,-.365,h),(2.92,.02,.028))
    box(gold,(.1,-.39,2.55),(2.22,.13,2.17))
    box(lamp,(.1,-.46,2.55),(2.1,.06,2.08))
    for i in (-1,0,1):
        box(forest,(.1+i*1.04,-.53,2.55),(.105,.17,2.12))
        box(forest,(.1,-.53,2.86+i*.74),(2.15,.17,.11))
    box(forest,(.1,-.53,1.51),(2.3,.25,.13))
    cord('b99252',[(-1.19,-.399,1.31),(-1.312,-.403,1.99),(-1.34,-.404,2.85),(-1.273,-.399,3.65)],.017)
    for i in range(10):
        x=-1.34+.067*((i-5)/5)**2
        z=1.594+.202*i;sign=1 if i%2 else -1
        ball('81a55c' if i%3 else '568865',(x+.076*sign,-.405,z),.05,.031,.126,(0,.71*sign,0))
        if i%3==0:ball(red,(x-.06*sign,-.43,z+.063),.055)
    sock(-.35,-.73,2.28,.98);flake(.62,-.66,3.22,.319)
    with node('Edit_Bow'):
        for i in range(3):
            cord(red,[(-1.84,-.38,1.27+i*.041),(-.33,-.42,1.09+i*.047),(.85,-.43,1.05+i*.043),(1.84,-.42,1.15+i*.03)],.032)
        for j in (-1,1):
            ring(red,(.8+j*.19,-.55,1.1),.185,.037,True)
            cord(red,[(.8,-.54,1.1),(.8+.32*j,-.51,.68),(.8+.5*j,-.5,.52)],.036)
        ball(red,(.8,-.59,1.11),.113)
        box(cream,(1.14,-.53,.65),(.57,.07,.77),.034,(0,-.24,0));star(gold,1.14,-.59,.59,.182)
    for i in range(10):
        x=-1.25+i*.135
        ball(jade,(x,-.395,.85+.045*sin(i)),.048,.045,.11,(0,-.6,0))
        if i%3==0:ball(red,(x,-.43,.93),.061)
    skyline(6)
    for i in range(24):ball(lamp,(r(-6,6),r(2,5),r(.05,6)),r(.04,.115))
    for j in range(3):book(-3.55,1.3,.51*j,1.7)
    mug(2.45,-.2,0);nightlight()
    light((0,-1.2,2.8),12,'ffb467',.75)
    camera((2.7,-10.5,4.23),(0,0,2.18),47,.16,(0,-.45,2.15))


def run(portraits=(), supplements=(), cast=Child):
    global parent,scene,mats,meshes,num,kid,kit
    for shot in shots:
        num=int(shot);random.seed(2425);mats={};meshes={};parent=None
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene=bpy.context.scene
        scene.world=bpy.data.worlds.new('Blue hour')
        scene.world.color=(.065,.105,.19)
        scene.render.engine='CYCLES'
        final_samples=40 if num==27 else 30 if num in (2,10,23,24,25,26) else 18
        scene.cycles.samples=6 if 0<width<850 else final_samples
        scene.cycles.use_denoising=True
        scene.cycles.max_bounces=5
        scene.cycles.sample_clamp_indirect=4
        scene.view_settings.view_transform='AgX'
        scene.view_settings.look='AgX - Medium High Contrast'
        scene.render.resolution_x=width;scene.render.resolution_y=round(width*(.84375 if num==27 else .625))
        scene.render.resolution_percentage=100
        scene.render.image_settings.file_format='JPEG'
        scene.render.image_settings.quality=96
        scene.render.filepath=str(out/f'{num:02}.jpg')
        kid=cast(put,node,asset_dir,num,width!=0)
        kit=FeltSet(kid) if num!=13 else None
        sets[num]()
        bpy.context.view_layer.update()
        if width<0 or (width>=850 and num in supplements):
            # An editable Cycles source copy, before the GLB material simplification.
            scene.render.resolution_x=1440;scene.render.resolution_y=1215 if num==27 else 900
            scene.render.filepath=f'//render/{num:02}'
            bpy.context.preferences.filepaths.save_version=0
            for screen in bpy.data.screens:
                for area in screen.areas:
                    if area.type!='VIEW_3D':continue
                    view=area.spaces.active
                    view.region_3d.view_perspective='CAMERA'
                    view.overlay.show_overlays=False
                    view.shading.color_type='MATERIAL'
                    view.shading.show_cavity=True
            bpy.ops.wm.save_as_mainfile(filepath=str(out/f'{num:02}.blend'),compress=True)
            if width<0:continue
            scene.render.resolution_x=width;scene.render.resolution_y=round(width*.625)
            scene.render.filepath=str(out.resolve()/f'{num:02}.jpg')
        if width:bpy.ops.render.render(write_still=True)
        if 30<=num<=33 or num in portraits:
            for obj in list(scene.objects):
                if obj.name.startswith('Backdrop'):bpy.data.objects.remove(obj,do_unlink=True)
        if num==13 and width:
            scene.render.film_transparent=False
            scene.render.image_settings.file_format='JPEG'
            scene.render.filepath=str(out/'13.jpg')
            bpy.data.images['Render Result'].save_render(scene.render.filepath)
        if (width>=850 or not width) and (num<16 or num in (23,24) or 30<=num<=33 or num in supplements):
            if num==24:
                parent=scene.objects['Edit_Visitor']
                everyday()
                parent=None
            kid.for_export()
            if 5<=num<=11: surround()
            if kit:kit.trim()
            for c,m in mats.items():
                if kit and fibre(c):
                    kit.export(m,c)
                    continue
                nt=m.node_tree
                for shader in list(nt.nodes):
                    if shader.type in ('TEX_NOISE','TEX_COORD','BUMP','MIX_RGB','VECT_MATH'):nt.nodes.remove(shader)
            bpy.ops.export_scene.gltf(filepath=str(out/f'{num:02}.glb'),export_format='GLB',export_cameras=True,export_yup=True,export_animations=False)
sets={0:cover}


def face(x,y,z,s=1,tilt=0,look=0,angle=0,mood='o',mom=False):
    if not mom:return kid.face(x,y,z,s,tilt,look,angle,mood)
    with node('Mother portrait',(x,y,z),(look,tilt,angle),s):
        kid.face(0,0,0,mood=mood,role='mother')
        # The bun gathers at the centre of the back, with a twisted wool seam
        # running from the hairline to the small hollow in the coil.
        def twist(a,v):
            t=pi*v
            swirl=a+1.82*cos(t)
            ridge=(.038*cos(3*swirl)+.005*cos(6*swirl)+.002*cos(15*swirl))*sin(t)
            r=sin(t)*(1+ridge*.72)
            return ((.505*r)*sin(a),(.406+ridge*1.8)*cos(t)-.187*math.exp(-t*t*6),.457*r*cos(a))
        bun=kid.wool_volume('Chignon','cocoa',80,48,twist,(1.72,.80),3680,True)
        bun.location=(.073,1.027,.724);bun.rotation_euler=(.45,.028,-.06)
        for j in range(5):
            a=tau*j/5
            kid.oval('button',(-.737+.121*cos(a),-.702,.588+.122*sin(a)),(.076,.064,.082),(0,-a,0),name='Amber petals')
        ball(gold,(-.737,-.773,.588),.058)

def felt(key,center,radius,rot=(0,0,0),name='Tailored panel',fuzz=0,fold=0):
    # Cut a regular ellipsoid on the bias; folds narrow at the ends.
    def panel(u,v):
        a=tau*u;t=pi*(v-.5)
        r=cos(t)*(1+fold*(cos(9*a+t*2)+.42*cos(17*a-3*t)))
        return radius[0]*r*sin(a),-radius[1]*r*cos(a),radius[2]*sin(t)
    ob=kid.grid(name,key,36 if max(radius)>.35 else 22,24 if max(radius)>.35 else 14,panel,
                lambda u,v,p:(u*max(radius)*3,v*radius[2]*1.8),fuzz=fuzz)
    ob.location=center;ob.rotation_euler=rot
    return ob

def fitted_arm(p,q,key,width):
    delta=V(q)-V(p);length=delta.length
    with node('Set in sleeve',p,delta.to_track_quat('Z','Y').to_euler()):
        felt(key,(0,0,length*.46),(width*1.16,width*1.17,length*.61),name='Brushed sleeve',fold=.022)
        for i in range(3):
            felt('wool' if i==1 else key,(0,0,length*(.73+i*.079)),(width*1.21,width*1.21,width*.46),name='Turnback',fuzz=96)
        kid.roll('Sleeve piping','cream',[(width*1.19*cos(t),width*1.19*sin(t),.727*length) for t in [tau*i/30 for i in range(31)]],.011)
        for i in range(16):
            a=i*tau/16
            kid.oval('thread',(width*1.15*cos(a),width*1.15*sin(a),length*.66),(.009,.022,.009),(0,0,a),name='Sleeve stitch')

def mother_arm(d,carry):
    shoulder=V((d*.651,0,2.06))
    if not carry:
        wrist=V((d*.946,-.204,1.522))
        center=(d*.987,-.263,1.426)
        rot=(1.366,-d*.042,d*.392)
        pose='relaxed'
        fitted_arm(shoulder,wrist,'berry',.218)
    else:
        # The near arm crosses under the child's thigh. The far one wraps
        # around the back, leaving the child's own hand free of the cuff.
        if d<0:
            elbow=V((-.421,-.720,1.911))
            center=V((.906,-.964,2.149))
            forward=V((1,.042,.136))
            contact=V((0,1,.205))
            pose='support'
        else:
            elbow=V((1.249,.105,2.046))
            center=V((1.649,-.492,2.485))
            forward=V((-.109,-1,.187))
            contact=V((-1,0,0))
            pose='steady'
        forward.normalize()
        across=forward.cross(contact).normalized()
        rot=Matrix((across,-forward,forward.cross(across))).transposed().to_euler()
        wrist=center-forward*.163
        reach=elbow-shoulder
        felt('berry',shoulder+reach*.52,(.255,.255,reach.length*.77),
             reach.to_track_quat('Z','Y').to_euler(),'Rounded upper sleeve',fold=.017)
        felt('berry',elbow,(.236,.233,.23),name='Folded elbow')
        fitted_arm(elbow,wrist,'berry',.204)
    with node('Wrist',wrist):
        hand=kid.palm(*(V(center)-wrist),-d,pose=pose,rotation=rot)
        hand.name='Mother hand '+str(d)
        kit.unwrap(hand.data,'hand',skin,(1,1,1))

def mother(carry,sleeve=mother_arm):
    coat=felt('berry',(0,0,1.817),(.875,.562,1.195),name='Cranberry wool coat',fuzz=900,fold=.008)
    for part in (coat,*coat.children):
        for vert in part.data.vertices:vert.co.z=max(-.745,vert.co.z)
    felt('berry',(0,0,1.155),(.819,.533,.246),name='Flared hem',fold=.009)
    for d in (-1,1):
        felt('wool',(.32*d,-.455,2.325),(.412,.127,.167),(0,-.49*d,0),'Peter Pan collar',265)
        felt('trouser',(d*.322,0,.676),(.287,.302,.728),name='Winter trousers')
        ball(oak,(d*.32,-.102,.102),.302,.334,.151)
        ball(walnut,(d*.32,-.104,.036),.302,.342,.075)
        sleeve(d,carry)
    for j in range(4):
        z=2.11-.273*j;y=-.567*sqrt(1-((z-1.817)/1.2)**2)
        kid.button(0,y,z)
    kid.roll('Piped front','cream',[(.092,-.563*sqrt(1-((z-1.817)/1.2)**2),z) for z in [1.02+.056*j for j in range(23)]],.011)
    face(-.245 if carry else 0,0,3.196,1.028,0,-.23 if carry else 0,.31 if carry else 0,'smile' if carry else 'warm',True)

def torso(x,y,z,c=blue,s=1):
    if c==blue:return kid.jacket(x,y,z,s)
    ball(c,(x,y,z),.694*s,.441*s,.95*s)
    for d in (-1,1):
        ball(cream,(x+d*.25*s,y-.386*s,z+.397*s),.317*s,.063*s,.134*s,(0,-.49*d,0))
    for i in range(3):ball(white,(x,y-.44*s,z+s*(.116-.21*i)),.052*s)
def arm(p,q,c=blue,w=.218):
    if c==blue and num not in (7,24,26):return kid.sleeve(p,q,w)
    v=V(q)-V(p);rot=v.to_track_quat('Z','Y').to_euler()
    ball(c,V(p)+v*.45,w*1.15,w*1.15,v.length*.55,rot)
    for i,col in enumerate([cream,c]):ball(col,V(p)+v*(.77+.076*i),w*1.09,w*1.09,w*.43,rot)
def hand(x,y,z,d=1,s=1):
    if num not in (3,7):return kid.palm(x,y,z,d,s)
    ball(skin,(x,y,z),.216*s,.165*s,.158*s)
    for j in range(4):
        ball(skin,(x+(j-1.5)*.086*s,y-.113*s,z-.017*s),.061*s,.128*s,.097*s,(.33,.12,0))
    ball(skin,(x+d*.17*s,y-.052*s,z+.076*s),.096*s,.135*s,.089*s)
@editable('Eraser')
def eraser(x,y,z,split=0,turn=0):
    box('ff9498',(x,y,z+.075),(.408,.22,.15),.03,(0,0,turn),'Blue sleeve')
    box('4382bf',(x+.048,y,z+.077),(.244,.228,.156),.012,(0,0,turn))
    for i in range(3):box(cream,(x+.075*i-.03,y,z+.158),(.038,.159,.006))
    if split!=1:
        x-=.31
        box('ff9498',(x,y,z+.075),(.203,.218,.15),.025,(0,0,turn),'Short half')
        box('4382bf',(x-.013,y-.112,z+.094),(.19,.012,.025),.004,(0,.13,turn))
        ball(wine,(x-.025,y,z+.15),.018)
def roomwall():
    box('ecb57d',(0,4,2),(18,.23,9))
    for j in range(-5,6):
        for i in range(5):box(('e4c29a','e8c89b')[(i+j)%2],(j*.81,3.835,i*.81-.4),(.8,.113,.8))
    for k in (1.5,3.27):
        box(oak,(0,3.56,k),(10,.79,.115))
        for i in range(-7,8):
            x=i*.64
            h=r(.37,.69)
            cyl(random.choice((jade,cream,blue,white)),(x,3.46,k+h/2+.08),.228,h)
            cyl(random.choice((red,gold,wood)),(x,3.46,k+h+.114),.24,.075)
            petals(x,3.23,k+.11+h/2,.098)
    for x in (-2,2):
        cyl(gold,(x,2.4,4.43),.04,2)
        ball(jade,(x,2.4,3.46),.5,.5,.239)
        bulb((x,2.4,3.23),26 if num in (10,27) else 81,.19)
@editable('Frame')
def frame(y,z=1.55):
    for d in (-1,1):
        box('134b3c',(2.4*d,y,z),(.48,.32,7))
        box(jade,(2.14*d,y-.08,z),(.14,.38,6))
        box(forest,(0,y,z+d*1.735),(5.3,.5,.217))
        for j in range(6):ball('d08a57',(d*(2.79+.146*j),y,z),.175,.34,2.65)
    box(jade,(0,y,z+1.54),(4.35,.18,.093))
    box(forest,(0,y-.09,z-1.57),(5,.74,.19))
    sew([[(-2.25,y-.462,z-1.57),(2.25,y-.462,z-1.57)]],'c19b5e',.119,.009)
    star(red,-1.71,y-.15,z+1.35,.254)
    flake(1.43,y-.195,z+1.37,.31)
    rod(gold,(-2.09,y-.31,z+.62),(-1.59,y-.31,z+.62),.063)
    ball(gold,(-1.62,y-.31,z+.62),.092)
    sock(-1.785,y-.411,z+.04,.91)
@editable('Pen')
def pen(p):
    v=V((-.323,.117,.872))
    rod('e7ae46',p,V(p)+v,.053)
    rod(gold,V(p)+v*.86,V(p)+v*.927,.055)
    rod(walnut,p,V(p)-v*.14,.024)
    rod(red,V(p)+v*.92,V(p)+v*1.05,.059)
def writing():
    table(12,3)
    box(walnut,(0,0,-1.6),(12,12,.2))
    skyline(6)
    frame(2.6,1.72)
    for i in range(8):box(forest,(-5+i*1.4,4.6,2),(.06,.1,6))
    with node('Edit_Child'):
        torso(.23,1,.44)
        face(.21,.754,1.649,1,.174,.279,-.123,'focus')
        arm((-.24,.83,.67),(-.69,-.21,.224));kid.palm(-.714,-.208,.229,1,1,'write')
        arm((.75,.83,.64),(.951,-.039,.172));hand(.947,-.043,.185,-1)
    with node('Edit_Letter'):
        box(white,(0,-.32,.025),(2.04,1.26,.037),.016,(0,0,.094))
        for i in range(3):
            for j in range(6):box('766357',(-.512+.19*j,-.116-i*.136+j*.018,.046),(.143,.021,.006))
    pen((-.59,-.44,.162))
    mug(-1.523,-.23,0);eraser(-.95,-1.01,0)
    book(1.9,-.68,.014,.71)
    for i in range(3):ball(orange,(-2.36+r(-.18,.23),r(-.83,-.22),.206),.239)
    nightlight()
    camera((1.71,-6.87,3.24),(0,.19,1.199),45,.26,(.1,0,1.03))
def frost_ledge():
    # A narrow fringe of frost catching the light at hand level.
    g=random.Random(264)
    for j in range(108):
        x=g.uniform(-2.22,2.22)
        y=g.uniform(-1.411,-1.137)
        if -.94<x<-.39 or .59<x<1.21:continue
        ball(g.choice([white,cream,'dce2d3']),(x,y,.19),g.uniform(.004,.055),g.uniform(.004,.012),g.uniform(.002,.012))
    for j in range(31):
        ball('ac784a',(g.uniform(-2.22,2.22),-1.396,.173),g.uniform(.013,.137),.008,.006)
def window():
    gift=num in (10,27)
    roomwall()
    crouch=num==9 or 16<=num<=22
    frame(-.94,1.66)
    table(12,8,-.12 if not crouch else .081)
    for d in (-1,1):
        box(wood,(2.45*d,2.5,.5),(2.7,1.57,1.34))
        box(cream,(2.45*d,2.5,1.177),(2.9,1.7,.101))
    mug(-1.49,1.925,1.231);eraser(-1.948,1.877,1.231,1)
    cord(gold,[(1.89,2.66,1.21),(1.89,2.66,2.09),(1.62,2.62,2.18),(1.38,2.62,2.08),(1.38,2.62,1.9)],.048)
    if crouch:
        knock=num==17
        with node('Edit_Stool'):
            box(wood,(-.706,.11,.931-.054*knock),(1.26,.841,.162),.087,(0,.094*knock,0),name='Stool')
            sew([[(-1.235,-.314,.935-.105*knock),(-.177,-.314,.935-.005*knock)]],'f7c685',.087,.007)
            for x in (-1.18,-.237):
                for y in (-.19,.38):
                    short=y<0 and x>-.5
                    box(oak,(x,y,.469+.064*short-.096*(knock and x>-.5)),(.155,.165,.81-.12*short))
                    if short:
                        box(cream,(x,y-.08,.405-.096*knock),(.058,.018,.168),.009,(0,.29,0))
        ex={16:.62,17:.62,18:.62,19:.117,20:.322,21:.021}.get(num,-.114)
        tall=num in (16,17,18,19)
        with node('Edit_Eraser'):
            box(pink,(ex,-.219,.166+.064*tall),(.421,.266,.154),.04,(1.571*tall,0,0),name='Wedge')
            box(blue,(ex+.042,-.349+.049*tall,.177+.032*tall),(.28,.024,.033))
        with node('Edit_Child'):
            torso(.869,.641,.728)
            for d in (-1,1):ball(blue,(1.13+d*.31,.493,.37),.29,.31,.35)
            arm((.48,.531,1.112),(-.65,.014,1.134));hand(-.71,.029,1.151)
            hx,hz=(-.234,1.15-knock*.102) if num in (16,17,22) else (ex+.34,.273+.064*tall)
            arm((1.31,.41,.95),(hx,-.251,hz));hand(hx,-.256,hz,-1)
            face(.416+.225*(num in (16,17,22)),.182,1.769+.121*(num in (16,17,22)),.957,-.284+.191*(num in (16,17,22)),.435,-.309,'focus')
        camera((-.7,-7.1,1.74),(0,.03,1.319),44,.31,(0,-.25,.79))
    else:
        with node('Edit_Child'):
            torso(.165,-.003 if gift else .14,.644)
            face(.16,-.342 if gift else -.157,1.932 if gift else 1.984,1.077,.224 if gift else -.124,.265 if gift else -.04,-.171,'o' if gift else 'smile')
            if gift:
                arm((.655,-.084,.83),(.884,-1.056,.301),w=.254);hand(.884,-1.133,.274,-1,1.14)
                arm((-.33,-.146,.792),(-.654,-1.34,.617),w=.254);kid.palm(-.714,-1.476,.608,1,1.23,'receive')
            else:
                box(cream,(.12,-1.113,1.02),(2.301,.063,1.452),.033,(0,-.062,0),'Secret')
                for d in (-1,1):
                    arm((.16+.48*d,.021,.75),(.116+d*1.203,-.959,.897),w=.202)
                    kid.palm(.121+d*1.191,-1.205,.921+.088*d,-d,1,'hold')
                for d in (-1,1):
                    cord('c5c595',[(.09,-1.154,1.461),(.31*d,-1.154,1.179),(.156*d,-1.154,1.192),(.402*d,-1.154,.938),(.2*d,-1.154,.957),(.559*d,-1.154,.661),(.055,-1.154,.64)],.014)
                star('c9b785',.103,-1.164,1.476,.105)
        if gift:
            mitten(-1.367,-1.967,.417,.828)
            camera((.61,-7.626,2.846),(.019,-.627,1.348),64 if num==27 else 49,.488,(0,-1.176,1.242))
            frost_ledge()
            if num==27:
                with node('Edit_Snow'):flake(-.701,-1.844,.841,.208,'!ffe5c8')
                g=random.Random(166)
                for j in range(84):
                    x=g.uniform(-2.36,2.36);z=g.uniform(.016,3.1)
                    if -.72<x<1.1 and 1.1<z<2.5:continue
                    ball(white,(x,g.uniform(-3.1,-1.87),z),g.uniform(.003,.017))
        else:camera((.584,-7.69,2.04),(0,-.36,1.48),43,.296,(0,-.755,1.42))
    if gift:
        light((-1.85,1.126,4.85),415,'ffb574',1.26,(0,-.28,1.87))
        light((-.74,-1.74,.94),1.5,'ffe0ad',.28)
    light((-2.4,-2.6,3.17),99 if gift else 168,'ffd2a0',1.97,(0,0,1.23))
    light((2,-3,2),39 if gift else 72,'acccff',3,(0,0,1))
    light((0,2,3.3),84 if gift else 356,'ffaf54',3,(0,0,1))
sets.update({2:writing,9:window,10:window,11:window,27:window})


@editable('Plant')
def plant(x,y,z,s):
    cyl('b35132',(x,y,z+.13*s),.165*s,.26*s)
    cyl(orange,(x,y,z+.247*s),.19*s,.064*s)
    for i in range(6):
        t=i*tau/6
        ball(('417847','719433','20674c')[i%3],(x+.102*s*cos(t),y+.104*s*sin(t),z+.417*s),.065*s,.067*s,r(.16,.29)*s,(-.6*sin(t),.6*cos(t),0))
@editable('Mailbox')
def mail(x,y,z,s):
    cyl(red,(x,y,z+.77*s),.334*s,1.548*s)
    for h,c,a in ((.102,night,.358),(.274,gold,.345),(1.377,wine,.35),(1.506,red,.406)):
        cyl(c,(x,y,z+h*s),a*s,.076*s)
    ball(red,(x,y,z+1.562*s),.371*s,.371*s,.153*s)
    ball(gold,(x,y,z+1.719*s),.057*s)
    box(wine,(x,y-.322*s,z+1.207*s),(.517*s,.14*s,.213*s))
    box(ink,(x,y-.404*s,z+1.205*s),(.421*s,.021*s,.11*s))
    sew([[(x+.334*s*sin(a),y-.334*s*cos(a),z+h*s) for a in [j*tau/32 for j in range(33)]] for h in (.39,1.05)],'f8c580',.068*s,.0065*s)
    box(gold,(x,y-.336*s,z+.741*s),(.306*s,.054*s,.442*s))
    box(cream,(x,y-.368*s,z+.738*s),(.259*s,.027*s,.372*s))
    for j in range(4):box(wood,(x,y-.388*s,z+(.634+j*.061)*s),(.151*s,.013*s,.016*s))
def lift_family():
    global parent
    parent=group('Edit_Family',(2.616,-1.573,.1),(0,0,.531),.323)
    with node('Edit_Mother'):mother(True)
    with node('Edit_Child'):
        for d in (-1,1):
            ball(blue,(1.143+d*.211,-.684,2.083),.184,.195,.518,(-.41,.154,0))
            ball(oak,(1.116+d*.209,-.946,1.67),.192,.233,.164)
        arm((.698,-.521,2.966),(.491,-.859,2.531),blue,.15)
        kid.palm(.49,-.887,2.513,1,.694,rotation=(.47,0,-.27))
        torso(1.037,-.529,2.861,blue,.713);face(1.032,-.549,3.785,.696,0,.115,.536,'smile')
        felt('flannel',(1,-.537,3.229),(.549,.42,.18),name='Child scarf')
        arm((1.341,-.616,2.91),(2.467,-.731,3.079),blue,.144)
        kid.palm(2.54,-.736,3.043,-1,.77,rotation=(.11,-.34,1.48))
    with node('Edit_Letter'):
        box(white,(2.862,-.618,3.169),(1.014,.627,.054),.019,(.43,-.13,.61))
    parent=None

def street(exterior_only=False):
    global parent
    box(oak,(0,.19,-.231),(9,4.51,.437),.154)
    box(gold,(0,.19,-.102),(9.017,4.53,.053))
    box('ac9785',(0,.15,.008),(8.92,4.41,.111))
    for i in range(-6,7):box('dec29c',(i*.661,-.779,.094),(.65,.657,.118))
    for j in range(-3,4):box(cream,(j*1.17,-1.556,.072),(.617,.061,.012))
    parent=group('Edit_House')
    box('dda66c',(0,.949,2.511),(4.668,2.155,4.918),.082)
    for z in (.311,4.942,5.06):box(forest if z<1 else 'a77956',(0,.95,z),(4.77,2.25,.381 if z<1 else .125))
    hem(0,-.13,2.61,4.49,4.36,.136,.012,'bc7946')
    sew([[(-4.26,-2.056,.116),(4.26,-2.056,.116)]],'f3dbad',.141,.011)
    for x in (-2.17,2.193):
        cyl('616976',(x,-.217,2.581),.042,4.96)
        for i in range(5):cyl(oak,(x,-.217,.942+i*.932),.064,.05)
    if not exterior_only:cyl('6c8191',(-1.497,.776,5.414),.45,.592)
    for i in range(0 if exterior_only else 3):cyl(night,(-1.497,.776,5.234+i*.21),.464,.045)
    rod(ink,(1.46,.606,5.06),(1.46,.606,5.863),.021)
    for j in range(3):rod(ink,(1.2,.606,5.61+.08*j),(1.724,.606,5.61+.08*j),.015)
    for floor in range(5):
        z=.641+.942*floor
        if floor:
            box(oak,(0,-.14,z),(.388,.128,.809))
            for j in range(3):box(lamp if j!=floor%3 else night,(0,-.21,z-.244+j*.24),(.223,.045,.187))
        else:
            box(forest,(0,-.176,.634),(.863,.134,.962))
            for j in (-1,1):box(lamp,(j*.185,-.246,.828),(.28,.043,.358))
            for j in range(2):box('928986',(0,-.49+j*.149,.166+j*.074),(1.154,.615-j*.174,.094))
        for d in (-1,1):
            x=d*1.192
            if floor==0 and d==1:
                for j in range(10):
                    X=x+(j%5-2)*.244; Z=z+j//5*.286-.14
                    box('3b645e',(X,-.242,Z),(.228,.27,.264))
                    box(ink,(X,-.378,Z+.052),(.17,.01,.033))
                    ball(gold,(X,-.394,Z-.051),.021)
                continue
            focus=(floor==3 and d==1)
            framecol=forest if focus else ('69504a','884539','554945')[floor%3]
            box(framecol,(x,-.183,z),(1.354,.171,.773))
            for j in (-1,0,1):
                box('!ffce73' if focus else random.choice(['ffbe63',lamp,'7fa0b6','f47f43',lamp]),(x+.393*j,-.281,z),(.333,.033,.606))
            box(framecol,(x,-.322,z+.104),(1.247,.071,.054))
            for h in (-.394,.411):box(framecol,(x,-.242,z+h),(1.49,.385,.086))
            if focus:
                if num!=41:sock(x-.391,-.41,z-.026,.362)
                if exterior_only:
                    box('286164',(x+.393,-.311,z),(.333,.019,.604))
                    with node('Edit_Cutout'):flake(x+.393,-.352,z+.117,.153)
                else:flake(x+.421,-.352,z+.176,.157)
                star(red,x-.372,-.363,z+.221,.091);plant(x+.228,-.369,z-.368,.583)
                light((x,-.666,z),6,'ffbc5b',.42)
            elif floor==3:
                box(cream,(x,-.602,z-.162),(1.423,.149,.739),.091)
                for j in range(8):petals(x-.504+j%4*.332,-.686,z-.344+j//4*.33,.143)
                for j in (-1,1):box(wood,(x+j*.54,-.675,z+.174),(.065,.109,.158))
            elif floor==2:
                for j in (-1,1):plant(x+j*.298,-.433,z-.346,.644)
                for j in range(-4,5):rod(ink,(x+j*.142,-.549,z-.35),(x+j*.142,-.549,z+.033),.013)
                rod(ink,(x-.67,-.549,z+.04),(x+.67,-.549,z+.04),.031)
            elif floor==1 and d==1:
                cyl(night,(x,-.346,z),.187,.052,(pi/2,0,0))
                for j in range(3):ball(aqua,(x,-.38,z),.167,.023,.023,(0,j*pi/3,0))
            elif floor==4:
                for j in (-1,1):box('f5905a',(x+j*.48,-.354,z),(.18,.042,.578))
    parent=None
    # Rooftop tabby
    with node('Edit_Cat'):
        x=.415 if num!=15 else .978
        ball(orange,(x,.23,5.289),.4,.236,.204)
        ball(orange,(x-.275,.087,5.434),.239,.206,.214)
        for d in (-1,1):
            ball(orange,(x-.275+.141*d,.094,5.594),.073,.078,.151,(0,d*.32,0))
            ball(ink,(x-.275+.083*d,-.107,5.46),.021,.016,.033)
            ball(cream,(x-.275+.038*d,-.117,5.393),.051,.029,.037)
            ball(oak,(x+.116*d,.203,5.408),.03,.173,.089)
        ball('713537',(x-.275,-.146,5.406),.025,.018,.019)
        for d in (-1,1):
            ball('fc9471',(x-.275+.128*d,.019,5.59),.038,.028,.091,(0,d*.32,0))
            for j in range(2):
                rod('f6e0c1',(x-.275+d*.084,-.109,5.397-j*.021),(x-.275+d*.201,-.115,5.424-j*.061),.004)
        sew([[(x+.023,-.004,5.277),(x+.237,.028,5.311)]],'a24929',.046,.006)
        cord(orange,[(x+.326,.149,5.248),(x+.517,.15,5.343),(x+.56,.148,5.509),(x+.507,.145,5.621)],.056)
    for d in (-1,1):
        x=d*3.341
        box('c58d5d',(x,1.082,.916),(1.84,1.894,1.698))
        box(night,(x,.081,.809),(1.681,.171,1.334))
        for j in range(9 if d<0 else 5):box('637578',(x,-.025,1.361-j*.136),(1.5,.13,.123))
        sew([[(x-.827,-.613,1.632),(x+.827,-.613,1.632)]],'c59358',.077,.007)
        for j in range(9):box(red if j%2 else cream,(x+(j-4)*.207,-.209,1.711),(.215,.87,.104),.024,(.3,0,0))
        plant(x+.614,-.38,.114,.964)
    with node('Edit_Ladder'):
        for j in (-1,1):rod(wood,(-3.57+j*.251,-.737,.106),(-3.57+j*.251,.13,2.426),.038)
        for i in range(8):rod(gold,(-3.84,-.646+i*.101,.347+i*.273),(-3.302,-.646+i*.101,.347+i*.273),.029)
    with node('Edit_Bike'):
        for j in (-1,1):ring(night,(-2.266+j*.373,-.762,.402),.268,.03,True)
        cord(jade,[(-2.635,-.761,.404),(-2.212,-.761,.779),(-1.9,-.761,.402),(-2.34,-.761,.407),(-2.635,-.761,.404)],.032)
        cord(night,[(-1.89,-.761,.404),(-2.284,-.761,.951),(-2.127,-.768,.984)],.024)
        box(ink,(-2.468,-.762,.777),(.236,.119,.072))
    with node('Edit_Light'):
        rod(ink,(2.887,-.812,.127),(2.887,-.812,2.599),.057)
        cord(night,[(2.883,-.812,2.591),(2.717,-.812,2.717),(2.461,-.812,2.622),(2.417,-.812,2.492)],.05)
        ball(forest,(2.42,-.812,2.476),.218,.223,.111)
        bulb((2.42,-.812,2.365),26,.112)
    mail(3.456,-.99,.134,.777)
    if exterior_only:return
    skyline(8)
    table(15,10,-.45)
    nightlight()
    if num in (1,15):
        parent=group('Edit_Child',(-.92,-1.394,.066),(0,0,-2.613),.517)
        torso(0,0,1.322)
        face(0,0,2.455,1,.14,-.31)
        for d in (-1,1):
            ball(blue,(d*.278,0,.476),.231,.23,.478)
            ball(oak,(d*.278,-.066,.131),.252,.309,.131)
            arm((d*.45,0,1.668),(d*.68,0,.971))
            kid.palm(d*.696,0,.857,-d,rotation=(1.27,0,0))
        ball(red,(0,0,1.773),.789,.649,.231)
        ball(red,(.581,.314,1.261),.198,.171,.631,(0,-.35,0))
        parent=None
        camera((3.75,-14.8,5.489),(0,.02,2.617),47,.32)
    elif num in (3,53):
        lift_family()
        light((2,-3,3),87,'fff1d6',2,(3,-1,1))
        camera((4.201,-5.04,1.971),(2.931,-1.19,.996),43 if num==53 else 48,.454,(2.933,-1.674,1.021))
    else:
        rafters()
        camera((-3.331,-14.24,6.016),(0,.048,2.437),43,.269)
sets.update({1:street,3:street,8:street,15:street})


def rafters():
    for d in (-1,1):
        box(oak,(d*5.9,4.5,3.34),(.48,.55,8.42))
        box(wood,(d*3.919,4.49,5.98),(.404,.51,5.343),.042,(0,-.882*d,0))
        for z in (.11,1.3,2.5,3.7):
            box(oak,(d*5.3,3.7,z),(3.4,.73,.144))
            for k in range(8):
                x=d*(4.024+k*.35)
                h=r(.377,1.054)
                box(random.choice((jade,red,gold,blue,oak)),(x,3.67,z+.07+h/2),(.303,.53,h))
                box(gold,(x,3.401,z+.28),(.306,.051,.055))
    for j in range(2):
        pts=[]
        for i in range(31):
            x=(i-15)*.425;z=3.4+.068*x*x+(j-.5)*x*.32+j*.427
            pos=(x,3.144+j*.55,z)
            pts.append(pos)
            ball(lamp,pos,.052+r(0,.051))
            if i%5==3:star(lamp,x,3.12+j*.55,z-.125,.163)
        cord(oak,pts,.021)
def letter(x,y,z,c,s=1,yaw=0):
    global parent
    prev=parent;parent=group('Letter',(x,y,z),(0,0,yaw),s)
    box(c,(0,0,.05),(1.52,.957,.096),.045)
    hem(0,0,.099,1.417,.857,.071,.005,'a87853',True)
    cord('b47754',[(-.727,.445,.096),(0,-.063,.103),(.727,.445,.096)],.012)
    cyl(wine,(0,-.036,.123),.146,.075)
    cyl(red,(0,-.036,.162),.119,.023)
    star(gold,0,-.056,.185,.061).rotation_euler.x=0
    box(gold,(.571,-.316,.104),(.213,.227,.017))
    parent=prev
@editable('Cloud')
def cloud(x,y,z,s):
    for j in range(6):
        t=j*tau/6
        ball(CLOUD,(x+cos(t)*.303*s,y+sin(t)*.218*s,z),.316*s,.269*s,r(.215,.34)*s)
    ball(CLOUD,(x-.062*s,y,z+.232*s),.361*s)
def workshop(letters=False):
    skyline(9);rafters();nightlight()
    table(12,6)
    for d in (-1,1):
        x=3.14*d
        rod(oak,(x,1.72,3.4),(x,1.72,7),.036)
        cyl(gold,(x,1.72,3.429),.144,.338)
        ball(jade,(x,1.72,3.169),.559,.559,.311)
        cyl(gold,(x,1.72,3.043),.565,.068)
        bulb((x,1.72,2.904),74,.206)
        cloud(d*2.204,5.31,2.687,.966)
    if num==5 or letters:
        for i,(x,y,count) in enumerate([(-2.55,-.427,9),(2.471,-.32,6),(-.02,.35,13),(-2.367,1.56,17),(1.939,1.391,19)]):
            if letters:x,y=[(-2.651,-.48),(2.78,-.439),(-.211,.126),(-1.437,1.435),(1.459,1.367)][i]
            with node('Edit_Letters'):
                for k in range(count):letter(x+r(-.105,.105),y,.107*k,random.choice((cream,aqua,pink,white,gold)),1,r(-.34,.34))
        if not letters:
            with node('Edit_Letter'):
                letter(-.365,-1.363,.012,white,1.23,.143)
        for i in range(2):box(night,(0,-2.06-i*.421,.025),(11,.061,.068))
        for i in range(30):box(oak,(-5.04+i*.35,-2.274,.031),(.138,.743,.059))
        with node('Edit_Train'):
            box(red,(1.849,-2.228,.365),(1.749,.685,.294))
            cyl(jade,(1.64,-2.25,.71),.291,1.178,(0,pi/2,0))
            cyl(gold,(1.119,-2.25,.71),.309,.109,(0,pi/2,0))
            bulb((1.034,-2.263,.712),8,.143)
            box(red,(2.323,-2.253,.923),(.641,.633,.884))
            hem(2.323,-2.574,.969,.514,.568,.082,.009,cream)
            sew([[(1.058,-2.573,.39),(2.657,-2.573,.39)]],cream,.083,.008)
            star('f4ce73',2.325,-2.587,.624,.071)
            box(lamp,(2.323,-2.58,.969),(.406,.043,.43))
            box(forest,(2.32,-2.256,1.399),(.837,.82,.127))
            cyl(night,(1.438,-2.25,1.121),.115,.49)
            cyl(gold,(1.438,-2.25,1.356),.146,.104)
            for i in range(3):
                x=1.316+i*.506
                cyl(night,(x,-2.592,.26),.232,.156,(pi/2,0,0))
                cyl(gold,(x,-2.68,.26),.147,.029,(pi/2,0,0))
                embroidered_ring(x,-2.671,.26,.192,14,'bc9f6e',.008)
                for d in (-1,1):ball(walnut,(x+.042*d,-2.701,.26),.02,.012,.02)
                rod('ffdfa4',(x-.04,-2.716,.26),(x+.04,-2.716,.26),.009)
            for i in range(4):ball(white,(1.421-i*.188,-2.242,1.552+i*.157),.066+i*.019)
        camera((-2.87,-10.284,4.726),(0,0,1.122),40 if letters else 43,.188,(0,-1.31,.57))
    elif num==6:
        for x in (-1.494,0,1.494):
            with node('Edit_Plate'):
                cyl(oak,(x,-1.31,.084),.574,.143)
                cyl(gold,(x,-1.31,.163),.614,.106)
                embroidered_ring(x,-1.31,.217,.476,30,'99522c',.009,True)
                ring(gold,(x,-1.31,.235),.574,.061)
        box(oak,(0,.156,.17),(6.827,1.665,.332))
        for i in range(4):cyl(gold,(-2.255+i*1.51,.046,.421),.568,.143)
        sew([[(-3.237,-.676,.19),(3.237,-.676,.19)]],'dfa46a',.099,.012)
        cloud(-2.217,0,.898,1.012)
        with node('Edit_Wind'):
            ball('32adb6',(-.735,0,1.028),.47,.467,.572)
            cyl('28bcb7',(-.735,0,1.508),.19,.382)
            cyl(gold,(-.735,0,1.681),.245,.094)
            cyl(wood,(-.735,0,1.811),.154,.219)
            for a in (-1,1):
                ball('f5cd76',(-.735+.173*a,-.394,1.261),.025)
            star('ffedbb',-.735,-.432,1.27,.082)
            for j in range(2):
                cord(white,[(-1.061+i*.054,-.491+.003*(i-6)**2,.857+.214*j+.083*sin(i*.509)) for i in range(13)],.02)
        with node('Edit_Fire'):
            for i in range(3):
                ball('ec420f',(.577+.18*i,0,.891),.122,.118,.34 if i!=1 else .525,(0,.354*(i-1)+.192,0))
                ball(fire,(.59+.155*i,-.088,.777),.091,.101,.208 if i!=1 else .333,(0,.222,0))
            light((.775,-.203,.845),2,'ff7b29',.182)
            ball('@ffe3c3',(.766,0,1.114),.53,.53,.699)
            ball(gold,(.766,0,1.803),.115)
        with node('Edit_Paper'):
            for j in range(7):box('fff5dd',(2.302,0,.52+j*.081),(1.018,.86,.074),.016,(0,0,r(-.438,.48)))
        camera((.511,-8.25,3.45),(0,0,.943),39,.327)
    else:
        with node('Edit_Snow'):
            flake(0,-.507,1.988,1.214)
        for d in (-1,1):
            with node('Edit_Hand'):
                fitted_arm((d*1.56,-1,.026),(d*1.12,-.85,.878),'teal',.29)
                kid.palm(d*1.12,-.856,.982,-d,1.31,'receive',rotation=(-1.087,0,-.78*d))
        for s in (1.918,2.085,3.221):
            pts=[(s*sin(i*tau/6),1.694,2.34+s*cos(i*tau/6)) for i in range(7)]
            cord(gold if s<2 else wood,pts,.045 if s<2 else .175)
        for i in range(6):
            t=i*tau/6
            rod(wood,(1.918*sin(t),1.694,2.34+1.918*cos(t)),(4*sin(t),1.694,2.34+4*cos(t)),.092)
        for j in range(18):flake(r(-3.57,3.57),r(.74,2.51),r(.34,3.944),r(.035,.153))
        camera((.162,-8.35,1.041),(0,-.32,1.912),46,.178,(0,-.516,2))
    if num!=7:
        cyl(gold,(1.32,.74,1.322),.046,2.466);star(red,1.32,.722,2.545,.417)
        if num==6:
            box(cream,(1.32,.658,1.766),(.878,.064,.927),.023,(0,-.138,0))
            star(gold,1.526,.619,1.521,.105)
        box(gold,(1.32,.572,2.213),(.25,.168,.34))
sets.update({5:workshop,6:workshop,7:workshop})


def surround():
    # Behind the reader. Positive Y faces the window or the workbench.
    global parent
    for k in range(1,8):
        parent=group('Night street' if num>=9 else 'Cloud loft',(0,-4,0),(0,0,k*pi/4))
        if num>=9:
            for i in range(5):
                x=i*3-6
                h=r(-4,4)
                box(night,(x,17,h-8),(3,3,16))
                for j in range(6):
                    for d in (-1,1):box(random.choice((lamp,'245b85',gold)),(x+d*.687,15.45,h-.912-j*1.773),(.805,.143,1.12))
        else:
            box('223358',(0,12,2),(10.186,.276,12))
            for i in range(28):ball(random.choice((ice,white,lamp)),(r(-4.83,4.83),11.69,r(-.833,7.11)),r(.023,.066))
            box(oak,(4.34,10.656,2),(.483,.546,12))
            box(wood,(0,10.844,5.68),(9.3,.481,.43))
            rod(oak,(4.34,10.656,5.74),(0,0,9.4),.204)
            for j in range(13):ball(lamp,((j-6)*.731,10.234,4.611+.019*j*(j-12)),.086)
            cloud(-2.91,10.461,2.34,1.927)
            if k==4:
                box(oak,(0,9.19,.32),(4.821,1.11,5.9))
                box(ink,(0,8.58,-.44),(3.871,.26,3.653))
                for i in range(9):ball(fire,((i-4)*.32,8.25,-.887),.349,.391,r(.593,1.182))
                ring(gold,(0,8.4,2.32),.79,.097,True)
                for d in (-1,1):sock(1.505*d,8.276,1.276,.67)
            else:
                for i in range(8):book(-3+i*.91,9.49,-1.64+(i%4)*.369,.882)
                box(oak,(0,9.49,-1.847),(8.15,1.55,.414))
        parent=None
    if num<9:
        cyl(oak,(0,-4,-2.631),13,.304)
        for i in range(6):rod(gold,(0,-4,9.2),(4*cos(i*pi/3),4*sin(i*pi/3)-4,8.47),.121)
        flake(0,-3.92,8.18,1.2)
    else:box('162339',(0,-6,-8),(45,45,.5))
def desk():
    skyline(7);table(18,10)
    for i in range(7):box(walnut,(i*1.67-5.1,3.785,3),(.126,.216,7))
    for h in (1.691,4.529):box(oak,(0,3.83,h),(16,.2,.12))
    with node('Edit_Carton'):
        box('b47c4b',(-2.244,1.56,.63),(2.93,1.875,1.227))
        hem(-2.244,.619,.64,2.739,1.022,.126,.012,'e2b985')
        box('efe1b7',(-2.96,.606,.655),(.761,.041,.375),.019)
        hem(-2.96,.581,.655,.664,.291,.067,.006,'aa6342')
        star(wine,-2.96,.574,.659,.105)
        box('cb9659',(-2.244,2.479,1.609),(2.93,.06,.957),.029,(-.294,0,0))
        for i in range(7):
            x=-3.308+i*.334
            box(random.choice((jade,red,night,blue,cream)),(x,1.58,1.31),(.309,1.194,r(.414,1.293)),.035,(0,.122,0))
            box(gold,(x,.99,1.462),(.307,.037,.066))
    with node('Edit_Computer'):
        box(night,(1.838,1.48,.081),(2.984,1.872,.139))
        box('4a4b59',(1.839,2.374,1.061),(2.949,.095,1.959),.041,(-.158,0,0))
        box('497daf' if num==4 else night,(1.839,2.292,1.061),(2.791,.052,1.836),.035,(-.158,0,0))
        if num==4:
            for i in range(2):
                box(ice,(1.599,2.127,1.429-i*.456),(1.766,.033,.311))
                ball(cream,(2.828,2.128,1.428-.456*i),.159)
        for i in range(12):
            for j in range(4):box('41445a',(.613+i*.22,1.527+j*.173,.178),(.185,.156,.061))
    with node('Edit_Meal'):
        ball(white,(-2.415,-.397,.369),.599,.599,.468)
        cyl(wood,(-2.415,-.397,.739),.524,.068)
        ring(blue,(-2.415,-.397,.74),.561,.044)
        for i in range(2):rod(oak,(-2.39+i*.144,-.536,.82),(-3.47+i*.22,-.236,1.716),.036)
    book(-.314,-.401,.053,1.479)
    with node('Edit_Key'):
        ring(gold,(1.451,-1.378,.078),.187,.049)
        cord(wine,[(1.31,-1.458,.094),(1.206,-1.609,.088),(1.04,-1.644,.088)],.026)
        for i in range(7):
            rod(red,(1.066,-1.645,.088),(.868+.018*sin(i),-1.651+.026*(i-3),.075),.017)
        cyl('cf9b53',(1.059,-1.643,.087),.05,.06,(0,pi/2,0))
        rod(gold,(1.585,-1.375,.086),(2.38,-1.215,.086),.067)
        for i in range(2):box(gold,(2.184+i*.16,-1.35,.091),(.095,.209,.104))
    mug(2.823,-.232,0)
    with node('Edit_Letter'):
        if num==4:letter(-.273,-.712,.548,cream,1.374,-.144)
        else:
            box(white,(.729,-.623,.312),(2.276,1.348,.043),.022,(0,.154,-.134))
            box(jade,(1.665,-1.233,.169),(.218,.065,.035))
            box('e49d65',(1.583,-.381,.25),(.327,.371,.053),.015,(0,.154,-.134))
            cyl(oak,(1.6,-.38,.288),.115,.025)
    nightlight()
    light((1,1.787,1.4),22,'7db2ff',.64)
    camera((2.783,-7.353,4.739),(-.079,-.217,.876),47 if num==4 else 54,.196,(-.012,-.93,.52))
sets.update({4:desk,12:desk})


def fir(standalone=True):
    # Each shoot has its own tangent, side buds, a darker underside and a fresh tip.
    verts=[];faces=[];indices=[]
    def spear(a,b,w,index):
        k=len(verts)
        verts.extend((a-w,a+w,b))
        faces.append((k,k+1,k+2));indices.append(index)
    up=V((0,0,1))
    def shoot(p,q,s):
        axis=(q-p).normalized()
        side=axis.cross(up).normalized()
        alt=side.cross(axis).normalized()
        for j in range(39):
            t=j/40
            base=p.lerp(q,t)
            a=2.39996*j
            ray=side*sin(a)+alt*cos(a)
            tip=base+(axis*r(.047,.12)+ray*r(.056,.133))*s*(1-.32*t)
            spear(base,tip,(side*cos(a)-alt*sin(a))*.012*s,random.choice((0,0,1,2,3)) if t<.89 else 3)
        spear(p,q,side*.022*s,4);spear(p,q,alt*.019*s,4)
    bend=.195 if standalone else .452
    def center(z):return V((bend*(z/5)**4,0,z))
    levels=15 if standalone else 10
    for i in range(levels):
        h=.658+i*(.281 if standalone else .446)
        radius=(1-i/levels)**.86*(1.624 if standalone else 1.536)
        n=(14 if standalone else 10)-i//2
        for j in range(n):
            t=i*1.586+j*tau/n+r(-.153,.153)
            axis=V((cos(t),sin(t),0));side=V((-sin(t),cos(t),0))
            L=radius*r(.812,1.144)
            def branch(t):
                z=t*.185-sin(pi*t)*.227*L+.061*t*i/15
                if not standalone:z=.316*(1-t)-.13*sin(pi*t)*L
                return center(h)+axis*t*L+up*z
            start=branch(0)
            for b in range(1,8):
                p=branch(b/7)
                shoot(start,p,1.144)
                for d in (-1,1):
                    v=(axis*r(.21,.36)+d*side*r(.2,.36)+up*r(-.045,.263))*(1-b/11)*(.55+L*.49)
                    tip=p+v
                    shoot(p,tip,1)
                    for f in (-1,1):
                        shoot(p+v*.45,tip+side*f*.149+up*r(.005,.15),.91)
                    if b>=(5 if standalone else 3) and r(0,1)<(.31 if standalone else .66):
                        for _ in range(13):
                            mid=p.lerp(tip,r(.06,1))+up*.063+side*r(-.046,.046)
                            spear(mid-axis*.055,mid+axis*.074+up*.014,side*r(.017,.044)+up*r(0,.029),5)
                            if not standalone:spear(mid-side*.07,mid+side*.081+up*.04,axis*.046+up*.03,5)
                start=p
    m=bpy.data.meshes.new('Abies')
    m.from_pydata(verts,[],faces)
    for c in ['0a211e','143934','305b42','5c8154','553313','dee7f1']:m.materials.append(mat(c))
    m.polygons.foreach_set('material_index',indices)
    put(m,'Fir needles',(0,0,0))
    cyl(oak,(0,0,2.582),.079,5.06)
    for i in range(5):cyl([walnut,oak,wood,gold,oak][i],(0,0,.069+.072*i),.432-i*.021,.078)
    box(pink,(.318,-.164,.038),(.259,.164,.065),.014,name='Pink wedge')
    box(blue,(.342,-.254,.038),(.149,.017,.021))
    if standalone:star(gold,.193,-.092,5.304,.402,.327)
    else:
        rod('553313',center(4.38),center(5.277),.037)
        star('!ffb339',.504,-.07,5.304,.327,.157)
    pts=[]
    nlights=224 if standalone else 103
    for i in range(nlights):
        f=i/nlights;t=(67 if standalone else 49)*f;z=.709+3.968*f+.076*sin(t*2.65)
        radius=(1-f)**.846*1.693+.108
        if not standalone:radius*=.84
        pos=center(z)+V((cos(t),sin(t),0))*radius
        pts.append(pos)
        ball('!ffd077',pos,r(.019,.041),name='Candle')
        if i%5==0:light(pos,6,'ffa042',.114)
    cord('362a17',pts,.009)
    if not standalone:return
    camera((1.39,-10.08,3.218),(.1,0,2.855),36,.58)
    light((-2,-4,6),461,'ffdea8',3,(0,0,2));light((3,2,6),585,'a4ccff',3,(0,0,3))
    light((0,-1,5.4),32,'ffbd64',.362)
    scene.world.color=(.007,.015,.043)
    scene.render.film_transparent=True
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.render.filepath=str(out/'fir.png')
sets[13]=fir
sets.update({i:window for i in range(16,23)})

# The child's memory and the mirror share one adult, down to the star on the glove.
from contextlib import contextmanager
@contextmanager
def node(name,p=(0,0,0),rot=(0,0,0),s=1):
    global parent
    previous=parent
    parent=group(name,p,rot,s)
    try:yield parent
    finally:parent=previous

def snow_wig():
    # A separate open cap. Short waves follow the hairline and tuck under the hat.
    def edge(a):
        c=cos(a)
        return 3.506+.316*c+.077*math.exp(-((c-.04)/.28)**2)
    def surface(a,z,h=0):
        q=(z-3.65)/.827
        r=sqrt(max(0,1-q*q))
        return V(((.896+h)*sin(a)*r,.021-(.779+h)*cos(a)*r,z))
    def dome(u,v):
        a=tau*u
        return surface(a,edge(a)+(4.477-edge(a))*v)
    kid.grid('Wig lining','snow hair',80,26,dome,lambda u,v,p:(u*3,v),cap=False)
    for i in range(-10,10):
        a=i*tau/20
        start=edge(a)+.025+.02*cos(i*2.6)
        phase=i*2.383
        def wave(u,v):
            t=tau*u
            bulb=math.sin(pi*v)**.53
            sweep=.085*sin(7*v+phase)+(.247 if i<2 else -.093)*v
            angle=a+sweep+.217*cos(t)*(.48+.52*bulb)
            z=start+(4.477-start)*v+.016*cos(t+phase)*math.exp(-11*v)
            relief=(.042+(.059+.083*bulb)*sin(t)+.009*sin(9*t+9*v+phase)+.004*cos(17*t-12*v))
            return surface(angle,min(z,4.477),relief*(1-v**4))
        kid.grid('Wavy white lock','snow hair',28,26,wave,lambda u,v,p:(u*.64,v),flip=True,fuzz=287,cap=True)
    # Roll each tuft around a tapered spiral in the plane tangent to the head.
    # The direction changes at the part, just above the left eyebrow.
    def ringlet(a,z,size,turn):
        side=V((cos(a),sin(a),0))
        outward=V((sin(a),-cos(a),0))
        up=V((0,0,1))
        center=surface(a,z,.063)
        def path(v):
            t=1.20+5.89*v
            r=(1-.84*v)*size
            return center+side*(turn*cos(t)*r*1.13)+up*(sin(t)*r)+outward*((v-.37)*.087+.021*sin(t))
        def curl(u,v):
            axis=(path(v+.001)-path(v-.001)).normalized()
            across=axis.cross(outward).normalized()
            flank=axis.cross(across)
            rad=size*(.584+.077*sin(5*v))*(.14+.86*sin(pi*v)**.39)
            theta=tau*u
            rad*=1+.044*sin(7*theta+4*v)+.022*cos(15*theta+6*v)
            return path(v)+(cos(theta)*across+sin(theta)*flank)*rad
        kid.grid('Rolled white curls','snow hair',24,35,curl,lambda u,v,p:(u*.54,v*.63),fuzz=121,cap=True)
    for i in range(-8,8):
        a=i*tau/16+.052
        ringlet(a,edge(a)+.128+.023*sin(i*5),.174+.015*cos(i*3.43),1 if i<0 else -1)
    # A second turn at each temple, with a softly scalloped curl over the ear.
    for d in (-1,1):
        for i in range(3):
            felt('snow hair',(d*(.806+.045*i),-.295+.216*i,3.682-.04*i),
                 (.16,.164,.187),(0,d*.24,d*i*.338),'Temple curl',129,.027)
        for i in range(4):
            a=1.91+i*.35
            felt('snow hair',(.80*d*sin(a),-.694*cos(a),3.32+.135*cos(a)),
                 (.198,.162,.175),(0,d*.39,d*a),'Nape curl',121,.028)

def waist_belt():
    # Sweep a rounded strap around the same elliptical centre and latitude
    # as the jacket. The inner edge seats in the wool, the outside clears
    # the folds and the nap even at the small of the back.
    section=[]
    for j,(dr,dz) in enumerate(((.021,.07),(-.015,.07),(-.015,-.07),(.021,-.07))):
        for k in range(5):
            t=pi*.5*(j+k/4)
            section.append((dr+.018*cos(t),dz+.018*sin(t)))
    n,m=96,len(section)
    verts=[];faces=[];uv=[]
    for i in range(n):
        a=tau*i/n
        for j,(offset,dz) in enumerate(section):
            z=1.737+dz
            taper=sqrt(1-((z-1.842)/.944)**2)
            verts.append(((.801*taper+offset)*sin(a),.025-(.607*taper+offset)*cos(a),z))
            ring=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
            faces.append(tuple((u%n)*m+v%m for u,v in ring))
            uv.extend((3*u/n,.34*v/m) for u,v in ring)
    mesh=bpy.data.meshes.new('Rounded strap')
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(mat(walnut))
    mesh.polygons.foreach_set('use_smooth',[True]*len(faces))
    mesh.uv_layers.new(name='Belt grain').data.foreach_set('uv',[coord for point in uv for coord in point])
    mesh.update()
    strap=put(mesh,'Waist belt',(0,0,0))
    kit.fluff(strap,walnut)
    box(gold,(0,-.632,1.737),(.433,.084,.308),.032,name='Brass buckle')
    box(walnut,(0,-.672,1.737),(.288,.042,.176),.019,name='Buckle inset')
    box(gold,(.112,-.708,1.737),(.163,.035,.032),.014,name='Buckle pin')

def uniform(key,festive,offering=False,on_shelf=False):
    coat='flannel' if festive else 'teal'
    if key=='wig':snow_wig()
    if key=='hat':
        def cap(u,v):
            a=u*tau;t=pi*v*.5
            bias=cos(t)*(1+.011*sin(a*11+3*v))
            return (.966*sin(a)*bias+.115*v*v, .034-.926*cos(a)*bias,4.024+.807*sin(t)+.062*sin(a)*bias)
        kid.grid('Scarlet crown','flannel',64,24,cap,lambda u,v,p:(u*3,v),fuzz=596,cap=True)
        felt('flannel',(.554,.058,4.496),(.561,.47,.31),(0,.21,0),'Falling crown',265,.022)
        felt('flannel',(.901,.046,4.227),(.206,.229,.412),(0,-.366,0),'Cap fold',154,.026)
        felt('wool',(1.03,-.031,3.94),(.251,.252,.254),name='Wool pompom',fuzz=1250,fold=.044)
        for i in range(24):
            a=tau*i/24
            felt('wool',(.884*cos(a),.797*sin(a),4.048+.064*cos(a)),(.189,.182,.162),(.22,0,a),'Twisted shearling',137,.018)
        star(gold,-.55,-.857,4.07,.128)
    if key=='beard':
        felt('cream',(0,-.442,2.926),(.675,.356,.536),name='Beard lining')
        for i in range(-4,5):
            k=i/4
            def wisp(u,v):
                a=u*tau
                f=max(.0001,sin(pi*v))**.54
                x=.61*k+(.138*k+.034*sin(7*v+i))*(v-.34)+.144*cos(a)*f
                y=-.713+.227*k*k-.072*sin(v*pi)+(.134+.012*cos(9*a+3*v))*sin(a)*f
                z=2.358+.29*k*k+.887*v+.039*sin(a)*f
                return x,y,z
            kid.grid('Combed beard','wool',28,24,wisp,lambda u,v,p:(u*.54,v*.78),flip=False,fuzz=374)
        if not on_shelf:kid.oval('inside',(0,-.918,3.049),(.089,.029,.079),name='Gentle smile')
        for d in (-1,1):
            felt('wool',(.234*d,-.9,3.167),(.276,.131,.121),(0,-d*.206,0),'Waxed moustache',344,.026)
            felt('wool',(.703*d,-.357,3.378),(.09,.122,.239),(0,.34*d,0),'Sideburn',122)
            if not on_shelf:felt('wool',(.295*d,-.718,3.663),(.167,.074,.058),(0,.116*d,0),'Frosted eyebrow',96)
    if key=='glasses':
        for d in (-1,1):
            ring(gold,(d*.302,-.795,3.432),.209,.025,True)
            cord(gold,[(d*.506,-.795,3.449),(d*.764,-.536,3.501),(d*.84,.02,3.459)],.028)
            if on_shelf:rod(wine,(d*.821,-.185,3.484),(d*.842,.035,3.456),.044)
        rod(gold,(-.096,-.797,3.451),(.096,-.797,3.451),.028)
    if key=='coat':
        felt(coat,(0,.025,1.842 if festive else 1.962),(.801,.607,.944 if festive else .812),name='Lined jacket',fuzz=1351,fold=.008)
        for j in range(16):
            z=1.445+.061*j
            y=.025-.61*sqrt(1-((z-(1.842 if festive else 1.962))/(.944 if festive else .812))**2)
            for d in (-1,1):
                kid.oval('thread',(.093*d,y,z),(.007,.009,.017),name='Lockstitch')
        if not festive:
            felt('teal',(0,0,2.798),(.515,.476,.213),name='Knitted neckband',fuzz=245,fold=.024)
            felt('teal',(0,.025,1.425),(.778,.557,.135),name='Ribbed hem')
        felt(coat,(0,0,2.382),(.724,.56,.595),name='Shoulder yoke',fuzz=362)
        for d in (-1,1):
            a=(.53*d,0,2.451)
            b=(-1.074,-.941,2.352) if offering and d<0 else (1.037*d,-.159,1.811)
            if num==56 and d==1:
                elbow=(.915,-.542,2.163)
                fitted_arm(a,elbow,coat,.24)
                felt(coat,elbow,(.261,.269,.26),name='Bent arm',fuzz=190)
                fitted_arm(elbow,(.907,-.996,2.767),coat,.222)
            else:fitted_arm(a,b,coat,.239)
            felt('wool',(.32*d,-.39,2.568),(.442,.109,.158),(0,-d*.456,0),'Shawl collar',224)
        for i in range(3):
            ball(gold if festive else cream,(0,-.577,2.371-.2*i),.071)
        if festive:
            for i in range(24):
                a=tau*i/24
                felt('wool',(.694*cos(a),.489*sin(a),1.337),(.139,.163,.135),name='Curly trim',fuzz=128)
            waist_belt()
    if key=='gloves':
        for d in (-1,1):
            offer=offering and d<0
            raised=num==56 and d==1
            pos=(.885,-1.044,2.996) if raised else (-1.203,-1.076,2.379) if offer else (d*1.089,-.188,1.665)
            pose=(.33,-.078,-.218) if raised else (0,-1.73 if offer else d*2.702,0)
            with node('Raised mitten' if raised else 'Palm',pos,pose):
                c='da3125' if festive else skin
                if not festive:
                    kid.palm(0,0,.062,-d,1.19,rotation=(-1.57,0,0))
                    continue
                if raised:
                    with node('Reflected wrist'):
                        felt('flannel',(0,0,0),(.222,.181,.323),name='Mittens',fuzz=380)
                        felt('flannel',(d*.152,-.098,-.02),(.115,.123,.176),(0,d*.59,0),'Thumb',60)
                        felt('wool',(0,0,-.224),(.264,.22,.108),name='Mitten trim',fuzz=170)
                        star(gold,0,.183,.019,.136,-.18)
                    continue
                felt('flannel',(0,0,0),(.222,.181,.323),name='Mittens',fuzz=380)
                felt('flannel',(d*.146,-.098,-.02),(.115,.123,.176),(0,d*.59,0),'Thumb',60)
                if festive:
                    felt('wool',(0,0,-.224),(.264,.22,.108),name='Mitten trim',fuzz=170)
                    star(gold,0,-.183,.048,.109)
    if key=='pants':
        fabric=red if festive else '374457'
        if not on_shelf:box(fabric,(0,.04,1.278),(1.184,.41,.324),.143)
        if on_shelf:
            box(fabric,(0,.028,1.31),(1.283,.639,.465),.184)
            box(wine,(0,.026,1.544),(1.277,.633,.105))
            ball(gold,(0,-.31,1.486),.059)
        for d in (-1,1):
            if on_shelf:
                for j in range(11):
                    z=.59+.076*j
                    kid.oval('thread',((.565+.07*(1-z))*d,-.309,z),(.012,.012,.021),name='Trouser stitch')
                box(fabric,(.344*d,.03,.926),(.635,.663,1.114),.144,(0,-d*.066,0))
                box(wine if festive else night,(.379*d,.03,.428),(.641,.665,.132))
            else:
                felt('flannel' if festive else 'trouser',(.368*d,.03,.961),(.319,.308,.641),(0,-d*.069,0),'Trouser leg',212,.015)
                for j in range(8):
                    z=.714+j*.066
                    kid.oval('thread',(.55*d,-.226*sqrt(1-((z-.961)/.64)**2),z),(.009,.009,.016),name='Topstitch')
    if key=='boots':
        for d in (-1,1):
            with node('Foot',(.381*d,0,0),(0,.0,.097*d)):
                c=walnut if festive else wood
                cyl(c,(0,0,.392),.32,.522)
                ball(c,(0,-.149,.206),.361,.522,.211)
                ball(ink,(0,-.159,.102),.366,.53,.107)
                cyl(cream if festive else oak,(0,0,.603),.355,.159)
                for i in range(17):
                    a=i*pi/16
                    kid.oval('thread',(.354*cos(a),-.149-.515*sin(a),.163),(.016,.008,.009),(0,0,pi/2-a),name='Welt stitch')
                if festive:box(gold,(0,-.323,.417),(.187,.059,.112))
items=('hat','glasses','beard','gloves','wig','coat','pants','boots')
def visitor(offering=False):
    kid.face(0,0,3.562,.87,mood='warm',role='visitor')
    if num in (26,31,66):
        everyday()
        return
    for key in items:
        with node('Wear_'+key):uniform(key,True,offering)

def everyday():
    # Body under each interchangeable layer, for the interactive mirror.
    if num==24:
        with node('Base_wig',(0,0,3.562),s=.87):kid.hair('visitor')
        with node('Base_beard'):
            for d in (-1,1):
                kid.roll('Natural eyebrow','brow',[(d*.29+t*.082,-.638+.025*d*t,3.63+.031*(1-t*t)) for t in [j/6 for j in range(-6,7)]],.014)
    for key in ('gloves','coat','pants','boots'):
        with node('Base_'+key):uniform(key,False)

def receive():
    skyline(6.9)
    for i in range(119):
        ball(random.choice([lamp,white,white,ice]),(r(-5,5),r(1.6,5.6),r(.2,6.12)),r(.011,.047))
    for d in (-1,1):
        x=2.88*d
        box(forest,(x,-1.38,3.325),(.411,.57,6.11))
        box(jade,(x-.238*d,-1.391,3.325),(.115,.568,6.11))
        for j in range(5):ball('c05836',(x+d*(.344+j*.193),-1.38,3.3),.156,.325,3.31)
        box(forest,(0,-1.39,3.323+1.781*d),(5.95,.661,.213))
    box(wood,(0,-1.423,1.527),(6.476,1.194,.169))
    for i in range(22):
        x=-2.56+i*.246
        ball(white,(x,-1.02,1.621),.304,.171,r(.041,.141))
    with node('Edit_Visitor',(1.253,-.106,0),(0,0,-.358)):visitor(True)
    with node('Edit_Child',(-1.718,-2.038,.42),(0,0,1.198),.905):
        torso(0,0,1.718)
        face(0,-.12,2.854,.972,-.115,-.074,.072)
        arm((.486,0,1.969),(.577,-1.219,2.168));kid.palm(.589,-1.26,2.175,-1,1.134,'receive')
        arm((-.426,0,1.959),(-.216,-1.064,1.87));hand(-.216,-1.133,1.879)
    if num==23:
        with node('Edit_Snow'):flake(-.26,-1.126,2.971,.338,'!b2eeff')
    light((-.202,-1.716,3.021),14,'a4deff',.265)
    light((-.43,-4.437,5.015),367,'ffc08a',3,(0,0,2.5))
    light((2.574,2.842,5.98),594,'87c2ff',3,(0,0,2.56))
    light((-4.478,0,4.292),249,'ffe59f',2,(0,-2,3))
    camera((.849,-10.12,3.861),(0,-.901,3.12),54,.642,(.284,-1.482,3.13))
sets[23]=sets[25]=receive

# A dressing alcove. The wardrobe and its reflection use the same garment generator.
racks=dict(hat=(-3.21,4.236,.67),glasses=(-3.21,3.205,1.034),
           beard=(-3.21,2.038,.681),gloves=(-3.21,.584,.936),
           wig=(3.21,4.568,.72),coat=(3.21,3.202,.679),pants=(3.21,1.766,.845),boots=(3.21,.557,1.022))
def silvered_glass():
    # A continuous raised sill, and one curved hoop with an open centre.
    # The virtual room has actual depth even in the portable model.
    def arc(r):
        return [(r*cos(i*pi/64),3.747+r*sin(i*pi/64)) for i in range(65)]
    def panel(name,points,y,material):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata([(x,y,z) for x,z in points],[],[tuple(range(len(points)))])
        mesh.materials.append(material)
        return put(mesh,name,(0,0,0))
    def glaze(name,points,y,opacity,glow):
        m=bpy.data.materials.new(name);m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF').inputs
        p['Base Color'].default_value=(.35,.68,.92,1)
        p['Roughness'].default_value=.19
        p['Alpha'].default_value=opacity
        p['Emission Color'].default_value=(.51,.82,1,1)
        p['Emission Strength'].default_value=glow
        panel(name,points,y,m)
    for c,y,r,w in [(oak,.66,1.79,.297),(gold,.573,1.866,.052),(wood,.551,1.752,.181),(gold,.51,1.64,.07),('e4c186',.521,1.593,.028)]:
        points=[(r,y,.33)]+[(x,y,z) for x,z in arc(r)]+[(-r,y,.33)]
        cord(c,points,w/2)
    box(oak,(0,.69,.197),(3.905,.53,.467),.09)
    box(wood,(0,.463,.227),(3.82,.118,.293),.053)
    for z in (.113,.36,.448):box(gold,(0,.388,z),(3.824,.065,.043),.016)
    for d in (-1,1):
        for j in range(8):ball(lamp,(1.747*d,.434,.599+.424*j),.045)
        for i in range(5):ball(gold,(d*(.291+i*.198),.39,.237),.029)
    for i in range(-8,9):
        t=i*.184
        ball(lamp,(sin(t)*1.744,.433,3.747+cos(t)*1.744),.045)
    for d in (-1,1):
        sew([[(1.702*d,.468,.47),(1.702*d,.468,3.721)]],'f6c480',.116,.009)
    star(gold,0,.275,5.419,.233)
    star(gold,0,.336,.235,.137)
    glaze('Silver glass',[(1.599,.42)]+arc(1.599)+[(-1.599,.42)],.625,.034,.16)
    # Bands are cut to the opening. They cross the figure, never the gilt rim.
    for j,(x,z,dx,dz,w,opacity) in enumerate([
            (-1.57,2.56,1.34,2.72,.169,.154),(-1.57,2.29,1.47,2.987,.042,.214),
            (.092,.49,1.485,3.023,.248,.12),(.48,.49,1.1,2.24,.067,.152),
            (.765,.49,.808,1.64,.024,.236)]):
        glaze('Glint '+str(j),[(x,z),(x+dx,z+dz),(x+dx-w,z+dz),(x-w,z)] if x>0
            else [(x,z),(x+dx,z+dz),(x+dx-w,z+dz),(x,z+w*2.03)],.607-j*.002,opacity*.75,.6)

def reflected_room():
    box('17354e',(0,5.14,3),(5.85,.13,6.58))
    box('4c3c49',(0,3.08,.41),(4.72,4.62,.184))
    for i in range(-4,5):
        box('87544a' if i%2 else '744544',(.53*i,3.08,.508),(.526,4.62,.052))
    ball('80293e',(0,2.53,.533),1.65,1.51,.024)
    for d in (-1,1):
        box('244054',(d*2.41,3.14,3),(.18,4.33,6.25))
        x=1.57*d
        box('456e91',(x,5.024,3.565),(1.243,.051,2.27))
        for i in (-1,0,1):
            box('2b3749',(x+.588*i,4.92,3.565),(.054,.134,2.295))
            box('2b3749',(x,4.92,3.565+1.091*i),(1.23,.134,.066))
        for i in range(20):ball(ice,(x+r(-.55,.55),4.98,r(2.49,4.63)),r(.005,.018))
        box('463037',(d*1.63,4.51,1.034),(1.57,.6,.986))
        box('986040',(d*1.63,4.51,1.59),(1.59,.757,.14))
        for i in range(4):
            cyl([wine,forest,blue,wood][i],(d*(1.39+.201*i),4.41,1.786),.098,.334)
            cyl(gold,(d*(1.39+.201*i),4.41,1.958),.096,.043)
    for i in range(4):
        rod(wood,(-1.61,4.36,1.881),(-1.55-.214*cos(4*i),4.33,2.241+.096*sin(i)),.024)
    cyl(walnut,(1.662,4.085,1.738),.191,.111)
    cyl(lamp,(1.662,4.085,1.966),.124,.372)
    cyl(gold,(1.662,4.085,2.179),.175,.073)
    for sign in (-1,1):rod(walnut,(1.662+.127*sign,4.021,1.75),(1.662+.142*sign,4.021,2.17),.018)
    light((1.661,3.95,2.07),8,'ffb747',.277)
    pts=[(i*.203,4.01,4.86-.921*sin(.251*i)**2) for i in range(-11,12)]
    cord(walnut,pts,.018)
    for x,y,z in pts:ball(lamp,(x,y,z-.052),.046)
    light((0,3.64,4.95),128,'acdeff',1.11)

def dressing(show_racks=True):
    table(18,10,-.034)
    for d in (-1,1):
        box('175447',(6.464*d,1.96,3),(9,.24,12))
        for i in range(3,14):box('214039',(d*i*.638,1.797,3),(.046,.07,12))
        # Spandrels close the wall above the curved opening.
        for i in range(49):
            x=i*.041
            z=3.747+sqrt(max(0,1.8**2-x*x))
            box('175447',(d*x,1.026,(8+z)/2),(.043,.192,8-z),0)
    for d in (-1,1):
        x=d*3.21
        box(oak,(x,.901,2.564),(2.62,.334,5.63),.149)
        box('582931',(x,.704,2.596),(2.376,.143,5.127),.076)
        for k in (-1,1):
            box(wood,(x+1.228*k,.414,2.656),(.171,.944,5.311),.071)
            box(gold,(x+1.228*k,-.061,2.656),(.048,.023,5.234))
        box(wood,(x,.346,5.275),(2.784,1.151,.174))
        for i in range(11):
            u=x-1.067+.213*i
            for k in range(7):
                a=k*.622-1.67
                ball([forest,'37644a','68834b'][k%3],(u+.097*sin(a),-.258-.016*k,5.23+.066*cos(a)+.087*(i-5)**2/16),.044,.044,.166,(0,a,0))
            if i%3==0:ball(lamp if i%2 else red,(u,-.419,5.242),.082)
        for z in ([.112,1.423,2.659,3.733] if d<0 else [.112,1.12,2.445,3.946]):
            box(wood,(x,.25,z),(2.348,1.07,.13))
            box(gold,(x,-.293,z),(2.311,.021,.024))
        for k in (-1,1):
            sew([[(x+1.28*k,-.059,.121),(x+1.28*k,-.059,5.118)]],'dd965a',.103,.0075)
        for j in range(3):
            x=d*(4.996+j*.61)
            box(oak,(x,.87,2.483),(.175,.36,6.888))
            for z in (1,2.5,4):
                box(wood,(x,.651,z),(.679,.797,.105))
                for k in (-1,1):
                    h=r(.68,1.39)
                    box(random.choice([forest,wine,night,blue]),(x+.143*k,.54,z+h*.5),(.242,.516,h))
                    box(gold,(x+.143*k,.281,z+.28),(.235,.034,.056))
    with node('Edit_Mirror'):silvered_glass()
    with node('Reflected workshop'):reflected_room()
    with node('Edit_Visitor',(0,2.54,.552),s=.966) as reflected:
        reflected.scale.x*=-1
        visitor()
    for key,(x,z,scale) in (racks.items() if show_racks else ()):
        with node('Edit_Rack_'+key,(x,-.132 if key=='wig' else .126,z),s=scale):
            with node('Hanger',(0,0,-dict(hat=4.266,wig=3.797,glasses=3.462,beard=3.102,gloves=1.683,coat=2.035,pants=.97,boots=.344)[key])):
                if key=='gloves':
                    for d in (-1,1):
                        with node('DisplayGlove',(d*.391,-.11,1.658),(0,.256*d,0),1.117):
                            felt('flannel',(0,0,0),(.246,.182,.316),name='Paired mitt',fuzz=380)
                            felt('flannel',(-.209*d,0,-.015),(.118,.121,.191),(0,-.599*d,0),'Thumb',60)
                            felt('wool',(0,0,-.274),(.264,.198,.094),name='Fleece trim',fuzz=140)
                            star(gold,0,-.192,.021,.109)
                else:uniform(key,True,on_shelf=True)
    light((-3.6,-4,5.7),562,'ffc387',4,(0,0,2.8))
    light((3.24,-3.2,3.75),331,'ffe9c1',3,(.4,0,2.32))
    light((0,1.37,4.99),23,'c3e8ff',.75)
    light((-1.04,.949,3.91),37,'ffe2bb',1.8,(0,2.54,3.32))
    camera((0,-12.87,3.858),(0,.554,2.687),43,2)
sets[24]=sets[26]=dressing


def portrait():
    if num==30:
        with node('Edit_Child'):
            torso(0,0,1.336)
            for ob in list(scene.objects):
                if ob.type=='MESH' and ob.parent and ob.parent.name=='Checked pyjamas':
                    for vert in ob.data.vertices:vert.co.z=max(-.65,vert.co.z)
            face(0,0,2.587,mood='o')
            for d in (-1,1):
                felt('teal',(.267*d,0,.555),(.257,.267,.523),name='Pyjama leg')
                ball(oak,(.267*d,-.074,.113),.262,.376,.137)
                arm((.456*d,0,1.77),(.774*d,-.43,1.314))
                kid.palm(.79*d,-.491,1.284,-d,.9,'receive' if d<0 else 'rest',rotation=(.17,0,0) if d<0 else (1.08,0,0))
    elif num==33:
        with node('Edit_Mother'):mother(False)
    else:
        with node('Edit_Visitor'):visitor()
    h=1.83 if num==30 else 2.25
    # A seamless warm cyc. It is excluded from the portable actor file.
    box('e1c6a4',(0,0,-.127),(120,120,.234),0,name='Backdrop')
    box('dec4a3',(0,3,12),(120,.24,30),0,name='Backdrop')
    light((-3.9,-4.5,6.38),577,'ffdbb5',3.7,(0,0,h))
    light((3.2,-3.97,4.3),205,'e3f3ff',4,(0,0,h))
    light((2,1.7,6),380,'ffd7aa',2.3,(0,0,h))
    camera((1.43,-h*6.88,h*1.52),(0,0,h),60,2)
sets.update({n:portrait for n in range(30,34)})
