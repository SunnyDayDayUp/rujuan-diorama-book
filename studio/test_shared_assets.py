"""Shared assets stay outside the approval state of each book."""
import json
from pathlib import Path
import struct
import tempfile
import unittest
from urllib.parse import quote

import server
import shared_assets as assets


class Assets(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.stories = Path(tmp.name)/'stories'
        for name in ('boat','window'):
            folder = self.stories/name
            folder.mkdir(parents=True)
            (folder/'book.json').write_text('{"approved":false}')
        self.label = quote(json.dumps(dict(title='本地布样',credit='织物工作室',ext='jpg'),ensure_ascii=False))
        self.photo = (server.ROOT.parent/'shared-assets/items/cloth/preview.jpg').read_bytes()

    def test_import_deduplication_and_local_edit(self):
        result = assets.store(self.stories,self.label,self.photo)
        self.assertTrue(result['added'])
        self.assertFalse(assets.store(self.stories,self.label,self.photo)['added'])
        slug = result['id']
        item, = assets.catalog(self.stories)['items']
        self.assertEqual(item['credit'],'织物工作室')
        self.assertEqual(item['kind'],'texture')
        self.assertEqual(item['books'],[])
        for book in ('boat','window'):
            self.assertTrue(assets.take(self.stories,book,slug)['added'])
        name = item['files'][0]
        edit = self.stories/'boat'/'shared'/slug/name
        edit.write_bytes(b'local version')
        self.assertFalse(assets.take(self.stories,'boat',slug)['added'])
        self.assertEqual(assets.file(self.stories,['boat',slug,name])[0],b'local version')
        self.assertEqual(assets.file(self.stories,['window',slug,name])[0],self.photo)
        self.assertEqual(assets.file(self.stories,[slug,name])[0],self.photo)
        self.assertCountEqual(assets.catalog(self.stories)['items'][0]['books'],['boat','window'])
        self.assertEqual((self.stories/'boat/book.json').read_text(),'{"approved":false}')

    def test_paths_and_bad_uploads(self):
        for invalid in [b'', b'no file', b'BLENDER-test']:
            with self.assertRaises(ValueError):
                assets.store(self.stories,self.label,invalid)
        slug = assets.store(self.stories,self.label,self.photo)['id']
        for bad in ('','../window','..','missing','book.json'):
            with self.assertRaises(ValueError):
                assets.take(self.stories,bad,slug)
        for bad in (['..','photo.jpg'],[slug,'item.json'],[slug,'../file'],[slug,'anything.jpg']):
            with self.assertRaises(ValueError):
                assets.file(self.stories,bad)
        (self.stories/'boat/shared').symlink_to(self.stories/'window',target_is_directory=True)
        with self.assertRaises(ValueError):
            assets.take(self.stories,'boat',slug)

    def test_copies_without_original_book(self):
        entry = assets.library(server.STORIES)/'cloth'
        dest = assets.library(self.stories)/'cloth'
        dest.mkdir(parents=True)
        for file in entry.iterdir():
            if file.is_file():
                (dest/file.name).write_bytes(file.read_bytes())
        self.assertTrue(assets.take(self.stories,'boat','cloth')['added'])
        self.assertTrue(assets.file(self.stories,['boat','cloth','cloth.blend'])[0])
        (dest/'preview.jpg').unlink()
        self.assertEqual(assets.catalog(self.stories)['warnings'],['cloth'])
        self.assertTrue(assets.file(self.stories,['boat','cloth','cloth.blend'])[0])

    def test_builtins(self):
        library = assets.catalog(server.STORIES)
        items = {i['id']:i for i in library['items']}
        self.assertEqual(items['felt-needle']['kind'], 'material')
        self.assertEqual(items['felt-needle']['files'], ['felt-needle.blend', 'wool.png'])
        self.assertEqual(items['felt-sherpa']['kind'], 'material')
        self.assertEqual(items['felt-sherpa']['files'], ['felt-sherpa.blend', 'loops.png'])
        for name in ('honey','cloth','cocoa','cream','button','rose','eye'):
            self.assertEqual(items[name]['kind'],'material')
            self.assertIn(name+'.blend',items[name]['files'])
        self.assertIn('CC0',items['fleece']['credit'])
        for pose in ('receive','rest','hold','write'):
            slug = 'hand-'+pose
            data,mime = assets.file(server.STORIES,[slug,slug+'.glb'])
            self.assertEqual(mime,'model/gltf-binary')
            self.assertEqual(struct.unpack_from('<4sII',data),(b'glTF',2,len(data)))
            size, = struct.unpack_from('<I',data,12)
            gltf = json.loads(data[20:20+size])
            self.assertEqual({n['name'] for n in gltf['nodes']},{'Hand_'+pose+'_'+side for side in ('L','R')})
            self.assertTrue(all('uri' not in b for b in gltf['buffers']))

    def test_felt_switch_is_book_local_and_reversible(self):
        source = assets.library(server.STORIES)/'felt-needle'
        dest = assets.library(self.stories)/'felt-needle'
        dest.mkdir(parents=True)
        for name in ('item.json','preview.jpg','wool.png','felt-needle.blend'):
            (dest/name).write_bytes((source/name).read_bytes())
        self.assertFalse(assets.felt_enabled(self.stories, 'boat'))
        with self.assertRaises(ValueError):
            assets.set_felt(self.stories, 'boat', 'false')
        self.assertFalse((self.stories/'boat/shared').exists())
        assets.set_felt(self.stories, 'boat', True)
        self.assertEqual(assets.catalog(self.stories)['items'][0]['activeBooks'], ['boat'])
        self.assertFalse(assets.felt_enabled(self.stories, 'window'))
        local = self.stories/'boat/shared/felt-needle'
        (local/'wool.png').write_bytes(b'book-specific swatch')
        for enabled in (False, True, True, False):
            assets.set_felt(self.stories, 'boat', enabled)
            self.assertEqual(assets.felt_enabled(self.stories, 'boat'), enabled)
            self.assertEqual((local/'wool.png').read_bytes(), b'book-specific swatch')
        self.assertEqual((self.stories/'boat/book.json').read_text(), '{"approved":false}')
        flag = local/'studio-finish.json'
        flag.unlink()
        flag.symlink_to(self.stories/'boat/book.json')
        with self.assertRaises(ValueError):
            assets.set_felt(self.stories, 'boat', True)

