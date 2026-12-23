"""Small highlights and practical lights. All geometry is local to its parent."""
from math import cos,sin,pi
from collections import defaultdict
import numpy as np
from mesh import merge
from assembly import Blocks

class Profiles:
    def __init__(self,m):
        self.m=m
        self.parts=defaultdict(list)

    def lathe(self,color,glow,at,profile,arc=(-pi,pi),steps=32):
        # Radius, height. The azimuth is measured from +Z, facing the reader.
        u=np.linspace(*arc,steps+1)
        r,h=np.array(profile).T
        r=np.maximum(r,.00015)[:,None]
        a=np.broadcast_to(u,(len(r),len(u)))
        b=np.broadcast_to(h[:,None],a.shape)
        p=np.stack([r*np.sin(a),b,r*np.cos(a)],-1)
        n=np.cross(np.gradient(p,axis=1),np.gradient(p,axis=0)).reshape(-1,3)
        n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-9)
        j=np.arange(a.size).reshape(a.shape)[:-1,:-1].ravel()
        t=np.vstack([np.stack([j,j+1,j+steps+1],1),np.stack([j+1,j+2+steps,j+steps+1],1)])
        ma=self.m.pigment(color,glow,.49 if color=='c78a44' else 0)
        self.parts[ma].append((p.reshape(-1,3)+at,n,t,None,None))

    def bead(self,at,r,c='ffe099',glow=1.58):
        self.lathe(c,glow,at,[(r*cos(a),r*sin(a)) for a in np.linspace(-pi*.5,pi*.5,7)],steps=10)

    def bake(self,parent,name,origin=(0,0,0)):
        self.m.mesh(self.m.node(parent,name,translation=(-np.array(origin)).tolist()),
            [self.m.primitive(ma,*merge(parts)) for ma,parts in self.parts.items()])

def vessels(m,root,info):
    # Keep contours legible against the snow outside. Transparent layers on
    # mobile can lose the specular term. Draw narrow coloured glass rims and
    # a rear meniscus; the ripple and flame remain visible from the front.
    for k,x,profile in [
        ('wind',.193,[(.101,-.130),(.121,-.115),(.126,-.088),(.124,.099),
                      (.116,.130),(.096,.155),(.056,.18),(.056,.22)]),
        ('fire',.555,[(.156,-.142),(.156,.045),(.154,.086),(.143,.121),(.125,.143),
                      (.10,.167),(.060,.185),(.014,.197)])]:
        glass=Profiles(m)
        pos=(x,0,-1.510)
        wind=k=='wind'
        tint='85dded' if wind else 'ffdeac'
        line='3d8297' if wind else 'bf895d'
        a=-.125 if wind else -.348
        for side in (-1,1):
            edge=a+1.5*side
            glass.lathe(line,.22,pos,profile,(edge-.063,edge+.063),4)
            edge-=.18*side
            glass.lathe(tint,.47,pos,profile[1:],(edge-.027,edge+.027),3)
        edge=a-.79
        glass.lathe('fff7db',.94,pos,profile[2:6],(edge-.027,edge+.027),3)
        glass.lathe(tint,.57,pos,profile[3:5],(a+.189,a+.368),4)
        r,y=profile[0]
        glass.lathe('c78a44',.34,pos,[(r+.003,y),(r+.004,y+.012),(r-.008,y+.012)])
        if wind:
            glass.lathe('1d8297',.29,pos,[(.107,-.106),(.109,.044)],(a+1.57,a+4.71))
            for r,y in [(.111,.047),(.071,.231),(.061,.192)]:
                glass.lathe(tint,.46,pos,[(r,y-.003),(r+.002,y),(r,y+.004)])
        else:
            glass.bead((x,.22,-1.51),.033,'a56c3a',.35)
            glass.bead((x-.018,.236,-1.489),.009)
        parent=next(j for j,n in enumerate(m.nodes) if n['name']=='WS_'+k)
        glass.bake(parent,'Glass relief '+k,info[k][:3])

def hearth(m,root):
    # A real interior in miniature visible through the mullions of the lodge.
    # Recess the lit panels behind the sorting shelves, past the coat hooks.
    b=Blocks(m)
    g=Profiles(m)
    for i in range(15):
        x=.704+i*.1135
        top=.94-.71*abs(x-1.51)
        b.box(['a0522c','bb6029','bd692f'][i%3],[x,(top-.825)*.5,-5.09+x*.18],
              [.113,top+.825,.026],.93,-.18)
    b.box('a1471f',[1.574,-.366,-4.558],[.886,.974,.05],.91,-.18)
    b.box('b06b37',[1.58,-.405,-4.237],[.79,.036,.20],.61,-.18)
    for j in range(3):
        b.box('ffcb7c',[1.516,-.358+.04*j,-4.219],[.233,.036,.141],.91,-.15)
    for i in range(3):
        x=1.299+i*.035
        b.box(['ffc165','ffe5ac','fff6d3'][i],[x,-.46,-3.719+x*.018],
              [.036,.775,.031],1.47)
    for i in range(5):
        x=1.28+.018*i
        b.box('b26b37',[x,-.86+.014*i,-3.30-.094*i],[.63,.035,.099],.19,-.18)
    b.box('5f3425',[1.46,.816,-4.18],[.018,.659,.018],.07)
    g.lathe('c78a44',.31,(1.46,.48,-4.18),[(.19,0),(.181,.035),(.075,.101),(.054,.169),(.03,.169)])
    g.bead((1.46,.477,-4.18),.068,'ffdfa3',2.2)
    g.lathe('ffe9af',1.8,(1.46,.48,-4.18),[(.193,-.008),(.193,.012)])
    for s in (-1,1):
        x=1.49+s*.59
        for j in range(4):
            y=-.48+j*.201
            z=-4.31+.18*x
            b.box('733e2c',[x,y,z],[.423,.019,.181],.27,-.18)
            for i in range(4):
                b.box(('d78d49','f2d098','973c24','f9d59c')[(i+j)%4],[x-.156+i*.103,y+.063,z],
                      [.088,.09+.017*((i+j)%3),.122],.51,-.18)
        g.bead((x,.229,z),.035)
        g.bead((x+s*.123,.218,z),.019)
        for j in range(10):
            a=pi*.5*j/10
            u=1.4+s*.825*cos(a)
            g.bead((u,.325+.524*sin(a),-4.036+.187*u),.014)
    g.bead((1.399,.852,-3.783),.019)
    g.bake(root,'Pendant and fairy lights')
    b.bake(m.node(root,'Sorting room'))
