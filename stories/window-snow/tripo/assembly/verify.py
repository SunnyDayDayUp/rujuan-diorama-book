"""Read-only checks for the assembled edition, including shared geometry."""
import argparse
import json
from pathlib import Path
from collections import Counter, defaultdict
from build import check
from stage import Asset, BOOK, HERE, LIBRARY, matrix, np, digest
from mesh import Source
from child_poses import KEYS as CHILD_SHOTS


def world(asset,index):
    frame = np.eye(4)
    while index is not None:
        frame = matrix(asset.nodes[index])@frame
        index = asset.parents.get(index)
    return frame


def mounted_meshes(asset,key):
    for i,node in enumerate(asset.nodes):
        if node.get('extras',{}).get('template')==key:
            yield tuple(asset.nodes[j]['mesh'] for j in asset.under(i) if 'mesh' in asset.nodes[j])


def streams(asset,mesh_ids):
    for i in mesh_ids:
        for p in asset.doc['meshes'][i]['primitives']:
            for title,j in sorted(p['attributes'].items()):
                attr = asset.doc['accessors'][j]
                yield title,attr['count'],digest(asset.view(attr['bufferView']))


def compare_original(scene,asset):
    for slot in scene.edits:
        assert np.allclose(world(scene,scene.edits[slot]),world(asset,asset.edits[slot])),slot
    for i,camera in enumerate(scene.nodes):
        if 'camera' in camera:
            j, = [j for j,n in enumerate(asset.nodes) if n.get('camera')==camera['camera']]
            assert np.allclose(world(scene,i),world(asset,j))
    # Reused bytes, such as a common fabric normal map, should not be copied
    # for every inserted asset. Check the actual image streams.
    images = [digest(asset.view(im['bufferView'])) for im in asset.doc.get('images',[])]
    assert len(set(images))==len(images),asset.path
    for skin in asset.doc.get('skins',[]):
        bind = asset.doc['accessors'][skin['inverseBindMatrices']]
        assert bind['type']=='MAT4' and bind['count']==len(skin['joints'])


def check_pen(asset,key):
    """Cast the physical nib on the triangles of the receiving sheet."""
    surface={'p01a':'Edit_Exercise','p02a':'Edit_Wish','p03c-write':'Edit_Letter'}[key]
    pencil='Edit_BluePen' if key=='p03c-write' else 'Edit_Pen'
    frame=np.linalg.inv(world(asset,asset.edits[surface]))
    geometry=object.__new__(Source)
    geometry.g,geometry.bin=asset.doc,asset.bin
    def triangles(name):
        for i in asset.under(asset.edits[name]):
            n=asset.nodes[i]
            if 'mesh' not in n:
                continue
            pose=frame@world(asset,i)
            for p in asset.doc['meshes'][n['mesh']]['primitives']:
                points=geometry.attr(p['attributes']['POSITION'])
                faces=geometry.attr(p['indices']).reshape(-1,3)
                yield (points@pose[:3,:3].T+pose[:3,3])[faces]
    points=np.concatenate(list(triangles(pencil))).reshape(-1,3)
    tip=points[points[:,1].argmin()]
    def cross(a,b):
        return a[:,0]*b[:,2]-a[:,2]*b[:,0]
    heights=[]
    for face in triangles(surface):
        a,b,c=face.transpose(1,0,2)
        u,v,d=b-a,c-a,tip-a
        det=cross(u,v)
        det[abs(det)<1.e-10]=np.nan
        s,t=cross(d,v)/det,cross(u,d)/det
        inside=(s>=0)&(t>=0)&(s+t<=1)
        heights.extend((a[:,1]+s*u[:,1]+t*v[:,1])[inside])
    assert heights and abs(tip[1]-max(heights))<.001,(key,tip,heights)


def check_child(asset,key):
    child=asset.edits['Edit_Child']
    chains={}
    geometry=object.__new__(Source)
    geometry.g,geometry.bin=asset.doc,asset.bin
    for i in asset.under(child):
        node=asset.nodes[i]
        if 'skin' not in node:
            continue
        skin=asset.doc['skins'][node['skin']]
        if not skin.get('name','').startswith('六岁 · '):
            continue
        bone=asset.nodes[skin['skeleton']]['name'].split(':')[-1]
        chains[bone]=skin
        for p in asset.doc['meshes'][node['mesh']]['primitives']:
            labels=geometry.attr(p['attributes']['JOINTS_0'])
            weights=geometry.attr(p['attributes']['WEIGHTS_0'])
            assert labels.max()<len(skin['joints']), (key,bone)
            assert np.allclose(weights.sum(axis=1),1,atol=1.e-5),(key,bone)
    assert {'Hips','Neck','LeftArm','RightArm','LeftHand','RightHand'}<=chains.keys(),(key,chains.keys())
    for side in ('Left','Right'):
        joints=chains[side+'Hand']['joints']
        assert len(joints)==21 and len(set(joints))==21,(key,side)
    if key in ('p01a','p02a','p03c-write'):
        check_pen(asset,key)
    if key=='p01a':
        clip=next(c for c in asset.doc['animations'] if c['name']=='Whisper')
        for channel in clip['channels']:
            target=channel['target']
            node=asset.nodes[target['node']]
            if target['path']=='weights' and node['name']=='脸部 · 16':
                mesh=asset.doc['meshes'][node['mesh']]
                assert mesh['extras']['targetNames']==['Blink','Listen']
                assert all(len(p['targets'])==2 for p in mesh['primitives'])
                data=geometry.attr(clip['samplers'][channel['sampler']]['output']).reshape(-1,2)
                assert np.allclose(data.max(0),1) and np.allclose(data.min(0),0)
                break
        else:
            raise AssertionError('缺少眨眼和抬眉动作')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--library',type=Path,default=LIBRARY)
    library = parser.parse_args().library
    report = json.loads(((HERE if library==LIBRARY else library)/'assembly.json').read_text())
    catalog = json.loads((HERE.parent/'props/catalog.json').read_text())
    scenes = {k:v for k,v in json.loads((BOOK/'spread-assets.json').read_text())['items'].items()
              if v['kind']=='scene'}
    assert set(report)==set(scenes) and len(scenes)==27
    actors,uses = set(),Counter()
    evidence = defaultdict(dict)
    for key,item in scenes.items():
        data = report[key]
        path = library/(key+'.glb')
        src = Asset(BOOK/item['model'])
        asset = Asset(path)
        stats = dict(villages=data['villages'])
        check(path,src,stats)
        for name,value in stats.items():
            assert value==data[name],(key,name)
        compare_original(src,asset)
        assert not data['poses'],(key,data['poses'])
        if key in CHILD_SHOTS:
            check_child(asset,key)
        if key in ('p05a','p06a'):
            assert any(a['name']=='FeltIdle' and a['channels'] for a in asset.doc['animations']),key
        recorded = Counter(n.get('extras',{}).get('template') for n in asset.nodes
                           if 'template' in n.get('extras',{}))
        assert recorded==data['instances'],key
        uses.update(recorded)
        for _,name,mode in data['mounts']:
            if mode=='person':
                actors.add(name)
            if name in ('prop-house','prop-eraser','prop-invitation','prop-letter','prop-train','prop-mirror'):
                meshes = next(mounted_meshes(asset,name))
                assert meshes
                evidence[name,mode if name=='prop-eraser' else None][key] = tuple(streams(asset,meshes))
        if key=='p01a':
            assert stats['sourceChannels']==20 and stats['animationChannels']>=25
            assert recorded['prop-exercise']==1
            for prefix in ('Edit_Table_','Edit_Seat_'):
                shared = [n['mesh'] for n in asset.nodes if n.get('name','').startswith(prefix)]
                assert len(shared)==16 and len(set(shared))==1
        if key in ('p01b','p06a'):
            cat,roof = asset.edits['Edit_Cat'],asset.edits['Edit_RepairShop']
            assert cat in asset.under(roof) and asset.box(cat) is not None
            assert recorded['prop-cat']==1
        if key in ('p04a','p04b','p04c','p07a','p07b','p07c','p07d'):
            assert recorded['prop-carton']==1
        if key=='p04c' and catalog['prop-cloud']['mode']=='tripo':
            sets = list(mounted_meshes(asset,'prop-cloud'))
            assert len(sets)==86 and len(set(sets))==3
        if key in ('p05a','p05b1','p05b2','p05b3'):
            assert data['villages']==(16 if key=='p05a' else 11)
    for asset,by_scene in evidence.items():
        assert len(set(by_scene.values()))==1,(asset,list(by_scene))
    for tag,shots in {
            ('prop-invitation',None):('p04a','p07d'),
            ('prop-letter',None):('p03c','p03c-write'),
            ('prop-house',None):('p01b','p06a'),
            ('prop-train',None):('p05b1','p05b2','p05b3'),
            ('prop-eraser','short'):('p06b2','p07d'),
            ('prop-eraser','long'):('p06b1','p06b3'),
            ('prop-mirror',None):('p05b4','p05b5')}.items():
        assert set(shots)<=set(evidence[tag]),tag
    print('场景',len(report),'编辑锚点',sum(v['anchors'] for v in report.values()),
          '母件实例',sum(uses.values()),'库内道具',len(uses.keys() & catalog.keys()))
    print('已装配人物',sorted(actors))
    print('未单独装配的道具',sorted(catalog.keys()-uses.keys()))


if __name__=='__main__':
    main()
