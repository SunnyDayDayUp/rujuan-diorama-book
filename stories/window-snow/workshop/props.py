"""Small interactive pieces. Local origin is the grip, or the centre of a cut."""
from math import sin, cos, pi
import numpy as np
from mesh import Model,merge

def make(save):
    m=Model()
    root=m.node(None,'Trinkets')
    def start(name):
        nonlocal node
        node=m.node(root,'FX_'+name)
        parts.clear()
    def finish():
        m.mesh(node,[m.primitive(k,*merge(items)) for k,items in parts.items()])
    def poly(color,points,z=0,shine=.2):
        p=np.array([[a,b,z] for a,b in points])
        tri=np.array([[0,i,i+1] for i in range(1,len(p)-1)])
        parts.setdefault(m.pigment(color,shine),[]).append((p,np.tile([0,0,1],(len(p),1)),tri,None,None))
    def stroke(color,a,b,w,z=0,shine=.2):
        a,b=np.array(a),np.array(b)
        h=(b-a)[::-1]*np.array([-1,1])*w/(2*np.linalg.norm(b-a))
        poly(color,[a-h,b-h,b+h,a+h],z,shine)
    def dot(c,x,y,r,z=0,shine=.3):
        poly(c,[(x+r*cos(t*pi/10),y+r*sin(t*pi/10)) for t in range(20)],z,shine)
    def star(color,r,z=0):
        for j in range(6):
            a=j*pi/3
            point=lambda t,d:(sin(t)*d,cos(t)*d)
            poly(color,[(0,0),point(a+pi/6,r*.38),point(a,r),point(a-pi/6,r*.38)],z,.52)
    def pinetree():
        for i in range(6):
            def at(d,w=0):
                a=i*pi/3
                return (sin(a)*d+w*cos(a),cos(a)*d-w*sin(a))
            stroke('fff9db',(0,0),at(.149),.009,shine=.76)
            for j in range(4):
                for s in (-1,1):
                    stroke('fff9db',at(.046+.025*j),at(.078+.021*j,s*(.035-.005*j)),.006,shine=.76)
    parts={};node=None
    cream='ffe8b4'
    start('lamp')
    dot('f39238',0,0,.016,0,1.5);dot('fff6b6',0,0,.010,.002,2);finish()
    start('dog')
    poly('d9933c',[(-.141,-.006),(.071,.042),(.106,-.032),(-.09,-.048)])
    poly(cream,[(-.125,-.008),(-.078,.072),(-.05,-.021)],.001)
    poly('f5c265',[(-.168,.015),(-.077,.057),(-.083,-.037),(-.143,-.043)],.002)
    poly('814028',[(-.115,.052),(-.049,.049),(-.093,-.02)],.003)
    dot('381c13',-.14,.012,.006,.004);dot('462118',-.165,.006,.009,.004)
    for a,b in [((-.08,-.032),(-.163,-.078)),((.076,-.012),(.105,-.078)),((.078,.013),(.135,.089))]:
        stroke('f2b351',a,b,.025)
    finish()
    start('fish')
    poly('528e9b',[(-.14,-.006),(.14,-.006),(.089,-.073),(-.089,-.073)])
    stroke(cream,(-.14,-.005),(.14,-.005),.01)
    poly('db713c',[(-.104,.015),(-.038,.07),(.08,.034),(-.007,-.005)],.002)
    poly('fdac55',[(.048,.037),(.113,.085),(.113,-.008)],.001);dot('2f231d',-.067,.035,.006,.004)
    for i in range(3):
        stroke(cream,(-.05+.05*i,.082),(-.04+.05*i,.126),.005)
    finish()
    for k in ('boat','bird'):
        start(k)
        poly('eab370',[(-.14,0),(.14,0),(.07,-.052),(-.061,-.052)])
        poly('ffedc7',[(-.087,0),(.025,.09),(.067,0)],.001)
        if k=='bird':
            poly('fff6df',[(0,0),(-.092,.134),(-.116,.058)],.002)
            poly('ffdf99',[(.052,-.039),(.086,.082),(.12,.063)],.003)
        finish()
    start('triangle')
    poly('f2bc7d',[(-.143,-.085),(.148,-.085),(.013,.133)])
    poly('ffedc7',[(-.143,-.085),(.094,-.085),(.012,.133)],.001)
    stroke('cf9052',(-.038,-.085),(.012,.133),.003,.002)
    finish()
    start('pine');pinetree();finish()
    start('six');star('fff1cd',.147);star('e2a654',.067,.001);star('fff8dd',.047,.002);finish()
    start('moon')
    for j in range(24):
        def edge(i,k):
            t=i*pi/24
            return (.05-(.17 if k==0 else .077)*sin(t),.134*cos(t))
        poly('fff6d9',[edge(j,0),edge(j+1,0),edge(j+1,1),edge(j,1)],0,.64)
    finish()
    start('sample')
    poly('f3d7ad',[(-.169,-.15),(.17,-.15),(.169,.15),(-.167,.14)])
    for i in range(6):
        a=i*pi/3
        stroke('a58152',(0,0),(.12*cos(a),.12*sin(a)),.002,.002)
    finish()
    start('crease')
    for i in range(6):
        a=i*pi/3
        for side in (1,-1):
            p=lambda d,w:(d*cos(a)-w*sin(a),d*sin(a)+w*cos(a))
            stroke('e3f7ff',p(.062,0),p(.096,.024*side),.004,.001,.62)
    finish()
    start('letter')
    poly('f2cd9b',[(-.166,-.104),(.164,-.104),(.164,.107),(-.166,.107)])
    poly('ffedcf',[(-.166,-.018),(.164,-.018),(.164,.107),(-.166,.107)],.002)
    star('aa331d',.039,.004)
    stroke('d8a152',(.125,.145),(.125,.065),.02,.009)
    dot('ffd684',.125,.138,.018,.012)
    finish()
    start('crystal')
    for i in range(6):
        angle=i*pi/3
        stroke('7fbddd',(0,0),(.139*cos(angle),.139*sin(angle)),.004,0,1.1)
    finish()
    start('cover')
    # Six radial shutters cover the open aperture until the paper unfolds.
    poly('4e2d23',[(0,0),(-.18,.305),(.18,.305)])
    stroke('cb8b48',(-.18,.305),(0,0),.008,.002)
    for i in range(1,6):stroke('774832',(-.028*i,.05*i),(.028*i,.05*i),.004,.001)
    finish()
    start('rain')
    for i in range(14):
        x=.075*sin(i*8)
        stroke('b5e7ff',(x,-i*.012),(x-.003,-i*.012-.023),.003,0,.58)
    finish()
    start('cloud')
    for i in range(6):dot('fff3df' if i%2 else 'e2eaff',.14*i-.31,.035*sin(i*4),.14+.04*sin(i*2),.002*i,.22)
    finish()
    start('rail')
    stroke('ffcb75',(-.008,0),(.008,0),.01)
    for i in range(16):
        def at(j):return (.077*(1-cos(j*pi/16)),.23*j/16)
        stroke('ffcf76',at(i),at(i+1),.008,.002,.92)
    finish()
    # The drag heading selects the cut position, the length controls its depth.
    for k in range(24):
        start('cut'+str(k))
        for j in range(6):
            a=j*pi/3
            pt=lambda d,h:(sin(a)*d+h*cos(a),cos(a)*d-h*sin(a))
            stroke('ffefcc',(0,0),pt(.14,0),.014)
            for l in range(3):
                d=.032+l*.036+.002*(k%8)
                for side in (1,-1):
                    stroke('fff8d7',pt(d,0),pt(d+.005*(k%8),side*(.018+k//8*.013)),.009)
        finish()
    for name,count in [('lamp',8),('cover',6),('cloud',2),('rail',2),('pine',2),('rain',1)]:
        template=next(n for n in m.nodes if n['name']=='FX_'+name)
        for i in range(count):m.node(root,'FX_'+name+str(i),mesh=template['mesh'])
    for name in ['moon','six','pine']+['cut'+str(i) for i in range(24)]:
        template=next(n for n in m.nodes if n['name']=='FX_'+name)
        for suffix in ('Cast','Shadow'):m.node(root,'FX_'+name+suffix,mesh=template['mesh'])
    save(m,'props')
