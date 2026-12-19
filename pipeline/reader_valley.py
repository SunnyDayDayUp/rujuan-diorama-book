"""Prepare only the APK copy. Spatial imports the skinned clip as joint curves."""
import json
import struct
import sys
from pathlib import Path


def bake_crowns(doc, buf):
    # Alpha-tested pine cards vanish on the Spatial renderer. Retain their exact
    # original placement and tint, cutting each card into a fan of needle tips.
    from array import array

    def read(index):
        a = doc['accessors'][index]
        v = doc['bufferViews'][a['bufferView']]
        return array('f',buf[v['byteOffset']:v['byteOffset']+v['byteLength']])

    def store(values, positions=False):
        offset = len(buf)
        buf.extend(values.tobytes())
        indices = values.typecode == 'I'
        view = dict(buffer=0, byteOffset=offset, byteLength=len(buf)-offset,
                    target=34963 if indices else 34962)
        attr = dict(bufferView=len(doc['bufferViews']), componentType=5125 if indices else 5126,
                    type='SCALAR' if indices else 'VEC3',count=len(values) if indices else len(values)//3)
        if positions:
            attr.update(min=[min(values[i::3]) for i in range(3)],max=[max(values[i::3]) for i in range(3)])
        doc['bufferViews'].append(view)
        doc['accessors'].append(attr)
        return len(doc['accessors'])-1

    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            mat = doc['materials'][prim['material']]
            if '松针' not in mat['name']:
                continue
            mat.pop('alphaMode', None)
            mat.pop('alphaCutoff', None)
            mat['pbrMetallicRoughness'].pop('baseColorTexture',None)
            attr = prim['attributes']
            xyz, rgb = read(attr['POSITION']), read(attr['COLOR_0'])
            pos, colors, normals, faces = array('f'),array('f'),array('f'),array('I')
            for i in range(0,len(xyz),12):
                start = len(pos)//3
                origin = [(xyz[i+j]+xyz[i+3+j])*.5 for j in range(3)]
                along = [(xyz[i+6+j]+xyz[i+9+j])*.5-origin[j] for j in range(3)]
                across = [xyz[i+3+j]-xyz[i+j] for j in range(3)]
                def vertex(h,w):
                    for j in range(3):
                        pos.append(origin[j]+h*along[j]+w*across[j])
                        colors.append((rgb[i+j]*(1-h)+rgb[i+6+j]*h)*(.18,.26,.33)[j])
                    normals.extend((0,.8,.6))
                vertex(0,0)
                for j in range(13):
                    w = (j-6)/12
                    h = (.64 if j%2 else 1.08)-abs(w)*.72
                    vertex(h,w)
                    if j:
                        faces.extend((start,start+j,start+j+1))
            prim.update(attributes=dict(POSITION=store(pos,True),NORMAL=store(normals),COLOR_0=store(colors)),
                        indices=store(faces))


def convert(source, dest):
    raw = source.read_bytes()
    size, = struct.unpack_from('<I',raw,12)
    doc = json.loads(raw[20:20+size])
    buf = bytearray(raw[28+size:])
    for i,node in enumerate(doc['nodes']):
        node['name'] = 'valley'+str(i)
    bake_crowns(doc,buf)
    for mat in doc['materials']:
        if mat['name'] in ('碎石驿道','松林腐殖土','裂纹松皮','苔岩'):
            mat['pbrMetallicRoughness']['baseColorFactor']=[.48,.64,.92,1]
        if mat.get('alphaMode') == 'MASK':
            mat.pop('alphaCutoff',None)
            mat['alphaMode'] = 'BLEND'
    skin, = doc['skins']
    root = skin['skeleton']
    doc['nodes'][root]['translation']=[0,0,0]
    # The source uses the armature parent for the walk across the clearing.
    # Include that parent in the joint table so Spatial can bind its curves.
    skin['joints'].append(root)
    acc = doc['accessors'][skin['inverseBindMatrices']]
    view = doc['bufferViews'][acc['bufferView']]
    start = view['byteOffset']
    matrices = buf[start:start+view['byteLength']]
    view['byteOffset'] = len(buf)
    buf.extend(matrices)
    buf.extend(struct.pack('<16f',*(int(i%5==0) for i in range(16))))
    acc['count'] += 1
    view['byteLength'] += 64
    doc['buffers'][0]['byteLength']=len(buf)
    clip, = doc['animations']
    clip['channels']=[c for c in clip['channels'] if c['target']['node'] in skin['joints']]
    header=json.dumps(doc,separators=(',',':')).encode()
    header+=b' '*(-len(header)%4)
    dest.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(header)+len(buf),len(header),b'JSON')
                     +header+struct.pack('<I4s',len(buf),b'BIN\0')+buf)


if __name__=='__main__':
    convert(Path(sys.argv[1]),Path(sys.argv[2]))
