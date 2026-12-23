"""Empty timber lodge for spread 05, before the movable sets are installed.

Model in glTF metres. The traveller's level eye is (0,0,0) facing -Z. The
front and left window openings look directly out at the cloud village. The
four wall panels, floor, roof, joinery and door can be viewed independently.
"""
from collections import defaultdict
from math import pi, sin, cos, hypot, sqrt
import struct
import zlib

import numpy as np
from mesh import Model, merge

LEFT, RIGHT = -3.35, 3.35
FRONT, BACK = -3.85, 3.45
FLOOR, EAVE, RIDGE = -1.43, 1.65, 3.25
SLOPE = (RIDGE - EAVE) / RIGHT
HALF_WINDOW, SILL, SPRING, ARCH_TOP = 1.81, -.60, .445, 1.62
WINDOW_LEFT, WINDOW_RIGHT = -1.06, 1.10
DOOR_LEFT, DOOR_RIGHT = 1.94, 2.96

# Pigments in sRGB. Components share the same cedar grain at different cuts.
OAK = ('A5653A', '995533', 'AB6340', 'AE6D43', 'A26444')
CEDAR = ('774532', '704022', '884F38', '885132', '79412A')
WALL = ('79452F', '75422E', '894B2C', '85462B', '79462E')
SPRUCE = ('19463C', '193A32', '1B473A', '19443C')
ROOF = ('49312C', '503729', '5E3727', '5B3226', '523022')
PLANK = '754129'
BEAM = '583120'
SABLE = '3C231F'
EDGE = 'AB6335'
BURL = '603225'
BRASS = 'BD8043'
GILT = 'E0AB5C'
IRON = '402D26'
SHADOW = '231815'


def _rgb(h):
    v = np.frombuffer(bytes.fromhex(h), dtype=np.uint8).astype('f4') / 255
    return np.power((v+.055) / 1.055, 2.4)


def _png(data):
    h,w,_ = data.shape
    def block(label, buf):
        return struct.pack('>I',len(buf)) + label + buf + struct.pack('>I',zlib.crc32(label+buf))
    rows = b''.join(b'\0'+row.tobytes() for row in data)
    return (b'\x89PNG\r\n\x1a\n'+block(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+
            block(b'IDAT',zlib.compress(rows,6))+block(b'IEND',b''))


def _cedar(m):
    """Generate a seamless, anisotropic grain tile. U runs along every timber."""
    rng = np.random.default_rng(2405)
    w,h = 768,384
    y,x = np.mgrid[:h,:w]
    x,y = x/w, y/h
    def noise(nx,ny):
        samples = rng.normal(size=(ny,nx))
        def smooth(q,n):
            t = q*n
            i = np.floor(t).astype('i4')
            u = t-i
            return i,(i+1)%n,u*u*(3-2*u)
        i,j,a = smooth(x,nx)
        k,l,b = smooth(y,ny)
        return ((1-a)*samples[k,i]+a*samples[k,j])*(1-b)+((1-a)*samples[l,i]+a*samples[l,j])*b
    bend = .021*noise(4,5)+.006*noise(7,13)+.0015*noise(18,33)
    # Pin knots bend the surrounding grain. Periodic distance keeps seams closed.
    knots = np.zeros_like(x)
    for cx,cy,r in ((.17,.32,1.),(.72,.64,.7),(.38,.93,.34),(.67,.072,.5)):
        dx=((x-cx+.5)%1-.5)/(.072*r)
        dy=((y-cy+.5)%1-.5)/(.056*r)
        radius=dx*dx+dy*dy
        bend -= .035*dy*np.exp(-radius*.6)
        knots += np.exp(-radius*3.)+.21*np.sin(radius*7.)*np.exp(-radius)
    fine = noise(32,128)
    fur = rng.normal(size=(h,w))
    rings = np.sin(2*pi*(y+bend)*28+.27*fine)
    pores = (.5+.5*rings)**4
    tones = .875+.059*noise(6,9)+.061*noise(12,98)+.047*fine+.048*fur-.17*pores-.34*knots
    base = np.stack((tones+.011,tones,tones-.018),axis=2)
    relief = 1.32*pores+.43*fine+.57*fur+.52*noise(13,171)-2*knots
    dx = np.roll(relief,1,1)-np.roll(relief,-1,1)
    dy = np.roll(relief,-1,0)-np.roll(relief,1,0)
    normal = np.stack((dx*.18,dy*.25,np.ones_like(dx)),axis=2)
    normal /= np.linalg.norm(normal,axis=2,keepdims=True)
    def texture(name, data):
        raw = _png(np.clip(data*255+.5,0,255).astype('u1'))
        index = len(m.g['textures'])
        m.g['textures'].append(dict(source=len(m.g['images'])))
        m.g['images'].append(dict(name=name,mimeType='image/png',bufferView=m.view(raw)))
        return index
    return texture('Hand planed cedar',base),texture('Cedar fibres',.5+.5*normal)


def _section(w,d,b):
    # A small, continuous chamfer catches the warm rim light on every exposed corner.
    x,z = w*.5,d*.5
    r = min(b,.42*min(w,d))
    if r <= 0:
        return np.array([[-x,-z],[x,-z],[x,z],[-x,z]])
    return np.array([[-x+r,-z],[x-r,-z],[x,-z+r],[x,z-r],
                     [x-r,z],[-x+r,z],[-x,z-r],[-x,-z+r]])


class _Joinery:
    def __init__(self,m):
        self.model = m
        self.root = m.node(None,'Cabin_Empty')
        self.layers = defaultdict(lambda:defaultdict(list))
        self.rng = np.random.default_rng(2512)
        color, normal = _cedar(m)
        self.wood = m.material(dict(name='Burnished cedar',emissiveFactor=[.005,.002,.001],
            pbrMetallicRoughness=dict(baseColorTexture=dict(index=color),roughnessFactor=.67,metallicFactor=0),
            normalTexture=dict(index=normal,scale=.85)))
        self.metal = m.material(dict(name='Weathered hardware',emissiveFactor=[.018,.008,.003],
            pbrMetallicRoughness=dict(roughnessFactor=.41, metallicFactor=.56)))

    def finish(self):
        for layer,parts in self.layers.items():
            node=self.model.node(self.root,'Cabin_'+layer)
            self.model.mesh(node,[self.model.primitive(mi,*merge(values)) for mi,values in parts.items()])

    def pick(self,palette):
        return palette[self.rng.integers(len(palette))]

    def sweep(self,layer,color,path,u,cross,metal=False):
        """Sweep a closed profile along a planar curve, with an independent UV strip at each face."""
        points=np.asarray(path,dtype='f8')
        t=np.gradient(points,axis=0)
        t/=np.linalg.norm(t,axis=1,keepdims=True)
        v=np.cross(t,u)
        v/=np.linalg.norm(v,axis=1,keepdims=True)
        u=np.cross(v,t)
        ring=points[:,None,:]+cross[None,:,0,None]*u[:,None,:]+cross[None,:,1,None]*v[:,None,:]
        lines=np.linalg.norm(np.diff(points,axis=0),axis=1)
        length,perimeter=np.r_[0,np.cumsum(lines)],len(cross)
        delta=np.roll(cross,-1,axis=0)-cross
        sides=np.linalg.norm(delta,axis=1)
        side_uv=np.r_[0,np.cumsum(sides)]
        step=perimeter*2
        a=np.arange(0,step*(len(points)-1),2)
        # Use per-strip normals, smooth along the arch, hard across the joinery.
        p=np.stack([ring,np.roll(ring,-1,axis=1)],axis=2).reshape(-1,3)
        norms=(delta[None,:,1,None]*u[:,None,:]-delta[None,:,0,None]*v[:,None,:])/sides[None,:,None]
        n=np.repeat(norms.reshape(-1,3),2,axis=0)
        uv=np.stack([np.repeat(length,step),np.tile(
            np.stack([side_uv[:-1],side_uv[1:]],axis=1).ravel(),len(points))],axis=1)
        faces=np.vstack([np.stack([a,a+1,a+1+step],axis=1),np.stack([a,a+1+step,a+step],axis=1)])
        end=np.array([[0,i,i+1] for i in range(1,perimeter-1)])
        faces=np.vstack([faces,len(p)+end[:,::-1], len(p)+perimeter+end])
        p=np.vstack([p,ring[0],ring[-1]])
        n=np.vstack([n,np.tile(-t[0],(perimeter,1)),np.tile(t[-1],(perimeter,1))])
        # Different cuts avoid repeating the same knots across neighbouring staves.
        scale=self.rng.uniform([1.42,.68],[2.14,.85])
        uv=np.vstack([uv,cross,cross])/scale+self.rng.random(2)
        c=np.tile(_rgb(color),(len(p),1))
        if not metal:
            # Slightly lighter rubbed bevels and darker end grain.
            gains=np.where(sides<.016,1.22,1.)
            c[:len(p)-2*perimeter] *= np.tile(np.repeat(gains,2),len(points))[:,None]
            c[-2*perimeter:] *= .72
        self.layers[layer][self.metal if metal else self.wood].append((p,n,faces,uv,np.clip(c,0,1).astype('f4')))

    def timber(self,layer,color,a,b,w,d,bevel=.006,u=None,metal=False):
        if u is None:
            t=np.subtract(b,a)
            u=(0,1,0) if abs(t[1])<max(abs(t[0]),abs(t[2])) else (1,0,0)
        self.sweep(layer,color,[a,b],u,_section(w,d,bevel),metal)

    def box(self,layer,color,centre,size,bevel=.004,metal=False):
        """Align grain with the longest axis, also on the wall boarding."""
        axis=int(np.argmax(size))
        span=np.eye(3)[axis]*.5*size[axis]
        j,k=(axis+1)%3,(axis+2)%3
        self.timber(layer,color,centre-span,centre+span,size[j],size[k],bevel,np.eye(3)[j],metal)

    def peg(self,layer,point,direction,r=.013,color=GILT,depth=.011):
        t=np.asarray(direction,dtype=float)
        v=np.array(point)
        u=(1,0,0) if t[0]==0 else (0,1,0)
        a=np.arange(8)*pi/4
        self.sweep(layer,color,[v-t*.004,v+t*depth],u,r*np.stack([np.cos(a),np.sin(a)],axis=1),True)

    def curve(self,layer,color,points,width,thick,bevel=.006,metal=False):
        self.sweep(layer,color,points,(0,0,1),_section(thick,width,bevel),metal)


def _floor(j):
    lay='Floor'
    j.box(lay,SHADOW,[0,FLOOR-.095,-.20],[6.90,.094,7.5])
    n=30
    w=6.74/n
    for i in range(n):
        x=(i+.5)*w-3.37
        z0=FRONT-.015
        z1=BACK+.015
        dividers=np.linspace(z0,z1,4)
        dividers[1:3]+=j.rng.uniform(-.68,.68,size=2)
        for a,b in zip(dividers[:-1],dividers[1:]):
            j.box(lay,j.pick(OAK),[x,FLOOR-.028,.5*(a+b)],[w-.003,.056,b-a-.003],.005)
        for z in (dividers[1]-.043,dividers[2]+.043):
            for side in (-1,1):
                j.peg(lay,[x+side*.063,FLOOR,z],[0,1,0],.0068,IRON,.0016)


def _front(j):
    name='Front'
    # Vertical gable planks follow the roof outside and the curved arch at the centre.
    # Backing rails conceal the fine gaps without filling the opening.
    width=(RIGHT*2+.06)/54
    for i in range(54):
        x=-RIGHT-.03+width*(i+.5)
        radius=max(0,abs(x)-width*.5)
        y1=RIDGE-SLOPE*radius+.048
        y0=FLOOR-.01
        if abs(x)<HALF_WINDOW+.04:
            y0=SPRING+(ARCH_TOP-SPRING)*sqrt(max(0,1-(radius/HALF_WINDOW)**2))+.008
        j.box(name,j.pick(WALL),[x,.5*(y0+y1),FRONT-.065],[width+.00034,y1-y0,.13],.003)
    j.box(name,SABLE,[0,(FLOOR+SILL)/2,FRONT-.095],[3.82,SILL-FLOOR,.105])
    for i in range(6):
        size=(SILL-FLOOR)/6
        j.box(name,j.pick(CEDAR),[0,FLOOR+(i+.5)*size,FRONT+.004],[3.74,size-.0006,.094])
    for y,h,d,c in [(FLOOR+.087,.189,.091,BEAM),(FLOOR+.18,.036,.113,EDGE)]:
        j.box(name,c,[0,y,FRONT+d*.53],[6.59-d,h,d],.006)
    # The outer bent frame, inner rebate and slim highlight on its inside edge.
    name='GreatWindow'
    def hoop(r,z,span,depth,pigment,tail):
        pts=[((HALF_WINDOW+r)*cos(a),SPRING+(ARCH_TOP-SPRING+r)*sin(a),z)
             for a in np.linspace(0,pi,57)]
        pts=[(HALF_WINDOW+r,SPRING-tail,z)]+pts+[(-HALF_WINDOW-r,SPRING-tail,z)]
        j.curve(name,pigment,pts,span,depth,.004)
    hoop(.086,FRONT-.046,.199,.22,BEAM,SPRING-SILL+.009)
    hoop(.087,FRONT+.039,.151,.145,PLANK,SPRING-SILL)
    hoop(.015,FRONT+.101,.024,.051,EDGE,SPRING-SILL-.004)
    hoop(.154,FRONT+.099,.029,.048,SABLE,SPRING-SILL-.008)
    for i in range(-3,4):
        x=i*HALF_WINDOW/3.55
        top=SPRING+(ARCH_TOP-SPRING)*sqrt(1-(x/HALF_WINDOW)**2)
        j.box(name,'2B1A17',[x,(top+SILL)/2,FRONT-.047],[.048 if i==0 else .036,top-SILL+.031,.070])
    for y in (-.118,.434,.986):
        half=HALF_WINDOW*sqrt(1-(max(y-SPRING,0)/(ARCH_TOP-SPRING))**2)
        j.box(name,'35211D',[0,y,FRONT-.047],[half*2+.036,.045 if y==.434 else .035,.059])
    j.box(name,BEAM,[0,SILL-.048,FRONT+.018],[3.94,.108,.317],.013)
    j.box(name,EDGE,[0,SILL-.005,FRONT+.048],[3.96,.045,.358])
    j.box(name,BRASS,[0,SILL-.055,FRONT+.18],[3.86,.013,.016],.003,True)
    # Copper-fastened joints, keystone and lintel spars.
    for a in np.linspace(.19,pi-.19,11):
        for r in (.05,.121):
            j.peg(name,[(HALF_WINDOW+r)*cos(a),SPRING+(ARCH_TOP-SPRING+r)*sin(a),FRONT+.112],[0,0,1],.010,BRASS,.006)
    j.box(name,BURL,[0,ARCH_TOP+.141,FRONT+.108],[.171,.259,.083],.01)
    j.peg(name,[0,ARCH_TOP+.143,FRONT+.15],[0,0,1],.035,BRASS,.014)

def _side_panels(j):
    for side in (-1,1):
        name='LookoutWall' if side<0 else 'WardrobeWall'
        x=side*(RIGHT+.066)
        if side<0:
            segments=[(FRONT-.02,WINDOW_LEFT,FLOOR-.04,EAVE+.055),
                      (WINDOW_RIGHT,BACK+.02,FLOOR-.04,EAVE+.055),
                      (WINDOW_LEFT,WINDOW_RIGHT,FLOOR-.04,-.46),
                      (WINDOW_LEFT,WINDOW_RIGHT,1.12,EAVE+.055)]
        else:
            # The mirror and clothes are removable. Keep its green panel in the lodge.
            segments=[(FRONT-.02,-1.46,FLOOR-.04,EAVE+.055),
                      (1.45,BACK+.02,FLOOR-.04,EAVE+.055)]
            for i in range(19):
                w=2.91/19
                j.box(name,j.pick(SPRUCE),[x,.12,-1.46+(i+.5)*w],[.132,3.19,w+.00025],.006)
        for z0,z1,y0,y1 in segments:
            h=y1-y0
            n=max(2,round(h/.179))
            for i in range(n):
                j.box(name,j.pick(WALL),[x,y0+(i+.5)*h/n,(z0+z1)/2],[.132,h/n+.00035,z1-z0+.0007],.007)
        # Continuous skirting and wainscot, a rubbed rail below the sill.
        for y,h,d,c in [(FLOOR+.088,.185,.076,BEAM),(FLOOR+.183,.038,.105,EDGE),
                        (-.801,.085,.081,BEAM),(-.753,.026,.105,EDGE)]:
            # The two mouldings key into different rebates in the wall and corner posts.
            rebate=.008 if c==BEAM else -.005
            j.box(name,c,[side*(RIGHT-d/2+rebate),y,-.20],[d,h,BACK-FRONT-.11+rebate])
        for z in (FRONT+.071, -1.46, 1.45,BACK-.071):
            j.box(name,BURL,[side*3.255,.127,z],[.187,3.153,.178],.009)
            for y in (-1.18,1.215):
                j.box(name,IRON,[side*3.246,y,z],[.206,.097,.198],.004,True)
                j.peg(name,[side*3.143,y,z],[-side,0,0],.017)
        j.box(name,BEAM,[side*3.238,1.545,-.20],[.238,.20,BACK-FRONT],.012)
    name='Lookout'
    for z in (WINDOW_LEFT-.049,WINDOW_RIGHT+.049):
        j.box(name,BURL,[LEFT+.016,.33,z],[.234,1.79,.125])
        j.box(name,EDGE,[LEFT+.108,.33,z],[.066,1.72,.027])
    for y in (-.513,1.166):
        j.box(name,BEAM,[LEFT+.01,y,.02],[.28,.112,2.54])
        j.box(name,EDGE,[LEFT+.041,y+.042,.02],[.287,.03,2.6])
    for y in (.02,.563):
        j.box(name,SABLE,[LEFT-.057,y,.02],[.049,.031,2.17])
    for z in (-.628,-.196,.236,.668):
        j.box(name,SABLE,[LEFT-.056,.33,z],[.056,1.601,.032])


def _rear(j):
    name='EntranceWall'
    centre=.5*(DOOR_LEFT+DOOR_RIGHT)
    width=DOOR_RIGHT-DOOR_LEFT
    # The door is framed by a pair of trimmed jambs, with a continuous gable above.
    for i in range(49):
        w=6.74/49
        x=-3.37+(i+.5)*w
        high=RIDGE-SLOPE*max(0,abs(x)-w/2)+.03
        j.box(name,j.pick(WALL),[x,.5*(FLOOR+high),BACK+.06],[w+.00031,high-FLOOR,.122])
    for x in (-3.22,-1.67,.005,DOOR_LEFT-.103,DOOR_RIGHT+.103):
        h=RIDGE-SLOPE*abs(x)-FLOOR
        j.box(name,BEAM,[x,FLOOR+h/2-.006,BACK-.093],[.186,h+.012,.192])
    for y,h,d,c in [(FLOOR+.088,.185,.076,BEAM),(FLOOR+.183,.038,.105,EDGE),
                    (-.801,.084,.081,BEAM),(-.753,.026,.105,EDGE)]:
        rebate=.009 if c==BEAM else -.004
        j.box(name,c,[(LEFT+DOOR_LEFT)/2,y,BACK-d/2+rebate],[DOOR_LEFT-LEFT-.105+rebate,h,d])
    # Turned copper hardware on a lapped green door. The narrow brass stripe is
    # inset into the casing so that the threshold does not float above the floor.
    name='Door'
    z=BACK-.039
    high=.658
    j.box(name,SABLE,[centre,(FLOOR+high)/2,z],[width+.076,high-FLOOR+.012,.053])
    for i in range(8):
        x=DOOR_LEFT+(i+.5)*width/8
        j.box(name,j.pick(('204643','1B413A','215249')),[x,(FLOOR+high)/2,z-.048],[width/8-.002,high-FLOOR,.067])
    for x in (DOOR_LEFT-.043,DOOR_RIGHT+.043):
        j.box(name,PLANK,[x,(FLOOR+high)/2,z-.091],[.127,high-FLOOR+.09,.198])
        j.box(name,BRASS,[x,(FLOOR+high)/2,z-.195],[.012,high-FLOOR-.008,.016],.003,True)
    j.box(name,BEAM,[centre,high+.085,z-.096],[1.48,.195,.216])
    j.box(name,EDGE,[centre,high+.184,z-.103],[1.51,.051,.238])
    j.box(name,EDGE,[centre,FLOOR+.014,z-.094],[1.133,.035,.25])
    for y in (-1.132,.366):
        j.box(name,IRON,[centre+.274,y,z-.096],[.489,.084,.041],.005,True)
        for x in (centre+.095,centre+.253,centre+.413):
            j.peg(name,[x,y,z-.116],[0,0,-1])
        j.box(name,IRON,[DOOR_RIGHT-.02,y,z-.120],[.059,.132,.051],.005,True)
    j.peg(name,[centre-.381,-.447,z-.084],[0,0,-1],.077,BRASS,.018)
    j.peg(name,[centre-.381,-.447,z-.096],[0,0,-1],.025,IRON,.065)
    j.peg(name,[centre-.381,-.447,z-.147],[0,0,-1],.051,GILT,.049)
    # An ochre six-branch frost carving set into the door.
    for i in range(6):
        a=i*pi/3
        def p(r,t=0):
            return [centre+r*sin(a)+t*cos(a),-.036+r*cos(a)-t*sin(a),z-.085]
        j.timber(name,'D19C57',p(.026),p(.235),.018,.013,.003,(0,0,1))
        for d in (-1,1):
            for h in (.092,.145):
                j.timber(name,'C8924E',p(h),p(h+.054,d*.053),.016,.011,.003,(0,0,1))
    j.peg(name,[centre,-.036,z-.082],[0,0,-1],.032,BRASS,.021)


def _trusses(j):
    angle=hypot(1,SLOPE)
    extent=RIGHT*angle
    for side in (-1,1):
        # Rows of cedar planking, clipped at the ridge, with broad cover over the eaves.
        for i in range(21):
            x=(i+.5)*RIGHT/21
            axis=np.array([side*SLOPE,1,0])/angle
            face=np.array([side*x,RIDGE-SLOPE*x,0])+.062*axis
            # Stagger the lap by half a centimetre on alternate roof boards.
            lap=.125 if i%2 else .12
            j.timber('Vault',j.pick(ROOF),face+[0,0,FRONT-lap],face+[0,0,BACK+lap],
                     .128,extent/21+.002,.004,axis)
        for x in (1.012,1.949,2.82):
            y=RIDGE-SLOPE*x-.067
            j.timber('Vault',j.pick(CEDAR),[x*side,y,FRONT],[x*side,y,BACK],
                     .143,.161,.009,(side*SLOPE,1,0))
    j.box('Vault',BURL,[0,RIDGE-.082,-.20],[.224,.222,BACK-FRONT],.014)
    for z in (FRONT+.156,-1.76,-.155,1.471,BACK-.156):
        name='Trusses'
        for side in (-1,1):
            # Mortised posts frame the two front shelves. Short collar and curved
            # haunches leave open space for the independently animated skylight.
            j.timber(name,BURL,[side*3.329,1.55,z],[0,RIDGE-.11,z],.217,.208,
                     .011,(side*SLOPE,1,0))
            beam_slope=(RIDGE-.11-1.55)/3.329
            rib=RIDGE-.11-.113*hypot(1,beam_slope)
            j.timber(name,EDGE,[side*3.252,rib-3.252*beam_slope,z],[side*.034,rib-.034*beam_slope,z],
                     .021,.192,.003,(side*SLOPE,1,0))
            if z < -3.5:
                x=side*1.941
                j.box(name,PLANK,[x,.401,z],[.183,3.68,.177],.013)
                j.box(name,EDGE,[x,.35,z+.091],[.053,3.58,.017])
                j.timber(name,BURL,[x,1.151,z],[side*.932,2.64,z],.149,.152,.009,
                         (side*.83,.55,0))
                for y in (-1.16,-.4,.702,1.168,1.868):
                    j.box(name,IRON,[x,y,z+.01],[.194,.079,.198],.004,True)
                    j.peg(name,[x,y,z+.106],[0,0,1],.018,BRASS,.01)
            elif not WINDOW_LEFT<z<WINDOW_RIGHT:
                j.box(name,BEAM,[side*3.153,.115,z],[.153,3.09,.175])
                a=np.linspace(0,1,17)
                path=np.stack([side*(3.154-.80*a*a),.81+1.18*(1-(1-a)**2),np.full_like(a,z)],axis=1)
                j.curve(name,PLANK,path,.156,.142)
                for x,y in ((3.14,1.475),(2.39,1.962)):
                    j.peg(name,[side*x,y,z+.106],[0,0,1],.022)
                    j.peg(name,[side*x,y,z-.106],[0,0,-1],.022)
        j.box(name,BURL,[0,2.966,z],[.24,.188,.215],.008)
        for d in (-1,1):
            j.peg(name,[0,2.962,z+d*.11],[0,0,d],.03)


def build():
    """Assemble only the structural modules. No table, movable props, lamps or sky."""
    m=Model()
    j=_Joinery(m)
    _floor(j)
    _front(j)
    _side_panels(j)
    _rear(j)
    _trusses(j)
    j.finish()
    return m

