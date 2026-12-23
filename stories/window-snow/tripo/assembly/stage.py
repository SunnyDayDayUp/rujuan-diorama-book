"""Read and repack this book's self-contained glTF scenes without baking transforms.

A fresh snapshot is built per target. Meshes, materials, images, and vertex
streams are pooled by content, not by a node's display name.
"""
import copy
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
BOOK = HERE.parents[1]
LIBRARY = HERE.parent/'library'
sys.path.insert(0, str(BOOK/'edition'))
from mesh import load, glb, matrix, quat  # noqa: E402


def digest(data):
    return hashlib.sha256(data).hexdigest()


def indexed(d):
    """Identify resource-equivalent records, keeping all rendering fields."""
    return json.dumps({k:v for k,v in d.items() if k != 'name'},
                      sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def one_scene(doc):
    return doc['scenes'][doc.get('scene', 0)]['nodes']


def corners(lower, upper):
    xyz = np.array(np.meshgrid(*zip(lower,upper))).reshape(3,-1)
    return np.vstack([xyz,np.ones(8)])


def transform(v):
    return np.asarray(v).T.reshape(-1).tolist()


def part(o):
    return o.get('name', '').split('.')[0].startswith('Edit_')


class Asset:
    def __init__(self, path):
        self.path = path
        self.doc, self.bin = load(path)
        if any('uri' in d for k in ('buffers','images') for d in self.doc.get(k, [])):
            raise ValueError(f'{path}: GLB 必须内嵌材质和模型数据')
        self.nodes = self.doc['nodes']
        self.roots = one_scene(self.doc)
        self.parents = {j:i for i,o in enumerate(self.nodes) for j in o.get('children', [])}
        self.edits = {o['name']:i for i,o in enumerate(self.nodes) if part(o)}
        self.bounds = {}
        self.mesh_boxes = {}
        self.targets = {c['target']['node'] for a in self.doc.get('animations', [])
                        for c in a['channels']}

    def under(self, root):
        yield root
        for i in self.nodes[root].get('children', []):
            yield from self.under(i)

    def mesh_box(self, mesh):
        if mesh not in self.mesh_boxes:
            array = [self.doc['accessors'][p['attributes']['POSITION']]
                     for p in self.doc['meshes'][mesh]['primitives']]
            self.mesh_boxes[mesh] = corners(np.min([a['min'] for a in array],0),
                                           np.max([a['max'] for a in array],0))
        return self.mesh_boxes[mesh]

    def box(self, root=None, embedded=False):
        """Box in the editable root's local frame, ignoring nested props."""
        key = root,embedded
        if key in self.bounds:
            return self.bounds[key]
        chunks = []
        def gather(i, parent):
            n = self.nodes[i]
            if parent is None:
                m = np.eye(4)
            else:
                if root is not None and part(n) and not embedded:
                    return
                m = parent @ matrix(n)
            if 'mesh' in n:
                chunks.append((m @ self.mesh_box(n['mesh']))[:3])
            for j in n.get('children', []):
                gather(j,m)
        if root is None:
            for i in self.roots:
                gather(i,np.eye(4))
        else:
            gather(root,None)
        if not chunks:
            return None
        a = np.hstack(chunks)
        box = np.stack([a.min(1),a.max(1)])
        self.bounds[key] = box
        return box

    def view(self, index):
        v = self.doc['bufferViews'][index]
        offset = v.get('byteOffset',0)
        return memoryview(self.bin)[offset:offset+v['byteLength']]


class Pool:
    """Copy reachable geometry into a new GLB; merge byte-identical resources."""
    def __init__(self, scene):
        self.doc = {k:copy.deepcopy(v) for k,v in scene.doc.items()
                    if k in ('asset','scene','scenes','extras','cameras')}
        self.doc['asset']['generator'] = '入卷 · 一扇窗的雪 · 分件拼装'
        one_scene(self.doc).clear()
        self.bin = bytearray()
        self.doc['nodes'] = self.nodes = []
        self.cache = {}
        self.ids = {}

    def add(self, name, record):
        array = self.doc.setdefault(name, [])
        idx = len(array)
        array.append(record)
        return idx

    def node(self, parent, record):
        i = self.add('nodes',record)
        if parent is None:
            one_scene(self.doc).append(i)
        else:
            self.nodes[parent].setdefault('children',[]).append(i)
        return i

    def transfer(self, source, kind, i):
        query = (source,kind,i)
        if query in self.cache:
            return self.cache[query]
        obj = copy.deepcopy(source.doc[kind][i])
        def get(k,n):
            return self.transfer(source,k,n)
        def redirect(d, field, new):
            if field in d:
                d[field] = get(new,d[field])
        if kind == 'meshes':
            for p in obj['primitives']:
                if 'extensions' in p:
                    raise ValueError(f'{source.path} 压缩网格需要先解压')
                redirect(p, 'material', 'materials')
                redirect(p, 'indices', 'accessors')
                for attrs in [p['attributes'],*p.get('targets',[])]:
                    for k in attrs:
                        attrs[k] = get('accessors',attrs[k])
        elif kind == 'materials':
            def textures(fields):
                for key,v in fields.items():
                    if not isinstance(v,dict):
                        continue
                    if key.endswith('Texture'):
                        redirect(v,'index','textures')
                    textures(v)
            textures(obj)
        elif kind == 'textures':
            redirect(obj,'source','images')
            redirect(obj,'sampler','samplers')
            for v in obj.get('extensions',{}).values():
                redirect(v,'source','images')
        elif kind in ('images','accessors'):
            redirect(obj,'bufferView','bufferViews')
            for item in ('indices','values'):
                if 'sparse' in obj:
                    redirect(obj['sparse'][item],'bufferView','bufferViews')
        elif kind == 'bufferViews':
            data = source.view(i)
            obj.pop('byteOffset',None)
            key = kind, indexed(obj), digest(data)
            if key not in self.ids:
                obj['byteOffset'] = len(self.bin)
                self.bin += data
                self.bin += bytes(-len(self.bin)%4)
        elif kind != 'samplers':
            raise ValueError(kind)
        for tag in ('extensionsRequired','extensionsUsed'):
            for ext in source.doc.get(tag,[]):
                if ext not in self.doc.setdefault(tag,[]):
                    self.doc[tag].append(ext)
        if kind != 'bufferViews':
            key = kind,indexed(obj),obj.get('name') if kind=='materials' else None
        if key not in self.ids:
            self.ids[key] = self.add(kind,obj)
        self.cache[query] = self.ids[key]
        return self.cache[query]

    def branch(self, src, parent, name, transform_fields):
        """Keep skins attached to the specific copy, not to a shared rig."""
        container = self.node(parent,dict(name=name,**transform_fields))
        remap,skins = {},{}
        def clone(i,par):
            node = src.nodes[i]
            fresh = {k:v for k,v in node.items() if k not in ('children','camera','skin')}
            # The studio selects Edit_ anchors by name; mounted children are not anchors.
            if part(node):
                fresh['name'] = 'Part · '+node['name'][5:]
            if 'mesh' in node:
                fresh['mesh'] = self.transfer(src,'meshes',node['mesh'])
            remap[i] = j = self.node(par,fresh)
            for c in node.get('children',[]):
                clone(c,j)
        for i in src.roots:
            clone(i,container)
        for i,j in remap.items():
            if 'skin' not in src.nodes[i]:
                continue
            s = src.nodes[i]['skin']
            if s not in skins:
                skin = copy.deepcopy(src.doc['skins'][s])
                skin['joints'] = [remap[b] for b in skin['joints']]
                if 'skeleton' in skin:
                    skin['skeleton'] = remap[skin['skeleton']]
                if 'inverseBindMatrices' in skin:
                    skin['inverseBindMatrices'] = self.transfer(src,'accessors',skin['inverseBindMatrices'])
                skins[s] = self.add('skins',skin)
            self.nodes[j]['skin'] = skins[s]
        return container

    def retain_animation(self, src, mapping):
        for anim in src.doc.get('animations',[]):
            out = copy.deepcopy(anim)
            for channel in out['channels']:
                target = channel['target']
                target['node'] = mapping[target['node']]
            for s in out['samplers']:
                for key in ('input','output'):
                    s[key] = self.transfer(src,'accessors',s[key])
            self.add('animations',out)

    def export(self):
        # Pose corrections allocate new geometry per actor. Reuse the same
        # content pool to discard the unused bind pose and its streams, without
        # renumbering nodes (joint, animation, camera and editor references).
        used = {n['mesh'] for n in self.nodes if 'mesh' in n}
        if len(used) == len(self.doc.get('meshes',[])):
            return glb(self.doc,self.bin)
        src = object.__new__(Asset)
        src.doc,src.bin = self.doc,self.bin
        out = Pool(src)
        out.doc['scenes'] = copy.deepcopy(self.doc['scenes'])
        for node in self.nodes:
            n = node.copy()
            if 'mesh' in n:
                n['mesh'] = out.transfer(src,'meshes',n['mesh'])
            out.nodes.append(n)
        for skin in self.doc.get('skins',[]):
            data = skin.copy()
            if 'inverseBindMatrices' in data:
                data['inverseBindMatrices'] = out.transfer(src,'accessors',data['inverseBindMatrices'])
            out.add('skins',data)
        out.retain_animation(src,range(len(self.nodes)))
        return glb(out.doc,out.bin)
