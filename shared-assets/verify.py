"""Verify the built-in library in Blender. Never open user imports."""
from pathlib import Path
import bmesh
import bpy

root = Path(__file__).resolve().parent/'items'
for key in ['honey','cloth','cocoa','cream','rose','button','eye',
            'hand-rest','hand-receive','hand-hold','hand-write',
            'felt-honey','felt-cocoa','felt-cloth','felt-flannel','felt-wool','felt-needle','felt-sherpa']:
    path = root/key/(key+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    assert not bpy.data.libraries
    marked = [a for a in [*bpy.data.objects,*bpy.data.materials] if a.asset_data]
    assert all(a.preview and a.preview.image_size[0]>0 for a in marked),key
    if key.startswith('hand-'):
        assert {o.name for o in marked}=={'Hand_'+key[5:]+'_'+side for side in ('L','R')}
        for ob in marked:
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            assert all(e.is_manifold for e in bm.edges) and all(v.is_manifold for v in bm.verts)
            assert bm.calc_volume(signed=True)>0
            bm.free()
    else:
        assert [a.name for a in marked]==['Little / '+key.removeprefix('felt-')]
        assert marked[0].node_tree.nodes.get('Principled BSDF')
        if key in ('felt-needle','felt-sherpa'):
            layer, = [n.node_tree for n in marked[0].node_tree.nodes if n.type=='GROUP']
            maps = [n.image for n in layer.nodes if n.type=='TEX_IMAGE']
            assert len(maps)==3 and all(i.packed_file and i.colorspace_settings.name=='Non-Color' for i in maps)
            if key == 'felt-sherpa':
                ball = next(o for o in bpy.context.scene.objects if o.name.startswith('Swatch'))
                nodes = ball.modifiers[0].node_group.nodes
                assert any(n.type=='INSTANCE_ON_POINTS' for n in nodes)
                tuft = next(n.inputs['Object'].default_value for n in nodes if n.type=='OBJECT_INFO')
                assert len(tuft.data.polygons)>100
        for n in marked[0].node_tree.nodes:
            if n.type=='TEX_IMAGE':
                assert n.image.packed_file and n.image.packed_file.size>0,key
    print('Verified',key)
print('All built-in assets verified')
