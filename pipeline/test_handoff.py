"""Exercise the reader allowlist without copying an entire book."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import handoff as h


class ShelfTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        p=patch.object(h,'ROOT',self.root)
        p.start()
        self.addCleanup(p.stop)

    def spec(self,reader='new-book',locked=None):
        f=self.root/'shelf.json'
        f.write_text(json.dumps(dict(reader=reader,locked={'old':'旧书'} if locked is None else locked)))
        return h.profile(f)

    def test_profile(self):
        self.assertEqual(self.spec()['reader'],'new-book')
        for value in [{'new-book':'x'}, {'../a':'x'}, {'/bad':'x'}, {'old':''}]:
            with self.assertRaises(ValueError):
                self.spec(locked=value)

    def test_future_title(self):
        root=self.root/'stories/old/reader'
        root.mkdir(parents=True)
        (root/'body.glb').write_bytes(b'body')
        with self.assertRaises(ValueError):
            h.shell('old')
        for part in h.PARTS:
            (root/part).write_bytes(part.encode())
        self.assertEqual(h.shell('old'),root)
        spec=self.spec()
        out=self.root/'copy'
        for f in ['stories/new-book/book.json','pico/app/src/main/assets/cabinet.glb',
                  'pico/app/src/main/assets/shelf-lock.glb']:
            (out/f).parent.mkdir(exist_ok=True,parents=True)
            (out/f).touch()
        h.write_json(out/'pico/handoff.json',spec)
        for part in h.PARTS:
            h.copy_file(root/part,out/'pico/shells/old'/part)
        h.audit(out,spec)
        (out/'pico/shells/old/body.glb').touch()
        with self.assertRaises(ValueError):
            h.audit(out,spec)

    def test_ignored_inputs(self):
        root=self.root/'stories/new-book'
        (root/'.history').mkdir(parents=True)
        for part in ('book.json','.history/old.json','voice.wav','draft.blend1','.env','model.glb'):
            (root/part).touch()
        out=self.root/'temp'
        self.assertEqual({p.name for p in h.story(out,'new-book')},{'book.json','voice.wav','model.glb'})
        (root/'link.glb').symlink_to(root/'model.glb')
        with self.assertRaises(ValueError):
            h.story(out,'new-book')
