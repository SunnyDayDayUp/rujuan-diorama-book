"""Small furniture parts in glTF metres, with local +Z facing the aisle.

Pieces batch their faces by finish. Linked nodes refer to one mesh per design.
"""
from collections import defaultdict
from functools import lru_cache
from math import pi, cos, sin
import numpy as np
from mesh import Model, F, merge, quat
from night import png


@lru_cache(None)
def walnut():
    """Broad wavy grain, filled pores, tool marks and low-relief open grain."""
    rng = np.random.default_rng(1103)
    h, w = 512, 1024
    x, y = np.meshgrid(np.arange(w) / w, np.arange(h) / h)

    def noise(nx, ny):
        a = rng.normal(size=(ny, nx))
        u, v = x * nx, y * ny
        i, j = u.astype(int), v.astype(int)
        u, v = u - i, v - j
        u, v = u*u*(3-2*u), v*v*(3-2*v)
        i1, j1 = (i+1) % nx, (j+1) % ny
        return ((1-v) * (a[j,i]*(1-u) + a[j,i1]*u) +
                v * (a[j1,i]*(1-u) + a[j1,i1]*u))

    grain = y + .006*noise(4, 8) + .0018*noise(6, 21) + .00032*noise(75, 210)
    knots = 0
    for u, v in [(.29,.24), (.13,.63), (.72,.76), (.87,.42), (.57,.61)]:
        r = ((x-u)/.086)**2 + ((y-v)/.047)**2
        grain += (y-v)*.91*np.exp(-r)
        knots += np.exp(-8*r)
    pores = noise(110, 500)
    streak = noise(17, 265)
    waves = (np.cos(2*pi*grain*46)*.5 + .5)**6
    flecks = rng.normal(size=(h,w))
    # Avoid strong contrast in the very fine fibres in peripheral vision.
    mix = (noise(2,12)*.046 + noise(6,49)*.049 + streak*.046 + pores*.037 +
           flecks*.028 - .14*waves - knots*.35)
    tint = [170,105,71] + mix[...,None]*[121,112,93]
    coat = .40*streak + .42*pores + .36*flecks - .68*waves
    normal = np.stack([.13*(np.roll(coat,1,1)-np.roll(coat,-1,1)),
                       .2*(np.roll(coat,-1,0)-np.roll(coat,1,0)), np.ones_like(coat)], axis=-1)
    normal /= np.linalg.norm(normal,axis=-1)[...,None]
    return (png(np.clip(tint,0,255).astype('u1')), png((127.5+127.5*normal).astype('u1')))


@lru_cache(None)
def felt_normal():
    """Carded wool. Alternate fibre direction in the compressed felt layers."""
    rng = np.random.default_rng(2512)
    h = np.zeros((256,256))
    for dx,dy in [(1,0),(1,1),(-1,2),(0,1),(2,1)]:
        fibres = rng.standard_normal(h.shape)
        for i in (-2,-1,0,1,2):
            h += (.16-.04*abs(i))*np.roll(fibres,(i*dy,i*dx),axis=(0,1))
    normal = np.stack([np.roll(h,1,1)-np.roll(h,-1,1),np.roll(h,-1,0)-np.roll(h,1,0),
                       np.full_like(h,1.7)],axis=-1)
    normal /= np.linalg.norm(normal,axis=-1)[...,None]
    return png((127.5+127.5*normal).astype('u1'))


def finish(m, name):
    """Small reusable PBR palette. Vertex paint controls individual colours."""
    roughness, metal = {
        'Wool': (.84,0), 'Varnish': (.44,0), 'Walnut': (.36,0),
        'Gilt': (.32,.58), 'Lamp': (.25,.06), 'Brass': (.26,.72),
        'Cord': (.95,0), 'Pearl': (.4,0)
    }[name]
    mat = dict(name='Workshop '+name, doubleSided=False,
               pbrMetallicRoughness=dict(metallicFactor=metal,roughnessFactor=roughness))
    if name in ('Lamp','Pearl'):
        mat['emissiveFactor'] = [1,.62,.20] if name=='Lamp' else [1,.32,.05]
    else:
        mat['emissiveFactor'] = [.014,.006,.002] if metal else [.009,.003,.001]
    if name == 'Wool':
        mat['normalTexture'] = dict(index=len(m.g['textures']),scale=.78)
        m.g['textures'].append(dict(source=len(m.g['images'])))
        m.g['images'].append(dict(name='Carded wool',mimeType='image/png',bufferView=m.view(felt_normal())))
    if name == 'Walnut':
        tex = []
        for desc, data in zip(('Colour','Normal'),walnut()):
            tex.append(len(m.g['textures']))
            m.g['textures'].append(dict(source=len(m.g['images'])))
            m.g['images'].append(dict(name='Walnut '+desc,mimeType='image/png',bufferView=m.view(data)))
        mat['normalTexture'] = dict(index=tex[1],scale=.64)
        mat['pbrMetallicRoughness']['baseColorTexture'] = dict(index=tex[0])
    return m.material(mat)


@lru_cache(None)
def linear(hexcode):
    return np.array([((int(hexcode[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)], F)


def yaw(deg):
    a = deg*pi/180
    return np.array([[cos(a),0,sin(a)],[0,1,0],[-sin(a),0,cos(a)]])


def frame_y(v):
    y = v / np.linalg.norm(v)
    seed = [0,0,1] if abs(y[2]) < .99 else [0,-1,0]
    x = np.cross(y,seed)
    x /= np.linalg.norm(x)
    return np.stack([x,y,np.cross(x,y)],axis=1)


@lru_cache(1200)
def block(dim, bevel):
    """Flat faces, eased shoulders and closed corners, in local coordinates."""
    half = np.array(dim)*.5
    radius = min(min(half)*.88,bevel)
    inner = half-radius
    vertices, normals, faces, uv = [],[],[],[]
    def side(cart,normal):
        axis = np.argmax(abs(normal))
        a,b = sorted((i for i in range(3) if i!=axis),key=lambda i:-dim[i])
        if np.dot(np.cross(cart[1]-cart[0],cart[2]-cart[1]),normal)<0:
            cart = cart[::-1]
        n = len(vertices)
        vertices.extend(cart)
        normals.extend([normal/np.linalg.norm(normal)]*len(cart))
        uv.extend(cart[:,[a,b]]/[2.2,1.06]+.5)
        for j in range(2,len(cart)):
            faces.append((n,n+j-1,n+j))
    corners = np.array([[-1,-1],[-1,1],[1,1],[1,-1]])
    for i in range(3):
        j,k = (i+1)%3,(i+2)%3
        for sign in (-1,1):
            plane = np.zeros((4,3))
            plane[:,i] = sign*half[i]
            plane[:,[j,k]] = corners*inner[[j,k]]
            side(plane,sign*np.eye(3)[i])
        if radius:
            for sj,sk in corners:
                edge = np.zeros((4,3))
                edge[:,j],edge[:,k] = sj*inner[j],sk*inner[k]
                edge[:2,j],edge[2:,k] = sj*half[j],sk*half[k]
                edge[:,i] = half[i]-radius
                edge[::3,i] *= -1
                side(edge,sj*np.eye(3)[j]+sk*np.eye(3)[k])
    if radius:
        for sj,sk in corners:
            for si in (-1,1):
                normal = np.array([si,sj,sk])
                side(normal*(inner+radius*np.eye(3)),normal)
    return np.array(vertices),np.array(normals),np.array(faces),np.array(uv)


@lru_cache(400)
def turned(profile,sides):
    """Revolve a (height, radius) section in order, allowing inner shade lips."""
    a = np.arange(sides)*2*pi/sides
    r = np.stack([np.sin(a),np.zeros_like(a),np.cos(a)],axis=-1)
    pts = []
    normals = []
    faces = []
    up = np.array([0,1,0])
    for i,(h,w) in enumerate(profile):
        lo,hi = profile[max(i-1,0)],profile[min(i+1,len(profile)-1)]
        n = r*(hi[0]-lo[0]) + up*(lo[1]-hi[1])
        n /= np.maximum(np.linalg.norm(n,axis=-1)[:,None],1e-12)
        k = len(pts)
        if w == 0:
            pts.append(h*up)
            normals.append(up if i else -up)
        else:
            pts.extend(h*up+w*r)
            normals.extend(n)
        if i:
            for j in range(sides):
                l = (j+1)%sides
                if lo[1] == 0: faces.append([k-1,k+l,k+j])
                elif w == 0: faces.append([k-sides+j,k-sides+l,k])
                else:
                    faces.append([k-sides+j,k-sides+l,k+j])
                    faces.append([k+j,k-sides+l,k+l])
    return np.array(pts),np.array(normals),np.array(faces),None


class Piece:
    def __init__(self):
        self.groups = defaultdict(list)
    def surface(self, material, color, pos, data, rot=None, light=None):
        p,n,t,u = data
        if rot is not None:
            p,n = p@rot.T,n@rot.T
        p = p+pos
        c = np.empty((len(p),4),F)
        c[:,:3] = linear(color)
        c[:,3] = 1
        if material not in ('Lamp','Pearl'):
            c[:,:3] *= (.88+.12*n[:,1:2])
        if light is not None:
            c[:,:3] *= light(p,n)
        if material=='Wool':
            u = (u*[8,4] if u is not None else
                 np.stack([p[:,0]+p[:,2]*.74,p[:,1]+p[:,2]*.69],axis=-1)*4)
        elif material!='Walnut':
            u = None
        self.groups[material].append((p,n,t,u,np.clip(c,0,1)))
    def box(self,color,pos,dim,bevel=0,mat='Varnish',rot=None,light=None):
        self.surface(mat,color,pos,block(tuple(dim),bevel),rot,light)
    def lathe(self,color,pos,profile,sides=12,mat='Gilt',rot=None):
        self.surface(mat,color,pos,turned(tuple(profile),sides),rot)
    def rod(self,color,start,end,r,sides=7,mat='Gilt',r2=None):
        d = np.subtract(end,start)
        h = np.linalg.norm(d)
        self.lathe(color,start,[(0,0),(0,r),(h,r if r2 is None else r2),(h,0)],sides,mat,frame_y(d))
    def ball(self,color,pos,r,mat='Lamp',sides=8):
        profile = [(-r,0),(-r*.71,r*.71),(0,r),(r*.71,r*.71),(r,0)]
        self.lathe(color,pos,profile,sides,mat)
    def star(self,pos,r,color='ffcb70',mat='Gilt',front=True):
        # An embossed five-point seal, viewed along local +Z or from above.
        a = np.arange(10)*pi/5
        v = np.arange(10)
        span = (v%2*-.54 + 1)*r
        p = np.array([span*np.sin(a),span*np.cos(a),np.zeros(10)]).T
        p = np.vstack((p,[0,0,r*.18]))
        n = p.copy()
        n[:,2] = r*2
        n /= np.linalg.norm(n,axis=1)[:,None]
        order = np.stack([v,(v-1)%10,np.full(10,10)],axis=1)
        self.surface(mat,color,pos,(p,n,order,None),None if front else np.array([[1,0,0],[0,0,1],[0,-1,0]]))
    def repeat(self,piece,pos,yaw_angle=0,scale=1):
        rot = yaw(yaw_angle)
        for key,geometry in piece.batches().items():
            p,n,t,u,c = geometry
            self.groups[key].append(((p*scale)@rot.T+pos,n@rot.T,t,u,c))
    def batches(self):
        return {key:merge(group) for key,group in self.groups.items()}


class Kit:
    def __init__(self):
        self.model = Model()
        self.cache = {}
        self.finishes = {}
    def put(self, name, piece, pos=(0,0,0), turn=0, scale=1.,parent=None):
        m = self.model
        node = m.node(parent,name,translation=list(pos),rotation=quat('y',turn),scale=[scale]*3)
        if piece not in self.cache:
            primitives = []
            for key,data in piece.batches().items():
                if key not in self.finishes:
                    self.finishes[key] = finish(m,key)
                primitives.append(m.primitive(self.finishes[key],*data))
            m.mesh(node,primitives)
            self.cache[piece] = m.nodes[node]['mesh']
        else:
            m.nodes[node]['mesh'] = self.cache[piece]
        return node

