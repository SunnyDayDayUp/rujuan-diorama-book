"""Disposable scenes exercise render isolation and the exact worker command."""
from pathlib import Path
import json
import os
import tempfile
import unittest
from unittest.mock import patch

import camera_render as render
from server import digest


class CameraRender(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.story = Path(tmp.name)/'window-snow'
        self.story.mkdir()
        self.scene = 'p01a'
        self.model = 'media/'+'1'*64+'.glb'
        self.source = self.story/'source'/'40.blend'
        self.script = self.story/'classroom'/'render_loop.py'
        for item in (self.source, self.script):
            item.parent.mkdir()
            item.write_bytes(b'fixture')
        self.pose = dict(eye=[-1,3,9], look=[0,1,0], lens=51)
        self.start = dict(action='start', model=self.model, pose=self.pose)
        self.switch(self.model)
        self.version = self.fetch()['version']
        self.tools = patch.object(render,'executable',side_effect=lambda name:'/local/'+name)
        self.tools.start()
        self.addCleanup(self.tools.stop)
        worker = patch.object(render.subprocess, 'Popen')
        self.proc = worker.start()
        self.proc.return_value.pid = os.getpid()
        self.addCleanup(worker.stop)

    def switch(self, model):
        (self.story/'spread-assets.json').write_text(json.dumps(dict(items={
            self.scene:dict(model=model,whisper=True)})))

    def fetch(self, update=None):
        return render.jobs(self.story,self.scene,digest,update,getattr(self,'version',None))

    def test_captured_and_detached(self):
        self.assertFalse((self.story/'camera-renders').exists())
        item = self.fetch(self.start)['current']
        self.assertEqual(item['pose'],self.pose)
        self.assertEqual(item['phase'],'starting')
        call = self.proc.call_args
        args = call.args[0]
        self.assertIn('-b',args)
        self.assertIn('--disable-autoexec',args)
        self.assertIn(str(self.source.resolve()),args)
        self.assertIn(str(self.script.resolve()),args)
        self.assertEqual(call.kwargs['stdin'],render.subprocess.DEVNULL)
        self.assertTrue(call.kwargs['start_new_session'])
        self.assertNotIn(call.kwargs['stdout'],(None,render.subprocess.PIPE))
        job = Path(args[-2])
        self.pose['lens'] = 90
        self.assertEqual(self.fetch()['current']['pose']['lens'],51)
        with self.assertRaises(ValueError):
            self.fetch(self.start)
        with self.assertRaises(ValueError):
            self.fetch(dict(action='cancel',model=self.model,id='wrong'))
        after = self.fetch(dict(action='cancel',model=self.model,id=item['id']))
        self.assertEqual(after['current']['phase'],'cancelling')
        self.assertTrue((job/'cancel').is_file())
        (job/'progress.json').write_text('{"phase":"cancelled","count":2}')
        self.assertEqual(self.fetch()['current']['phase'],'cancelled')
        self.assertFalse(self.fetch()['finished'])

    def test_output_history_and_scoping(self):
        first = self.fetch(self.start)['current']
        path = Path(self.proc.call_args.args[0][-2])
        file = first['id']+'.webp'
        with self.assertRaises(ValueError):
            render.movie(self.story,self.scene,file)
        (path/'loop.webp').write_bytes(b'output')
        self.assertEqual(render.movie(self.story,self.scene,file).read_bytes(),b'output')
        self.assertEqual(self.fetch()['current']['phase'],'ready')
        self.assertEqual(len(self.fetch(self.start)['finished']),1)
        self.switch('media/'+'2'*64+'.glb')
        self.assertFalse(self.fetch()['finished'])
        with self.assertRaises(ValueError):
            render.movie(self.story,self.scene,file)
        with self.assertRaises(ValueError):
            self.fetch(self.start)

    def test_validation(self):
        for changes in [dict(model='other'),dict(pose=dict(self.pose,lens=0)),
                        dict(pose=dict(self.pose,look=self.pose['eye'])),
                        dict(script='external'),dict(action='unknown')]:
            with self.assertRaises(ValueError):
                self.fetch(dict(self.start,**changes))
        for scene in ('p01b','../source','s00'):
            with self.assertRaises(ValueError):
                render.jobs(self.story,scene,digest)
        for filename in ('../x.webp','40.blend','progress.json'):
            with self.assertRaises(ValueError):
                render.movie(self.story,self.scene,filename)
        self.proc.assert_not_called()

    def test_missing_worker_can_retry(self):
        self.fetch(self.start)
        with patch.object(render,'alive',return_value=False):
            self.assertEqual(self.fetch()['current']['phase'],'failed')
            self.fetch(self.start)
        self.assertEqual(self.proc.call_count,2)
