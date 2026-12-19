"""Load the pinned, local glTF and PBR inputs for the page 12 night scene."""
import json
import struct
import numpy as np
from scene import Scene, Mesh
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]/'stories/sangetsuki-long'

SOURCE = ROOT/'sources/open-valley'


class Model:
    def __init__(self, file):
        path = SOURCE/file
        if path.suffix == '.glb':
            raw = path.read_bytes()
            n = struct.unpack_from('<I',raw,12)[0]
            self.doc = json.loads(raw[20:20+n])
            self.buffer = raw[n+28:]
        else:
            self.doc = json.loads(path.read_bytes())
            self.buffer = (SOURCE/self.doc['buffers'][0]['uri']).read_bytes()

    def view(self, i):
        view = self.doc['bufferViews'][i]
        start = view.get('byteOffset',0)
        return self.buffer[start:start+view['byteLength']]

    def attribute(self, i):
        a = self.doc['accessors'][i]
        view = self.doc['bufferViews'][a['bufferView']]
        fmt = {5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
        width = {'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]
        size = np.dtype(fmt).itemsize
        return np.ndarray((a['count'],width),fmt,self.view(a['bufferView']),
                          a.get('byteOffset',0),(view.get('byteStride',size*width),size)).copy()

    def geometry(self, i):
        p = self.doc['meshes'][i]['primitives'][0]
        attrs = p['attributes']
        m = Mesh()
        m.xyz = self.attribute(attrs['POSITION'])
        m.uv = self.attribute(attrs['TEXCOORD_0']).tolist()
        m.tris = self.attribute(p['indices']).reshape(-1,3)
        m.rgb = np.full_like(m.xyz,255)
        return m, self.attribute(attrs['NORMAL'])


class Valley(Scene):
    def __init__(self):
        super().__init__()
        self.textures = {}

    def texture(self, name, data=None):
        if name not in self.textures:
            blob = data if data is not None else (SOURCE/name).read_bytes()
            mime = 'image/jpeg' if blob[:2]==b'\xff\xd8' else 'image/png'
            source = self.add('images',dict(name=name,mimeType=mime,bufferView=self.buffer(blob)))
            self.textures[name] = self.add('textures',dict(source=source))
        return dict(index=self.textures[name])

    def pbr(self, name, diffuse, normal=None, arm=None, cut=None, strength=.72):
        pbr = dict(baseColorTexture=self.texture(diffuse),metallicFactor=0,roughnessFactor=.95)
        mat = dict(name=name,pbrMetallicRoughness=pbr,doubleSided=True)
        if normal:
            mat['normalTexture'] = dict(**self.texture(normal),scale=strength)
        if arm:
            pbr['metallicRoughnessTexture'] = self.texture(arm)
            mat['occlusionTexture'] = dict(**self.texture(arm),strength=.7)
        if cut is not None:
            mat.update(alphaMode='MASK',alphaCutoff=cut)
        return self.add('materials',mat)

    def object(self, name, m, mat, normals=None, **props):
        node = self.node(name,m,mat,**props)
        mesh = self.doc['meshes'][self.doc['nodes'][node]['mesh']]
        attrs = mesh['primitives'][0]['attributes']
        if normals is None:
            points = np.asarray(m.xyz)
            a,b,c = points[np.asarray(m.tris)].transpose(1,0,2)
            n = np.cross(b-a,c-a)
            normals = np.zeros(points.shape)
            for j in np.asarray(m.tris).T:
                np.add.at(normals,j,n)
        normals = normals / np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-9)
        normals[np.linalg.norm(normals,axis=1)<.01] = [0,1,0]
        attrs['NORMAL'] = self.accessor(normals,'VEC3')
        return node,attrs

    def copy(self, name, prototype, **props):
        node = self.node(name,**props)
        self.doc['nodes'][node]['mesh'] = self.doc['nodes'][prototype]['mesh']
        return node
