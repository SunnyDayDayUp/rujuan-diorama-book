"""Check publication, revision handling, and reader isolation on a temporary copy."""
import importlib.util
import json
from pathlib import Path
import shutil
import struct
import tempfile
import unittest

import book_library
import server


SNOW = Path(__file__).resolve().parents[1]/'stories/window-snow'
spec = importlib.util.spec_from_file_location('snow_publish', SNOW/'tripo/publish.py')
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)


def mock_glb(name=''):
    payload = dict(scenes=[dict(nodes=[0])], nodes=[dict(mesh=0, skin=0, name=name), dict(name='Head')],
                   skins=[dict(joints=[1])],
                   meshes=[dict(primitives=[dict(attributes=dict(JOINTS_0=1, WEIGHTS_0=2))])])
    meta = json.dumps(payload).encode()
    meta += b' '*(-len(meta) % 4)
    return struct.pack('<4sIII4s', b'glTF', 2, len(meta)+20, len(meta), b'JSON') + meta


class ModelEditions(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.book=Path(tmp.name)/'stories'/'window-snow'
        self.library=self.book/'tripo/library'
        self.library.mkdir(parents=True)
        (self.book/'media').mkdir()
        for name in ('screening.json','studio-assets.json','spread-assets.json'):
            shutil.copyfile(SNOW/name,self.book/name)
        self.story=publisher.read(SNOW/'book.json')
        self.initial=book_library.originals(self.book,self.story)
        plan={'prop-cloud':{'tier':'场景素材'}, 'prop-invitation':{'tier':'一级素材'}, 'prop-cat':{'tier':'二级素材'}}
        (self.library.parent/'plan.json').write_text(json.dumps(plan))
        (self.library/'child.glb').write_bytes(mock_glb())
        (self.library/'child.blend').write_bytes(b'BLENDER')
        (self.library/'child.jpg').write_bytes(b'\xff\xd8\xff\xe0')
        (self.library/'prop-cloud.glb').write_bytes(mock_glb())

    def get(self, data=None, rev=None):
        return book_library.catalog(self.book,self.story,server.digest,data,rev)

    def item(self, key):
        return next(i for i in self.get()['items'] if i['id']==key)

    def test_material_choices_are_person_and_edition_local(self):
        slug='felt-needle'
        # Keep the test's shared library inside the disposable project.
        dest=self.book.parent.parent/'shared-assets/items'/slug
        shutil.copytree(SNOW.parents[1]/'shared-assets/items'/slug,dest)
        publisher.publish(self.book)
        before=self.item('child')
        pick=dict(id=slug,strength=80,keepColor=True)
        def update(picks, published=True):
            item=dict(kind='person',title=before['title'],materialPicks=picks)
            self.get(dict(id='child',published=published,item=item),self.get()['version'])
        update({'@all':pick})
        after=self.item('child')
        self.assertEqual(after['original'],before['original'])
        self.assertEqual(after['model'],before['model'])
        self.assertEqual(after['materialPicks']['@all'],pick)
        self.assertNotIn('materialPicks',self.item('adult'))
        for bad in [dict(pick,id='../child'),dict(pick,strength=True),dict(pick,strength=101),
                    dict(pick,keepColor=1),dict(pick,extra='unrecognized')]:
            with self.assertRaises(ValueError):
                update({'@all':bad})
        update({'Little / cloth':pick},False)
        self.assertEqual(self.item('child')['original']['materialPicks'],{'Little / cloth':pick})
        self.assertEqual(self.item('child')['materialPicks'],{'@all':pick})
        self.assertTrue(any('materialPicks' in s for shot in book_library.screening(self.book)['shots'] for s in shot['styles']))

    def test_scene_material_is_local_to_the_selected_placement(self):
        slug='felt-needle'
        dest=self.book.parent.parent/'shared-assets/items'/slug
        shutil.copytree(SNOW.parents[1]/'shared-assets/items'/slug,dest)
        (self.library/'p01a.glb').write_bytes(mock_glb('Edit_Child'))
        publisher.publish(self.book)
        pick=dict(id=slug,strength=100,keepColor=True)
        child=self.item('child')
        def save(picks=None, published=True, **fields):
            item=dict(kind='scene',title='教室',**fields)
            if picks is not None:
                item['sceneMaterials']=picks
            self.get(dict(id='p01a',published=published,item=item),self.get()['version'])
        save({'Edit_Child':pick})
        self.assertEqual(self.item('p01a')['sceneMaterials'],{'Edit_Child':pick})
        self.assertNotIn('sceneMaterials',self.item('p01a')['original'])
        self.assertEqual(self.item('child'),child)
        added='Edit_Add_'+'a'*32
        save({added:pick},instances=[dict(id=added,asset='child',label='另一个孩子')])
        self.assertEqual(self.item('p01a')['sceneMaterials'],{added:pick})
        for bad in [{'@root':pick},{'Edit_Missing':pick},{added:pick},{'Edit_Child':dict(pick,strength=101)}]:
            with self.assertRaises(ValueError):
                save(bad)
        with self.assertRaises(ValueError):
            save({'Edit_Child':pick},False)
        with self.assertRaises(ValueError):
            save({added:pick},instances=[dict(id=added,asset='prop-cloud',label='云')])
        save()
        self.assertNotIn('sceneMaterials',self.item('p01a'))

    def test_hidden_parts_only_affect_the_published_scene(self):
        (self.library/'p01b.glb').write_bytes(mock_glb())
        publisher.publish(self.book)
        def change(parts, published=True):
            request = dict(id='p01b', published=published,
                           item=dict(kind='scene', title='放学', hiddenParts=parts))
            self.get(request, self.get()['version'])
        change(['Edit_Cat'])
        self.assertEqual(self.item('p01b')['hiddenParts'], ['Edit_Cat'])
        self.assertNotIn('hiddenParts', self.item('p01b')['original'])
        for invalid in ('Edit_Cat', ['@root'], [False], ['Edit_Cat']*2):
            with self.assertRaises(ValueError):
                change(invalid)
        with self.assertRaises(ValueError):
            change(['Edit_Cat'], False)
        change([])
        self.assertEqual(self.item('p01b')['hiddenParts'], [])

    def test_published_files_are_optional(self):
        original=self.item('child')
        publisher.publish(self.book)
        current=self.item('child')
        self.assertEqual(current['original'],original)
        self.assertEqual((current['joints'],current['meshes']), (1,1))
        self.assertNotEqual(original['image'],current['image'])
        self.assertEqual(self.item('prop-cloud')['sceneNode'],'Edit_Cloud')
        self.assertNotIn('node',self.item('prop-cloud'))
        self.assertTrue(self.item('prop-cloud')['originalStill'])
        self.assertEqual(self.item('prop-invitation')['tier'],'一级素材')
        self.assertEqual(self.item('prop-cat')['tier'],'二级素材')
        before=self.get()
        publisher.publish(self.book)
        self.assertEqual(before,self.get())
        self.assertEqual(len(list((self.book/'media').glob('*.glb'))),1)
        self.assertEqual(book_library.model_source(self.book,'child.blend'),self.library/'child.blend')
        for name in ['../child.blend','mother.blend','child.glb']:
            with self.assertRaises(ValueError):
                book_library.model_source(self.book,name)
        (self.book/current['model']).unlink()
        self.assertEqual(self.item('child'),original)

    def test_save_and_restore_independent_editions(self):
        old=dict(id='child',item=dict(kind='person',title='试读孩子',transforms={'@root':[0,.2,0,0,0,0,1]}))
        before=self.get(old,self.get()['version'])
        preview=book_library.screening(self.book)
        publisher.publish(self.book)
        self.assertIsNone(self.get(old,before['version']))
        self.assertEqual(self.item('child')['title'],'试读孩子')
        self.assertNotIn('transforms',self.item('child'))
        self.assertEqual(self.item('child')['original']['transforms'],old['item']['transforms'])
        first=self.get()
        new=dict(id='child',published=True,item=dict(kind='person',title='新版孩子',transforms={'Head':[0,0,0,0,20,0,1]}))
        saved=self.get(new,first['version'])
        self.assertEqual(self.item('child')['original']['title'],'试读孩子')
        self.assertEqual(self.item('child')['title'],'新版孩子')
        self.assertEqual(book_library.screening(self.book),preview)
        restored=self.get(dict(id='child',published=True,reset=True),saved['version'])
        self.assertEqual(first,restored)
        with self.assertRaises(ValueError):
            self.get(dict(new,id='mother'),restored['version'])

    def test_existing_art_and_imported_model_are_not_lost(self):
        old=self.initial['prop-cloud']
        for field in ('art','model'):
            src=self.initial['child'][field]
            shutil.copyfile(SNOW/src,self.book/src)
        imported=dict(kind='prop',title='手工云层',note='保留云层边缘',
                      art=self.initial['child']['art'],model=self.initial['child']['model'])
        self.get(dict(id='prop-cloud',item=imported),self.get()['version'])
        before=(self.book/'book-assets.json').read_bytes()
        publisher.publish(self.book)
        cloud=self.item('prop-cloud')
        self.assertEqual(cloud['title'],imported['title'])
        self.assertEqual(cloud['note'],imported['note'])
        self.assertEqual(cloud['art'],imported['art'])
        self.assertNotIn('frame',cloud)
        self.assertNotIn('frame',cloud['original'])
        self.assertNotEqual(cloud['model'],imported['model'])
        self.assertNotEqual(old['model'],imported['model'])
        self.assertEqual(cloud['original']['model'],imported['model'])
        self.assertTrue(cloud['original']['replaced'])
        self.assertEqual(before,(self.book/'book-assets.json').read_bytes())

    def test_failed_publish_keeps_last_catalog(self):
        publisher.publish(self.book)
        before=self.get()
        (self.library/'child.glb').write_bytes(b'broken'*4)
        with self.assertRaises(ValueError):
            publisher.publish(self.book)
        self.assertEqual(self.get(),before)
