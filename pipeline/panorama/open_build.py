"""Rebuild the open-asset edition offline, without submitting generation jobs."""
import os
from pathlib import Path
from moonlight import surround
from open_assets import ROOT, SOURCE, Valley
from open_valley import land, forest, rocks, undergrowth, reeds, thickets, gravel, rng
from walking_tiger import tiger

from hilltop import STEM, EYE, PITCH, FOV, SKY_DROP, SKY_YAW, ROARS, FADE, END, PAUSE, LEAVE


def build():
    out = Path(os.environ.get('RUJUAN_OUT',ROOT/'build'))
    out.mkdir(parents=True,exist_ok=True)
    file = out/(STEM+'.glb')
    scene = Valley()
    licenses = [f.read_text() for f in sorted(SOURCE.glob('*-LICENSE.txt'))]
    scene.doc['asset']['copyright'] = 'Walking Tiger (Mint) and Poly Haven assets: CC0.\\n'+'\\n'.join(licenses)
    rng.seed(202612)
    scene.doc['scenes'][0]['extras'] = dict(eye=EYE,pitch=PITCH,verticalFov=FOV,
        clearing=[-15.8,-18.1],sky=[28.4+SKY_YAW,15.4-SKY_DROP],roadPitch=-7,
        entryYaw=180,lookBackYaw=0,waitForLookBack=1.8,playOnce=True,returnStart=FADE,
        returnEnd=END,roars=ROARS,linger=[PAUSE,LEAVE],nightLighting=True)
    surround(scene,EYE,SKY_DROP,SKY_YAW)
    for make in (land,forest,rocks,undergrowth,reeds,thickets,gravel,tiger):
        make(scene)
    scene.save(file)
    print(file, file.stat().st_size, 'bytes')


if __name__=='__main__':
    build()
