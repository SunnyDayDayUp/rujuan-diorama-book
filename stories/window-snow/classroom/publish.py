"""Prepare S01A assets in an editorial copy. Never approve a book or change another cut."""
import hashlib,json,shutil,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
work=Path(sys.argv[1]).resolve()
build=work/'build'
def media(file):
    path='media/'+hashlib.sha256(file.read_bytes()).hexdigest()+file.suffix
    if not (root/path).exists():shutil.copyfile(file,root/path)
    return path
def save(name,record):
    dest=root/name
    tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    tmp.replace(dest)
if sys.argv[2]=='room':
    index=json.loads((root/'spread-assets.json').read_text())
    for key,item in index['items'].items():
        if item.get('source')!=40:continue
        item['model']=media(build/'40.glb')
        if key=='p01a':
            item.update(lens=56,whisper=True,image=media(build/'hero.jpg'),
                        note='窗边第一排。手拢到嘴边，说了两句。孩子眨眼，停笔，慢半拍抬起头。')
    save('spread-assets.json',index)
    shutil.copyfile(build/'40.blend',root/'source/40.blend')
elif sys.argv[2]=='page':
    book=json.loads((root/'book.json').read_text())
    edition=json.loads((root/'edition.json').read_text())
    slot='roof-mini'
    model=book['assets'][slot]
    if model!=edition['candidates'][slot] or model.get('approved') or book.get('approved'):
        raise ValueError('The first page has changed. Reconcile the candidate in a working copy.')
    page=next(p for p in edition['items'] if p['slot']==slot)
    page['model']=media(work/'animated/roof-mini.glb')
    model.update(model=page['model'],editionCandidate=page['model'],prototypePreview=media(build/'hero.jpg'))
    edition['candidates'][slot]=model
    shot=json.loads((root/'spread-assets.json').read_text())['items']['p01a']
    tiles=[media(build/f'plate{n}.webp') for n in range(8)] if (build/'plate7.webp').exists() else []
    page['classroom']=dict(model=shot['model'],eye=shot['eye'],look=shot['look'],lens=shot['lens'],
                            frameRate=12,frameCount=48,columns=3,rows=2,plates=tiles)
    save('edition.json',edition)
    save('book.json',book)

