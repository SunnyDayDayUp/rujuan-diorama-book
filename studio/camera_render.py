"""Persistent Cycles jobs shared by the Electron profiles and local HTTP desk."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time
import uuid

from camera_views import check_pose, scene_model

JOB_ID = re.compile(r'[0-9]{19}-[a-f0-9]{12}')
PENDING = ('starting', 'rendering', 'encoding', 'cancelling')


def checked(path):
    if path.is_symlink():
        raise ValueError('精渲路径错误')
    return path


def paths(folder, scene):
    model = scene_model(folder, scene)
    source = checked(checked(folder/'source')/'40.blend')
    script = checked(checked(folder/'classroom')/'render_loop.py')
    storage = checked(checked(folder/'camera-renders')/(scene+'-'+Path(model).stem))
    return model, source, script, storage


def movie(folder, scene, filename):
    directory = paths(folder, scene)[-1]
    if not filename.endswith('.webp') or not JOB_ID.fullmatch(filename[:-5]):
        raise ValueError('精渲文件名错误')
    job = checked(directory/filename[:-5])
    clip = checked(job/'loop.webp')
    if not clip.is_file():
        raise ValueError('精渲动画尚未生成')
    return clip


def executable(name):
    # Finder does not necessarily pass the user's login PATH to Electron.
    search = os.pathsep.join([os.environ.get('PATH', ''), '/opt/homebrew/bin',
                              '/usr/local/bin', '/Applications/Blender.app/Contents/MacOS'])
    path = shutil.which(name, path=search)
    if not path:
        raise ValueError('没有找到 Blender，请先安装 Blender。' if name == 'blender'
                         else '没有找到 img2webp，请安装 WebP 编码工具。')
    return str(Path(path).absolute())


def read(path):
    return json.loads(checked(path).read_text(encoding='utf-8'))


def alive(job):
    pid = int(checked(job/'pid').read_text())
    if os.name == 'posix':
        try:
            os.kill(pid, 0)  # Only probe for existence. Cancellation never signals an external PID.
        except ProcessLookupError:
            return False
    latest = job/'progress.json'
    if not latest.exists():
        latest = job/'request.json'
    return time.time()-latest.stat().st_mtime < 3600


def status(storage):
    if not storage.exists():
        return None, []
    # A request is published only after its worker has a PID. The finished
    # movie is renamed atomically, so a partial frame sequence is never served.
    current, finished = None, []
    for job in sorted(storage.iterdir(), reverse=True):
        if not JOB_ID.fullmatch(job.name) or job.is_symlink() or not (job/'pid').is_file():
            continue
        request = read(job/'request.json')
        info = dict(id=job.name, pose=request['pose'], started=request['started'])
        if checked(job/'loop.webp').is_file():
            finished.append(info)
            if not current:
                current = dict(info, phase='ready', count=48)
            continue
        if current:
            continue
        progress = job/'progress.json'
        state = read(progress) if progress.exists() else dict(phase='starting', count=0)
        if state['phase'] in PENDING:
            if not alive(job):
                state.update(phase='failed', message='Blender 已停止，未生成完整循环。请重新精渲。')
            elif (job/'cancel').exists():
                state.update(phase='cancelling')
        current = dict(info, **state)
    return current, finished


def start(storage, source, script, model, pose):
    check_pose(pose)
    if not source.is_file() or not script.is_file():
        raise ValueError('缺少教室 Blender 工程或渲染脚本')
    blender, encoder = executable('blender'), executable('img2webp')
    if shutil.disk_usage(storage).free < 220*1024*1024:
        raise ValueError('可用空间不足，请为精渲预留至少 220 MB。')
    job = storage/f'{time.time_ns():019d}-{uuid.uuid4().hex[:12]}'
    job.mkdir()
    request = dict(model=model, started=int(time.time()*1000), pose=pose)
    (job/'request.json').write_text(json.dumps(request), encoding='utf-8')
    args = [blender, '-b', '-t', '5', '--factory-startup', '-noaudio', '--disable-autoexec',
            '--python-exit-code', '1', str(source.resolve()), '-P', str(script.resolve()),
            '--', str(job.resolve()), encoder]
    # The Python desktop bridge exits after replying. Never retain its pipes
    # in Blender or Electron would wait for the whole movie before returning.
    with (job/'blender.log').open('wb') as log:
        proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                cwd=str(job), close_fds=True, start_new_session=True)
    (job/'worker.tmp').write_text(str(proc.pid))
    (job/'worker.tmp').replace(job/'pid')
    # The long-lived HTTP handler also needs to reap the child.
    threading.Thread(target=proc.wait, daemon=True).start()


def jobs(folder, scene, digest, update=None, version=None):
    model, source, script, storage = paths(folder, scene)
    revision = digest(dict(model=model, source=source.stat().st_mtime_ns if source.is_file() else 0))
    if update is not None:
        if update.get('model') != model or version != revision:
            raise ValueError('教室模型或源文件已更改，请重新打开取景。')
        storage.mkdir(parents=True, exist_ok=True)
        # There can be several short-lived bridge processes in two apps.
        with checked(storage/'.lock').open('a') as lock:
            if os.name == 'posix':
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX)
            latest, _ = status(storage)
            busy = latest and latest['phase'] in PENDING
            if update.get('action') == 'start' and set(update) == {'action', 'model', 'pose'}:
                if busy:
                    raise ValueError('此镜头正在精渲，请等待完成或取消。')
                start(storage, source, script, model, update['pose'])
            elif update.get('action') == 'cancel' and set(update) == {'action', 'model', 'id'}:
                if not busy or update['id'] != latest['id']:
                    raise ValueError('当前任务已结束或发生变化。')
                checked(storage/latest['id']/'cancel').touch()
            else:
                raise ValueError('未知精渲操作')
    current, finished = status(storage)
    return dict(version=revision, model=model, current=current, finished=finished)
