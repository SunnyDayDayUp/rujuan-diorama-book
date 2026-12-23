"""Camera bookmark tests with a disposable manuscript."""
import json
import io
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import book_library
import server
from camera_views import views
from server import digest


class CameraViews(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)/'window-snow'
        self.folder.mkdir()
        self.model = 'media/'+'a'*64+'.glb'
        self.source(self.model)
        self.pose = dict(eye=[0,3,9],look=[.1,1,-.4],lens=56)
        self.first = self.read()

    def source(self, model):
        path = self.folder/'spread-assets.json'
        path.write_text(json.dumps(dict(items=dict(p01a=dict(whisper=True,model=model)))))

    def read(self, scene='p01a'):
        return views(self.folder, scene, digest)

    def save(self, slot='A', pose=None, version=None):
        return views(self.folder, 'p01a', digest,
                     dict(slot=slot, pose=pose or self.pose, model=self.model),version or self.first['version'])

    def test_independent_slots(self):
        self.assertFalse((self.folder/'camera-views').exists())
        a = self.save()
        b = self.save('B', dict(self.pose,lens=42), a['version'])
        self.assertEqual(self.read(), b)
        self.assertEqual(b['slots']['A'], self.pose)
        self.assertEqual(b['slots']['B']['lens'], 42)
        self.assertIsNone(self.save('C'))
        self.assertEqual(self.read(), b)
        self.assertFalse((self.folder/'book.json').exists())

    def test_scopes(self):
        self.save()
        with self.assertRaises(ValueError):
            self.read('p01b')
        self.source('media/'+'b'*64+'.glb')
        self.assertEqual(self.read()['slots'], {})
        with self.assertRaises(ValueError):
            self.save()
        self.source(self.model)
        self.assertEqual(self.read()['slots']['A'],self.pose)

    def test_coordinates(self):
        for edit in [dict(eye=[0]),dict(lens=False),dict(lens=121),dict(lens=0),
                     dict(look=self.pose['eye']),dict(look=[0,1,float('nan')]),dict(camera=0)]:
            with self.assertRaises(ValueError):
                self.save(pose=dict(self.pose,**edit))
        with self.assertRaises(ValueError):
            self.save('../B')
        self.assertEqual(self.read(),self.first)

    def publish(self):
        root=self.folder/'tripo'
        root.mkdir()
        (self.folder/'media').mkdir()
        (self.folder/self.model).write_bytes(b'shared model')
        names=book_library.NEW_SCENES
        items={name:dict(kind='scene',model=self.model,whisper=name=='p01a') for name in names}
        index={name:dict(model=self.model) for name in names}
        index['child']=dict(model=self.model)
        (self.folder/'spread-assets.json').write_text(json.dumps(dict(items=items)))
        (root/'index.json').write_text(json.dumps(index))
        return root

    def test_all_new_shots_isolate_their_own_bookmarks_and_the_original(self):
        root=self.publish()
        self.assertEqual(len(book_library.NEW_SCENES),27)
        old=self.save('A')
        self.assertFalse((root/'camera-views').exists())
        for i,scene in enumerate(sorted(book_library.NEW_SCENES)):
            first=views(self.folder,scene,digest,published=True)
            self.assertEqual(first['model'],self.model)
            self.assertEqual(first['slots'],{})
            self.assertNotEqual(first['version'],self.first['version'])
            update=dict(slot='A',model=self.model,pose=dict(self.pose,lens=40+i))
            self.assertIsNone(views(self.folder,scene,digest,update,self.first['version'],published=True))
            saved=views(self.folder,scene,digest,update,first['version'],published=True)
            self.assertIsNone(views(self.folder,scene,digest,update,first['version'],published=True))
            for slot in ('B','C'):
                saved=views(self.folder,scene,digest,dict(update,slot=slot),
                            saved['version'],published=True)
            self.assertEqual(set(saved['slots']),set('ABC'))
            self.assertEqual(views(self.folder,scene,digest,published=True),saved)
        self.assertEqual(self.read(),old)
        for i,scene in enumerate(sorted(book_library.NEW_SCENES)):
            self.assertEqual(views(self.folder,scene,digest,published=True)['slots']['A']['lens'],40+i)
        for key in ('../p01a','s01','child','p99a','prop-chair'):
            with self.assertRaises(ValueError):
                views(self.folder,key,digest,published=True)

    def test_assembled_and_replaced_models_get_separate_bookmarks(self):
        root=self.publish()
        scene='p03c-write'
        def read():
            return views(self.folder,scene,digest,published=True)
        initial=read()
        assembled='media/'+'b'*64+'.glb'
        replacement='media/'+'c'*64+'.glb'
        for path in [assembled,replacement]:
            (self.folder/path).write_bytes(b'model')
        data=dict(_assemblies={scene:dict(base=self.model,model=assembled,meshes=4,joints=2)})
        edits=root/'edits.json'
        edits.write_text(json.dumps(data))
        self.assertEqual(read()['model'],assembled)
        update=dict(slot='C',model=assembled,pose=self.pose)
        saved=views(self.folder,scene,digest,update,read()['version'],published=True)
        edits.write_text(json.dumps({**data,scene:dict(model=replacement)}))
        self.assertEqual(read()['model'],replacement)
        self.assertEqual(read()['slots'],{})
        with self.assertRaises(ValueError):
            views(self.folder,scene,digest,update,saved['version'],published=True)
        edits.write_text(json.dumps(data))
        self.assertEqual(read(),saved)
        edits.write_text('{}')
        self.assertEqual(read(),initial)
        (self.folder/self.model).unlink()
        with self.assertRaises(ValueError):
            read()

    def test_new_bookmarks_reject_links_and_extra_fields(self):
        root=self.publish()
        params=(self.folder,'p01a',digest)
        first=views(*params,published=True)
        update=dict(slot='B',model=self.model,pose=self.pose)
        for bad in (dict(update,raw=True),dict(update,slot='D'),dict(update,pose={}),[]):
            with self.assertRaises(ValueError):
                views(*params,bad,first['version'],published=True)
        (root/'camera-views').symlink_to(self.folder)
        with self.assertRaises(ValueError):
            views(*params,update,first['version'],published=True)

    def test_desktop_and_http_handler_use_the_published_query(self):
        self.publish()
        (self.folder/'book.json').write_text('{}')
        def send(query,update=None,version=''):
            raw=json.dumps(update).encode()
            req=SimpleNamespace(command='GET' if update is None else 'POST',
                path='/api/window-snow/camera-views/p01a'+query,
                server=SimpleNamespace(server_port=0),rfile=io.BytesIO(raw),
                headers={'Host':'localhost:0','Content-Length':str(len(raw)),'X-Revision':version},
                send=lambda payload, code=200:(code,payload))
            with patch.object(server,'STORIES',self.folder.parent):
                return server.Handler.handle_request(req)
        route='?published=1'
        current=send(route)[1]
        self.assertNotEqual(current['version'],send('')[1]['version'])
        post=dict(slot='B',model=current['model'],pose=self.pose)
        self.assertEqual(send(route,post,current['version'])[0],200)
        self.assertEqual(send(route,post,current['version'])[0],409)
        self.assertEqual(send(route)[1]['slots'],{'B':self.pose})
        self.assertEqual(send('')[1],self.first)
