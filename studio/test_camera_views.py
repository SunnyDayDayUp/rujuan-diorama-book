"""Camera bookmark tests with a disposable manuscript."""
import json
from pathlib import Path
import tempfile
import unittest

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
