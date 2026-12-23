"""Lossless geometric crops from the book's own model sheets. No re-illustration."""
from pathlib import Path
import json, subprocess, shutil
book=Path(__file__).resolve().parents[2]
data={**json.loads((book/'studio-assets.json').read_text()),**json.loads((book/'spread-assets.json').read_text())['items']}
dest=book/'tripo/inputs'
def crop(key,path,top,left,width,height,view):
    target=dest/key/(view+path.suffix)
    target.parent.mkdir(exist_ok=True,parents=True)
    offset=left==0 or top==0
    if offset:
        if left==0:left,width=1,width-1
        if top==0:top,height=1,height-1
    if offset or not target.is_file():
        subprocess.run(['sips','-c',str(height),str(width),'--cropOffset',str(top),str(left),str(path),'--out',str(target)],check=True,stdout=subprocess.DEVNULL)
for key,v in data.items():
 if key in ['deskmate','reindeer','courier','cyclist','mother']:
    path=book/v['art'] if key=='mother' else book/v['variants'][0]['image']
    boundaries=([0,544,1016,1536] if key=='mother' else [0,474,966,1440] if key in ['cyclist','courier'] else [0,487,948,1440])
    for i,view in enumerate(['front','left' if key=='mother' else 'right','back']):
        crop(key,path,0,boundaries[i],boundaries[i+1]-boundaries[i],1024 if key=='mother' else 702,view)
 if key.startswith('prop-') and 'frame' in v:
    (dest/key).mkdir(exist_ok=True,parents=True)
    if key=='prop-rack_wig':
        shutil.copyfile(book/'art/wig.png',dest/key/'front.png')
        continue
    if v.get('spreadAsset'):
        shutil.copyfile(book/v['image'],dest/key/'study.jpg')
    l,t,w,h,*_=v['frame']
    crop(key,book/v['art'],t,l,w,h,'front')
