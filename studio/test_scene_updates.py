"""Regression tests for the browser and desktop's shared, local scene updates."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import book_library
import scene_updates
import server
from test_model_editions import SNOW, mock_glb


def glb(mark):
    return mock_glb().replace(b'Head', mark.encode().ljust(4,b'_'))


def scene_glb():
    data=json.loads(mock_glb()[20:])
    data['nodes'][0].update(name='Edit_Desk.001',children=[1])
    data['nodes'].extend([dict(name='Edit_Inactive'),dict(name='Edit_Add_Reserved')])
    data['scenes'][0]['nodes'].append(3)
    data['scenes'].append(dict(nodes=[2]))
    raw=json.dumps(data).encode()
    raw+=b' '*(-len(raw)%4)
    return struct.pack('<4sIII4s',b'glTF',2,20+len(raw),len(raw),b'JSON')+raw


class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)/'window-snow'
        self.root = self.folder/'tripo'
        self.models = self.root/'library'
        for path in (self.models, self.root/'assembly', self.folder/'media'):
            path.mkdir(parents=True)
        for file in ('book.json','screening.json','studio-assets.json','spread-assets.json'):
            shutil.copyfile(SNOW/file,self.folder/file)
        self.book = book_library.read(self.folder,'book.json',{})
        index = {}
        for i,key in enumerate(('child','prop-cloud','p01a','p01b','p04c')):
            content = glb(str(i))
            (self.models/(key+'.glb')).write_bytes(content)
            index[key]=dict(model=server.store_media(self.folder,'model',content))
        scene_updates._write(self.root/'index.json',index)
        self.links={'p01a':{'watched':['child']},'p01b':{'watched':['child','prop-cloud']},
                    'p04c':{'mounts':[['Edit_Cloud','prop-cloud','tripo']]}}
        scene_updates._write(self.root/'assembly/assembly.json',self.links)
        self.calls=[]
        mocked=patch.object(scene_updates,'_assemble',self.assemble)
        mocked.start()
        self.addCleanup(mocked.stop)

    def assemble(self,folder,work,paths,shots):
        self.assertEqual(folder,self.folder)
        self.calls.append(set(shots))
        output=work/'built'
        output.mkdir()
        result={}
        for k in shots:
            tags=b''.join(paths[s].read_bytes() for s in sorted(scene_updates._dependency_keys(self.links[k])))
            content=glb(hashlib.sha256(tags).hexdigest()[:4])
            (output/(k+'.glb')).write_bytes(content)
            result[k]=dict(self.links[k],sha256=hashlib.sha256(content).hexdigest())
        return result

    def catalog(self):
        return book_library.catalog(self.folder,self.book,server.digest)

    def save(self,key,**edits):
        row=self.row(key)
        change=dict(id=key,published=True)
        if edits:
            change['item']=dict(kind=row['kind'],title=row['title'],**edits)
        else:
            change['reset']=True
        return book_library.catalog(self.folder,self.book,server.digest,change,self.catalog()['version'])

    def row(self,key):
        return next(i for i in self.catalog()['items'] if i['id']==key)

    def rebuild(self,version=None):
        return scene_updates.rebuild(self.folder,server.digest,version or self.catalog()['version'])

    def test_update_preserves_edits_stills_and_original_reader(self):
        self.save('p01b',hiddenParts=['Edit_Child'],transforms={'Edit_Cloud':[0,.2,0,0,0,0,1]})
        self.save('prop-cloud',colors={'white':'#ccffff'})
        reader=book_library.screening(self.folder)
        unchanged=self.row('p01a')
        old=self.row('p01b')
        before=self.catalog()['modelVersion']
        (self.models/'prop-cloud.glb').write_bytes(glb('new'))
        result=self.rebuild()
        self.assertNotEqual(before,result['modelVersion'])
        self.assertEqual(self.calls,[{'p01b','p04c'}])
        self.assertEqual(result['rebuilt'],dict(assets=['prop-cloud'],scenes=['p01b','p04c']))
        self.assertNotEqual(self.row('p01b')['model'],old['model'])
        self.assertTrue((self.folder/old['model']).is_file())
        for key in ('original','image','hiddenParts','transforms'):
            self.assertEqual(self.row('p01b')[key],old[key])
        self.assertEqual(self.row('p01a'),unchanged)
        self.assertEqual(self.row('prop-cloud')['colors']['white'],'#ccffff')
        self.assertEqual(book_library.screening(self.folder),reader)
        self.assertEqual(self.rebuild()['rebuilt'],dict(assets=[],scenes=[]))
        self.assertEqual(len(self.calls),1)

    def test_replacement_cache_reset_and_scene_override(self):
        initial=self.row('p01b')
        raw=(self.models/'p01b.glb').read_bytes()
        index=(self.root/'index.json').read_bytes()
        path=server.store_media(self.folder,'model',glb('alt'))
        child=server.store_media(self.folder,'model',glb('rig'))
        self.save('prop-cloud',model=path)
        first=self.row('p01b')
        self.assertNotEqual(first['model'],initial['model'])
        self.assertFalse(first.get('replaced'))
        self.save('p01b',model=first['model'],hiddenParts=['Edit_Cat'])
        self.save('prop-cloud',model=path,colors={'wool':'#aaaaaa'})
        self.assertEqual(len(self.calls),1)
        self.save('child',model=child)
        self.assertEqual(self.calls[-1],{'p01a','p01b'})
        self.assertNotEqual(first['model'],self.row('p01b')['model'])
        self.assertEqual(set(self.row('p01b')['assembled']),{'child','prop-cloud'})
        self.save('child')
        self.assertEqual(first['model'],self.row('p01b')['model'])
        self.save('prop-cloud')
        self.assertEqual(self.row('p01b')['model'],initial['model'])
        self.assertEqual(self.row('p01b')['hiddenParts'],['Edit_Cat'])
        self.assertEqual((self.models/'p01b.glb').read_bytes(),raw)
        self.assertEqual((self.root/'index.json').read_bytes(),index)

    def test_conflicts_and_validation(self):
        before=self.catalog()
        self.save('child',transforms={'Head':[0,0,0,0,-5,0,1]})
        self.assertIsNone(self.rebuild(before['version']))
        (self.models/'prop-cloud.glb').write_bytes(b'broken')
        with self.assertRaisesRegex(ValueError,'GLB'):
            self.rebuild()
        path=server.store_media(self.folder,'model',glb('alt'))
        with patch.object(scene_updates,'_assemble',side_effect=ValueError('不兼容')):
            with self.assertRaisesRegex(ValueError,'不兼容'):
                self.save('prop-cloud',model=path)
        self.assertFalse(self.row('prop-cloud').get('replaced'))
        self.assertFalse(self.calls)

    def test_input_changed_during_rebuild(self):
        old=self.catalog()
        path=self.models/'child.glb'
        path.write_bytes(glb('a'))
        def concurrent(*args):
            result=self.assemble(*args)
            path.write_bytes(glb('b'))
            return result
        with patch.object(scene_updates,'_assemble',concurrent):
            self.assertIsNone(self.rebuild())
        self.assertEqual(old,self.catalog())

    def test_commit_rolls_back_working_files(self):
        file=self.models/'p01a.glb'
        prior=file.read_bytes()
        incoming=self.root/'updated.glb'
        incoming.write_bytes(glb('new'))
        with self.assertRaises(FileNotFoundError):
            scene_updates._commit(self.root,[(incoming,file),(self.root/'missing',self.root/'index.json')])
        self.assertEqual(file.read_bytes(),prior)

    def test_handler_uses_revision_and_same_api_for_desktop(self):
        raw=b'{"rebuild":true}'
        def post(version):
            request=SimpleNamespace(command='POST',path='/api/window-snow/book-library',
                server=SimpleNamespace(server_port=0),rfile=io.BytesIO(raw),
                headers={'Host':'localhost:0','Content-Length':str(len(raw)),'X-Revision':version},
                send=lambda payload,code=200:(code,payload))
            with patch.object(server,'STORIES',self.folder.parent):
                return server.Handler.handle_request(request)
        self.assertEqual(post('old')[0],409)
        code,payload=post(self.catalog()['version'])
        self.assertEqual((code,payload['rebuilt']['scenes']),(200,[]))

    def install_shot(self):
        path=self.models/'p01a.glb'
        path.write_bytes(scene_glb())
        index=book_library.read(self.root,'index.json',{})
        index['p01a']['model']=server.store_media(self.folder,'model',path.read_bytes())
        scene_updates._write(self.root/'index.json',index)

    def test_camera_and_layout_survive_reloading_and_master_changes(self):
        self.install_shot()
        first=self.catalog()
        prior=self.row('p01a')
        self.assertNotIn('p01a',self.row('prop-cloud')['instances'])
        entries=[dict(id='Edit_Add_1',asset='prop-cloud',label='云朵 1'),
                 dict(id='Edit_Add_2',source='Edit_Desk.001',label='课桌 2'),
                 dict(id='Edit_Add_child_1',asset='child',label='新增小演员')]
        layout=dict(instances=entries,hiddenParts=['Edit_Desk.001','Edit_Add_1'],
                    camera=dict(eye=[1,2,3],look=[0,0,0],lens=46),
                    transforms={'Edit_Add_2':[1,2,3,0,90,0,1],'Edit_Add_child_1':[1,0,0,0,0,0,.5]})
        saved=self.save('p01a',**layout)
        self.assertEqual(saved,self.catalog())
        self.assertNotEqual(saved['version'],first['version'])
        self.assertNotEqual(saved['modelVersion'],first['modelVersion'])
        self.assertEqual(self.row('prop-cloud')['instances']['p01a'],1)
        self.assertEqual(self.row('p01a')['original'],prior['original'])
        self.assertNotIn('camera',self.row('p01a')['original'])
        self.assertNotIn('instances',self.row('p01a')['original'])
        self.assertFalse((self.folder/'book-assets.json').exists())
        self.assertEqual(self.row('p01a')['eye'],prior['eye'])
        self.save('prop-cloud',colors={'wool':'#dddddd'})
        for key,value in layout.items():
            self.assertEqual(self.row('p01a')[key],value)
        request=dict(id='p01a',published=True,reset=True)
        self.assertIsNone(book_library.catalog(self.folder,self.book,server.digest,request,saved['version']))
        self.save('p01a')
        self.assertEqual(self.row('p01a'),prior)
        self.assertNotIn('p01a',self.row('prop-cloud')['instances'])
        self.assertEqual(self.row('prop-cloud')['colors'],{'wool':'#dddddd'})
        self.save('prop-cloud')
        self.assertEqual(first,self.catalog())

    def test_bad_layout_and_old_editions_cannot_write(self):
        self.install_shot()
        prior=self.catalog()
        added=dict(id='Edit_Add_01',asset='prop-cloud',label='云朵')
        copy=dict(id='Edit_Add_02',source='Edit_Desk.001',label='课桌')
        pose=dict(eye=[1,3,7],look=[0,1,0],lens=45)
        for changed in (
                None, 'bad', {}, [None], [added,added], [copy,dict(added,id=copy['id'])],
                [dict(added,source='Edit_Desk.001')], [dict(added,transform=[])],
                [dict(added,id='Edit_Add_Reserved')], [dict(added,id='Edit_Add_')],
                [dict(added,id='Edit_Add_../a')], [dict(added,id='Edit_Add_'+'x'*65)],
                [dict(added,id='Edit_Desk.001')], [dict(added,label=' ')], [dict(added,label='x'*61)],
                [dict(added,asset='p01b')], [dict(added,asset='prop-unavailable')],
                [dict(added,asset='adult')], [dict(added,asset=None)], [dict(copy,source='Head')],
                [dict(copy,source='Edit_Inactive')], [dict(copy,source='Edit_NotReal')],
                [added,dict(copy,source=added['id'])], [dict(added,id=f'Edit_Add_{n}') for n in range(65)]):
            with self.subTest(entries=str(changed)[:64]), self.assertRaises(ValueError):
                self.save('p01a',instances=changed)
        for args in (dict(instances=[],hiddenParts=['Edit_Add_01']),
                     dict(transforms={'Edit_Add_missing':[0,0,0,0,0,0,1]}),
                     dict(camera=dict(pose,lens=False)),dict(camera=dict(pose,look=pose['eye'])),
                     dict(camera=dict(pose,eye=[0,0,float('nan')])),dict(camera=None)):
            with self.assertRaises(ValueError):
                self.save('p01a',**args)
        for values in (dict(camera=pose),dict(instances=[added])):
            with self.assertRaises(ValueError):
                self.save('child',**values)
            old=dict(id='p01a',item=dict(title='旧教室',kind='scene',**values))
            with self.assertRaises(ValueError):
                book_library.catalog(self.folder,self.book,server.digest,old,prior['version'])
        self.assertEqual(prior,self.catalog())

    def test_copy_source_protected_during_update(self):
        self.install_shot()
        before=self.save('p01a',instances=[dict(id='Edit_Add_X',source='Edit_Desk.001',label='课桌')])
        (self.models/'p01a.glb').write_bytes(glb('lost'))
        with self.assertRaisesRegex(ValueError,'Edit_Desk.001'):
            self.rebuild()
        self.assertEqual(before,self.catalog())

    def test_assembled_layout_survives_gui_replacement_and_local_rebuild(self):
        layout=dict(instances=[dict(id='Edit_Add_C',asset='child',label='孩子')],
                    transforms={'Edit_Add_C':[0,1,2,3,4,5,1]},
                    camera=dict(eye=[0,1,2],look=[.2,.3,.4],lens=65))
        self.save('p01b',**layout)
        initial=self.row('p01b')
        self.save('prop-cloud',model=server.store_media(self.folder,'model',glb('swap')))
        linked=self.row('p01b')
        self.assertNotEqual(linked['model'],initial['model'])
        (self.models/'child.glb').write_bytes(glb('rig'))
        self.rebuild()
        rebuilt=self.row('p01b')
        self.assertNotEqual(rebuilt['model'],linked['model'])
        self.save('prop-cloud')
        for row in (linked,rebuilt,self.row('p01b')):
            for key,value in layout.items():
                self.assertEqual(row[key],value)

