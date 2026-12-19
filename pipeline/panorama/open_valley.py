"""Dressed circular set. Coordinates in metres, +Z along the outward road."""
from math import pi, exp, hypot, sin, cos
import gzip
import json
import random
import numpy as np
from scene import Mesh, TAU, mix, axis, smooth, tint
from open_assets import SOURCE, Model
from valley import ground as terrain, road, ribbon
from hilltop import RISE, LEAVE, EMPTY


def ground(x,z):
    y = terrain(x,z)
    radius = hypot(x,z)
    # The ridge under the reader slopes down to the flat clearing. All
    # meshes, including the road edges, root clusters and grasses, follow it.
    ridge = RISE*smooth((z+9.25)/11.25)*(1-smooth((z-4)/17))
    # Drop the far rim below the visible mountain line, even from the crest.
    fall = max(0,-z-21)*.54
    return ridge+y-(y+3.3+fall)*smooth((radius-18)/12)*smooth((-z-11)/7)

rng = random.Random(202612)
rnd = rng.uniform


def path_width(z):
    return .88+.15*sin(z*.94)+.06*sin(z*2.31)+.06*sin(z*7.93)


def land(scene):
    # Topology follows both edges of the winding road. Share the boundary
    # positions so a grazing view from the opposite side cannot see a seam.
    mats = [scene.pbr('松林腐殖土','forrest_ground_01_diff_1k.jpg','forrest_ground_01_nor_gl_1k.jpg'),
            scene.pbr('碎石驿道','rock_path_diff_1k.jpg','rock_path_nor_gl_1k.jpg','rock_path_arm_1k.jpg')]
    cols = np.r_[0:2:.12,2:9:.23,9:35:.64]
    depth = np.r_[-46:-18:.53,-18:13:.153,13:36:.52]
    for s in (-1,0,1):
        track = not s
        m = Mesh()
        for i,z in enumerate(depth):
            width = path_width(z)
            offsets = np.linspace(-width,width,16) if track else (cols+width)*s
            for d in offsets:
                x = road(z)+d
                y = ground(x,z)
                # Shadow from broad masses of foliage and moss-covered rock.
                k = .94+.083*sin(2.32*x-1.7*z)*sin(.42*z+1.3*x)+rnd(-.06,.06)
                for cx,cz,r in [(-5.43,-8.2,2.4),(4.8,-8.9,3),(3,3,2.5),(-3.5,5,2.1),(-7,-2,3)]:
                    k *= 1-.66*exp(-((x-cx)**2+(z-cz)**2)/(r*r))
                if track:
                    k *= .56+.47*smooth((width-abs(d))/.24)
                    color = (241,248,255)
                else:
                    k *= .76+.19*smooth((abs(d)-width)*1.6)
                    color = (123,178,189)
                m.point((x,y,z),tint(color,k),(x*.31+sin(z*.89)*.032,z*.32))
            if i:
                m.strip((i-1)*len(offsets),len(offsets))
        if s>=0:
            m.tris = np.array(m.tris)[:,[0,2,1]]
        scene.object('驿道' if track else ('西坡' if s<0 else '东坡'),m,mats[int(track)])


def scatter(scene, base, title, mat, placements):
    models = Model(base+'_1k.gltf')
    templates = {}
    for i,(index,x,y,z,size,angle) in enumerate(placements):
        props = dict(translation=[x,y,z],rotation=axis(1,angle),scale=list(size))
        name = title+'_%03d'%i
        if index not in templates:
            mesh,n = models.geometry(index)
            height = mesh.xyz[:,1]
            shade = np.clip((height-height.min())/(height.max()-height.min()),0,1)
            mesh.rgb *= (.46+.54*shade**.45)[:,None]
            templates[index],_ = scene.object(name,mesh,mat,n,**props)
        else:
            scene.copy(name,templates[index],**props)


def rocks(scene):
    mat = scene.pbr('苔岩','rock_moss_set_01_diff_1k.jpg','rock_moss_set_01_nor_gl_1k.jpg')
    placements = []
    groups = [(-6.2,-7.7,.85),(-4.7,-6.75,.54),(-4.4,-5.8,.31),(-6,-4,1.2),
              (4.2,-7,.66),(6.4,-9.4,1.1),(2.65,3,.57),(-3.63,4.5,1.08),(4.1,8,1.45)]
    for j in range(20):
        t = rnd(.73,TAU-.73)
        d = rnd(6.8,18)
        x,z = d*sin(t),-d*cos(t)
        if abs(x-road(z))>4:
            groups.append((x,z,rnd(.69,2.2)))
    for x,z,r in groups:
        for j in range(3):
            a = rnd(0,TAU)
            px,pz = x+j*.64*r*sin(a),z+j*.64*r*cos(a)
            q = r if j==0 else r*rnd(.11,.47)
            placements.append((rng.choice([2,2,3,5]),px,ground(px,pz)-q*.06,pz,
                               (q,rnd(.55,1.13)*q,q),rnd(0,TAU)))
    # Low stones close to the eye give the descending path a near edge.
    for x,z,r in [(-2.25,-1.02,.56),(-1.79,-1.38,.28),(-2.72,-1.43,.41),
                  (2.54,-1.2,.36),(2.11,-1.29,.25)]:
        placements.append((3,x,ground(x,z)-.08,z,(r,r*.79,r*1.13),x))
    scatter(scene,'rock_moss_set_01','苔石',mat,placements)


def forest(scene):
    bark = scene.pbr('裂纹松皮','pine_bark_diff_1k.jpg','pine_bark_nor_gl_1k.jpg','pine_bark_arm_1k.jpg')
    leaf = scene.pbr('松针','ez-pine.png',cut=.32)
    templates = json.loads(gzip.decompress((SOURCE/'pines.json.gz').read_bytes()))
    trees = [(0,-6.52,-8.1,pi-.05,1.11,1.24),
             (0,9.75,-12.8,2.4,.81,.74),(1,6.35,-15,.1,.63,.43),(2,7.8,-16.7,1.1,.69,.46),
             (2,5.2,-17.6,3.7,.49,.4),(1,-10.1,-15.9,2.8,.69,.45)]
    for j in range(79):
        a = rnd(.68,TAU-.68)
        r = rnd(6.2,31)
        x,z = r*sin(a),-r*cos(a)
        if (x>0 and z<-8 and x<-.87*z) or abs(road(z)-x)<2.5 or (x<0 and z<-4 and x>-9):
            continue
        h = rnd(.61,1.38)
        trees.append((rng.randrange(3),x,z,rnd(0,TAU),h*rnd(.51,.91),h))
    cache = {}
    for i,(idx,x,z,angle,r,h) in enumerate(trees):
        props = dict(translation=[x,ground(x,z)-(.09 if i==0 else .32*h),z],rotation=axis(1,angle),scale=[r,h,r])
        name = '林缘松_'+str(i-1) if i else '老松_横枝'
        if idx in cache:
            trunk,crown = cache[idx]
            scene.copy(name,trunk,**props)
            scene.copy('针叶_'+str(i),crown,**props)
            continue
        src = templates[idx]
        m = Mesh()
        m.xyz = np.reshape(src['position'],(-1,3))
        m.rgb = np.sqrt(np.reshape(src['color'],(-1,3)))*255
        m.uv = np.reshape(src['uv'],(-1,2)).tolist()
        m.tris = np.reshape(src['index'],(-1,3))
        # Lift the tip of the long low limb clear of the tiger's walking line.
        def prune(p):
            a,b,c = p
            if idx==0:
                b += 1.14*smooth((b-1)/1.2)*smooth((-a-1.3)/1.33)
                a -= .4*smooth(b/3.)+.65*smooth((b-4)/1.7)
                b -= .63*smooth((b-4)/1.75)
            return np.array((a,b,c))
        m.xyz = np.array([prune(p) for p in m.xyz])
        trunk,_ = scene.object(name,m,bark,np.reshape(src['normal'],(-1,3)),**props)
        spray = Mesh()
        tips = list(src['tips'])
        if idx==0:
            tips.extend([(-1.75,3.12,.33),(-2.13,3.03,.27),(-1.88,5.87,.24),
                         (-1.46,5.75,.02),(-2.5,6.12,.23),(-1.8,5.92,-.35)])
        for p in tips:
            center = prune(p)
            for j in range(55 if not idx else 32):
                angle = j*2.4+rnd(-.2,.2)
                length = rnd(.4,.86)
                tilt = rnd(-.26,.56)
                v = np.array([sin(angle),tilt,cos(angle)])
                tangent = np.array([cos(angle),rnd(-.65,.65),-sin(angle)])
                base = center + v*rnd(0,.53)+[0,rnd(-.11,.16),0]
                c = tint((162,218,245),rnd(.73,1.16))
                for t in (0,1):
                    for side in (-1,1):
                        pt = base + length*(v*t+.48*tangent*side)
                        spray.point(pt,tint(c,.56+.45*t),((side+1)/2,1-t))
                spray.strip(len(spray.xyz)-4,2)
        crown,_ = scene.object('针叶_'+str(i),spray,leaf,**props)
        cache[idx] = trunk,crown


def undergrowth(scene):
    clumps = []
    for i in range(236):
        z = rnd(-12,11)
        edge = path_width(z)
        x = road(z)+rng.choice([-1,1])*(edge+rng.random()**2*4)
        if -16<z<-8 and x<2.4:
            continue
        s = rnd(1.05,2.69)*min(1,.48+abs(x-road(z))*.25)
        clumps.append((rng.choice([0,0,2,4]),x,ground(x,z)-.029,z,(s,s,s),rnd(0,TAU)))
    mat = scene.pbr('林下野草','grass.png','grass_medium_02_nor_gl_1k.jpg',cut=.37)
    scatter(scene,'grass_medium_02','野草',mat,clumps)
    # Quick_Grass variation and quadratic blade curvature, tessellated
    # once at export. Short far blades need only one segment.
    m = Mesh()
    for i in range(18200):
        z = rnd(-19,13)
        d = rng.choice([-1,1])*(path_width(z)+rng.random()**1.43*10-.115)
        x = road(z)+d
        near = hypot(x,z)<8.2
        y = ground(x,z)-.016
        h = rnd(.049,.24)*(.39 if -16<z<-9 and x<3 else 1)
        hue = mix((43,77,85),(99,134,134),.5+.5*sin(x*2+z*1.6))
        for j in range(2):
            a = rnd(0,TAU)
            width = rnd(.003,.009)
            height = h*rnd(.7,1.24)
            c = tint(hue,rnd(.62,1.13))
            for t in ((0,.52,1) if near else (0,1)):
                r = height*(.14*t+.54*t*t)
                p = (x+r*cos(a)+.12*height*t*t,y+height*t,z+r*sin(a))
                w = width*(1-.97*t*t)
                for sign in (-1,1):
                    m.point((p[0]+sign*w*sin(a),p[1],p[2]-sign*w*cos(a)),
                            tint(c,(.22+.95*t)*(.9+.06*sign)))
                if t:
                    m.strip(len(m.xyz)-4,2)
    scene.node('风草',m)


def reeds(scene):
    # Splayed, pendulous florets with a brighter moon-facing edge.
    for i,(cx,cz,size) in enumerate([(2.6,-3.9,1.42),(3.2,-5.2,1.88),(4.6,-5.9,2.14),
                                    (4.7,-7.6,1.85),(4.3,-9.3,1.82),(5.7,-10.6,1.98),
                                    (4.5,-11.3,2.1),(5.2,-12.6,2.02),(4.85,-13.7,2.02),
                                    (-4.2,4.6,1.42),(3.7,4.6,1.36),(3.3,6.3,1.48),(2.52,-1.18,.92),(-2.84,-1.53,.65)]):
        patch = Mesh()
        for j in range(37):
            x,z = cx+rnd(-1.24,1.24),cz+rnd(-.82,.82)
            if i<9:
                x = max(x,.5-.24*z)
            y = ground(x,z)-.05
            h = size*rnd(.57,1.15)
            dx,dz = rnd(-.18,.27)*h,rnd(-.16,.16)*h
            c = tint((52,86,103),rnd(.6,1.11))
            for _ in range(6):
                a,l = rnd(0,TAU),h*rnd(.34,.95)
                line = [(x+dx*t+.47*l*cos(a)*t*t,y+l*t*(1.52-.97*t),
                         z+dz*t+.47*l*sin(a)*t*t) for t in (0,.32,.6,.81,1)]
                ribbon(patch,line,[.006,.017,.014,.009,.001],
                       [tint(c,.25),tint(c,.75),c,tint(c,1.24),tint(c,1.36)],a+1.15)
            line = [(x+dx*t*t,y+h*t,z+dz*t*t) for t in (0,.36,.72,1)]
            ribbon(patch,line,[.006,.005,.004,.003],[tint(c,.41),c,c,tint(c,1.51)])
            top = np.asarray(line[-1])
            l,a = rnd(.15,.265)*h,rnd(-.8,.8)
            pale = tint((135,177,212),rnd(.62,1.2))
            for k in range(13):
                phi = a+rnd(-.3,.3)
                b = l*rnd(.66,1.19)
                slope = .62+k*.055
                curve = [top+[b*cos(phi)*t,b*t*(1.23-slope*t),b*sin(phi)*t] for t in (0,.33,.66,1)]
                tone = tint(pale,rnd(.73,1.12))
                ribbon(patch,curve,[.002,.006,.003,.0004],
                       [tint(tone,.51),tone,tint(tone,1.1),tint(tone,1.24)],phi+1.21)
        center = np.array([cx,ground(cx,cz),cz])
        patch.xyz = np.array(patch.xyz)-center
        node = scene.node('芒花_%02d'%i,patch,translation=center.tolist())
        def wind(t):
            gust = smooth((t-.35)/1.65)*(1-smooth((t-2.7)/1.3))+smooth((t-LEAVE)/2.15)*(1-smooth((t-EMPTY+.25)/1.25))
            a = .042*sin(t*2.3+i*1.66)+.021*sin(t*3.39+i)
            if 5<=i<=8:
                a += (-1 if i%2 else 1)*.22*gust
            return axis(2,a)
        times = np.arange(129)/4
        scene.animate(node,times,rotation=[wind(t) for t in times])

def thickets(scene):
    # Understorey around the perimeter, deliberately open across the walk.
    for index,species in enumerate(('ash','oak')):
        mat = scene.pbr('林下枝叶'+str(index),'ez-'+species+'.png',cut=.43)
        m = Mesh()
        groups = [(5.65,-12.1,1.27),(6.37,-12.8,1.25),(5.12,-14.75,1.23)]
        for j in range(1150):
            a = rnd(0,TAU)
            d = rnd(4.1,30)
            x,z = sin(a)*d,-cos(a)*d
            edge = abs(x-road(z))
            if edge<1.65 or (-16.3<z<-3.5 and -7.8<x<6):
                continue
            if z<-16.3:
                r = rnd(.4,1.16)*min(1,edge/5)
                if -6.7<x<-2.7:
                    r *= .57
            else:
                r = rnd(.31,1.34)*smooth((edge-1)/2.5)*min(1,d/10)
            if r>.16:
                groups.append((x,z,r))
        for x,z,r in groups:
            y = ground(x,z)-.09*r
            tone = tint((106,163,170) if index else (124,176,181),rnd(.6,1.2))
            for j in range(13 if hypot(x,z)<14 else 7):
                a = j*2.4+rnd(-.3,.3)
                dx,dz = sin(a),cos(a)
                height = rnd(.51,1.36)*r
                width = rnd(.32,.7)*r
                tilt = rnd(.04,.96)
                for t in (0,1):
                    for side in (-1,1):
                        p = (x+dx*(.16+t*tilt)*r+side*width*dz,y+t*height,
                             z+dz*(.16+t*tilt)*r-side*width*dx)
                        m.point(p,tint(tone,.42+.63*t),((side+1)/2,1-t))
                m.strip(len(m.xyz)-4,2)
        # A dense pocket behind the moving reeds screens the run-in and
        # run-out. Keep the main set's random stream unchanged.
        cover = random.Random(252+index).uniform
        for _ in range(66):
            x,z = cover(4.14,5.92),cover(-12.78,-11.52)
            h = cover(1.84,2.47)
            for j in range(4):
                a = cover(-.65,.65)
                for t in (0,1):
                    for sign in (-1,1):
                        m.point((x+sign*.6*cos(a),-.05+t*h,z+sign*.6*sin(a)),
                                tint((99,147,161),.42+.54*t),((sign+1)/2,1-t))
                m.strip(len(m.xyz)-4,2)
        scene.object('灌木_'+str(index),m,mat)

    # Thin distant pines, in several irregular bands across the hillside.
    wood,leaves = Mesh(),Mesh()
    for j in range(560):
        a = rnd(0,TAU)
        r = rnd(13,31)
        x,z = sin(a)*r,-cos(a)*r
        if abs(x-road(z))<2.43 or (z<-3 and -8<x<6.6 and z>-16.6):
            continue
        h = rnd(3.45,10.2)
        if z<-6 and abs(x)<-z*.86:
            if -7<x<3.3:
                continue
            h *= .18+.28*smooth((abs(x)-6)/8)
        y = ground(x,z)-.18
        dx = rnd(-.09,.09)*h
        shade = tint((22,43,54),rnd(.76,1.31))
        wood.tube([(x,y,z),(x+.3*dx,y+.55*h,z),(x+dx,y+h,z)],
                  [h*.022,h*.013,h*.003],shade,5)
        for k in range(23):
            a = k*2.4
            t = k/23
            ht = y+h*(.43+.6*t)
            s = h*rnd(.25,.34)*(1-.5*t)
            cx,cz = x+dx*(.4+.55*t),z
            for t in (0,1):
                for side in (-1,1):
                    leaves.point((cx+s*(t*sin(a)+side*.66*cos(a)),ht+s*(.6*t-.13),
                                  cz+s*(t*cos(a)-side*.66*sin(a))),
                                 tint((70,111,130),.54+.49*t),((side+1)/2,1-t))
            leaves.strip(len(leaves.xyz)-4,2)
    scene.node('远林枝干',wood)
    mat = scene.pbr('远林松针','ez-pine.png',cut=.23)
    scene.object('远林树冠',leaves,mat)


def gravel(scene):
    stones = Mesh()
    for i in range(3100):
        z = rnd(-20,12)
        width = path_width(z)
        d = rng.choice([-1,1])*(width+rnd(-.23,.18) if i%2 else rnd(0,width))
        x = road(z)+d
        y = ground(x,z)+.003
        s = .005+rng.random()**5*.046
        c = tint(rng.choice([(115,141,166),(72,94,115),(54,80,97)]),rnd(.64,1.09))
        top = stones.point((x,y+s*.56,z),tint(c,.86))
        for k in range(5):
            a = TAU*k/5
            stones.point((x+s*cos(a)*rnd(.72,1.3),y-.004,z+s*.73*sin(a)),tint(c,.68+.29*cos(a)))
            stones.tri(top,top+k+1,top+(k+1)%5+1)
    scene.node('路边砂砾',stones)
