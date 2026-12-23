"""Offline review of a PICO shelf using bindings read directly from the APK.

blender -b --factory-startup --python-exit-code 1 -P pipeline/preview_shelf.py -- app.apk preview.png
"""
import json
import sys
import tempfile
import zipfile
from math import radians
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


def shift(*coords):
    return Matrix.Translation(coords)


def turn(axis):
    return Matrix.Rotation(radians(90), 4, axis)


def add_asset(archive, folder, name, pose):
    glb = folder / 'part.glb'
    glb.write_bytes(archive.read('assets/' + name + '.glb'))
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb), import_pack_images=True)
    # glTF +Y up to Blender +Z up. Keep hierarchy and authored transforms.
    axis = turn('X')
    for obj in set(bpy.context.scene.objects) - before:
        if obj.parent is None:
            obj.matrix_world = axis @ pose @ axis.inverted() @ obj.matrix_world


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def lighting(position, power, size, color):
    bpy.ops.object.light_add(type='AREA', location=position)
    lamp = bpy.context.object
    lamp.data.energy = power
    lamp.data.size = size
    lamp.data.color = color
    aim(lamp, (0, 0, .05))


def preview(apk, path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    with zipfile.ZipFile(apk) as archive, tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        rows = json.loads(archive.read('assets/library.json'))[:5]
        # Match ShelfRow, Binding.unfold(0) and shelfX in the reader.
        add_asset(archive, folder, 'cabinet', shift(0, .056, -.024) @ turn('X')
                  @ Matrix.Diagonal((1, 1.9, 1, 1)))
        for index, row in enumerate(rows):
            x = (index - (len(rows) - 1) * .5) * .098
            pose = shift(x, .056, -.008) @ turn('Y') @ shift(-.125, 0, 0) @ turn('X')
            prefix = 'books/' + row['id'] + '/'
            for part in ('cover', 'back'):
                add_asset(archive, folder, prefix + part, pose)
            add_asset(archive, folder, prefix + 'spine', pose @ shift(-.0025, 0, 0) @ turn('Z'))
            if row.get('locked'):
                add_asset(archive, folder, 'shelf-lock', shift(x, -.043, .137))
    scene.world = bpy.data.worlds.new('Neutral room')
    scene.world.color = (.22, .24, .27)
    bpy.ops.object.camera_add(location=(.055, -1.35, .102))
    scene.camera = bpy.context.object
    aim(scene.camera, (0, 0, .045))
    scene.camera.data.lens = 46
    lighting((-.4, -.6, .64), 11, .52, (1, .92, .83))
    lighting((.54, -.41, .14), 5, .44, (.82, .9, 1))
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 740
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = str(path.resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    preview(*[Path(s) for s in sys.argv[sys.argv.index('--') + 1:]])
