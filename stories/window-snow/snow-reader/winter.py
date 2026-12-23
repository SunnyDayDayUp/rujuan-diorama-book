"""A metre-scale fir and drifting snow for the mixed stage, outside the paper book."""
from math import pi,sin,cos,tau,sqrt
from collections import defaultdict
import random
import numpy as np
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'edition'))
from mesh import Model, F, glb

def build(dest):
    rng=random.Random(1225)
    rnd=rng.uniform
    m=Model()
    root=m.node(None,'December')
    tree=m.node(root,'Unfold')
    pine=m.node(tree,'Boughs')
    batches=defaultdict(lambda:([],[],[],[]))
    def flush(parent):
        prims=[]
        for (color,power), (p,n,t,c) in batches.items():
            mat=m.pigment(color,power)
            prims.append(m.primitive(mat,np.asarray(p),np.asarray(n),np.asarray(t),col=np.asarray(c,F)))
        m.mesh(parent,prims)
        batches.clear()
    def add(color,p,n,t,c,power=0):
        a,b,d,e=batches[color,power]
        i=len(a)
        a.extend(p); b.extend(n); d.extend(tuple(i+v for v in tri) for tri in t)
        e.extend([[val]*3 for val in c])
    def sphere(col,x,y,z,sx,sy,sz,shine=0,count=7):
        pts=[];norm=[];faces=[];rgb=[]
        for j in range(5):
            q=j*pi/4
            for i in range(count):
                a=i*tau/count
                u,v,w=cos(a)*sin(q),cos(q),sin(a)*sin(q)
                pts.append((x+u*sx,y+v*sy,z+w*sz))
                norm.append((u,v,w))
                rgb.append(.77+.21*v)
                if j:
                    k=(j-1)*count+i;l=(j-1)*count+(i+1)%count
                    faces.extend([(k,l,k+count),(l,l+count,k+count)])
        add(col,pts,norm,faces,rgb,shine)
    def rod(color,a,b,r,s,bright=0,count=5):
        D=np.subtract(b,a)
        D/=np.linalg.norm(D)
        U=np.cross(D,[1,0,0] if abs(D[1])>.87 else [0,1,0])
        U/=np.linalg.norm(U)
        V=np.cross(D,U)
        normals=[U*cos(i*tau/count)+V*sin(i*tau/count) for i in range(count)]
        pts=[a+r*k for k in normals]+[b+s*k for k in normals]
        faces=[]
        for i in range(count):
            j=(i+1)%count
            faces.extend([(i,j,i+count),(j,j+count,i+count)])
        add(color,pts,normals*2,faces,[.85+.14*k[1] for k in normals]*2,bright)
    def plank(parent,col,x,y,z,dx,dy,dz):
        for k in range(3):
            for s in (-1,1):
                n=np.eye(3)[k]*s
                a=np.eye(3)[(k+1)%3]
                b=np.eye(3)[(k+2)%3]*s
                points=[(n+u*a+v*b)*[dx,dy,dz]+[x,y,z] for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
                add(col,points,[n]*4,[(0,1,2),(0,2,3)],[.69,.82,1,.93])
        flush(m.node(parent,'Wood_'+str(len(m.nodes))))
    # An uneven cedar box and the small rubber wedge with its blue sleeve.
    for k in range(5):
        plank(pine,['795039','6b4430','815439','855631','946846'][k],0,.045+.041*k,0,.184,.020,.146)
    for x in [-.15,.15]:
        plank(pine,'543520',x,.123,.15,.016,.10,.005)
    wedge=m.node(tree,'Wedge')
    plank(wedge,'ec8179',.16,.015,.133,.074,.015,.044)
    plank(wedge,'6288a6',.19,.016,.135,.021,.017,.045)
    rod('4a2f20',(0.,.2,0),(-.012,1.42,.013),.046,.014,count=12)
    rod('553421',(-.012,1.42,.013),(.115,1.835,.009),.014,.004)
    for layer in range(16):
        f=layer/15
        length=(.525-.423*f)*rnd(.94,1.05)
        h=.36+layer*.09
        cx=.095*max(0,(f-.72)/.28)**1.2
        number=round(12-6*f)
        for j in range(number):
            a=2.4*layer+tau*(j+rnd(-.19,.19))/number
            r=length*rnd(.83,1.09)
            rise=rnd(-.03,.06)+f*.065
            def branch(t):
                return (cx+r*t*cos(a),h+rise*t-.086*sin(pi*t)*(1-.57*f),r*t*sin(a))
            rod('594029',branch(.01),branch(.54),.009,.006)
            rod('453424',branch(.54),branch(1),.006,.001)
            for n in range(10):
                t=.12+.086*n
                x,y,z=branch(t)
                b=a+(-1 if n%2 else 1)*rnd(.48,1.15)
                L=(.045+.102*(1-f))*(1-.52*t)
                up=rnd(-.02,.069)
                snowy=rng.random()<.26
                tint=rng.choice(['23513a','27543f','1f4934','2b583c','37583c','143b32'])
                tip=(x+L*cos(b),y+up,z+L*sin(b))
                rod('22422e',(x,y,z),tip,.011,.002)
                # Each individual needle has a lit tip. Let the final spray bend
                # up after drooping under its load of snow.
                for i in range(28):
                    u=rnd(.03,1)
                    px=x+L*u*cos(b);pz=z+L*u*sin(b);py=y+u*up-.01*sin(u*pi)
                    az=b+(-1 if i%2 else 1)*rnd(.19,1.36)
                    nd=rnd(.024,.064)*(1-.29*u)
                    thick=rnd(.002,.005)
                    dx,dz=cos(az),sin(az)
                    lift=rnd(-.021,.037)+.015*u
                    front=(px+dx*nd,py+lift,pz+dz*nd)
                    p=[(px+dz*thick,py,pz-dx*thick),(px-dz*thick,py,pz+dx*thick),front]
                    N=(dx*.6,.8,dz*.6)
                    shade=(.33+.52*t)*rnd(.63,1.09)
                    add(tint,p,[N]*3,[(0,1,2)],[.46*shade,.8*shade,1.36*shade],.11)
                if snowy:
                    s=rnd(.011,.024)
                    sphere('edf4ff',tip[0],tip[1]+.014,tip[2],s*1.45,s*.55,s,.12,6)
                    if n%3==0:sphere('dce9f4',x,y+.017,z,.033,.014,.033,.12,6)
    flush(pine)
    # Hand-strung brass wire, amber glass and a separate star light.
    last=None
    for i in range(248):
        t=i/247
        a=5.8*tau*t
        r=.527-.413*t
        p=(.093*t**6+r*cos(a),.379+1.345*t+.033*sin(4*a),r*sin(a))
        if last:rod('9e7637',last,p,.0021,.0021,.08)
        last=p
        if i%2==0:
            sphere('ffab48',*p,.012,.013,.012,1.7,6)
            sphere('fff2bc',p[0],p[1]+.003,p[2]+.007,.008,.008,.008,2,6)
    flush(m.node(pine,'Lanterns'))
    for lit in [False,True]:
        star=m.node(pine,'Lit' if lit else 'Tin')
        for i in range(10):
            def xy(k):
                a=k*pi/5+.18
                r=.04 if k%2 else (.065 if k==8 else .101)
                return (.116+r*sin(a),1.846+r*cos(a),.02)
            add('ffdc74' if lit else '976124',[(.116,1.846,.06),xy(i+1),xy(i)],
                [(0,0,1)]*3,[(0,1,2)],[1.25,.91,.66],1.65 if lit else .14)
        flush(star)
    for i in range(20):
        layer=m.node(root,'Drift_'+str(i))
        # A band of flakes with individual 3D depths, never a texture on a quad.
        for _ in range(40):
            z=rnd(-2.35,1.16)
            x=rnd(-3.4,3.4)
            if abs(x)<.58 and z>-.32:continue
            y=rnd(-.28,.28)
            r=rnd(.002,.008) * (1 if z<.5 else .61)
            col=rng.choice(['f9feff','d5e7fb','fff4de'])
            b=rnd(.66,1)
            add(col,[(x+r*cos(a*pi/3),y+r*sin(a*pi/3),z) for a in range(6)],[(0,0,1)]*6,
                [(0,j,j+1) for j in range(1,5)],[b]*6,.84)
        flush(layer)
    dest.write_bytes(glb(m.g,m.b))

if __name__=='__main__':
    build(Path(sys.argv[1]))
