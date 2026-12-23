"""Run inside a fresh background Blender process with the tripo directory as the last argument."""
from pathlib import Path
import math
import sys

import bpy
import numpy as np
from mathutils import Matrix

root = Path(sys.argv[-1]).resolve()
sys.dont_write_bytecode = True
sys.path.insert(0, str(root / "child-06"))
import finger_rig

assert bpy.app.background


def positions(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    chunks = []
    for mesh in meshes:
        obj = mesh.evaluated_get(dg)
        xyz = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
        obj.data.vertices.foreach_get('co', xyz)
        transform = np.array(obj.matrix_world)
        chunks.append(xyz.reshape((-1, 3)) @ transform[:3, :3].T + transform[:3, 3])
    return np.vstack(chunks)


def verify(role, height):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path = root / "library" / (role + ".glb")
    bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=True, bone_heuristic='BLENDER',
                              guess_original_bind_pose=True)
    objects = bpy.context.scene.objects
    rig, = [ob for ob in objects if ob.type == 'ARMATURE']
    meshes = [o for o in objects if o.type == 'MESH' and o.find_armature() == rig]
    assert len(meshes) == (41 if role == 'child' else 1)
    assert len(rig.data.bones) == 65
    assert any(tuple(im.size) == (4096,4096) for im in bpy.data.images)
    assert all(ob.data.uv_layers.active and len(ob.data.materials) for ob in meshes)
    base = positions(meshes)
    assert abs(base[:, 2].min()) < .0001 and abs(base[:, 2].max() - height) < .0001
    labels = []
    for ob in meshes:
        for v in ob.data.vertices:
            assert 1 <= len(v.groups) <= 4
            assert abs(sum(g.weight for g in v.groups) - 1) < .0001
            largest = max(v.groups, key=lambda g: g.weight)
            labels.append(ob.vertex_groups[largest.group].name.split(':')[-1])
    labels = np.array(labels)
    trunk = np.isin(labels, ['Hips','Spine','Spine1','Spine2','Head'])
    print('ASSET', role, len(meshes), sum(len(o.data.polygons) for o in meshes), round(base[:,2].max(),6))
    for side, opposite in [('Left','Right'),('Right','Left')]:
        for bone in ['Arm','ForeArm','Hand','UpLeg','Leg']:
            limb = rig.pose.bones['mixamorig:' + side + bone]
            original = limb.matrix_basis.copy()
            limb.matrix_basis = original @ Matrix.Rotation(math.radians(24),4,'X')
            bpy.context.view_layer.update()
            delta = np.linalg.norm(positions(meshes) - base, axis=1)
            leg = bone.endswith('Leg')
            mobile = labels == side + ('Foot' if leg else 'Hand')
            fixed = (labels == opposite + 'Foot') if leg else trunk
            assert delta[mobile].max() > .001
            assert delta[fixed].max() < .000001
            print('POSE', role, side+bone, round(float(delta[mobile].max())*1000,3),
                  round(float(delta[fixed].max())*1000,5), 'mm')
            limb.matrix_basis = original
            bpy.context.view_layer.update()
    if role == 'child':
        finger_rig.root = root
        finger_rig.resolve()
        finger_rig.check()


for entry, h in [('mother', .9804077), ('deskmate', .9807126), ('child', 1.)]:
    verify(entry, h)
print('Validation passed')

