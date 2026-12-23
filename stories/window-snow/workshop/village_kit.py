"""S05A. Individually authored snow banks and cottages, then the 360-degree build.

All distances use glTF metres and +Y up. The point at (0,0,0) on a cloud
is the flat seat for the cottage's centre. Repeated models use the same
glTF mesh, including its normals, vertex colours and baked fleece textures.
"""
from collections import defaultdict
from functools import lru_cache
from math import cos, sin, pi, tau, radians
import numpy as np

from mesh import Model, merge, quat
from night import png


@lru_cache(maxsize=None)
def rgb(hex_triplet):
    c = np.array([int(hex_triplet[i:i+2], 16) for i in (0, 2, 4)]) / 255
    return ((c + .055)/1.055)**2.4


def normalize(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-10)


def faces(rows, columns):
    n = np.arange((rows-1)*columns).reshape(rows-1, columns)[:, :-1].ravel()
    a, b, c, d = n, n+1, n+columns, n+columns+1
    return np.vstack((np.stack([a,b,c],1), np.stack([b,d,c],1)))


def smooth_normal(p, tri, seams=()):
    a,b,c = p[tri].transpose(1,0,2)
    cross = np.cross(b-a, c-a)
    n = np.zeros_like(p,dtype=np.float64)
    for ix in tri.T:
        np.add.at(n, ix, cross)
    for seam in seams:
        n[seam] = n[seam].sum(0)
    return normalize(n)


@lru_cache(maxsize=1)
def fleece_tile():
    """Synthesize a tile of crimped fibres on a torus. No runtime shader."""
    rng = np.random.default_rng(122405)
    side, count = 512, 30500
    x,z = rng.random((2,count))*side
    angle = rng.uniform(0,tau,count)
    curv = rng.normal(0,.051,count)
    phase = rng.uniform(0,tau,count)
    bright = rng.uniform(.36,1.1,count)
    height = np.zeros((side,side))
    for j in range(27):
        angle += curv + .048*np.sin(.37*j+phase)
        x += np.cos(angle)
        z += np.sin(angle)
        np.add.at(height,(z.astype(int)%side,x.astype(int)%side),bright)
    blur = (np.roll(height,1,0)+np.roll(height,1,1)+np.roll(height,-1,0)+np.roll(height,-1,1))*.25
    height = .65*height+.35*blur
    value = np.clip(215+(height-height.mean())*14,145,254)
    albedo = np.stack([value*.995,value,value],-1)
    d = [np.roll(height,-1,k)-np.roll(height,1,k) for k in (1,0)]
    normal = normalize(np.stack([-.127*d[0],.127*d[1],np.ones_like(height)],-1))
    return png(albedo.astype('u1')),png((normal*127+128).astype('u1'))


def mat(m, surface):
    light = surface == 'glow'
    factors = dict(metallicFactor=.03 if light else 0,roughnessFactor=.45 if light else .9)
    attrs = dict(name='S05A '+surface, doubleSided=False,
                 emissiveFactor=[1.,.595,.194] if light else [.021,.024,.051],
                 pbrMetallicRoughness=factors)
    if surface == 'fleece':
        def texture(key, data):
            if key not in m.images:
                m.images[key] = len(m.g['textures'])
                m.g['textures'].append(dict(source=len(m.g['images'])))
                m.g['images'].append(dict(name=key,mimeType='image/png',bufferView=m.view(data)))
            return m.images[key]
        a,b = fleece_tile()
        factors['baseColorTexture'] = dict(index=texture('Spun ivory',a))
        attrs['normalTexture'] = dict(index=texture('Raised nap',b),scale=.82)
        attrs['emissiveFactor'] = [.031,.044,.082]
    elif surface == 'tow':
        attrs.update(doubleSided=True,emissiveFactor=[.148,.173,.257])
    elif surface == 'ridge':
        attrs.update(emissiveFactor=[.014,.021,.063])
    return m.material(attrs)


# Flat faces with independent loops allow smooth highlights elsewhere.
_BOX = np.array([[[1,-1,-1],[1,1,-1],[1,1,1],[1,-1,1]],
                 [[-1,-1,1],[-1,1,1],[-1,1,-1],[-1,-1,-1]],
                 [[-1,1,1],[1,1,1],[1,1,-1],[-1,1,-1]],
                 [[-1,-1,-1],[1,-1,-1],[1,-1,1],[-1,-1,1]],
                 [[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],
                 [[-1,1,-1],[1,1,-1],[1,-1,-1],[-1,-1,-1]]]).reshape(24,3)*.5
_NORMAL = np.repeat(np.r_[np.eye(3),-np.eye(3)][[0,3,1,4,2,5]],4,axis=0)
_BOX_F = np.array([f for n in range(0,24,4) for f in [(n,n+1,n+2),(n,n+2,n+3)]])


def frame(x):
    x = normalize(np.array(x))
    z = normalize(np.cross(x, [0,1,0] if abs(x[1]) < .998 else [0,0,1]))
    return np.array([x,np.cross(z,x),z])


class Part:
    """Group geometry by surface before export, not one batch per window pane."""
    def __init__(self):
        self.parts = defaultdict(list)

    def add(self, p, tri, color, material='pine', n=None, uv=None):
        if n is None:
            n = smooth_normal(p,tri)
        color = rgb(color) if isinstance(color,str) else color
        c = np.broadcast_to(color,p.shape)
        self.parts[material].append((p,n,tri,uv,np.clip(c,0,1).astype('f4')))

    def box(self, color, xyz, extent, basis=None, material='pine'):
        p,n = _BOX*extent,_NORMAL
        if basis is not None:
            p,n = p@basis,n@basis
        self.add(p+xyz,_BOX_F,color,material,n)

    def beam(self,color,start,end,w,h=None):
        a,b = np.asarray(start),np.asarray(end)
        self.box(color,(a+b)/2,(np.linalg.norm(b-a),w,h or w),frame(b-a))

    def frustum(self,color,xyz,r,bottom,h,segments=7,material='pine'):
        t = np.arange(segments)*tau/segments
        dx = np.stack([np.sin(t),np.zeros_like(t),np.cos(t)],1)
        p = np.vstack((dx*bottom, dx*r+[0,h,0]))+xyz
        n = np.arange(segments)
        b = (n+1)%segments
        tri = np.vstack((np.stack([n,b,n+segments],1),np.stack([b,b+segments,n+segments],1),
            [[0,i+1,i] for i in range(1,segments-1)],
            [[segments,segments+i,segments+i+1] for i in range(1,segments-1)]))
        self.add(p,tri,color,material)

    def bead(self, xyz, radius):
        p = np.array([[1,0,0],[0,1,0],[-1,0,0],[0,-1,0],[0,0,1],[0,0,-1]],float)
        tri = np.array([v for i in range(4) for v in [(i,(i+1)%4,4),((i+1)%4,i,5)]])
        self.add(p*radius+xyz,tri,'fff5ce','glow',p)

    def attach(self,m,parent,name,**transform):
        node = m.node(parent,name,**transform)
        m.mesh(node,[m.primitive(mat(m,surface),*merge(data)) for surface,data in self.parts.items()])
        return node


# A curl, a long bank, and a higher double crest. The central seat is
# independent of the envelope, so the cottage and pine feet sit at y=0.
CLOUDS = [
    (1.65,1.05,.82, [(.7,.22,.23),(-.56,.48,.16),(-.45,-.69,.21),(.11,.76,.12)]),
    (2.09,1.14,.66, [(-.75,.16,.21),(-.23,-.7,.10),(.06,.72,.055),(.55,.31,.15),(.66,-.4,.19)]),
    (1.72,1.36,1.12,[(-.56,-.44,.36),(.42,-.52,.39),(.41,.64,.17),(-.48,.62,.15)]),
]


def cloud(kind, detail=False):
    rx,rz,h,lumps = CLOUDS[kind]
    around,high = (68,27) if detail else (32,13)
    u,v = np.meshgrid(np.arange(around+1)/around,np.linspace(0,1,high+1))
    a,b = tau*u,(v-.5)*pi
    r = np.cos(b)**.91
    x,z = r*np.sin(a),r*np.cos(a)
    radial = 1+.091*np.sin(5*a+.9*kind+3*v)+.065*np.sin(3*a-1.7*kind+2*v)+.042*np.cos(11*a+4*v)
    x,z = x*radial,z*radial
    lift = np.zeros_like(x)
    for cx,cz,amplitude in lumps:
        lift += amplitude*np.exp(-((x-cx)**2+(z-cz)**2)*10.3)
    noise = .048*np.sin(9*x+2*z)*np.cos(9*z-3*x)+.019*np.cos(17*x-4*z)*np.sin(15*z)
    plateau = np.clip((np.hypot(x*1.13,z)-.435)*4,0,1)
    sy = np.sin(b)
    y = -.46*h + np.sign(sy)*np.abs(sy)**.75*h*.46+(lift*1.2+noise)*plateau
    y = np.where(v>.5, y*plateau,y)
    lattice = np.stack([x*rx,y,z*rz],-1)
    # Round the return at the outer lobes while keeping the cabin seat level.
    p0 = lattice[:,:-1]
    for _ in range(3 if detail else 2):
        adj = np.roll(p0,-1,0)+np.roll(p0,1,0)+np.roll(p0,-1,1)+np.roll(p0,1,1)
        p0[1:-1] += (adj[1:-1]*.25-p0[1:-1])*.58
    lattice[:,-1] = p0[:,0]
    p=lattice.reshape(-1,3)
    # At the poles all meridians meet. Preserve the UV discontinuity and
    # average normals across it without keeping collapsed triangles.
    tri = faces(high+1,around+1)
    rows = np.arange(len(p)).reshape(high+1,around+1)
    tri = tri[(tri//(around+1)==0).sum(1)<2]
    tri = tri[(tri//(around+1)==high).sum(1)<2]
    n = smooth_normal(p,tri,[*rows[1:-1,[0,-1]],rows[0],rows[-1]])
    # Cool occluded undersides and a peach reflection near a cabin door.
    occlusion = np.clip(.53+sy*.48+lift*.62+noise*2.4,.125,1.1)
    lamplight = np.exp(-((x-.04)**2*10+(z-.42)**2*19))*np.clip(sy*2,0,1)
    c = rgb('a8c2ea')*occlusion[...,None] + lamplight[...,None]*[.56,.148,-.31]
    uv = np.stack([u*6,(1-v)*2.3],-1)
    used,inv = np.unique(tri.ravel(),return_inverse=True)
    patch=Part()
    patch.add(p[used],inv.reshape(-1,3),c.reshape(-1,3)[used],'fleece',n[used],uv.reshape(-1,2)[used])
    if detail: nap(patch,p,n,2670,.041,570+kind)
    return patch


def snowcap(part,x,z,width,depth,top,rise,seed,detail):
    """Soft edge extends past the timber. Baked blue occlusion under the eaves."""
    rng = np.random.default_rng(seed)
    count = 13 if detail else 7
    rows = 8 if detail else 4
    u,v = np.meshgrid(np.linspace(-1,1,count),np.linspace(1,-1,rows))
    y = top - rise*np.abs(u)**1.15 + .07 + rng.uniform(-.015,.015,u.shape)
    p = np.stack([x+u*width*.54,y,z+depth*.54*v],-1).reshape(-1,3)
    tri = faces(rows,count)
    st=np.arange(count*rows).reshape(rows,count)
    edge=np.r_[st[0,:-1],st[:-1,-1],st[-1,:0:-1],st[:0:-1,0]]
    ring = p[edge]
    lower = [x,0,z]+(ring-[x,.08,z])*[.945,1,.944]
    mid = [x,0,z]+(ring-[x,.046,z])*[1.025,1,1.025]
    verts = np.vstack([p,mid,lower])
    a = np.arange(len(edge))+len(p)
    b = a+len(edge)
    for first,second in ((edge,a),(a,b)):
        tri=np.vstack([tri,np.stack([first,second,np.roll(first,-1)],1),
                       np.stack([second,np.roll(second,-1),np.roll(first,-1)],1)])
    # Underside covered by the gabled timbers. Frost edge uses a darker return.
    colors = np.repeat([rgb('e9efff'),rgb('dae3f5'),rgb('8fa3ce')],[len(p),len(a),len(a)],axis=0)
    part.add(verts,tri,colors)


def gable(part,x,z,w,depth,y,rise,wall,seed,detail):
    front,back = z+depth*.5,z-depth*.5
    footing=.024 if x else .028
    part.box(wall,[x,(y-footing)*.5,z],[w,y+footing,depth])
    # Solid triangular loft and pair of weathered roof planks.
    tri=np.array([[0,1,2],[3,5,4],[0,3,1],[1,3,4],[0,2,3],[3,2,5],[1,4,2],[4,5,2]])
    p=np.array([(u,v,k) for k in (front-.003,back+.003) for u,v in
                ((x-w*.5,y-.01),(x+w*.5,y-.01),(x,y+rise))])
    part.add(p,tri,wall)
    for side in (-1,1):
        part.beam('5c3023',[x,y+rise,z],[x+side*w*.60,y-.2*rise,z],.073,depth+.151)
        part.beam('915535',[x,y+rise,front+.091],[x+side*w*.598,y-.2*rise,front+.091],.046,.041)
        part.box('482624',[x+side*w*.454,y/2,front],[.044,y+.042,.051])
        bulbs=6 if detail else 3
        for j in range(1,bulbs+1):
            t = j/bulbs
            part.bead([x+side*w*.572*t,y+rise-.016-1.152*rise*t,front+.107],.016)
    part.box('47271d',[x,y-.044,front],[w+.07,.051,.066])
    snowcap(part,x,z,w*1.15,depth+.118,y+rise,rise*1.18,seed,detail)
    if detail:
        for j in range(1,9):
            part.box('865239' if j%2 else '77432f',[x,y*j/10,front+.003],[w*.96,.012,.012])
            for side in (-1,1):
                part.box('724432',[x+side*w*.50,y*j/10,z],[.012,.01,depth-.008])


def window(part,x,y,z,w,h,side=0):
    # Relief casing, glowing panes, two mullions and a snow-filled sill.
    axis=np.array([[0.,0.,-side],[0.,1.,0.],[side,0.,0.]]) if side else np.eye(3)
    if side==2: axis=np.diag([-1.,1.,-1.])
    def layer(color,dy,dz,sx,sy,sz,mat='pine'):
        part.box(color,np.array([x,y,z])+[0,dy,dz]@axis,[sx,sy,sz],axis,mat)
    layer('522418',0,.021,w+.044,h+.037,.04)
    layer('ffd57e',0,.044,w,h,.011,'glow')
    layer('7c411b',.012,.052,w+.007,.014,.012)
    layer('74361b',0,.052,.014,h+.01,.015)
    layer('dfebff',-.5*h-.009,.045,w+.066,.023,.085)


def pine_tree(part,x,y,z,size,detail=False):
    part.frustum('553022',[x,y-.06,z],.028*size,.042*size,size*.64)
    for i in range(4):
        r=(.276-.046*i)*size
        level=y+size*(.125+.173*i)
        segments=9 if detail else 6
        part.frustum('244842',[x,level,z],.013*size,r,.375*size,segments)
        part.frustum('d4e1f6',[x,level+.047*size,z],.017*size,r*1.024,.393*size,segments)
        if detail:
            for j in range(6):
                t=(i+j)*1.046
                part.bead([x+sin(t)*r,level+.018*size,z+cos(t)*r],.012*size)


def smoke(part,cx,high,kind):
    # A tapering wisp of wool. The chimney opening covers its narrow root.
    r=np.array([.028,.032,.045,.039,.063,.049,.071,.053,.064,.052,.009])
    a,v=np.meshgrid(np.arange(7)*tau/7,np.linspace(0,1,len(r)))
    width=r[:,None]*(1+.114*np.cos(3*a+5*v))
    x=cx+np.sin(a)*width+.321*v**1.79+.048*kind*v
    y=high+.239+.363*v+.014*np.sin(11*v)-.34*np.sin(a)*width
    z=-.107+np.cos(a)*width+.052*np.sin(3*v)
    p=np.stack([x,y,z],-1).reshape(-1,3)
    ring=np.arange(len(p)).reshape(a.shape)
    ring=np.column_stack([ring,ring[:,0]])
    tri=ring.ravel()[faces(*ring.shape)]
    c=rgb('a4b2d6')*(.62+.24*np.cos(6*v)+.11*np.sin(a))[...,None]
    part.add(p,tri,c.reshape(-1,3))


def cottage(kind, detail=False):
    part=Part()
    width,depth,height,rise,wall=[
        (.91,.74,.584,.358,'773727'),
        (1.18,.76,.53,.318,'713927'),
        (.83,.76,.737,.375,'8f432a')
    ][kind]
    front=depth*.5
    gable(part,0,0,width,depth,height,rise,wall,522+kind,detail)
    # Individual stove and snow cap. All chimneys sink into the roof.
    cx=(-.25,.369,-.246)[kind]
    high=height+rise-.08
    part.box('703d31',[cx,high,-.107],[.122,.429,.133])
    part.box('9e6041',[cx,high+.18,-.107],[.15,.072,.154])
    part.box('deeaff',[cx,high+.22,-.107],[.153,.043,.166])
    part.box('593228',[cx,high+.244,-.107],[.078,.011,.082])
    if kind!=2: smoke(part,cx,high,kind)
    # Lamp-lit gable and tall door with an inset lite.
    window(part,0,height+rise*.32,front,.155,.12)
    part.box('401d19',[0,.201,front+.02],[.214,.41,.053])
    part.box('a04e30',[0,.188,front+.053],[.17,.375,.025])
    part.box('ffc473',[0,.296,front+.071],[.105,.103,.012],material='glow')
    part.bead([.054,.144,front+.083],.014)
    part.box('ccdbec',[0,.006,front+.08],[.29,.04,.183])
    for side in (-1,1):
        window(part,side*width*.285,height*.418,front,width*.215,.225)
        window(part,width*.5*side,.267,.04,.202,.241,side)
        if detail:
            window(part,side*.22,.286,-depth*.5,.164,.221,2)
    if kind==1:
        # Projecting entry wing beside the main lodge.
        gable(part,-.461,.242,.386,.59,.418,.229,'8a4731',835,detail)
        window(part,-.461,.216,.537,.16,.182)
    if kind==2:
        # An octagonal bell lantern and copper finial on the watch house.
        tx,tz=.321,-.096
        part.box('6f3324',[tx,.5,tz],[.29,1.069,.28])
        part.box('f4a054',[tx,1.126,tz],[.239,.188,.233],material='glow')
        for u in (-1,1):
            for v in (-1,1):
                part.box('683622',[tx+u*.106,1.124,tz+v*.109],[.028,.21,.031])
        part.frustum('563525',[tx,1.222,tz],.017,.25,.403,8)
        part.frustum('e2e7ea',[tx,1.326,tz],.014,.21,.352,8)
        part.bead([tx,1.681,tz],.039)
    if detail:
        for k in range(16):
            a=tau*k/16
            part.box('2f5932',[.079*cos(a),.433+.079*sin(a),front+.097+.003*(k%2)],[.033,.032,.03])
            if k%3==1:part.bead([.078*cos(a),.433+.078*sin(a),front+.114],.012)
        for s in (-1,1):
            part.beam('b92421',[s*.051,.38,front+.12+s*.002],[0,.349,front+.12+s*.002],.041,.028)
    return part


def nap(part,p,n,count,size,seed):
    """Sewn tufts. Sink roots in the same vertex as the supporting surface."""
    rng = np.random.default_rng(seed)
    a = rng.integers(0,len(p),count)
    root,normal = p[a],n[a]
    u=normalize(np.cross(normal,rng.normal(size=(count,3))))
    v=normalize(np.cross(normal,u))
    scale=rng.uniform(.6,1.34,(count,1))*size
    t=np.array([-.11,.4,.67,.805])[None,:,None]
    h=np.array([-.12,.59,.71,.38])[None,:,None]
    r=np.array([.038,.028,.015,.002])[None,:,None]
    curve=root[:,None,:]+scale[:,None,:]*(normal[:,None,:]*h+u[:,None,:]*t)
    half=scale[:,None,:]*r*v[:,None,:]
    verts=np.stack([curve-half,curve+half],2).reshape(-1,3)
    tri=(np.arange(count)[:,None,None]*8+faces(4,2)).reshape(-1,3)
    colors=rgb('dfebff')*rng.uniform(.77,1.,(count,1))
    part.add(verts,tri,np.repeat(colors,8,axis=0),'tow',np.repeat(normal,8,axis=0))


# bearing, horizontal range, cloud seat elevation, uniform scale, cabin and
# cloud style (zero based), extra yaw in degrees. Front is 0, right is +90.
# The numbered anchors also control the neighbouring hills and rope bridges.
HAMLETS = (
    (-29.4, 9.7, 1.42, .743, 1,0,-19),  # 0 left overlook
    (-10.6,7.9, .63, .598, 0,2, 20),  # 1 directly above the gift bearers
    ( -4.9,13.6,1.96,.65, 1,1, -27),
    (  3.6,14.5,2.28,.74, 0,0, 12),
    ( 10.5,19.6,5.30,1.07, 2,1, -13),
    (-14.6,18.2,3.35,.655,0,1, -24), # 5 distant toymaker
    (-38.6,20.4,4.79,.875,2,2, 19),
    ( 25.4,13.1,2.03,.84, 0,1, 15),
    ( 41.3, 9.8,1.34,.83, 1,2,-27),
    ( 58.1, 6.5, .09,.73, 0,0, 19),
    ( 68.8,13.7,2.72,.98, 2,1, -13), # 10
    ( 84.1, 5.7,-.31,.97, 1,1, -22),
    (105.2, 9.1,1.035,.95,0,0, 32),
    (117.7,17.5,3.56,1.1, 1,2,-22),
    (129.4, 6.8, .22,.98, 2,1,-13),
    (150.3, 9.8,1.39,.805,1,0,17), # 15
    (163.9,16.0,3.91,.987,2,2,-24),
    (178.7,5.52,-.42,.891,0,0,-19),
    (-163., 6.9, .16,.913,1,1,31),
    (-152.,14.6,2.89,1.09,0,0,-24),
    (-132., 8.7,.995,.825,1,0, -8), # 20
    (-115., 5.1,-.51,.857,2,2, -28),
    (-103.,12.1,2.23,.852,0,1, 17),
    (-89.8, 7.4, .41,.695,0,1, 25),
    (-75.9,16.3,4.02,.959,1,0,-24),
    (-62.4, 6.4,-.25,.973,1,1,-21), # 25
    (-49.8,13.4,2.32,.966,0,2, 13),
)


def anchor(row):
    a,d,y=row[:3]
    t=radians(a)
    return np.array([d*sin(t),y,-d*cos(t)])


def fade(value):
    t=np.clip(value,0.,1.)
    return t*t*(3-2*t)


def terrain():
    # Radial strip mesh. Dense crests near the sled, and continuous slopes
    # down from each cottage seat instead of a flat polygon or separate balls.
    part=Part()
    around=242
    d=np.r_[np.linspace(0,4.9,57),np.geomspace(5.03,30,59)]
    theta,r=np.meshgrid(np.arange(around)*tau/around,d[1:])
    x,z=r*np.sin(theta),-r*np.cos(theta)
    reach=fade((r-3.6)/4)
    outside=fade((r-5.6)/16)
    # Winding furrows, with a smaller ripple in the cross direction.
    q=1+np.maximum(0,r-3.6)*.24
    drift=np.log(q)/.24+np.minimum(r,3.6)
    u=np.sin(theta)*drift+.18*np.cos(2.7*z/q)
    v=-np.cos(theta)*drift+.17*np.sin(3.2*x/q)
    ripple=(np.cos(6*u-1.8*v)*np.cos(5*v+1.8*u)
            +.42*np.cos(9.3*u-1.25*v)*np.sin(8.5*v-3.45*u)
            +.12*np.sin(16*u+3*v)*np.sin(16*v-6*u))
    wave=np.sin(2.9*u+.36*v)*np.cos(2.37*v-1.8*u)+.45*np.cos(4*u+3*v)
    loft=(.128*ripple+.175*wave)*(.74+.31*q)
    y=-1.32+.48*fade(r/2.4)+.53*fade((r-3.2)/2.2)
    y+=reach*(.059*r+.145*np.sin(9*theta+q)+.13*np.sin(13*theta-2*q))
    y+=loft*(.47+.53*fade((r-.37)/1.46))+.53*outside-.47*fade((r-4.7)/1.55)
    glow=np.zeros_like(y)
    for row in HAMLETS:
        cx,cy,cz=anchor(row)
        w=row[3]
        dist2=((x-cx)**2+(z-cz)**2)/(w**2)
        # Bank blends into the underside of its island over two radii.
        summit=cy-.32*w+loft*.09
        bank=summit-(.06+.007*max(cy,0))*dist2+loft*.39
        y=np.maximum(y,bank)
        y=y+(np.minimum(y,summit)-y)*fade(1.65-.47*dist2)
        glow+=np.exp(-dist2*.51)
    # Keep the approach at each door clear, even where two hills meet.
    for row in HAMLETS:
        cx,cy,cz=anchor(row)
        w=row[3]
        d2=((x-cx)**2+(z-cz)**2)/w**2
        y+=np.minimum(0,cy-.246*w-y)*fade(1.71-.31*d2)
    # Exact footings, and higher drifts framing the lamplit path to the door.
    apron=fade((x+3.15)/.9)*fade((3.35-x)/.96)*fade((-z-2.03)/.586)*fade((5.39+z)/.85)
    path=1.18+.765*(z+3.38)*-1
    track=np.exp(-((x-path)/.44)**2-((z+2.86)/1.22)**2)
    y=y+(np.minimum(y,-.842+.009*ripple)-y)*track
    y=y+(-.853+.003*ripple+.002*wave-y)*apron
    y+=.003*np.exp(-((x+1.68)**2+(z+2.98)**2)*18)
    y-=.005*np.exp(-((x+1.14)**2+(z+3.15)**2)*17)
    y+=.004*np.exp(-((x-1.2)**2+(z+3.39)**2)*12)
    # Rounded pillow just inside the bottom of the frame. A shallow dip
    # separates it from the sleigh runners on the left.
    skirt=fade((z+2.74)/.386)*fade((-z-1.4)/.54)
    bound=-.714+.075*np.sin(7*x)+.063*np.cos(5*x+8*z)-.205*fade(-x-.12)
    y=y+(bound-y)*skirt*fade((2.49-abs(x))/.38)
    # A touch of roughness with highlights at the turn of each bank.
    # Keep colour contrast in hollows, even with a flat runtime sky light.
    p=np.vstack([[0,-1.32,0],np.stack([x,y,z],-1).reshape(-1,3)])
    i=np.arange(len(x)*around).reshape(-1,around)+1
    i=np.column_stack([i,i[:,0]])
    tri=np.vstack([i.ravel()[faces(*i.shape)],np.stack([i[0,1:],i[0,:-1],np.zeros(around,int)],1)])
    n=smooth_normal(p,tri)
    relief=n[1:,1].reshape(x.shape)
    # Painted bounce from the door and the rope lanterns. Recessed cool flanks.
    facet=(.304+.345*relief+.245*loft+.157*ripple)*(1-.41*outside-.164*reach)
    c=rgb('a3bde6')*facet[...,None]
    spill=np.clip(1.03*track+1.24*np.exp(-((x-1.21)**2+(z+3.334)**2)*4)
                  +.67*np.exp(-((x+1.1)**2+(z+2.76)**2)*3.3)+.51*glow,0,1)
    c=c*(1-spill[...,None]*.89)+rgb('ffba6a')*spill[...,None]
    color=np.vstack([rgb('b6c3e0'),c.reshape(-1,3)])
    uv=p[:,[0,2]]/.678
    part.add(p,tri,color,'fleece',n,uv)
    near=(np.hypot(p[:,0],p[:,2])<3.65)&(p[:,1]<-.61)&(p[:,1]>-.822)
    nap(part,p[near],n[near],1080,.036,1224)
    return part


def peaks():
    # Two wrapped alpine ridges behind the villages. Jagged snow line,
    # shaded facets and a haze-blue foot dissolving into the back slopes.
    part=Part()
    rng=np.random.default_rng(3009)
    for layer in range(2):
        a,t=np.meshgrid(np.linspace(0,tau,393),np.linspace(0,1,10))
        noise=rng.uniform(-1,1,393)
        noise[-1]=noise[0]
        ridge=.149+.045*layer+.024*np.sin(7*a+3*layer)+.031*np.cos(12*a+2+layer)
        ridge+=.019*np.cos(29*a-1.4)+.013*np.sin(47*a-2.3)+.011*noise
        r=22.3+layer*6+8*t+.54*np.sin(11*a+.53*t)
        elev=-.054+(.054+ridge)*t**.77+.076*np.sin(46*a+3*t)*t*(1-t)+.017*noise*(1-t)
        p=np.stack([r*np.sin(a),r*elev,-r*np.cos(a)],-1).reshape(-1,3)
        tri=faces(*a.shape)
        ring=np.arange(len(p)).reshape(a.shape)
        n=smooth_normal(p,tri,ring[:,[0,-1]])
        dust=fade((t+.039*np.sin(39*a)+.055*noise-.866)*6.84)
        c=rgb('213960' if not layer else '335478')*(1-dust[...,None])+rgb('9db6d3')*dust[...,None]
        part.add(p,tri,c.reshape(-1,3),'ridge',n)
    return part


# Only short walks span neighbouring ledges. A sag factor belongs to each
# span, independent of the house orientation or elevation at either end.
BRIDGES = ((0,1,.06),(1,7,.041),(2,3,.065),(3,4,.019),
           (8,9,.053),(10,12,.049),(12,14,.058),(14,15,.045),
           (17,18,.051),(18,20,.049),(21,23,.037),(25,0,.034))


def footbridge(part,left,right,sag):
    a,b=anchor(left),anchor(right)
    tangent=normalize((b-a)*[1,0,1])
    lateral=np.cross(tangent,[0,1,0])
    size=.5*(left[3]+right[3])
    a+=.54*left[3]*tangent
    b-=.54*right[3]*tangent
    span=np.linalg.norm(b-a)
    half=.148*size*lateral
    up=np.array([0,1,0])*size
    count=int(np.clip(round(span/(size*.32)),9,23))
    def deck(t):
        return a+(b-a)*t-4*t*(1-t)*span*sag*np.array([0,1,0])+.05*up
    for i in range(count):
        p,q=deck(i/count),deck((i+1)/count)
        part.beam('60351f',p,q,size*.064,size*.31)
        if i%4==2:
            # Keep piers buried in the valley even across large changes in
            # elevation. The brace joins the top of the pier, not its base.
            foot=p.copy()
            foot[1]=min(-1.6,p[1]-size*.65)
            part.beam('784831',p,foot,.078*size)
            part.beam('6a4329',q,p-up*.32,.061*size)
        part.beam('bbc9df',p+.04*up,q+.04*up,size*.03,size*.32)
        for s in (-1,1):
            f,g=p+s*half,q+s*half
            part.beam('734128',f+up*.261,g+up*.261,.025*size)
            if i%2 == 0:
                part.beam('4b2921',f-.048*up,f+up*.326,size*.039)
                part.bead(f+up*.342,.061*size)
            else:
                part.bead(f+up*.242,.032*size)


# Additional banks step up in depth, breaking up the crest between settlements.
# Each has its own XYZ seat, dimensions and heading. The near drifts are kept
# below the players' foot line at the intended eye height.
DRIFTS = (
    (-2.41,-.733,-2.12, .485,.676,.431, 1,-29),
    (-1.23,-.877,-1.99, .473,.523,.465, 0, 11),
    (-.032,-.857,-2.11, .484,.712,.471, 2, -8),
    ( .934,-.798,-1.89, .53,.637,.469, 0, 13),
    ( 2.24,-.748,-2.24, .536,.782,.486, 1, 29),
    (-3.49,-.387,-4.58, .91,1.02,.74, 2,-44),
    (-1.69,-.422,-4.82, .85,.943,.613, 0, 14),
    ( .247,-.457,-4.65, .653,.678,.608, 2,-16),
    ( 1.86,-.332,-4.93, .804,.874,.684, 0, 23),
    ( 4.14,-.179,-4.55, 1.05,1.36,.871, 1, 51),
    (-4.79, .117,-5.58, 1.15,1.24,.899, 2,-11),
    (-2.87, .108,-6.32, .825,1.04,.741, 0,-14),
    ( -.84, .146,-6.98, .884,1.26,.951, 2, 12),
    ( 1.17,-.021,-6.53, .886,1.541,.996, 1, 18),
    (-3.62, 1.286,-11.5,1.287,1.282,1.13,0,-13),
    (-1.74, 2.783,-17.5,1.58,1.97,1.27,2,-17),
    ( 2.45, 4.144,-18.4,1.42,1.94,1.21,0,16),
    ( 4.68, 4.672,-18.6,1.41,1.54,1.32,2,-23),
)


def surround():
    m=Model()
    root=m.node(None,'Cloud hamlets')
    terrain().attach(m,root,'Clouds · footings and drifts')
    peaks().attach(m,root,'Two alpine ridges')
    houses=[cottage(i) for i in range(3)]
    banks=[cloud(i) for i in range(3)]
    pines=Part()
    pine_tree(pines,0,0,0,1)
    mesh_cache={}
    def place(part,parent,name,**fields):
        if part not in mesh_cache:
            index=part.attach(m,parent,name,**fields)
            mesh_cache[part]=m.nodes[index]['mesh']
        else:
            index=m.node(parent,name,mesh=mesh_cache[part],**fields)
        return index
    for i,row in enumerate(HAMLETS):
        a,d,y,size,h,c,twist=row
        node=m.node(root,'Hamlet %02d'%i,translation=anchor(row).tolist(),
                    rotation=quat('y',-a+twist),scale=[size]*3)
        place(banks[c],node,'Cloud %d'%(c+1),scale=[1.19,1.175,1.19])
        place(houses[h],node,'Cottage %d'%(h+1))
        side=-1 if i%2 else 1
        for j in range(1+i%2):
            scale=(.847+.118*(i%3))*(1-.34*j)
            place(pines,node,'Snow fir',translation=[side*(.774+.287*j),-.094,-.254+.245*j],
                  scale=[scale]*3)
        if i in (0,4,6,13,16,24):
            scale=.609 if i%2 else .678
            place(houses[(h+2)%3],node,'Annex',translation=[-side*.89,-.035,-.066],
                  rotation=quat('y',side*27),scale=[scale]*3)
    for i,(x,y,z,sx,sy,sz,kind,angle) in enumerate(DRIFTS):
        place(banks[kind],root,'Drift %02d'%i,translation=[x,y,z],scale=[sx,sy,sz],rotation=quat('y',angle))
    for i,angle in enumerate(range(50,311,20)):
        t=radians(angle)
        place(banks[i%3],root,'Skirt %02d'%i,
              translation=[4.26*sin(t),-.524+.099*sin(i*3.51),-4.26*cos(t)],
              scale=[.696,.996,.819],rotation=quat('y',-angle+13*sin(i)))
    lights=Part()
    for a,b,sag in BRIDGES:
        footbridge(lights,HAMLETS[a],HAMLETS[b],sag)
    lights.attach(m,root,'Lantern walks')
    return m


def build() -> dict[str, Model]:
    """Return six origin-centred inspection assets and the eye-centred ring."""
    models={'village_ring':surround()}
    for prefix,create in [('house',cottage),('cloud',cloud)]:
        for i in range(3):
            key=f'{prefix}_{i+1}'
            models[key]=m=Model()
            create(i,detail=True).attach(m,None,key)
    return models

