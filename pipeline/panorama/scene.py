"""Small deterministic GLB writer for the full-space scene. Metres, Y up, -Z forward."""
import json
import struct
import zlib
from math import cos, sin, pi, sqrt
import numpy as np

TAU = pi * 2


def clamp(x):
    return min(1., max(0., x))


def smooth(x):
    t = clamp(x)
    return t*t*(3-2*t)


def tint(rgb, k):
    return tuple(c*k for c in rgb)


def mix(a, b, t):
    return tuple(x+(y-x)*t for x, y in zip(a, b))


def axis(k, angle):
    v = [0., 0., 0., cos(angle/2)]
    v[k] = sin(angle/2)
    return v


def unit(v):
    return v/max(np.linalg.norm(v), 1e-8)


class Mesh:
    def __init__(self):
        self.xyz, self.rgb, self.uv, self.tris = [], [], [], []

    def point(self, p, rgb, uv=None):
        n = len(self.xyz)
        self.xyz.append(p)
        self.rgb.append(rgb)
        if uv is not None:
            self.uv.append(uv)
        return n

    def tri(self, a, b, c):
        self.tris.append((a, b, c))

    def strip(self, first, count, closed=False):
        for j in range(count if closed else count-1):
            a, b = first+j, first+(j+1)%count
            self.tris.extend(((a, b, a+count), (b, b+count, a+count)))

    def ball(self, p, radii, color, n=10, m=7):
        x, y, z = p
        a, b, c = radii
        for i in range(m+1):
            v = pi*(i/m-.5)
            r = max(.001, cos(v))
            for j in range(n):
                u = TAU*j/n
                normal = (r*cos(u), sin(v), r*sin(u))
                rgb = color(*normal) if callable(color) else tint(color, .84+.24*sin(v)+.1*cos(u))
                self.point((x+a*normal[0], y+b*normal[1], z+c*normal[2]), rgb)
            if i:
                self.strip(len(self.xyz)-2*n, n, True)

    def tube(self, path, radii, color, n=8):
        """Transport a ring along a curved stem without twisting its bark."""
        path = np.asarray(path)
        side = np.array([.02, .01, 1.])
        for i, p in enumerate(path):
            direction = unit(path[min(i+1, len(path)-1)]-path[max(0, i-1)])
            up = unit(np.cross(direction, side))
            side = np.cross(up, direction)
            for j in range(n):
                angle = TAU*j/n
                normal = cos(angle)*side+sin(angle)*up
                if callable(color):
                    rgb, r = color(i, j, normal)
                else:
                    rgb, r = tint(color, .86+.26*normal[1]+.1*normal[0]), 1.
                self.point(p+normal*radii[i]*r, rgb)
            if i:
                self.strip(len(self.xyz)-2*n, n, True)


def png(array):
    # Encode procedural RGB/RGBA maps in memory, including in Blender's Python.
    def chunk(kind, data):
        return struct.pack('>I', len(data))+kind+data+struct.pack('>I', zlib.crc32(kind+data))
    h, w, k = array.shape
    head = struct.pack('>IIBBBBB', w, h, 8, 6 if k == 4 else 2, 0, 0, 0)
    rows = np.clip(array, 0, 255).astype('uint8')
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', head)
            +chunk(b'IDAT', zlib.compress(b''.join(b'\0'+r.tobytes() for r in rows), 5))
            +chunk(b'IEND', b''))


class Scene:
    def __init__(self):
        self.data = bytearray()
        self.clip = dict(name='LookBack', samplers=[], channels=[])
        self.doc = dict(asset=dict(version='2.0', generator='入卷 · 回望残月'),
                        extensionsUsed=['KHR_materials_unlit'], scene=0,
                        scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[],
                        textures=[], images=[], animations=[self.clip], accessors=[], bufferViews=[])
        self.material('月色')

    def add(self, key, value):
        self.doc[key].append(value)
        return len(self.doc[key])-1

    def buffer(self, data):
        start = len(self.data)
        self.data.extend(data)
        self.data.extend(bytes(-len(data)%4))
        return self.add('bufferViews', dict(buffer=0, byteOffset=start, byteLength=len(data)))

    def accessor(self, data, kind, fmt='f', bounds=False, normalized=False):
        values = np.asarray(data, dtype='<'+fmt)
        opt = {}
        if bounds:
            opt.update(min=np.min(values, axis=0).reshape(-1).tolist(),
                       max=np.max(values, axis=0).reshape(-1).tolist())
        if normalized:
            opt['normalized'] = True
        return self.add('accessors', dict(bufferView=self.buffer(values.tobytes()),
                        componentType={'f':5126, 'H':5123, 'I':5125}[fmt],
                        type=kind, count=len(values), **opt))

    def material(self, name, texture=None, alpha=False):
        pbr = dict(roughnessFactor=1, metallicFactor=0)
        if texture is not None:
            source = self.add('images', dict(name=name, mimeType='image/png',
                                            bufferView=self.buffer(png(texture))))
            pbr['baseColorTexture'] = dict(index=self.add('textures', dict(source=source)))
        return self.add('materials', dict(name=name, doubleSided=True, pbrMetallicRoughness=pbr,
                        extensions={'KHR_materials_unlit':{}}, alphaMode='BLEND' if alpha else 'OPAQUE'))

    def node(self, name, mesh=None, material=0, parent=None, **kwargs):
        node = dict(name=name, **kwargs)
        if mesh is not None:
            rgb = np.clip(np.array(mesh.rgb)/255, 0, 1)
            linear = np.where(rgb < .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)
            attrs = dict(POSITION=self.accessor(mesh.xyz, 'VEC3', bounds=True),
                         COLOR_0=self.accessor(linear, 'VEC3'))
            if mesh.uv:
                assert len(mesh.uv) == len(mesh.xyz)
                attrs['TEXCOORD_0'] = self.accessor(mesh.uv, 'VEC2')
            fmt = 'H' if len(mesh.xyz) < 65535 else 'I'
            idx = self.accessor(np.ravel(mesh.tris), 'SCALAR', fmt)
            node['mesh'] = self.add('meshes', dict(name=name, primitives=[
                dict(attributes=attrs, indices=idx, material=material)]))
        index = self.add('nodes', node)
        if parent is None:
            self.doc['scenes'][0]['nodes'].append(index)
        else:
            self.doc['nodes'][parent].setdefault('children', []).append(index)
        return index

    def animate(self, index, times, **channels):
        time = self.accessor(times, 'SCALAR', bounds=True)
        for prop, values in channels.items():
            assert len(times) == len(values)
            values = np.array(values, dtype=float)
            rotation = prop == 'rotation'
            if rotation:
                for j in range(1, len(values)):
                    if np.dot(values[j-1], values[j]) < 0:
                        values[j] *= -1
            self.doc['nodes'][index][prop] = values[0].tolist()
            output = self.accessor(values, 'VEC4' if rotation else 'VEC3')
            self.clip['channels'].append(dict(sampler=len(self.clip['samplers']),
                                          target=dict(node=index, path=prop)))
            self.clip['samplers'].append(dict(input=time, output=output, interpolation='LINEAR'))

    def save(self, file):
        self.doc['buffers'] = [dict(byteLength=len(self.data))]
        desc = json.dumps(self.doc, ensure_ascii=False, separators=(',', ':')).encode()
        desc += b' '*(-len(desc)%4)
        with file.open('wb') as out:
            out.write(struct.pack('<4sIII4s', b'glTF', 2, len(desc)+len(self.data)+28, len(desc), b'JSON'))
            out.write(desc)
            out.write(struct.pack('<I4s', len(self.data), b'BIN\0'))
            out.write(self.data)
