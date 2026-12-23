"""Background-only S01A job. Run by studio/camera_render.py in a fresh job directory."""
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

import bpy
from mathutils import Vector


def blender_point(values):
    # Three.js / glTF is Y-up. The source camera and set are Blender Z-up.
    x, y, z = values
    return Vector((x, -z, y))


def write_state(job, phase, count, message=''):
    state = dict(phase=phase, count=count, message=message)
    temp = job/'progress.tmp'
    temp.write_text(json.dumps(state, ensure_ascii=False), encoding='utf-8')
    temp.replace(job/'progress.json')


def render(job, encoder):
    frames = [job/f'f{n:02d}.png' for n in range(48)]
    partial = job/'partial.webp'
    count = 0
    try:
        pose = json.loads((job/'request.json').read_text(encoding='utf-8'))['pose']
        scene = bpy.context.scene
        camera = scene.camera
        eye, target = blender_point(pose['eye']), blender_point(pose['look'])
        camera.location = eye
        camera.rotation_euler = (target-eye).to_track_quat('-Z', 'Y').to_euler()
        data = camera.data
        data.lens = pose['lens']
        data.sensor_fit = 'HORIZONTAL'
        data.sensor_width = 36
        data.dof.focus_object = None
        data.dof.focus_distance = (target-eye).length
        data.dof.use_dof = data.dof.focus_distance < 23
        scene.render.engine = 'CYCLES'
        scene.render.use_persistent_data = True
        scene.render.resolution_percentage = 100
        scene.render.resolution_x = 1088
        scene.render.resolution_y = 680
        scene.cycles.samples = 16
        scene.cycles.use_denoising = True
        scene.cycles.use_animated_seed = False
        scene.render.image_settings.file_format = 'PNG'
        scene.render.image_settings.color_mode = 'RGB'
        scene.render.image_settings.color_depth = '8'
        print('S01A', pose, 'Blender', tuple(eye), tuple(target), flush=True)
        args = [encoder, '-loop', '0', '-sharp_yuv', '-lossy', '-q', '94', '-m', '4']
        write_state(job, 'rendering', 0)
        # Frame 49 duplicates frame 1 and must never be included in the WebP.
        for n, path in enumerate(frames):
            if (job/'cancel').exists():
                write_state(job, 'cancelled', count)
                return
            scene.frame_set(n+1)
            scene.render.filepath = str(path)
            if 'FINISHED' not in bpy.ops.render.render(write_still=True) or not path.is_file():
                raise RuntimeError('未能输出完整的 PNG 序列。')
            delay = round((n+1)*1000/12)-round(n*1000/12)
            args += ['-d', str(delay), str(path)]
            count += 1
            write_state(job, 'rendering', count)
        if not (job/'cancel').exists():
            write_state(job, 'encoding', count)
            subprocess.run([*args, '-o', str(partial)], check=True, timeout=180)
        if (job/'cancel').exists():
            write_state(job, 'cancelled', count)
            return
        if not partial.is_file() or partial.stat().st_size < 100:
            raise RuntimeError('未能写入动画。')
        partial.replace(job/'loop.webp')
        write_state(job, 'ready', count)
    except Exception:
        traceback.print_exc()
        write_state(job, 'failed', count, '动画合成失败，请检查 WebP 编码器和可用空间。' if count == 48 else 'Blender 渲染失败，请检查源文件和可用空间。')
        raise
    finally:
        for file in [*frames, partial]:
            file.unlink(missing_ok=True)


if __name__ == '__main__':
    path, executable = sys.argv[sys.argv.index('--')+1:]
    render(Path(path), executable)
