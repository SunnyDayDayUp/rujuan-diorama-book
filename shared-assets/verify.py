"""Verify the built-in library in Blender. Never open user imports."""
from pathlib import Path
import bmesh
import bpy

root = Path(__file__).resolve().parent/'items'
for key in ['honey','cloth','cocoa','cream','rose','button','eye',
            'hand-rest','hand-receive','hand-hold','hand-write',
            'felt-honey','felt-cocoa','felt-cloth','felt-flannel','felt-wool']:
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
        for n in marked[0].node_tree.nodes:
            if n.type=='TEX_IMAGE':
                assert n.image.packed_file and n.image.packed_file.size>0,key
    print('Verified',key)
print('All built-in assets verified')
