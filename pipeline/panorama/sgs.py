"""Import the approved PICO SGS text-to-3D tree in the valley's moonlight."""
import json
from math import sin, cos
from pathlib import Path

import numpy as np
from scene import Mesh, axis

SOURCE = Path(__file__).resolve().parents[2]/'stories/sangetsuki-long/sources/panorama'


def pines(scene):
    # Tripo task 3abb7510-324c-46f8-8c12-fefc8a0370b5. Keep the PBR original
    # intact. Bake the direction of the moon in vertex colour for unlit players.
    data = (SOURCE/'old-pine.glb').read_bytes()
    length = int.from_bytes(data[12:16],'little')
    doc = json.loads(data[20:20+length])
    payload = memoryview(data)[28+length:]
    def view(index):
        part = doc['bufferViews'][index]
        start = part.get('byteOffset',0)
        return payload[start:start+part['byteLength']]
    def attribute(index):
        a = doc['accessors'][index]
        return np.frombuffer(view(a['bufferView']),dtype={5126:'<f4',5125:'<u4'}[a['componentType']],
                             offset=a.get('byteOffset',0))
    primitive = doc['meshes'][0]['primitives'][0]
    attrs = primitive['attributes']
    mesh = Mesh()
    mesh.xyz = attribute(attrs['POSITION']).reshape(-1,3)-[.055,-.469,.12]
    mesh.uv = attribute(attrs['TEXCOORD_0']).reshape(-1,2).tolist()
    mesh.tris = attribute(primitive['indices']).reshape(-1,3)
    normals = attribute(attrs['NORMAL']).reshape(-1,3)
    angle = -2.29
    sun = np.array([.46,.51,-.73])
    local = np.array([cos(angle)*sun[0]-sin(angle)*sun[2],sun[1],
                      sin(angle)*sun[0]+cos(angle)*sun[2]])
    brightness = .53+.22*normals[:,1]+.45*np.maximum(0,normals@local)
    mesh.rgb = np.minimum(255,brightness[:,None]*[121,189,243]+[8,18,36])
    image = doc['images'][doc['textures'][0]['source']]
    source = scene.add('images',dict(name='老松_树皮与针叶',mimeType=image['mimeType'],
                                     bufferView=scene.buffer(view(image['bufferView']))))
    texture = scene.add('textures',dict(source=source))
    material = scene.material('松间月光')
    scene.doc['materials'][material]['pbrMetallicRoughness']['baseColorTexture'] = dict(index=texture)
    tree = scene.node('老松_横枝',mesh,material,translation=[-4.81,-.14,-7.65],
                      scale=[7.82,7.15,7.82],rotation=axis(1,angle))
    # Reuse the geometry beyond the reeds. The tiger disappears between trunks.
    model = scene.doc['nodes'][tree]['mesh']
    for i,(x,z,h,a) in enumerate([(5.68,-10.94,4.1,1.17),(7.45,-13,4.78,.81),
                                   (5.1,-17.75,4.79,2.13),(-4.7,8,5.3,1.8),(4.5,7.8,6.4,-1.95)]):
        index = scene.node('林缘松_%d'%i,translation=[x,-.10,z],scale=[h*.78,h,h*.78],
                           rotation=axis(1,a))
        scene.doc['nodes'][index]['mesh'] = model
