"""Static, uncompressed GLB utility for the window-snow prop library.
Keep the authored glTF coordinates. Y is up. The camera looks down -Z.
No image conversion, flattening of controls, or export of whole scenes.
"""
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import struct

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIB = HERE.parent / 'library'
RAW = HERE.parent / 'raw'
TRS = ('translation', 'rotation', 'scale', 'matrix')
DTYPES = {5120:'i1', 5121:'u1', 5122:'<i2', 5123:'<u2', 5125:'<u4', 5126:'<f4'}
TYPES = {'SCALAR':1, 'VEC2':2, 'VEC3':3, 'VEC4':4}


def assets():
    old = json.loads((ROOT/'studio-assets.json').read_text())
    spreads = json.loads((ROOT/'spread-assets.json').read_text())
    return {k:v for k,v in (old|spreads['items']).items() if v.get('kind') == 'prop'}


def matrix(n):
    if 'matrix' in n:
        return np.asarray(n['matrix'], dtype=float).reshape(4,4).T
    x,y,z,w = n.get('rotation', [0,0,0,1])
    m = np.eye(4)
    m[:3,:3] = np.array([[1-2*y*y-2*z*z, 2*(x*y-z*w), 2*(x*z+y*w)],
                         [2*(x*y+z*w), 1-2*x*x-2*z*z, 2*(y*z-x*w)],
                         [2*(x*z-y*w), 2*(y*z+x*w), 1-2*x*x-2*y*y]]) * n.get('scale',[1,1,1])
    m[:3,3] = n.get('translation',[0,0,0])
    return m


def box(g, buf, root=0):
    lo = np.full(3, np.inf)
    hi = -lo
    def visit(i,parent):
        n = g['nodes'][i]
        m = parent @ matrix(n)
        if 'mesh' in n:
            for prim in g['meshes'][n['mesh']]['primitives']:
                p = array(g,buf,prim['attributes']['POSITION'])
                xyz = p @ m[:3,:3].T + m[:3,3]
                np.minimum(lo,xyz.min(axis=0),out=lo)
                np.maximum(hi,xyz.max(axis=0),out=hi)
        for child in n.get('children', []):
            visit(child,m)
    visit(root,np.eye(4))
    if not np.isfinite([lo,hi]).all():
        raise ValueError('No visible geometry')
    return np.array([lo,hi])


def array(g,buf,i):
    a = g['accessors'][i]
    v = g['bufferViews'][a['bufferView']]
    assert not a.get('sparse') and not v.get('byteStride')
    return np.frombuffer(buf,dtype=DTYPES[a['componentType']],count=a['count']*TYPES[a['type']],
                         offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)


@lru_cache(maxsize=2)
def read(path):
    with path.open('rb') as f:
        magic,version,size,n,kind = struct.unpack('<4s4I',f.read(20))
        assert magic == b'glTF' and version == 2 and size == path.stat().st_size and kind == 0x4e4f534a
        g = json.loads(f.read(n))
        n,kind = struct.unpack('<2I',f.read(8))
        assert kind == 0x004e4942
        buf = f.read(n)
        assert len(buf) == n and not f.read(1)
        return g,buf


def replace_if_changed(path,data):
    if not path.exists() or path.read_bytes() != data:
        stage = path.with_suffix(path.suffix+'.tmp')
        stage.write_bytes(data)
        stage.replace(path)


class Prop:
    def __init__(self,key,item):
        self.key = key
        self.item = item
        self.g = dict(asset=dict(version='2.0',generator='入卷 · 一扇窗的雪 · 道具母件'),
                      scene=0,scenes=[dict(name=item['title'],nodes=[0])],nodes=[])
        self.bin = bytearray()
        self.nodes = self.g['nodes']
        self.node(None,item['node'],extras=dict(assetKey=key, title=item['title']))
        self.seen = {}
        self.views = {}
        self.meta = dict(source=item['model'], node=item['node'], transform={}, mode='native')
        self.skipped = set()
        self.extensions = set()

    def node(self,parent,name,**fields):
        i = len(self.nodes)
        self.nodes.append(dict(name=name,**fields))
        if parent is not None:
            self.nodes[parent].setdefault('children',[]).append(i)
        return i

    def push(self,kind,obj):
        items = self.g.setdefault(kind,[])
        items.append(obj)
        return len(items)-1

    def data(self,raw,**fields):
        sig = (hashlib.sha256(raw).digest(),tuple(sorted(fields.items())))
        if sig in self.views:
            return self.views[sig]
        i = self.push('bufferViews',dict(buffer=0,byteOffset=len(self.bin),byteLength=len(raw),**fields))
        self.views[sig] = i
        self.bin += raw
        self.bin += b'\0' * (-len(self.bin)%4)
        return i

    def field(self,a,indices=False,position=False):
        a = np.ascontiguousarray(a, dtype=('<u2' if a.max()<65536 else '<u4') if indices else '<f4')
        view = self.data(a.tobytes(),target=34963 if indices else 34962)
        info = dict(bufferView=view,count=len(a),type='SCALAR' if indices else 'VEC'+str(a.shape[1]),
                    componentType=5123 if a.dtype==np.uint16 else 5125 if indices else 5126)
        if position:
            info.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
        return self.push('accessors',info)

    def triangles(self,parent,name,mat,pts,tri,uv=None,normals=None):
        p = np.asarray(pts,dtype=float)
        t = np.asarray(tri,dtype=int)
        if normals is None:
            a,b,c = p[t].transpose(1,0,2)
            face = np.cross(b-a,c-a)
            normals = np.zeros_like(p)
            for col in t.T:
                np.add.at(normals,col,face)
            normals /= np.maximum(1.e-12,np.linalg.norm(normals,axis=1)[:,None])
        attr = dict(POSITION=self.field(p,position=True),NORMAL=self.field(np.asarray(normals)))
        if uv is not None:
            attr['TEXCOORD_0'] = self.field(np.asarray(uv))
        prim = dict(material=mat,attributes=attr,indices=self.field(t.ravel(),indices=True))
        mesh = self.push('meshes',dict(name=name,primitives=[prim]))
        return self.node(parent,name,mesh=mesh)

    def load(self,path):
        self.file = path
        self.src,self.raw = read(path)
        return self.src

    def ref(self,kind,idx):
        key = (self.file,kind,idx)
        if key in self.seen:
            return self.seen[key]
        obj = deepcopy(self.src[kind][idx])
        i = None
        if kind == 'bufferViews':
            at = obj.get('byteOffset',0)
            assert obj['buffer']==0 and 'extensions' not in obj
            i = self.data(self.raw[at:at+obj['byteLength']],**{k:obj[k] for k in ('target','byteStride') if k in obj})
        if kind in ('accessors','images'):
            assert 'sparse' not in obj and 'uri' not in obj
            obj['bufferView'] = self.ref('bufferViews',obj['bufferView'])
        if kind == 'meshes':
            for p in obj['primitives']:
                assert p.get('mode',4)==4 and not p.get('targets') and not p.get('extensions')
                for k,v in p['attributes'].items():
                    p['attributes'][k]=self.ref('accessors',v)
                if 'indices' in p:
                    p['indices']=self.ref('accessors',p['indices'])
                if 'material' in p:
                    p['material']=self.ref('materials',p['material'])
        if kind == 'materials':
            def remap(v):
                if not isinstance(v,dict):
                    return
                for k,entry in v.items():
                    if k.endswith('Texture') and isinstance(entry,dict) and 'index' in entry:
                        entry['index']=self.ref('textures',entry['index'])
                    if k=='extensions':
                        self.extensions.update(entry)
                    remap(entry)
            remap(obj)
        if kind == 'textures':
            obj['source'] = self.ref('images',obj['source'])
            if 'sampler' in obj:
                obj['sampler'] = self.ref('samplers',obj['sampler'])
        if i is None:
            i = self.push(kind,obj)
        self.seen[key] = i
        return i

    def branch(self,parent,i,skip=True):
        n = self.src['nodes'][i]
        name = n.get('name',f'Mesh {i}')
        if skip and name.startswith('Edit_'):
            self.skipped.add(name)
            return
        assert 'skin' not in n and 'camera' not in n
        fields = {k:deepcopy(n[k]) for k in (*TRS,'extras') if k in n}
        if 'mesh' in n:
            fields['mesh']=self.ref('meshes',n['mesh'])
        j = self.node(parent,name,**fields)
        for child in n.get('children',[]):
            self.branch(j,child,skip)
        return j

    def extract(self,keep=lambda node: True):
        src = self.load(ROOT/self.item['model'])
        node, = [n for n in src['nodes'] if n.get('name')==self.item['node']]
        assert 'mesh' not in node
        self.meta['transform'] = {k:node[k] for k in TRS if k in node}
        for j in node['children']:
            if keep(src['nodes'][j]):
                self.branch(0,j)
        self.meta['externalChildren'] = sorted(self.skipped)
        return self

    def material(self,hexcolor,name=None,metal=0,rough=.72,alpha=1):
        rgb = [((int(hexcolor[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4)]
        mat = dict(name=name or hexcolor,doubleSided=True,pbrMetallicRoughness=dict(
            baseColorFactor=rgb+[alpha],roughnessFactor=rough,metallicFactor=metal))
        if alpha<1:
            mat.update(alphaMode='BLEND')
        for i,v in enumerate(self.g.get('materials',[])):
            if v==mat:
                return i
        return self.push('materials',mat)

    def encode(self):
        self.g['buffers']=[dict(byteLength=len(self.bin))]
        if self.extensions:
            self.g['extensionsUsed']=sorted(self.extensions)
        js = json.dumps(self.g,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
        js += b' '*(-len(js)%4)
        return (struct.pack('<4s4I',b'glTF',2,28+len(js)+len(self.bin),len(js),0x4e4f534a)+js+
                struct.pack('<2I',len(self.bin),0x004e4942)+self.bin)

    def save(self):
        self.meta['bounds']=box(self.g,self.bin).round(6).tolist()
        self.meta['nodes']=len(self.nodes)
        output = self.encode()
        self.meta['sha256']=hashlib.sha256(output).hexdigest()
        replace_if_changed(LIB/(self.key+'.glb'),output)
        return self.meta

