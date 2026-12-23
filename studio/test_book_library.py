"""Regression checks on the authoring desk, without writing into anyone's books."""
import hashlib
import json
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
from collections import Counter

import book_library as library
import server
import visual_library

SNOW = Path(__file__).resolve().parents[1]/'stories/window-snow'


class LibraryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.snow = self.path/'window-snow'
        self.snow.mkdir()
        for name in ('studio-assets.json','screening.json','book.json'):
            shutil.copyfile(SNOW/name,self.snow/name)
        self.book = json.loads((self.snow/'book.json').read_text())

    def catalog(self, change=None, version=None):
        return library.catalog(self.snow, self.book, server.digest, change, version)

    def test_trial_without_spreads(self):
        items = library.originals(self.snow, self.book)
        self.assertEqual(Counter(x['kind'] for x in items.values()),dict(person=4,scene=16,prop=38))

    def test_complete_desk(self):
        shutil.copyfile(SNOW/'spread-assets.json',self.snow/'spread-assets.json')
        items = library.originals(self.snow, self.book)
        self.assertEqual(Counter(x['kind'] for x in items.values()),dict(person=8,scene=43,prop=78))
        files,models = set(),{}
        for key,record in items.items():
            self.assertNotEqual(record['art'],record['image'])
            if record['kind']=='prop':
                if key=='prop-rack_wig':
                    self.assertEqual(record['node'],'Edit_Rack_wig')
                    self.assertEqual(record['refs'],['s07b','p05b4'])
                else:
                    x,y,w,h,width,height=record['frame']
                    self.assertTrue(0<=x<x+w<=width and 0<=y<y+h<=height)
            else:
                n = record.get('source') or {'s03a':23,'s07b':24}.get(key)
                if n is None:
                    n=int(key[1:])
                self.assertTrue((SNOW/'source'/f'{n:02}.blend').is_file(),key)
            for ref in record.get('refs',[]):
                self.assertEqual(items[ref]['kind'],'scene')
            files.update(record.get(k) for k in ('image','model','art') if record.get(k))
            files.update(v['image'] for v in record.get('variants',[]))
        for filename in files:
            path=SNOW/filename
            raw=path.read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),path.stem)
            if path.suffix=='.glb':
                magic,version,length,count=struct.unpack_from('<4sIII',raw)
                self.assertEqual((magic,version,length),(b'glTF',2,len(raw)))
                model=json.loads(raw[20:20+count])
                self.assertTrue(model['meshes'])
                models[filename]={o.get('name') for o in model['nodes']}
        for key,record in items.items():
            for ref in record.get('refs',[]):
                target=record.get('targets',{}).get(ref,record.get('node'))
                for node in target if isinstance(target,list) else [target]:
                    self.assertIn(node,models[items[ref]['model']],(key,ref))
            if record['kind']=='prop':
                self.assertIn(record['node'],models[record['model']])
                if record.get('spreadAsset'):
                    self.assertEqual(record['model'],items[record['refs'][0]]['model'])
        before=models[items['p05b4']['model']]
        after=models[items['p05b5']['model']]
        outfit={'hat','wig','glasses','beard','coat','pants','gloves','boots'}
        self.assertEqual({n[10:] for n in before if n and n.startswith('Edit_Rack_')},outfit)
        self.assertTrue({'Base_coat','Wool foundation'}<=before)
        self.assertFalse(any(n and n.startswith('Edit_Rack_') for n in after))
        self.assertTrue({'Wear_'+piece for piece in outfit}<=after)
        self.assertTrue({'Edit_StarGlove','Raised mitten','Reader wrist','Reflected wrist'}<=after)
        self.assertIn('Base_coat',models[items['adult']['model']])
        self.assertNotIn('Wear_coat',models[items['adult']['model']])
        self.assertIn('Wear_coat',models[items['santa']['model']])
        self.assertIn('Wear_wig',models[items['santa']['model']])
        self.assertNotIn('Wear_wig',models[items['adult']['model']])

    def test_felt_models_in_their_scenes(self):
        shutil.copyfile(SNOW/'spread-assets.json',self.snow/'spread-assets.json')
        items=library.originals(self.snow,self.book)
        def model(key):
            with (SNOW/items[key]['model']).open('rb') as stream:
                stream.seek(12)
                size,kind=struct.unpack('<I4s',stream.read(8))
                self.assertEqual(kind,b'JSON')
                return json.loads(stream.read(size))
        def parts(scene):
            return {ob.get('name') for ob in scene['nodes']}
        for key in ('deskmate','p01a','p01b'):
            self.assertTrue({'Fitted short hair','Cropped curls'}<=parts(model(key)),key)
        self.assertTrue({'Bent sleeve','Hand_steady_R','Hand_rest_L'}<=parts(model('p01a')))
        sky=model('p05a')
        for scene in (model('reindeer'),sky):
            self.assertTrue({'Velvet antler','Fleece muzzle','White fleece bib','Harness','Listening'}<=parts(scene))
            self.assertEqual(sum(ob.get('name','').split('.')[0]=='Hoof' for ob in scene['nodes']),4)
        self.assertIn('Edit_WhiteCurls',parts(model('courier')))
        self.assertTrue({'Edit_WhiteCurls','Edit_WhiteCurls.001','Edit_WhiteCurls.002'}<=parts(sky))
        polar=next(m for m in sky['meshes'] if m['name']=='Polar sky')['primitives'][0]
        self.assertIn('COLOR_0',polar['attributes'])
        self.assertFalse(any(sky['materials'][polar['material']].get('emissiveFactor',[])))
        for key,required in {
            'p05b2':{'Edit_Cloud','Edit_Wind','Edit_Fire','Edit_Paper','Edit_Plate.002'},
            'p05b3':{'Edit_Hand','Edit_Hand.001','Edit_Skylight'},
            'p06b2':{'Edit_Stool','Edit_Eraser','Edit_Mist'},
            'p06c1':{'Edit_Snow','Edit_Child','Edit_Visitor'},
            'p07d':{'Edit_Fir','Edit_TreeBase','Edit_Adult','Edit_Flurry'},
        }.items():
            self.assertFalse(required-parts(model(key)),key)

    def test_spread_sources_and_packed_materials(self):
        index=json.loads((SNOW/'spread-assets.json').read_text())['items']
        scenes=[entry for entry in index.values() if entry['kind']=='scene']
        self.assertEqual({s['source'] for s in scenes},set(range(40,67)))
        self.assertEqual(len({s['model'] for s in scenes}),27)
        for shot,material in [('p01a','73452c'),('p03c','942624'),('p05b1','754e3c'),
                              ('p03a','@ffeec9'),('p06b1','@f3d6ab'),('p06b2','@ffefdb')]:
            with self.subTest(shot=shot):
                with (SNOW/index[shot]['model']).open('rb') as f:
                    f.seek(12)
                    size,kind=struct.unpack('<I4s',f.read(8))
                    self.assertEqual(kind,b'JSON')
                    model=json.loads(f.read(size))
                m=next(m for m in model['materials'] if m['name']==material)
                maps=[m['pbrMetallicRoughness']['baseColorTexture']]
                if material.startswith('@'):
                    self.assertEqual(m['alphaMode'],'BLEND')
                    self.assertNotIn('KHR_materials_transmission',m.get('extensions',{}))
                else:
                    maps.append(m['normalTexture'])
                for texture in maps:
                    image=model['textures'][texture['index']]['source']
                    self.assertIn('bufferView',model['images'][image])

    def test_school_and_revision_scope(self):
        shutil.copyfile(SNOW/'spread-assets.json',self.snow/'spread-assets.json')
        items=library.originals(self.snow,self.book)
        self.assertEqual(items['deskmate']['targets']['p01a'],'Edit_Deskmate')
        self.assertEqual(items['p01a']['source'],40)
        for key in ('child','deskmate','prop-desk','prop-chair','prop-pen','prop-exercise','prop-crayons','prop-pencilcase'):
            self.assertIn('p01a',items[key]['refs'])
        self.assertEqual(items['p01b']['eye'],items['p06a']['eye'])
        self.assertNotIn('p03b',items['santa']['refs'])
        self.assertIn('p06c1',items['santa']['refs'])
        self.assertIn('frame',items['deskmate'])
        previous=items['p01a']['model']
        self.book['samples']['ref-snowart01a']['image']=items['p01b']['art']
        changed=library.originals(self.snow,self.book)
        for key in ['p01a','deskmate','prop-chair']:
            self.assertEqual(changed[key]['art'],items['p01b']['art'])
            self.assertNotIn('frame',changed[key])
        self.assertEqual(changed['p01a']['model'],previous)
        self.assertEqual(changed['s01'],items['s01'])
        self.assertEqual(changed['s03a']['code'],changed['p03a']['code'])
        self.assertNotEqual(changed['s03a']['model'],changed['p03a']['model'])

    def test_classroom_edit_restore(self):
        shutil.copyfile(SNOW/'spread-assets.json',self.snow/'spread-assets.json')
        original=self.catalog()
        pos={'Edit_PencilCase':[.11,.24,0,0,0,0,1]}
        edit=dict(id='p01a',item=dict(title='教室',kind='scene',transforms=pos))
        current=self.catalog(edit,original['version'])
        saved=next(x for x in self.catalog()['items'] if x['id']=='p01a')
        self.assertEqual(saved['transforms'],pos)
        self.assertEqual(self.book,json.loads((self.snow/'book.json').read_text()))
        restored=self.catalog(dict(id='p01a',reset=True),current['version'])
        self.assertEqual(restored,original)

    def test_live_preview_and_restore(self):
        version=self.catalog()['version']
        shot=library.screening(self.snow)
        edit=dict(id='santa',item=dict(title='试色',kind='person',colors={'Little / flannel':'#237722'},
                                       transforms={'Wear_hat':[.12,0,0,0,0,0,1]}))
        current=self.catalog(edit,version)
        self.assertNotEqual(version,current['version'])
        self.assertIsNone(self.catalog(edit,version))
        data=library.screening(self.snow)
        for value in data['cutaways'].values():
            self.assertEqual(value['styles'][0]['node'],'Edit_Visitor')
            self.assertEqual(value['styles'][0]['colors'],edit['item']['colors'])
        self.assertFalse(any(x['styles'] for x in data['shots']))
        self.assertEqual(self.book,json.loads((self.snow/'book.json').read_text()))
        self.catalog(dict(id='santa',reset=True),current['version'])
        self.assertEqual(library.screening(self.snow),shot)

    def test_imported_model_has_own_scope(self):
        glb=library.originals(self.snow,self.book)['child']['model']
        (self.snow/'media').mkdir()
        shutil.copyfile(SNOW/glb,self.snow/glb)
        item=dict(kind='prop',title='代用模型',model=glb,colors={'red':'#fefefe'})
        catalog=self.catalog(dict(id='prop-book',item=item),self.catalog()['version'])
        record=next(x for x in catalog['items'] if x['id']=='prop-book')
        self.assertNotIn('node',record)
        self.assertTrue(record['replaced'])
        self.assertFalse(any(x['styles'] for x in library.screening(self.snow)['shots']))

    def test_isolated_books_and_legacy_settings(self):
        other=self.path/'second'
        other.mkdir()
        key='custom-abcdefabcdef1234'
        self.catalog(dict(id=key,item=dict(kind='prop',title='新礼物',refs=['s03a'])),self.catalog()['version'])
        self.assertEqual(self.catalog()['items'][0]['id'],key)
        empty=dict(pages=[],assets={})
        self.assertEqual(library.catalog(other,empty,server.digest)['items'],[])
        value=dict(tint='#834410',strength=80,light=100)
        visual_library.save(other,dict(key='place-library',value=value),server.digest({}),server.digest)
        self.assertEqual(visual_library.read(self.snow),{})
        self.assertEqual(visual_library.read(other),{'place-library':value})

    def test_invalid_data_never_written(self):
        version=self.catalog()['version']
        for change in (dict(kind='scene'),dict(refs=['mother']),dict(refs=['../s03a']),
                       dict(model='../other.glb'),dict(colors={'eye':'blue'}),
                       dict(transforms={'hand':[0]*7}),dict(transforms={'hand':[0]*5+[float('inf'),1]})):
            payload=dict(title='测试',kind='person')
            payload.update(change)
            with self.assertRaises(ValueError):
                self.catalog(dict(id='child',item=payload),version)
        self.assertFalse((self.snow/'book-assets.json').exists())

