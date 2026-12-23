"""A confirmation is a snapshot, never a live link to an unfinished draft."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import scene_release as api
from server import digest


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/'window-snow'
        (self.root/'tripo').mkdir(parents=True)
        (self.root/'media').mkdir()
        (self.root/'book.json').write_text('{}')
        self.orig={'items':[dict(slot='roof-mini',model='original',classroom=dict(plates=['old'])),
                            dict(slot='cloud-mini',model='cloud')]}
        (self.root/'edition.json').write_text(json.dumps(self.orig))
        self.file=self.media(self.root,b'model','glb')
        self.poster=self.media(self.root,b'preview','jpg')
        self.actors=[dict(id='child',kind='person',published=True,model=self.file,instances={'p01a':1})]
        self.shots=[dict(id=key,title=key,code=key.upper(),kind='scene',model=self.file,
                     eye=[1,2,9],look=[0,0,0],lens=41,published=True) for key in ('p01a','p05a')]
        self.catalog=dict(items=self.shots+self.actors,version='draft')
        for mock in [patch.object(api.library,'catalog',return_value=self.catalog),
                     patch.object(api.library,'screening',return_value={'shots':[]}),
                     patch.object(api.subprocess,'run',side_effect=self.compiler)]:
            mock.start()
            self.addCleanup(mock.stop)

    @staticmethod
    def media(root,data,ext):
        path='media/'+sha256(data).hexdigest()+'.'+ext
        (root/path).write_bytes(data)
        return path

    def compiler(self,cmd,**kwargs):
        output=Path(cmd[cmd.index('--output')+1])
        (output/'media').mkdir()
        scenes=json.loads(Path(cmd[cmd.index('--manifest')+1]).read_text())['scenes']
        book=json.loads((self.root/'edition.json').read_text())
        for i,key in enumerate(('p01a','p05a')):
            if key in scenes:
                if key in api.manifest(self.root)['scenes']:
                    book['items'][i]['model']=api.edition(self.root)['items'][i]['model']
                else:
                    book['items'][i]['model']=self.media(output,key.encode(),'glb')
        (output/'edition.json').write_text(json.dumps(book))
        return SimpleNamespace(returncode=0)

    def status(self,key='p01a'):
        return api.release(self.root,key,digest)

    def publish(self,key='p01a',**opts):
        body=dict(version=self.status(key)['version'],poster=self.poster,model=self.file)
        body.update(opts)
        return api.release(self.root,key,digest,body,'draft')

    def test_confirm_second_page_cache_and_withdraw(self):
        self.assertFalse(self.status()['confirmed'])
        self.assertNotIn('confirmed',api.screening(self.root))
        self.shots[0]['camera']=dict(eye=[3,2,1],look=[0,0,0],lens=76)
        self.assertTrue(self.publish()['current'])
        first=api.edition(self.root)['items'][0]
        self.assertEqual(first['classroom']['plates'],[])
        self.assertEqual(first['classroom']['lens'],76)
        self.assertEqual(self.publish('p05a')['count'],2)
        self.assertEqual(api.edition(self.root)['items'][0],first)
        self.assertEqual([s['id'] for s in api.screening(self.root)['confirmed']],['p01a','p05a'])
        self.assertFalse(self.publish(withdraw=True)['confirmed'])
        self.assertEqual(api.edition(self.root)['items'][0],self.orig['items'][0])
        self.assertTrue(self.status('p05a')['current'])
        self.assertEqual(self.publish('p05a',withdraw=True)['count'],0)
        self.assertEqual(api.edition(self.root),self.orig)
        self.assertNotIn('confirmed',api.screening(self.root))

    def test_stale_or_failed_submission_keeps_previous(self):
        old=self.status()
        self.publish()
        record=api.manifest(self.root)
        self.assertIsNone(self.publish('p05a',version=old['version']))
        with patch.object(api,'_compile',side_effect=ValueError('failed')):
            with self.assertRaises(ValueError):
                self.publish('p05a')
        with patch.object(api,'_compile',side_effect=lambda *args:self.catalog.update(version='other')):
            self.assertIsNone(self.publish('p05a'))
        self.assertEqual(api.manifest(self.root),record)

    def test_only_used_model_changes_stale_this_confirmation(self):
        self.publish()
        self.actors[0]['instances']['p05a']=1
        self.assertTrue(self.status()['current'])
        self.actors[0]['transforms']={'@root':[1,0,0,0,0,0,1]}
        self.assertFalse(self.status()['current'])
        self.shots[0]['lens']=58
        self.assertEqual(api.screening(self.root)['confirmed'][0]['lens'],41)

    def test_invalid_media(self):
        for path in ['../bad.glb',self.poster,'media/'+'a'*64+'.glb']:
            with self.assertRaises(ValueError):
                self.publish(model=path)
        (self.root/self.file).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.publish()
        self.assertFalse(self.status()['confirmed'])
