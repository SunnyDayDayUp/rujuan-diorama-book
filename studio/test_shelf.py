import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import server


class ShelfTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        stories = self.root / 'stories'
        stories.mkdir()
        scope = patch.object(server, 'STORIES', stories)
        scope.start()
        self.addCleanup(scope.stop)
        server.create('sangetsuki-long', '山月记')
        (self.root/'library.json').write_text('{"sangetsuki-long":"release"}')

    def test_independent_draft_and_duplicate(self):
        data = dict(id='first', title=' 初稿 ', action='create')
        server.edit_catalog(data, 'new')
        for slug in ('first', '../escape', 'a/b', '.bad', ''):
            with self.assertRaises(ValueError):
                server.edit_catalog(dict(data, id=slug), 'new')
        rows = {item['id']:item for item in server.catalog()}
        self.assertEqual(rows['first']['title'], '初稿')
        self.assertEqual(rows['first']['stage'], 1)
        self.assertEqual(rows['first']['target'], 'local')
        self.assertEqual(rows['sangetsuki-long']['target'], 'release')
        book = json.loads((server.STORIES/'first/book.json').read_text())
        self.assertFalse(book['approved'])
        self.assertEqual(book['assets'], {})

    def test_no_drafts_and_no_empty_release(self):
        server.create('new-book', '新书')
        version = server.digest(server.selection())
        for slug, target in [('new-book', 'debug'), ('new-book', 'release'),
                             ('sangetsuki-long','local'), ('sangetsuki-long','debug')]:
            with self.assertRaises(ValueError):
                server.edit_catalog(dict(id=slug, action='target', target=target), version)
        self.assertEqual(server.selection(), {'sangetsuki-long':'release'})

    def test_reject_stale_catalog(self):
        with self.assertRaisesRegex(ValueError, '已更新'):
            server.edit_catalog(dict(id='sangetsuki-long', action='target',target='release'), 'stale')

    def test_sample_ready_and_voice_change_invalidates_it(self):
        folder = server.ROOT.parent/'stories/paper-boat'
        book = json.loads((folder/'book.json').read_text())
        self.assertEqual(server.delivery_issue(folder, book), '')
        book['pages'][0]['voice'] += '新台词'
        self.assertIn('prepare_book', server.delivery_issue(folder, book))
