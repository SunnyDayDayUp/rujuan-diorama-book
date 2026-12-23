"""Build an offline before/after proof of the book's authored stills. Requires Netpbm."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from html import escape
import json
from pathlib import Path
import statistics
import subprocess

ROOT = Path(__file__).resolve().parent


def read_assets(root):
    def load(name):
        return json.loads((root/name).read_text())
    paintings = load('book.json')['samples']
    entries = {**load('spread-assets.json')['items'], **load('studio-assets.json')}
    for k, entry in entries.items():
        if not (entry['kind']=='person' or entry['kind']=='scene' and entry.get('spreadAsset')):
            continue
        current = paintings.get(entry.get('sample'), {}).get('image')
        if current and current != entry['art']:
            entry['art'] = current
            entry.pop('frame', None)
        yield k,entry


def frame(path, crop=None):
    """Use a consistent 96×64 area average. JPEG previews are for viewing only."""
    def run(*args, data=None):
        return subprocess.check_output(args, input=data)
    if path.suffix.lower() not in ('.jpg','.jpeg','.png'):
        raise ValueError(f'Expected a PNG or JPEG still, got {path.name}')
    raw = run('pngtopnm' if path.suffix.lower()=='.png' else 'djpeg', str(path))
    if crop:
        raw = run('pamcut', *map(str, crop[:4]), data=raw)
    if raw.split(b'\n',3)[2] != b'255':
        raw = run('pamdepth','255',data=raw)
    small = run('pnmscale','-width','96','-height','64',data=raw)
    pix = small.split(b'\n',3)[-1]
    if len(pix)!=96*64*3:
        raise ValueError(f'Expected RGB data for {path.name}')
    lum, sat, dark = 0,0,0
    for r,g,b in zip(pix[::3],pix[1::3],pix[2::3]):
        y=(.2126*r+.7152*g+.0722*b)/255
        v=max(r,g,b)
        lum+=y
        sat+=1-min(r,g,b)/v if v else 0
        dark+=y<.1
    preview = run('pnmscale','-width','940',data=raw)
    encoded = base64.b64encode(run('cjpeg','-quality','91',data=preview)).decode()
    return encoded, tuple(x/(96*64) for x in (lum,sat,dark))


def measures(values):
    return '　'.join(f'{key} {v:.1%}' for key,v in zip(('亮度','饱和度','暗部'),values))


def report(out, root=ROOT, previous=None):
    items=dict(read_assets(root))
    old=dict(read_assets(previous)) if previous else {}
    scenes=[k for k,v in items.items() if v['kind']=='scene']
    people=sorted((k for k,v in items.items() if v['kind']=='person'),key=lambda k:items[k]['source'])
    keys=scenes+people
    def row(k):
        entry=items[k]
        fields=[('概念图' if k in scenes else '角色参考', root/entry['art'], entry.get('frame'))]
        if k in old:fields.append(('上一版',previous/old[k]['image'],None))
        fields.append(('本次渲染',root/entry['image'],None))
        code='03C 补写' if k=='p03c-write' else entry.get('code','').lstrip('S') or entry['title']
        title=escape(entry['title'])
        views=[]
        for label,path,crop in fields:
            data,values=frame(path,crop)
            subtitle=measures(values) if k in scenes else ''
            views.append((label,values,f'<figure><figcaption><b>{label}</b><small>{subtitle}</small></figcaption>'
                f'<button class="image" aria-label="放大{title}的{label}"><img loading="lazy" alt="{title} · {label}" '
                f'src="data:image/jpeg;base64,{data}"></button></figure>'))
        menu=f'<a href="#{k}">{escape(code)}</a>'
        block=(f'<article id="{k}"><div class="title"><h2>{title}</h2><span>{escape(code)}　/　Blender {entry["source"]}</span></div>'
               f'<div class="frames">{"".join(v[2] for v in views)}</div><p>{escape(entry["note"])}</p></article>')
        return menu,block,{name:values for name,values,_ in views}
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(row,keys))
    means=[]
    for label in rows[0][2]:
        samples=[stats[label] for _,_,stats in rows[:len(scenes)] if label in stats]
        if len(samples)==len(scenes):
            mean=tuple(map(statistics.fmean,zip(*samples)))
            means.append(f'<div><b>{label}</b>　{measures(mean)}</div>')
    document=(ROOT/'review_frames.html').read_text()
    for name,value in [('N',str(len(scenes))),('P',str(len(people))),('MEAN',''.join(means)),
                       ('MENU',''.join(line[0] for line in rows)),('ROWS',''.join(line[1] for line in rows))]:
        document=document.replace('@@'+name+'@@',value)
    out.write_text(document)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--previous',type=Path,help='Earlier window-snow folder with its two indexes and media')
    options=parser.parse_args()
    if options.output.suffix.lower()!='.html':
        parser.error('Use an .html output file')
    report(options.output, previous=options.previous)

