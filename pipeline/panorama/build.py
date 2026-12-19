"""Build the one-shot moonlit valley. No editor or network required."""
import os
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import Scene
from moonlight import surround
from tiger import tiger
from sgs import pines
import valley

STEM = 'look-back-pano-v0.2'
ROOT = Path(__file__).resolve().parents[2]/'stories/sangetsuki-long'


def build():
    out = Path(os.environ.get('RUJUAN_OUT',ROOT/'build'))
    out.mkdir(parents=True,exist_ok=True)
    file = out/(STEM+'.glb')
    scene = Scene()
    scene.doc['scenes'][0]['extras'] = dict(eye=[0,1.86,0],pitch=-1.4,verticalFov=44,
        entryYaw=180,lookBackYaw=0,waitForLookBack=1.8,playOnce=True,returnStart=27,returnEnd=32,roars=[[15.5,16.7],[17.6,19]])
    for make in (surround,valley.soil,pines,valley.meadow,valley.silvergrass,valley.woods,tiger):
        make(scene)
    scene.save(file)
    print(file, file.stat().st_size, 'bytes')


if __name__ == '__main__':
    build()
