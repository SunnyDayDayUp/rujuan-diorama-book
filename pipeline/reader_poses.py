"""Convert morph animations to pose changes on Spatial's supported transform tracks.

Keep the desktop source intact. Reuse the original vertex buffers and the shared
indices/materials. Only the Android build copy needs this compatibility pass.
"""
from array import array
import json
from pathlib import Path
import struct
import sys


def bake(file):
    with file.open('rb') as f:
        size, = struct.unpack_from('<I',f.read(20),12)
        doc = json.loads(f.read(size))
        clip, = doc['animations']
        curves = [c for c in clip['channels'] if c['target']['path']=='weights']
        if not curves:
            return
        f.read(8)
        buf = bytearray(f.read())
    views, accessors = doc['bufferViews'], doc['accessors']
    nodes, meshes = doc['nodes'], doc['meshes']

    def offset(index):
        a = accessors[index]
        v = views[a['bufferView']]
        assert a['componentType']==5126 and 'sparse' not in a
        assert v.get('byteStride',12)==12
        return v.get('byteOffset',0)+a.get('byteOffset',0)

    def floats(index):
        a = accessors[index]
        start = offset(index)
        count = a['count']*(3 if a['type']=='VEC3' else 1)
        return array('f',buf[start:start+4*count])

    def track(values,width):
        view = len(views)
        views.append(dict(buffer=0,byteOffset=len(buf),byteLength=len(values)*4))
        buf.extend(array('f',values).tobytes())
        accessors.append(dict(bufferView=view,componentType=5126,count=len(values)//width,
                             type='SCALAR' if width==1 else 'VEC3',
                             min=[min(values[i::width]) for i in range(width)],
                             max=[max(values[i::width]) for i in range(width)]))
        return len(accessors)-1

    for curve in curves:
        clip['channels'].remove(curve)
        sampler = clip['samplers'][curve['sampler']]
        times, weights = floats(sampler['input']),floats(sampler['output'])
        node = nodes[curve['target']['node']]
        mid = node.pop('mesh')
        mesh = meshes[mid]
        primitive, = mesh['primitives']
        targets = primitive.pop('targets')
        mesh.pop('weights',None)
        mesh.pop('extras',None)
        n = len(targets)
        assert len(weights)==len(times)*n
        # Select the closest authored pose, including the unmodified rest mesh.
        selected = []
        for i in range(len(times)):
            w = weights[i*n:i*n+n]
            scores = [1-sum(w),*w]
            selected.append(scores.index(max(scores)))
        # The head follows a continuous transform as a torso kneels or
        # stands. Preserve the matching blend at every sampled contact.
        joint = node.get('extras',{}).get('articulation')
        blends = {}
        if joint:
            deltas = [floats(t['POSITION']) for t in targets]
            for i,t in enumerate(times):
                if not ((joint=='Attendant' and 18 <= t < 18.8) or
                        (joint=='Yuan_seated' and 35.8 <= t < 37.1)):
                    continue
                w = tuple(weights[i*n:i*n+n])
                if not any(0 < v < 1 for v in w):
                    continue
                if w not in blends:
                    blends[w] = n+1+len(blends)
                    mixed = array('f',(sum(a*b for a,b in zip(w,values)) for values in zip(*deltas)))
                    targets.append({'POSITION':track(mixed,3)})
                selected[i] = blends[w]
        base = floats(primitive['attributes']['POSITION'])
        for pose in sorted(set(selected)):
            if pose:
                attr = targets[pose-1]['POSITION']
                target = floats(attr)
                absolute = array('f',(x+y for x,y in zip(base,target)))
                start = offset(attr)
                buf[start:start+4*len(absolute)] = absolute.tobytes()
                accessors[attr].update(min=[min(absolute[i::3]) for i in range(3)],
                                       max=[max(absolute[i::3]) for i in range(3)])
                attrs = dict(primitive['attributes'],POSITION=attr)
                meshes.append(dict(primitives=[dict(primitive,attributes=attrs)]))
            index = len(nodes)
            node.setdefault('children',[]).append(index)
            scale = 1 if selected[0]==pose else .000001
            nodes.append(dict(name=node['name']+'pose'+str(pose),mesh=len(meshes)-1 if pose else mid,scale=[scale]*3))
            if len(set(selected))==1:
                continue
            keys, values = [0.], [scale]*3
            for i,t in enumerate(times[1:],1):
                if (selected[i]==pose)==(selected[i-1]==pose):
                    continue
                change = (t+times[i-1])*.5
                keys.extend([change-.00005,change])
                values.extend([scale]*3)
                scale = 1 if selected[i]==pose else .000001
                values.extend([scale]*3)
            keys.append(times[-1])
            values.extend([scale]*3)
            clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=index,path='scale')))
            clip['samplers'].append(dict(input=track(keys,1),output=track(values,3),interpolation='LINEAR'))

    doc['buffers'][0]['byteLength']=len(buf)
    header=json.dumps(doc,separators=(',',':')).encode()
    header+=b' '*(-len(header)%4)
    with file.open('wb') as f:
        f.write(struct.pack('<4sIII4s',b'glTF',2,28+len(header)+len(buf),len(header),b'JSON'))
        f.write(header)
        f.write(struct.pack('<I4s',len(buf),b'BIN\0'))
        f.write(buf)


if __name__=='__main__':
    for file in Path(sys.argv[1]).glob('*.glb'):
        bake(file)
