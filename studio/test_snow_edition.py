"""Validate staged assets without mutating any editorial decisions."""
import hashlib
import json
import math
import struct
import unittest

import server


def model(path):
    raw=path.read_bytes()
    magic,version,total,length,chunk=struct.unpack_from('<4s4I',raw)
    assert (magic,version,total,chunk)==(b'glTF',2,len(raw),0x4e4f534a)
    if path.parent.name=='media':
        assert hashlib.sha256(raw).hexdigest()==path.stem
    meta=json.loads(raw[20:20+length])
    offset=28+length
    assert meta['buffers'][0]['byteLength']==len(raw)-offset
    return meta,memoryview(raw)[offset:]


def data(meta,buf,i):
    a=meta['accessors'][i]
    v=meta['bufferViews'][a['bufferView']]
    n={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
    return list(struct.iter_unpack('<'+'f'*n,buf[v['byteOffset']:v['byteOffset']+v['byteLength']]))


class SnowEdition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=server.STORIES/'window-snow'
        cls.index=json.loads((cls.root/'edition.json').read_text())
        cls.book=json.loads((cls.root/'book.json').read_text())
        cls.slots={v['slot']:v for v in cls.index['items']}

    def test_structure(self):
        self.assertEqual(len(self.slots),12)
        self.assertEqual(set(self.index['candidates']),set(server.slots(self.book)))
        total=0
        scenes=set()
        for i,page in enumerate(self.book['pages'],1):
            slot=page['id']+'-mini'
            v=self.slots[slot]
            self.assertEqual((v['page'],v['seconds']),(i,page['seconds']))
            total+=v['seconds']
            t=0
            for c in v['cuts']:
                self.assertEqual(c['start'],t)
                self.assertGreater(c['end'],t)
                t=c['end']
                scenes.add(c['number'])
            self.assertEqual(t,v['seconds'])
        self.assertEqual(total,403)
        self.assertEqual(scenes|{self.slots['tree-extra']['cuts'][0]['number']},set(range(40,67)))
        self.assertEqual([c['number'] for c in self.slots['post-mini']['cuts']],[45,46,53,47,53])
        self.assertEqual(self.slots['cloud-pano']['cuts'],self.slots['cloud-mini']['cuts'])
        for slot,a in self.index['candidates'].items():
            self.assertFalse(a['approved'])
            self.assertEqual(a['model'],self.slots[slot]['model'])
            self.assertTrue((self.root/a['image']).is_file())
        for part in ['back','spine','cover']:
            file=self.root/self.slots[part]['model']
            g,_=model(file)
            self.assertEqual(file.read_bytes(),(self.root/'reader'/(part+'.glb')).read_bytes())
            if part=='cover':
                a=g['animations'][0]['samplers'][0]
                self.assertEqual(g['accessors'][a['input']]['max'],[10])

    def test_clip_contents(self):
        for slot,entry in self.slots.items():
            if not entry['cuts']:continue
            g,b=model(self.root/entry['model'])
            self.assertEqual(g['extras']['cuts'],entry['cuts'])
            self.assertEqual([a['name'] for a in g['animations']],['Scene'])
            clip=g['animations'][0]
            self.assertTrue(all('uri' not in a for a in g['buffers']+g.get('images',[])))
            duration=0
            channels={}
            moving=set()
            for c in clip['channels']:
                obj=g['nodes'][c['target']['node']]
                name=obj['name'];prop=c['target']['path']
                sample=clip['samplers'][c['sampler']]
                times=[p[0] for p in data(g,b,sample['input'])]
                vals=data(g,b,sample['output'])
                self.assertEqual(len(times),len(vals))
                self.assertTrue(all(a<z for a,z in zip(times,times[1:])))
                self.assertTrue(all(math.isfinite(x) for v in vals for x in v))
                self.assertNotIn((name,prop),channels)
                channels[name,prop]=dict(zip(times,vals))
                if 'shot' in obj.get('extras',{}):moving.add(obj['extras']['shot'])
                duration=max(duration,max(times))
            self.assertEqual(duration,entry['seconds'])
            self.assertEqual(moving,{c['number'] for c in entry['cuts']})
            for c in entry['cuts']:
                t=(c['start']+c['end'])/2
                active=[name for (name,prop),track in channels.items() if name.startswith('Cut_') and prop=='scale'
                        and track[max(k for k in track if k<=t)][1]>.98]
                self.assertEqual(active,['Cut_'+str(c['number'])])
            if slot=='roof-mini':
                self.assertFalse(any(key in ('S40_pen','S40_Edit_Pen','S40_Hand_write_R') for key,prop in channels))
                for key in ['S40_pal_lean','S40_child_head','S40_pal_lean_whisper']:
                    turns=channels[key,'rotation']
                    self.assertLess(math.dist(turns[2],turns[6]),1e-7)
            if slot.startswith('cloud-'):
                dress=entry['cuts'][-2]
                self.assertEqual(len(dress['wardrobe']),8)
                self.assertIn('白色假发',dress['wardrobe'])
                for key in ['coat','pants','boots','wig','glasses','hat','beard','gloves']:
                    a=channels['S66_visitor_Wear_'+key,'scale']
                    b0=channels['S66_rack_'+key,'scale']
                    self.assertLess(a[95][0],.01)
                    self.assertAlmostEqual(a[105][0],1)
                    self.assertLess(b0[105][0],.01)

    def test_classroom_models(self):
        page=self.slots['roof-mini']
        room=page['classroom']
        index=json.loads((self.root/'spread-assets.json').read_text())['items']
        self.assertEqual(room['model'],index['p01a']['model'])
        self.assertEqual((room['frameRate'],room['frameCount'],room['lens']),(12,48,56))
        self.assertEqual((room['rows'],room['columns'],len(room['plates'])),(2,3,8))
        for path in room['plates']:
            target=self.root/path
            raw=target.read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),target.stem)
            self.assertEqual(raw[8:12],b'WEBP')
        g,b=model(self.root/room['model'])
        nodes={n['name']:n for n in g['nodes']}
        for obj in ('Table','Seat'):
            meshes=[n['mesh'] for k,n in nodes.items() if k.startswith('Edit_'+obj+'_')]
            self.assertEqual(len(meshes),16)
            self.assertEqual(len(set(meshes)),1)
            prim=g['meshes'][meshes[0]]['primitives'][0]
            dye=g['accessors'][prim['attributes']['COLOR_0']]
            view=g['bufferViews'][dye['bufferView']]
            offset=view.get('byteOffset',0)
            self.assertGreater(len(set(b[offset:offset+view['byteLength']])),6)
        for node in nodes.values():
            for i in node.get('children',[]):
                child=g['nodes'][i]['name']
                if child.startswith('Book '):self.assertTrue(node['name'].startswith('Edit_Table_'))
                if child.startswith('Bag '):self.assertTrue(node['name'].startswith('Edit_Seat_'))
        clip=g['animations'][0]
        self.assertEqual((clip['name'],len(clip['channels'])),('Whisper',20))
        native={}
        for channel in clip['channels']:
            target=channel['target']
            name=g['nodes'][target['node']]['name']
            self.assertNotIn(name,('Edit_Pen','Hand_rest_L','Hand_rest_L.001','Hand_write_R','Edit_Exercise'))
            sample=clip['samplers'][channel['sampler']]
            poses=data(g,b,sample['output'])
            self.assertEqual(len(poses),49)
            self.assertEqual(poses[0],poses[-1])
            self.assertGreater(len(set(poses)),1)
            native[name,target['path']]=poses
        self.assertEqual(len({k for k,p in native}),13)
        # On the page the same 48 poses start at t=2, loop once at t=6.
        small,buf=model(self.root/page['model'])
        take=small['animations'][0]
        matched=set()
        for channel in take['channels']:
            target=channel['target']
            puppet=small['nodes'][target['node']].get('extras',{}).get('puppet')
            if not puppet:continue
            key=puppet,target['path']
            sample=take['samplers'][channel['sampler']]
            self.assertEqual(data(small,buf,sample['output'])[24:73],native[key])
            matched.add(key)
        self.assertEqual(matched,set(native))

    def test_pending_assembly_is_not_approval(self):
        # Synthetic draft, never modify the author’s copy.
        b=dict(approved=False,style='felt',pages=[],samples={'ref-felt':{'image':'test'}},
               assets={'roof-mini':dict(approved=False,model='a',editionCandidate='a')})
        server.update(b,'direction',dict(key='ref-felt',image='test',brief='felt'))
        self.assertEqual(b['assets']['roof-mini']['model'],'a')
        self.assertFalse(b['assets']['roof-mini']['approved'])
        server.update(b,'direction',dict(key='ref-felt',image='test',brief='paper'))
        self.assertNotIn('model',b['assets']['roof-mini'])

