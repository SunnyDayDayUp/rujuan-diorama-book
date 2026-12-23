"""Pack small 3D stage sets with named joints from the original glTF geometry.
All calculations use right-handed glTF metres, +Y up and positive Z toward the reader.
"""
from collections import defaultdict
import copy,hashlib,json,math,struct
import numpy as np
from layout import ROOT,SHOTS

F=np.float32
TYPES={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
def load(path):
    with path.open('rb') as file:
        magic,version,total,n,key=struct.unpack('<4s4I',file.read(20))
        assert magic==b'glTF' and version==2 and key==0x4e4f534a
        gltf=json.loads(file.read(n))
        n,key=struct.unpack('<2I',file.read(8))
        assert key==0x004e4942
        return gltf,file.read(n)

def quat(axis,degree):
    a=degree*math.pi/360
    return [*(math.sin(a) if c==axis else 0 for c in 'xyz'),math.cos(a)]

def matrix(o):
    if 'matrix' in o:return np.array(o['matrix']).reshape(4,4).T
    x,y,z,w=o.get('rotation',[0,0,0,1])
    m=np.eye(4)
    m[:3,:3]=np.array([[1-2*y*y-2*z*z,2*(x*y-z*w),2*(x*z+y*w)],
                       [2*(x*y+z*w),1-2*x*x-2*z*z,2*(y*z-x*w)],
                       [2*(x*z-y*w),2*(y*z+x*w),1-2*x*x-2*y*y]])*o.get('scale',[1,1,1])
    m[:3,3]=o.get('translation',[0,0,0])
    return m

def glb(data,binary):
    data['buffers']=[dict(byteLength=len(binary))]
    js=json.dumps(data,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
    js+=b' '*(-len(js)%4)
    return (struct.pack('<4s4I',b'glTF',2,len(js)+len(binary)+28,len(js),0x4e4f534a)+js+
            struct.pack('<2I',len(binary),0x004e4942)+binary)

class Model:
    def __init__(self,leaf=None):
        if leaf:
            self.g,b=load(leaf)
            self.b=bytearray(b)
        else:
            self.g=dict(asset={'version':'2.0'},scene=0,scenes=[dict(nodes=[])])
            self.b=bytearray()
        for k in ('accessors','materials','meshes','nodes','images','textures','bufferViews'):
            self.g.setdefault(k,[])
        self.g['asset']['generator']='入卷 · 一扇窗的雪'
        self.images={}
        self.mats={}
        self.arrays={}
        self.nodes=self.g['nodes']
        self.joints={}
        self.roots={}
    def view(self,data,target=None):
        view=dict(buffer=0,byteOffset=len(self.b),byteLength=len(data))
        if target:view['target']=target
        self.g['bufferViews'].append(view)
        self.b+=data
        self.b+=bytes(-len(self.b)%4)
        return len(self.g['bufferViews'])-1
    def field(self,array,name=''):
        array=np.ascontiguousarray(array)
        if array.ndim==1:array=array[:,None]
        typ={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4'}[array.shape[1]]
        buf=array.tobytes()
        key=(name,typ,array.dtype,hashlib.sha256(buf).digest())
        if key in self.arrays:return self.arrays[key]
        target=(34963 if name=='I' else 34962) if name else None
        values=dict(bufferView=self.view(buf,target),type=typ,count=len(array),
            componentType={'u2':5123,'u4':5125,'f4':5126,'u1':5121}[array.dtype.str[1:]])
        if name=='COLOR_0' and array.dtype==np.uint8:values['normalized']=True
        if name=='POSITION' or not name:
            values.update(min=array.min(axis=0).tolist(),max=array.max(axis=0).tolist())
        self.g['accessors'].append(values)
        self.arrays[key]=index=len(self.g['accessors'])-1
        return index
    def node(self,parent,name,**fields):
        index=len(self.nodes)
        self.nodes.append(dict(name=name,**fields))
        if parent is None:self.g['scenes'][self.g['scene']]['nodes'].append(index)
        else:self.nodes[parent].setdefault('children',[]).append(index)
        return index
    def material(self,m):
        key=json.dumps(m,sort_keys=True)
        if key not in self.mats:
            self.mats[key]=len(self.g['materials'])
            self.g['materials'].append(m)
        return self.mats[key]
    def pigment(self,hexcode,shine=0,metal=0):
        rgb=[((int(hexcode[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)]
        return self.material(dict(name='Paper '+hexcode,doubleSided=True,emissiveFactor=[min(1,v*shine) for v in rgb],
             pbrMetallicRoughness=dict(baseColorFactor=rgb+[1],roughnessFactor=.8-.47*metal,metallicFactor=metal)))
    def primitive(self,mat,p,n,tri,uv=None,col=None):
        attrs={'POSITION':self.field(p.astype(F),'POSITION'),'NORMAL':self.field(n.astype(F),'NORMAL')}
        if uv is not None:attrs['TEXCOORD_0']=self.field(uv.astype(F),'TEXCOORD_0')
        if col is not None:attrs['COLOR_0']=self.field(col,'COLOR_0')
        indices=self.field(tri.ravel().astype('<u2' if len(p)<65535 else '<u4'),'I')
        return dict(attributes=attrs,material=mat,indices=indices)
    def mesh(self,parent,primitives):
        if not primitives:return
        name=self.nodes[parent]['name']
        self.nodes[parent]['mesh']=len(self.g['meshes'])
        self.g['meshes'].append(dict(name=name,primitives=primitives))

class Source:
    def __init__(self,model,number,*,root=ROOT,info=None):
        self.model=model
        self.number=number
        if info is None:info=SHOTS[number]
        self.g,self.bin=load(root/info['model'])
        self.eye=np.array(info['eye'],F)
        aim=np.array(info['look'],F)-self.eye
        self.dist=np.linalg.norm(aim)
        back=-aim/self.dist
        right=np.cross([0,1,0],back)
        right/=np.linalg.norm(right)
        self.basis=np.array([right,np.cross(back,right),back],F)
        self.focal=.427*info['lens']/36
        self.materials={}
    def view(self,i):
        v=self.g['bufferViews'][i]
        start=v.get('byteOffset',0)
        return memoryview(self.bin)[start:start+v['byteLength']]
    def attr(self,i):
        a=self.g['accessors'][i]
        v=self.g['bufferViews'][a['bufferView']]
        size={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        dt=np.dtype(TYPES[a['componentType']])
        arr=np.ndarray((a['count'],size),dt,self.bin,
            offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',size*dt.itemsize),dt.itemsize))
        if a.get('normalized'):return arr.astype(F)/np.iinfo(dt).max
        return arr
    def material(self,i):
        model=self.model
        if i in self.materials:return self.materials[i]
        m=copy.deepcopy(self.g['materials'][i])
        def transfer(d):
            for k,v in d.items():
                if isinstance(v,dict):
                    if k.endswith('Texture') and 'index' in v:
                        im=self.g['images'][self.g['textures'][v['index']]['source']]
                        data=self.view(im['bufferView'])
                        sha=hashlib.sha256(data).digest()
                        if sha not in model.images:
                            model.images[sha]=len(model.g['textures'])
                            model.g['textures'].append(dict(source=len(model.g['images'])))
                            model.g['images'].append(dict(im,bufferView=model.view(data)))
                        v['index']=model.images[sha]
                    else:transfer(v)
        transfer(m)
        for ext in m.get('extensions',{}):
            if ext not in model.g.setdefault('extensionsUsed',[]):model.g['extensionsUsed'].append(ext)
        self.materials[i]=index=model.material(m)
        return index
    def project(self,p):
        # A shallow perspective theatre with real occluding geometry. Front
        # and rear set pieces retain depth, bounded by the physical leaf.
        a=(p-self.eye)@self.basis.T
        d=np.maximum(-a[:,2],self.dist*.042)
        gap=(self.dist-d)*self.focal/self.dist
        z=gap/np.sqrt(1+(gap/.097)**2)
        a[:,:2]*=(self.focal*(1-z/.795)/d)[:,None]
        a[:,2]=z
        return a
    def triangles(self,ob,transform,part,path):
        mat=transform[:3,:3].astype(F)
        for prim in self.g['meshes'][ob['mesh']]['primitives']:
            a=prim['attributes']
            p=self.attr(a['POSITION'])@mat.T+transform[:3,3].astype(F)
            tri=self.attr(prim['indices']).reshape(-1,3)
            if np.linalg.det(mat)<0:tri=tri[:,::-1]
            n=self.attr(a['NORMAL'])@np.linalg.inv(mat)@self.basis.T
            n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-8)
            uv=self.attr(a['TEXCOORD_0']) if 'TEXCOORD_0' in a else None
            c=self.attr(a['COLOR_0']) if 'COLOR_0' in a else None
            yield part,prim['material'],p,n,tri,uv,c

    def gather(self,group):
        g=self.g
        chunks=defaultdict(list)
        def visit(index,parent,path):
            ob=g['nodes'][index]
            name=ob.get('name','')
            transform=parent@matrix(ob)
            path=path+(name,)
            for child in ob.get('children',[]):visit(child,transform,path)
            if 'mesh' not in ob:return
            part=group(self.number,path)
            if not part:return
            for part,mi,p,n,tri,uv,c in self.triangles(ob,transform,part,path):
                projected=self.project(p)
                if np.any(projected.min(axis=0)[:2]>[.219,.136]) or np.any(projected.max(axis=0)[:2]<[-.219,-.136]):continue
                # A long slab may cross the camera plane. Tessellate just those
                # spans to preserve parallax at the edges of tables and roofs.
                for depth in range(6):
                    lo=projected[:,:2]<[-.219,-.136];hi=projected[:,:2]>[.219,.136]
                    reject=lo[tri].all(axis=1).any(axis=1)|hi[tri].all(axis=1).any(axis=1)
                    tri=tri[~reject]
                    if not len(tri) or len(tri)>20000:break
                    if depth==0 and np.ptp(projected,axis=0).max()<.061:break
                    spans=np.ptp(projected[tri],axis=1)
                    big=(spans[:,:2].max(axis=1)>.085)&((spans[:,2]>.012)|(spans[:,:2].max(axis=1)>.33))
                    if not big.any():break
                    a0,a1,a2=tri[big].T
                    edges=np.stack([np.stack((a0,a1)),np.stack((a1,a2)),np.stack((a2,a0))])
                    x,y,z=np.arange(len(p),len(p)+3*len(a0)).reshape(3,-1)
                    tri=np.vstack([tri[~big],np.array([[a0,x,z],[a1,y,x],[a2,z,y],[x,y,z]]).transpose(0,2,1).reshape(-1,3)])
                    def split(data):
                        if data is not None:return np.vstack([data,data[edges].mean(axis=1).reshape(-1,data.shape[1])])
                    p,n,uv,c=map(split,(p,n,uv,c))
                    projected=self.project(p)
                if not len(tri):continue
                if self.number==56 and part in ('wrist','sleeve'):
                    # Preserve the round section of the near mitten for its half turn.
                    depth=(p-self.eye)@self.basis[2]
                    projected[:,2]=.067+.093*(depth+4.56)
                p=projected
                if 'Edit_Exercise' in path or 'Gingham towel' in path:
                    p[:,1]+=.0015
                    p[:,2]+=.0032
                p[:,:2]=np.clip(p[:,:2],[-.219,-.136],[.219,.136])
                if c is not None:
                    c=np.clip(c*255+.5,0,255).astype('u1')
                chunks[(part,mi,uv is not None,c is not None)].append((p,n,tri,uv,c))
        for root in g['scenes'][g.get('scene',0)]['nodes']:visit(root,np.eye(4),())
        return chunks

def merge(items):
    offset=0
    points=[];normals=[];indices=[];uvs=[];colors=[]
    for p,n,tri,uv,col in items:
        points.append(p);normals.append(n);indices.append(tri.astype('i4')+offset)
        offset+=len(p)
        if uv is not None:uvs.append(uv)
        if col is not None:colors.append(col)
    return np.vstack(points),np.vstack(normals),np.vstack(indices),np.vstack(uvs) if uvs else None,np.vstack(colors) if colors else None
