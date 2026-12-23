"""Authoring companion. Eight scenes share the indoor objects and materials."""
from pathlib import Path
import bpy, sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import render_layers as proof

names={'shell':'01　木屋 · 空屋','furniture':'02　木屋 · 陈设','village':'03　云村 · 透光的小屋',
       'desk':'04　抽信 · 小火车','mix':'05　配料 · 玻璃器皿','sky':'06　撕纸 · 天窗',
       'mirror':'07　衣帽镜 · 整装','star':'08　翻掌 · 星星'}
parts={'clouds':'极光与星空','village_ring':'棉云、小屋与灯桥','room':'空屋 · 墙窗与梁柱',
       'furniture':'信架、灯、窗边椅与时钟','workbench':'胡桃木长桌','village':'驯鹿、雪橇与主屋',
       'desk':'信件与火车','mix':'配料与铜盘','sky':'双手、纸样与天窗',
       'mirror':'镜柜与穿戴层','star':'手套特写'}
cache={}
load=proof.read
def layer(name,scale=1,dy=0,right=False,hidden=()):
    scene=bpy.context.scene
    key=(name,scale,dy,right,hidden)
    if key in cache:
        scene.collection.children.link(cache[key])
        return
    collection=bpy.data.collections.new(parts[name]+(' · 窗外' if scale>1 else ''))
    cache[key]=collection
    scene.collection.children.link(collection)
    load(name,scale,dy,right,hidden)
    for obj in list(bpy.context.selected_objects):
        collection.objects.link(obj)
        for other in list(obj.users_collection):
            if other!=collection:other.objects.unlink(obj)
        if obj.hide_render:obj.hide_viewport=True

def verify():
    scenes={k:bpy.data.scenes[n] for k,n in names.items()}
    for k in ['room','furniture','workbench']:
        col=bpy.data.collections[parts[k]]
        assert len(col.objects)>0
        for scene in ('desk','mix','sky','mirror','star'):
            assert scenes[scene].collection.children.get(parts[k])==col
    for k,scene in scenes.items():
        assert scene.camera and scene.camera.type=='CAMERA'
        assert scene.objects.get('WS_wish') is not None if k=='desk' else not scene.objects.get('WS_wish')
        print('scene',k,'objects',len(scene.objects),'collections',len(scene.collection.children))
    for img in bpy.data.images:
        if img.source=='FILE' and img.filepath and img.has_data:assert img.packed_file,img.filepath
    assert not bpy.data.texts
    print('Linked interiors and packed resources verified')

if __name__=='__main__':
    if '--verify' in sys.argv:
        verify()
    else:
        proof.read=layer
        bpy.ops.wm.read_factory_settings(use_empty=True)
        first=bpy.context.scene
        for key,label in names.items():
            scene=first if key=='shell' else bpy.data.scenes.new(label)
            scene.name=label
            bpy.context.window.scene=scene
            proof.frame(key,edit=True)
            rig=bpy.data.collections.new('摄影机与灯光 · '+key)
            scene.collection.children.link(rig)
            for obj in list(scene.objects):
                if obj.type not in ('LIGHT','CAMERA'):continue
                rig.objects.link(obj)
                for old in list(obj.users_collection):
                    if old!=rig:old.objects.unlink(obj)
            scene.camera.name='镜头 · '+label
            scene.render.resolution_x=1600
            scene.render.resolution_y=900
            scene.cycles.samples=32
            scene.render.filepath='//proofs/'+key+'.jpg'
            bpy.ops.object.select_all(action='DESELECT')
        bpy.context.window.scene=bpy.data.scenes[names['desk']]
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.camera=bpy.context.scene.camera
                space.region_3d.view_perspective='CAMERA'
                space.clip_start=.02
                space.clip_end=150
                space.overlay.show_overlays=False
                space.shading.color_type='MATERIAL'
        bpy.ops.file.pack_all()
        verify()
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(here/'云上工坊-分层.blend'),compress=True)
