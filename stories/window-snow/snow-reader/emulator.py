"""User-initiated launch of the local review build on the existing PICO 6.3 AVD."""
import json
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
APK=ROOT/'pico/app/build/outputs/apk/snow/rujuan-window-snow.apk'
AVD='Pico_Emulator_6_3'
PACKAGE='com.rujuan.reader.snow'

def query(*args):
    raw=subprocess.check_output(['pico-cli',*args,'--format','json'],text=True)
    report=json.loads(raw)
    if report.get('tool_status')!='SUCCESS': raise SystemExit(report.get('summary',raw))
    return report['data']

def main():
    if not APK.is_file(): raise SystemExit('请先按 stories/window-snow/snow-reader/README.md 构建整书试读包。')
    if not shutil.which('pico-cli'): raise SystemExit('未找到本机 pico-cli。')
    info=query('emulator','status')
    if info.get('processRunning'):
        if info.get('state',{}).get('avd')!=AVD or not info.get('adbOnline'):
            raise SystemExit('已有其他模拟器在用，或模拟器尚未就绪。')
        device=info['adbDeviceId']
        if subprocess.check_output(['pico-cli','shell','getprop','sys.boot_completed','--device',device],text=True).strip()!='1':
            raise SystemExit('模拟器还未完成启动。')
    else:
        if AVD not in [x['name'] for x in query('emulator','list')['avds']]:
            raise SystemExit('未找到本地已有的 PICO 6.3 模拟器。')
        print('启动 PICO 模拟器…',flush=True)
        info=query('emulator','start','--avd',AVD)
        if not info.get('bootCompleted'): raise SystemExit('模拟器尚未启动完成。')
        device=info['adbDeviceId']
    targets=query('device','list')['devices']
    if not any(d['id']==device and d['type']=='emulator' and d['state']=='device' for d in targets):
        raise SystemExit('未确认模拟器连接，已停止。')
    print('安装并打开《入卷 · 一扇窗的雪》静音试读版…',flush=True)
    subprocess.run(['pico-cli','app','install',str(APK),'--replace','--device',device],check=True)
    subprocess.run(['pico-cli','app','launch',PACKAGE,'--device',device],check=True)

if __name__=='__main__':
    main()
