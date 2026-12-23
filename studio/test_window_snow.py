"""Offline checks for the script-04 screening version, independent of editorial approvals."""
import hashlib
import json
import struct
from pathlib import Path
import unittest
import wave

import server


class WindowSnow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = server.ROOT.parent / 'stories/window-snow'
        cls.data = json.loads((cls.root / 'screening.json').read_text())
        cls.shots = cls.data['shots']

    def test_spreads_and_voice(self):
        self.assertEqual([s['spread'] for s in self.shots], [0,1,2,3,4,5,5,5,5,6,6,6,7,8])
        self.assertEqual(sum(s['seconds'] for s in self.shots), 450)
        lines = self.data['lines']
        self.assertCountEqual([k for s in self.shots for k in s['voice']], list(lines))
        self.assertEqual(self.shots[12]['voice'], ['41','42','43','44','45'])
        self.assertEqual(lines['45'][:2], ['成人','收到了。'])
        self.assertEqual(lines['18A'][0], lines['45'][0])
        for key, (_, text, seconds) in lines.items():
            self.assertTrue(text.strip())
            with wave.open(str(self.root/'voice'/f'{key}.wav')) as wav:
                self.assertAlmostEqual(wav.getnframes()/wav.getframerate(), seconds, delta=.002)
                self.assertGreater(wav.getnframes(), 5000)

    def test_visual_assets(self):
        def fetch(path):
            self.assertRegex(path, server.MEDIA)
            data = (self.root / path).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), (self.root/path).stem)
            return data
        for s in self.shots:
            self.assertNotEqual(s['art'], s['still'])
            self.assertTrue(fetch(s['art']).startswith(b'\xff\xd8'))
            self.assertTrue(fetch(s['still']).startswith(b'\xff\xd8'))
            raw = fetch(s['model'])
            magic, version, size, count = struct.unpack_from('<4sIII', raw)
            self.assertEqual((magic, version, size), (b'glTF', 2, len(raw)))
            meta = json.loads(raw[20:20+count])
            self.assertTrue(meta['meshes'] and meta['cameras'])
            self.assertFalse(any('uri' in v for v in meta['buffers']))
        self.assertEqual(len(self.data['extra']['stool']), 7)
        for value in self.data['extra'].values():
            for path in value if isinstance(value, list) else [value]:
                self.assertTrue(fetch(path))


    def test_receiving_dressing_and_editable_parts(self):
        cuts = self.data['cutaways']
        self.assertEqual({v['code'] for v in cuts.values()}, {'S03A', 'S07B'})
        self.assertEqual(cuts['receive']['spread'], 3)
        self.assertEqual(cuts['dress']['spread'], 5)
        layers = {'hat', 'glasses', 'beard', 'gloves', 'wig', 'coat', 'pants', 'boots'}

        def nodes(shot):
            raw = (self.root / shot['model']).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), Path(shot['model']).stem)
            n, = struct.unpack_from('<I', raw, 12)
            return {o['name'] for o in json.loads(raw[20:20+n])['nodes'] if 'name' in o}

        for shot in self.shots[:13]:
            self.assertTrue(any(name.startswith('Edit_') for name in nodes(shot)), shot['title'])
        for shot in cuts.values():
            self.assertTrue({'Wear_'+k for k in layers} <= nodes(shot))
            self.assertIn('Edit_Visitor', nodes(shot))
        self.assertTrue({'Edit_Snow', 'Edit_Child'} <= nodes(cuts['receive']))
        self.assertTrue({'Edit_Rack_'+k for k in layers} <= nodes(cuts['dress']))
        self.assertTrue({'Base_'+k for k in ('coat', 'pants', 'gloves', 'boots', 'wig', 'beard')} <= nodes(cuts['dress']))
        self.assertNotIn('Base_wig',nodes(cuts['receive']))
        self.assertIn('白色假发',cuts['dress']['scene'])
        for path in [cuts['receive']['still'], self.data['extra']['openHand'],
                     cuts['dress']['still'], cuts['dress']['before']]:
            raw = (self.root / path).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), Path(path).stem)
            self.assertTrue(raw.startswith(b'\xff\xd8'))

    def test_wig_and_hat_switch_separately(self):
        shot = self.data['cutaways']['dress']
        raw = (self.root / shot['model']).read_bytes()
        size, = struct.unpack_from('<I', raw, 12)
        nodes = json.loads(raw[20:20+size])['nodes']
        names = {o.get('name'):i for i,o in enumerate(nodes)}

        def descendants(i):
            yield i
            for child in nodes[i].get('children', []):
                yield from descendants(child)

        visitor = set(descendants(names['Edit_Visitor']))
        groups = {key:set(descendants(names[key])) for key in
                  ('Wear_wig','Base_wig','Wear_hat','Wear_beard','Edit_Rack_wig')}
        for key, contents in groups.items():
            if key.startswith('Edit_Rack_'):
                self.assertTrue(contents.isdisjoint(visitor))
            else:
                self.assertTrue(contents < visitor)
            for other, parts in groups.items():
                if other != key:
                    self.assertTrue(contents.isdisjoint(parts))
        natural = {i for name, i in names.items() if name and name.split('.')[0] in ('Torn fringe', 'Nape', 'Wool foundation', 'Crown locks', 'Soft fringe')}
        self.assertTrue(natural)
        self.assertTrue(natural < groups['Base_wig'])
        for key in ('Wear_wig','Edit_Rack_wig'):
            self.assertEqual(sum(nodes[i].get('name','').startswith('Rolled white curls')
                                 for i in groups[key]),16)

    def test_reflection_is_behind_glass(self):
        shot = self.data['cutaways']['dress']
        raw = (self.root / shot['model']).read_bytes()
        size, = struct.unpack_from('<I', raw, 12)
        model = json.loads(raw[20:20+size])
        nodes = {node.get('name'): node for node in model['nodes']}
        visitor = nodes['Edit_Visitor']
        self.assertLess(visitor['scale'][0]*visitor['scale'][1]*visitor['scale'][2], 0)
        self.assertIn('Reflected workshop', nodes)
        glass = model['meshes'][nodes['Silver glass']['mesh']]['primitives'][0]
        material = model['materials'][glass['material']]
        self.assertEqual(material['alphaMode'], 'BLEND')
        self.assertTrue(0 < material['pbrMetallicRoughness']['baseColorFactor'][3] < .2)
        plane = model['accessors'][glass['attributes']['POSITION']]['min'][2]
        self.assertLess(visitor['translation'][2], plane)
        self.assertLess(plane, shot['eye'][2])
        self.assertEqual((self.root / shot['art']).read_bytes(), (self.root / 'art/S07B-mirror.png').read_bytes())

    def test_wardrobe_and_cast_keep_pile(self):
        items = json.loads((self.root/'studio-assets.json').read_text())
        figures = [entry for entry in items.values() if entry['kind']=='person']
        for entry in figures + list(self.data['cutaways'].values()):
            raw = (self.root/entry['model']).read_bytes()
            size, = struct.unpack_from('<I', raw, 12)
            data = json.loads(raw[20:20+size])
            names = {m['name']:m for m in data['materials']}
            self.assertIn('normalTexture',names['Little / honey'])
            self.assertTrue(any(n.startswith('Tufts / ') for n in names))
            images = {image['name'] for image in data['images']}
            self.assertIn('wool_boucle_nor_gl_1k',images)
            if 'Little / snow hair' in names:
                self.assertIn('polar_fleece_nor_gl_1k',images)
        for key in ('honey','cloth','cocoa','flannel','wool'):
            folder = self.root.parents[1]/'shared-assets/items'/('felt-'+key)
            item = json.loads((folder/'item.json').read_text())
            self.assertIn('CC0',item['credit'])
            self.assertTrue((folder/item['files'][0]).is_file())

    def test_felt_sets_and_individual_props(self):
        # Check the selected subtree, not a sibling prop elsewhere in the file.
        models = {}
        for shot in self.shots + list(self.data['cutaways'].values()):
            with (self.root/shot['model']).open('rb') as glb:
                glb.seek(12)
                n, = struct.unpack('<I', glb.read(4))
                self.assertEqual(glb.read(4), b'JSON')
                doc = models[shot['model']] = json.loads(glb.read(n))
            mats = doc['materials']
            piles = [m for m in mats if m['name'].startswith('Nap / ')]
            if shot['spread'] == 8:
                self.assertFalse(piles)
                continue
            self.assertTrue(piles, shot['title'])
            self.assertIn('wool_boucle_nor_gl_1k', [i['name'] for i in doc['images']])
            self.assertTrue(all('bufferView' in image for image in doc['images']))
            for m in mats:
                if m['name'].startswith(('!', '@', 'Silver glass')) or m['name']=='e3a24e':
                    self.assertNotIn('normalTexture',m)
            for mesh in doc['meshes']:
                for p in mesh['primitives']:
                    if 'normalTexture' in mats[p['material']]:
                        self.assertIn('TEXCOORD_0',p['attributes'])

        def surfaces(doc,node):
            if 'mesh' in node:
                for part in doc['meshes'][node['mesh']]['primitives']:
                    yield doc['materials'][part['material']]
            for child in node.get('children',[]):
                yield from surfaces(doc,doc['nodes'][child])

        assets = json.loads((self.root/'studio-assets.json').read_text())
        props = [v for v in assets.values() if v['kind']=='prop']
        self.assertEqual(len(props),38)
        self.assertEqual(assets['prop-snow']['model'], self.shots[7]['model'])
        for prop in props:
            doc = models[prop['model']]
            node = next(n for n in doc['nodes'] if n.get('name')==prop['node'])
            self.assertTrue(any('normalTexture' in m for m in surfaces(doc,node)),prop['title'])

    def test_santa_belt_and_mother_hands(self):
        assets = json.loads((self.root/'studio-assets.json').read_text())

        def model(entry):
            with (self.root/entry['model']).open('rb') as glb:
                glb.seek(12)
                size, = struct.unpack('<I', glb.read(4))
                self.assertEqual(glb.read(4), b'JSON')
                return json.loads(glb.read(size))

        for entry, count in [(assets['santa'], 1), (self.data['cutaways']['receive'], 1),
                             (self.data['cutaways']['dress'], 2)]:
            doc = model(entry)
            belts = [i for i, node in enumerate(doc['nodes']) if node['name'].startswith('Waist belt')]
            self.assertEqual(len(belts), count)
            for idx in belts:
                belt = doc['nodes'][idx]
                # Both the worn and the displayed strap must clear the jacket
                # at the back (negative glTF Z), as well as at the buckle.
                parent, = [n for n in doc['nodes'] if idx in n.get('children', [])]
                jacket, = [doc['nodes'][i] for i in parent['children']
                           if doc['nodes'][i]['name'].startswith('Lined jacket')]

                def extent(node, limit):
                    prim, = doc['meshes'][node['mesh']]['primitives']
                    bounds = doc['accessors'][prim['attributes']['POSITION']]
                    return bounds[limit][2] + node.get('translation', [0, 0, 0])[2]

                self.assertLess(extent(belt, 'min'), extent(jacket, 'min') - .01)
                self.assertGreater(extent(belt, 'max'), extent(jacket, 'max') + .01)

        for entry, poses in [(assets['mother'], ('relaxed R', 'relaxed L')),
                             (self.shots[3], ('support R', 'steady L'))]:
            doc = model(entry)
            nodes = {n['name']: n for n in doc['nodes']}
            for hand, pose in zip(('Mother hand -1', 'Mother hand 1'), poses):
                mesh = doc['meshes'][nodes[hand]['mesh']]
                self.assertTrue(mesh['name'].endswith(pose))
                part, = mesh['primitives']
                self.assertIn('TEXCOORD_0', part['attributes'])
                self.assertEqual(doc['materials'][part['material']]['name'], 'Little / honey')

    def test_layered_wool_hair_in_portraits_and_scenes(self):
        assets = json.loads((self.root/'studio-assets.json').read_text())
        cases = [(self.shots[i], ['Little one']) for i in (1, 2, 9, 10, 11)]
        cases += [(self.shots[3], ['Little one', 'Mother']),
                  (self.data['cutaways']['receive'], ['Little one']),
                  (self.data['cutaways']['dress'], ['Base_wig']),
                  (assets['child'], ['Little one']), (assets['adult'], ['Snowmaker']),
                  (assets['mother'], ['Mother'])]
        for entry, heads in cases:
            with self.subTest(title=entry['title']):
                with (self.root/entry['model']).open('rb') as glb:
                    glb.seek(12)
                    size, = struct.unpack('<I', glb.read(4))
                    self.assertEqual(glb.read(4), b'JSON')
                    doc = json.loads(glb.read(size))
                nodes = {node.get('name', ''): node for node in doc['nodes']}
                self.assertFalse(any(name.startswith(('Felted cap', 'Temple and nape lining')) for name in nodes))
                self.assertNotIn('Little / shadow', [m['name'] for m in doc['materials']])

                def children(node):
                    return {doc['nodes'][i]['name']: doc['nodes'][i] for i in node.get('children', [])}

                def bottom(node, material=None):
                    mesh, = doc['meshes'][node['mesh']]['primitives']
                    surface = doc['materials'][mesh['material']]
                    if material:
                        self.assertEqual(surface['name'], material)
                    self.assertIn('normalTexture', surface)
                    self.assertIn('TEXCOORD_0', mesh['attributes'])
                    return doc['accessors'][mesh['attributes']['POSITION']]['min'][1]

                for head in heads:
                    # These exact keys are also used for saved per-person edits
                    # in the two-person shot and for the visitor without his wig.
                    suffix = ' - Mother' if head == 'Mother' else ''
                    parts = children(nodes[head])
                    base = bottom(parts['Wool foundation' + suffix], 'Little / chestnut')
                    rear = children(parts['Crown locks' + suffix])
                    fringe = children(parts['Soft fringe' + suffix])
                    self.assertTrue(all(name.startswith('Torn fringe') for name in fringe))
                    self.assertTrue(all(name.startswith('Nape') for name in rear))
                    self.assertEqual(len(fringe), 10 if head == 'Little one' else 9)
                    self.assertEqual(len(rear), 9)
                    # Head-local glTF Y is upright. Keep the tips clear of the
                    # eyebrows and leave a visible band of short wool at the nape.
                    self.assertGreater(min(map(bottom, fringe.values())), .04)
                    exposed = min(map(bottom, rear.values())) - base
                    lo, hi = {'Little one': (.10, .24), 'Mother': (.06, .20)}.get(head, (.44, .66))
                    self.assertGreater(exposed, lo)
                    self.assertLess(exposed, hi)

    def test_felt_child_surfaces(self):
        portrait = self.root / self.data['extra']['portrait']
        self.assertTrue(portrait.read_bytes().startswith(b'\xff\xd8'))
        child_shots = [self.shots[i] for i in (1, 2, 3, 9, 10, 11)]
        child_shots.append(self.data['cutaways']['receive'])
        for shot in child_shots:
            raw = (self.root / shot['model']).read_bytes()
            n, = struct.unpack_from('<I', raw, 12)
            d = json.loads(raw[20:20+n])
            self.assertTrue(all('bufferView' in i for i in d['images']))
            self.assertIn('Blue check cotton', [i['name'] for i in d['images']])
            names = {m['name']: m for m in d['materials']}
            self.assertIn('baseColorTexture', names['Little / cloth']['pbrMetallicRoughness'])
            for key in ('cloth', 'umber', 'cocoa'):
                surface = names['Little / '+key]
                self.assertIn('normalTexture', surface)
                sheen = surface.get('extensions', {}).get('KHR_materials_sheen', {})
                self.assertLess(max(sheen.get('sheenColorFactor', [0])), .25)
            for mesh in d['meshes']:
                for primitive in mesh['primitives']:
                    if 'normalTexture' in d['materials'][primitive['material']]:
                        self.assertIn('TEXCOORD_0', primitive['attributes'])
            node_names = {node.get('name','') for node in d['nodes']}
            portraits=[n for n in d['nodes'] if n.get('name') in ('Little one','Mother','Snowmaker')]
            self.assertIn('Little one',node_names)
            for head in portraits:
                ears=[i for i in head.get('children',[]) if d['nodes'][i]['name'].startswith('Pinched ear')]
                self.assertEqual(len(ears),2,head['name'])
            self.assertFalse(any(name.startswith('Inner ear') for name in node_names))
            hand_names = {name for name in node_names if name.startswith('Hand_')}
            self.assertEqual(len(hand_names), 2)
            self.assertEqual({name[-1] for name in hand_names}, {'L','R'})
            if shot == self.shots[2]:
                self.assertIn('Hand_write_R', hand_names)
            if shot == self.shots[10]:
                self.assertIn('Hand_receive_R', hand_names)
            if shot == self.shots[11]:
                self.assertEqual(hand_names, {'Hand_hold_R', 'Hand_hold_L'})
            if shot == self.data['cutaways']['receive']:
                self.assertIn('Hand_receive_L', hand_names)
            for feature in ('Patted rose', 'Hand rolled brow', 'Torn fringe', 'Turned cuff'):
                self.assertTrue(any(node.get('name', '').startswith(feature) for node in d['nodes']), feature)

