"""Finishing passes for props where small geometry or material control matters."""
from math import sin, cos, tau, pi, exp
import random

import numpy as np

from core import array
from forms import Strokes, lathe, panel


def glasses(p):
    clear=p.material('c5edee','透明镜片',rough=.068,alpha=.134)
    hardware=Strokes()
    glints=Strokes()
    for d in (-1,1):
        # Slight meniscus in each lens. The bridge must stay unobstructed.
        x=.302*d
        pts=[(x,-.03,.813)]
        tris=[]
        n=48
        for k in range(1,8):
            rho=.195*k/7
            for j in range(n):
                t=tau*j/n
                pts.append((x+rho*cos(t),-.03+rho*sin(t),.813-.018*(k/7)**2))
                a=(k-1)*n+1+j
                b=(k-1)*n+1+(j+1)%n
                if k==1:tris.append((0,a,b))
                else:tris.extend([(a-n,a,b),(a-n,b,b-n)])
        p.triangles(0,'镜片',clear,pts,tris)
        for off in (0,.034):
            glints.line([(x-.113+off+.048*t,.017+.061*t-off,
                         .813-.018*((-.113+off+.048*t)**2+(.047+.061*t-off)**2)/.195**2)
                        for t in np.linspace(0,1,9)],.0035 if off else .006,6,True)
        hardware.dot((d*.514,-.013,.785),(.032,.041,.029),12)
        hardware.line([(d*.124,-.102,.787),(d*.104,-.137,.761),(d*.114,-.147,.751)],.009)
        hardware.dot((d*.111,-.143,.742),(.021,.04,.021),12)
    glints.emit(p,0,'镜面高光',p.material('fffce1','反光',rough=.13,alpha=.64))
    hardware.emit(p,0,'鼻托和镜腿铰链',p.material('d8a44f','黄铜',metal=.82,rough=.22))


def chalkboard(p):
    # Chalk has an uneven edge and falls into the tray. Keep the classroom
    # background quiet, with no extra text or added story clues.
    rng=random.Random(1225)
    dust=Strokes()
    edge=Strokes()
    for i in range(137):
        x=rng.uniform(-1.88,.397)
        y=rng.uniform(-.948,.987)
        dust.dot((x,y,.166),(.004*rng.random()+.002,.004,.0018),6)
    for i in range(123):
        x=rng.uniform(-1.285,.113)
        z=rng.uniform(.201,.414)
        dust.dot((x,-1.258,z),(.008,.004,.006),6)
    for j in range(3):
        h=.58-.403*j
        w=.314+.174*j
        path=[(-1.05,h),(-1.05-w,h-.525),(-1.05+w,h-.525),(-1.05,h)]
        for a,b in zip(path,path[1:]):
            for _ in range(3):
                start=rng.uniform(.08,.39)
                line=np.linspace(start,start+.4,11)
                edge.line([(a[0]*(1-t)+b[0]*t+.004*sin(t*61),a[1]*(1-t)+b[1]*t+.005*cos(t*49),.185)
                           for t in line],.004,6)
    edge.emit(p,0,'粉笔划痕',p.material('a8b99b'))
    dust.emit(p,0,'粉笔末',p.material('bdcbb0',alpha=.45))
    seam=Strokes()
    seam.stitch((.518,-1.142,.421),(1.069,-1.142,.421),.005,20)
    seam.emit(p,0,'板擦车线',p.material('92acb4'))


def steel(p):
    # Brushed along the verticals, with a warm light source under the door.
    m=p.g['materials'][0]
    m['pbrMetallicRoughness'].update(metallicFactor=.742,roughnessFactor=.417)
    if 'normalTexture' in m:m['normalTexture']['scale']=.161
    m.setdefault('extensions',{})['KHR_materials_anisotropy']={
        'anisotropyStrength':.73,'anisotropyRotation':1.57079633}
    p.extensions.add('KHR_materials_anisotropy')
    fine=Strokes()
    bevel=Strokes()
    rng=random.Random(45)
    for _ in range(239):
        x=rng.uniform(-2.212,2.541)
        y=rng.uniform(.126,5.732)
        fine.line([(x,y,.107),(x,y+rng.uniform(.104,.301),.107)],.00094,4)
    for x in (-2.218,2.544):
        bevel.line([(x,.088,.113),(x,6.04,.113)],.007,7)
    bevel.line([(-2.206,.102,.109),(2.527,.102,.109)],.006,7)
    fine.emit(p,0,'细拉丝',p.material('b8a894','拉丝',metal=.69,rough=.33))
    bevel.emit(p,0,'压边',p.material('cab595','磨边钢',metal=.82,rough=.29))


def track(p):
    fasteners=Strokes()
    pins=Strokes()
    for j in range(-17,18):
        for d in (-1,1):
            x=j*.343
            for side in (-1,1):
                z=d*.34+side*.058
                fasteners.line([(x-.031,.036,z),(x+.031,.036,z)],.009,6)
                pins.dot((x,.041,z),(.014,.009,.014),8)
    fasteners.emit(p,0,'压轨片',p.material('85512e','铜扣',metal=.73))
    pins.emit(p,0,'枕木钉',p.material('c5884a','铜钉',metal=.8,rough=.31))


def bluepen(p):
    lathe(p,0,'圆珠笔尖',p.material('d6c7ae','笔尖',metal=.88,rough=.27),
          [(.003,.0001),(.007,.004),(.009,.031),(.023,.045),(.023,.092),(.035,.097)],sides=24)
    clip=Strokes()
    clip.line([(.038,.883,.004),(.053,.872,.021),(.055,.771,.033),(.048,.682,.027)],.007,8,True)
    clip.dot((.047,.678,.029),(.013,.016,.009),12)
    clip.emit(p,0,'蓝笔挂夹',p.material('c78f47','旧铜',metal=.67))


def flake(p):
    # Embroidered inner ridges follow the original sixfold sketched silhouette.
    step=1.214
    embroidery=Strokes()
    glints=Strokes()
    for i in range(6):
        a=pi*i/3
        def point(d,off=0,z=.558):
            return (step*d*sin(a+off),1.988+step*d*cos(a+off),z)
        embroidery.line([point(.023,0,.564),point(.969,0,.564)],.009,6,True)
        for d in (-1,1):
            for f in (.55,.76):
                embroidery.line([point(f-.19),point(f+.09,d*.32)],.006,6)
        glints.dot(point(.953,0,.567),(.018,.018,.01),8)
        glints.line([point(.028,0,.572),point(.156,0,.569)],.006,6)
    embroidery.emit(p,0,'雪花压棱',p.material('eed3a9','雪棱'))
    glints.emit(p,0,'冰晶折光',p.material('fffbeb','冰光',rough=.26))


def sockwish(p):
    embroidery=Strokes()
    thread=Strokes()
    for j in range(3):
        y=.079+.074*j
        for d in (-1,1):
            embroidery.dot((-.071+.009*d,y,.202),(.0035,.0035,.002),8)
        thread.line([(-.08,y,.203),(-.062,y,.203)],.0015,6)
    embroidery.emit(p,0,'袜扣针眼',p.material('85372d'))
    thread.emit(p,0,'扣线',p.material('deb67a'))


def patchwork(p):
    # The replacement floats over the knee. Follow the exact spread drape
    # for all seams, checking, and stray fibres instead.
    def point(i,j,h=.008):
        x=-2.376+.625*i
        y=-2.726+.576*j+.241*sin(x+1.133)
        z=.208+.321*exp(-.987*x*x)+.141*exp(-1.728*(x-1.312)**2)
        z+=.043*sin(x*5.17+y*1.37)+.071*cos(2.513*y+x)-.243*(y+.798)**2
        z-=.344*min(1,max(0,1-j))**2
        z+=.071*sin(pi*(i%1))**.61*sin(pi*(j%1))**.61
        return [x,z+h,-y]
    rng=random.Random(1762)
    cream=Strokes()
    dye=Strokes()
    for i in range(8):
        for j in range(5):
            if (i-j)%4==0:
                for v in np.linspace(.15,.85,4):
                    dye.line([point(i+v,j+t) for t in np.linspace(.02,.98,11)],.0046,5)
                    dye.line([point(i+t,j+v) for t in np.linspace(.02,.98,11)],.0046,5)
            for k in range(14):
                u,v=i+rng.uniform(.052,.926),j+rng.uniform(.033,.947)
                cream.line([point(u,v,.004),point(u+.013,v+.005,.011),point(u+.026,v+.015,.004)],.0014,4)
            if (i+j)%2==1:
                for m in range(7):
                    t=i+(m+.18)/7
                    cream.line([point(t+f,j+.027,.012) for f in (0,.041,.087)],.006,6)
    dye.emit(p,0,'拼布 · 细方格',p.material('d49e67'))
    cream.emit(p,0,'暖色回针与细毛',p.material('f4c995'))


def pear(p):
    # The scene has three independently placed pear trees with folded leaves.
    # Follow their creases with fine, subtly warmer veins.
    trees=list(p.nodes[0]['children'])
    for tree in trees:
        j=p.nodes[tree]['children'][0]
        m=p.g['meshes'][p.nodes[j]['mesh']]
        golden=Strokes()
        for prim in m['primitives']:
            if p.g['materials'][prim['material']]['name'] in ('653e29','493426'):continue
            faces=array(p.g,p.bin,prim['indices']).reshape(-1,12).copy()
            co=array(p.g,p.bin,prim['attributes']['POSITION']).copy()
            for face in faces[::7]:
                a,b,c=co[face[[0,2,7]]]
                golden.line([a,b,c*.87+b*.13],.0026,4)
        golden.emit(p,j,'叶脉',p.material('bd974c','秋金'))


def cutout(p):
    # Paper cut-out, distinct from the large snowy branching felt flake.
    dots=Strokes()
    for i in range(6):
        t=i*pi/3
        for j in range(7):
            r=.035+.031*j
            dots.dot((sin(t)*r,cos(t)*r,.013),(.004,.004,.0015),7)
    dots.emit(p,0,'窗花压点',p.material('e7c28d'))


def goldenpath(p):
    st=Strokes()
    for d in (-1,1):
        for i in range(37):
            t=.061+i*.024
            a=max(0,(t-.096)/.904)
            y=.066+.948*a*a*(3-2*a)
            x=-.07+3.619*a*a*(3-2*a)+.453*sin(a*3*pi)*sin(a*pi)
            x+=d*(.217-.049*t)
            st.dot((x,y+.019,1.836-9.864*t),(.012,.008,.026),7)
    gold=p.material('ffca68','金丝',metal=.39)
    p.g['materials'][gold]['emissiveFactor']=[.611,.253,.009]
    st.emit(p,0,'金丝 · 引线',gold)


def flurry(p):
    ice=Strokes()
    rng=random.Random(303)
    for j in range(33):
        x,y,z=rng.uniform(-2.688,2.464),rng.uniform(.367,4.175),rng.uniform(-2.765,-1.018)
        r=rng.uniform(.018,.036)
        for i in range(3):
            a=i*pi/3+.18*j
            ice.line([(x+sin(a)*r*t,y+cos(a)*r*t,z) for t in (-1,1)],.0029,5)
    snow=p.material('e7f3ff','雪点')
    p.g['materials'][snow]['emissiveFactor']=[.377,.521,.648]
    ice.emit(p,0,'近窗碎雪',snow)


FINISH={
    'cutout':cutout,
    'goldenpath':goldenpath,
    'flurry':flurry,
    'blackboard':chalkboard,
    'steeldoor':steel,
    'track':track,
    'bluepen':bluepen,
    'snow':flake,
    'rack_glasses':glasses,
    'sockwish':sockwish,
    'treeline':pear,
    'patchwork':patchwork,
}
