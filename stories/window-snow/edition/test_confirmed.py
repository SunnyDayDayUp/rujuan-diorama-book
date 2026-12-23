"""Tests for the reversible approval → miniature → PICO path.

Run from the repository with
python3 -B -m unittest discover -s stories/window-snow/edition -p test_confirmed.py
"""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

from confirmed import compile_book
from mesh import Model, Source, glb, load
from layout import ROOT, ITEMS

sys.path.insert(0,str(ROOT/'snow-reader'))
from prepare import read_edition, build, current


def index(edition):
    return {it['slot']:it for it in edition['items']}


class Confirmation(unittest.TestCase):
    def setUp(self):
        context=tempfile.TemporaryDirectory()
        self.addCleanup(context.cleanup)
        tmp=Path(context.name)
        self.out=tmp/'result'
        self.book=tmp/'book'
        self.manifest=tmp/'requested.json'
        (self.book/'media').mkdir(parents=True)
        (self.book/'tripo').mkdir()
        shutil.copyfile(ROOT/'edition.json',self.book/'edition.json')
        self.origin=json.loads((self.book/'edition.json').read_text())
        self.scenes={}

    def stage(self,key):
        source=ITEMS[key]
        for entry in self.origin['items']:
            if entry['slot'].endswith('-mini') and any(c['source']==key for c in entry['cuts']):
                shutil.copyfile(ROOT/entry['model'],self.book/entry['model'])
        scene=Model(ROOT/'tripo'/'library'/(key+'.glb'))
        if key=='p01a':
            # An inserted instance with a matrix and an inner name that would
            # otherwise collide with the classroom's animated writing prop.
            root=scene.node(None,'Edit_Add_test',matrix=[
                .11,0,0,0, 0,.11,0,0, 0,0,.11,0, 0,.38,.7,1])
            mesh=next(n['mesh'] for n in scene.nodes if 'mesh' in n and 'skin' not in n)
            scene.node(root,'Edit_Pen',mesh=mesh)
        data=glb(scene.g,scene.b)
        filename='media/'+hashlib.sha256(data).hexdigest()+'.glb'
        (self.book/filename).write_bytes(data)
        self.scenes[key]=dict(model=filename,eye=list(source['eye']),look=list(source['look']),
                              lens=source['lens'],revision='test')

    def run_compile(self,dry=False):
        self.manifest.write_text(json.dumps(dict(scenes=self.scenes)))
        previous=self.manifest.read_bytes()
        report=compile_book(self.book,self.out,self.manifest,dry_run=dry)
        self.assertEqual(self.manifest.read_bytes(),previous)
        self.assertEqual(json.loads((self.book/'edition.json').read_text()),self.origin)
        return report

    def test_preview_and_invalid_inputs_do_not_publish(self):
        self.stage('p01a')
        self.assertEqual(self.run_compile(True)['rebuilt'],['roof-mini'])
        self.assertFalse(self.out.exists())
        self.scenes['p01a']['eye']=self.scenes['p01a']['look']
        with self.assertRaises(ValueError):self.run_compile()
        self.scenes['p01a']['model']='../media/'+('a'*64)+'.glb'
        with self.assertRaises(ValueError):self.run_compile()
        self.assertFalse(self.out.exists())

    def test_reuse_and_placement(self):
        self.stage('p01a')
        result=self.run_compile()
        self.assertEqual(result['rebuilt'],['roof-mini'])
        self.assertEqual(result['shots'][0]['additions'],['Edit_Add_test'])
        self.assertGreater(result['shots'][0]['skins'],0)
        edition=json.loads((self.out/'edition.json').read_text())
        items=index(edition)
        for key,v in index(self.origin).items():
            if key!='roof-mini':self.assertEqual(v,items[key])
        item=items['roof-mini']
        self.assertEqual(item['cuts'],index(self.origin)['roof-mini']['cuts'])
        self.assertEqual(item['classroom']['model'],self.scenes['p01a']['model'])
        first=self.out/item['model']
        g,b=load(first)
        self.assertNotIn('skins',g)
        self.assertTrue(all('skin' not in n for n in g['nodes']))
        clip,=g['animations']
        self.assertEqual(clip['name'],'Scene')
        names={g['nodes'][c['target']['node']]['name'] for c in clip['channels']}
        self.assertTrue({'S40_child_head','S40_pal_lean','S40_pal_lean_head','S42_cutout'}<=names)
        for name in ('Edit_Add_test','S40_child_head','S40_pal_lean_head'):
            self.assertTrue(any(n.get('name')==name and 'mesh' in n for n in g['nodes']))
        # Camera adjustment must move actual projected vertices, not metadata.
        def marker(doc,bin):
            reader=object.__new__(Source)
            reader.g,reader.bin=doc,bin
            node=next(n for n in doc['nodes'] if n.get('name')=='Edit_Add_test')
            primitive=doc['meshes'][node['mesh']]['primitives'][0]
            index=primitive['attributes']['POSITION']
            return reader.attr(index).mean(0)
        original=marker(g,b)
        with tempfile.TemporaryDirectory() as directory:
            packed=Path(directory)/'roof.glb'
            build(first,packed,'roof-mini')
            self.assertTrue(current(packed,first))
            self.assertFalse(current(packed,Path(index(self.origin)['roof-mini']['model'])))
            packed.with_suffix('.motion').write_bytes(b'incomplete')
            self.assertFalse(current(packed,first))
        shutil.copyfile(first,self.book/item['model'])
        approval=self.book/'tripo'/'confirmed.json'
        approval.write_text(json.dumps(dict(scenes=self.scenes,edition=edition)))
        self.assertEqual(read_edition(self.book),edition)
        self.assertEqual(self.run_compile()['reused'],['roof-mini'])
        self.scenes['p01a']['eye'][0]+=.5
        self.assertEqual(self.run_compile()['rebuilt'],['roof-mini'])
        changed=index(json.loads((self.out/'edition.json').read_text()))['roof-mini']
        self.assertNotEqual(item['model'],changed['model'])
        point=marker(*load(self.out/changed['model']))
        self.assertGreater(abs(original-point).max(),1.e-5)

    def test_two_visits_remain_distinct(self):
        self.stage('p03c')
        result=self.run_compile()
        self.assertEqual(len(result['shots']),1)
        item=index(json.loads((self.out/'edition.json').read_text()))['post-mini']
        self.assertEqual([c['start'] for c in item['cuts'] if c['source']=='p03c'],[29,39])
        g,_=load(self.out/item['model'])
        self.assertEqual(sum(n.get('name')=='Cut_53' for n in g['nodes']),1)
        self.assertTrue(any(n['name']=='S53_letter' and 'mesh' in n for n in g['nodes']))


if __name__=='__main__':
    unittest.main()
