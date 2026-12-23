"""Build the read-only asset index from story shots and curated figure studies."""
from hashlib import sha256
from pathlib import Path
import json
import struct
import sys

ROOT = Path(__file__).resolve().parent
PEOPLE = [
    ('child','六岁的我','童年','格纹睡衣，短绒脸颊。写信时皱起眉毛，看到雪花时张开手心。','Edit_Child'),
    ('adult','二十年后的我','工坊','雾蓝短绒外套，卷边袖口。做完雪，站到灯镜前，戴上白色假发，再试试红帽子。','Edit_Visitor'),
    ('santa','圣诞老人','工坊','红帽下面露出雪白的卷发，金框眼镜、梳成束的白胡子。手套上的金星与小时候记住的那一颗相同。','Edit_Visitor'),
    ('mother','妈妈','童年','红莓色外套，奶油色圆领，发髻旁别着小花。送信时托起孩子。','Edit_Mother'),
]
NAMES = dict(Book='旧绘本',Cup='搪瓷杯',Bow='红绳与纸签',Stocking='红袜子',Ladder='梯子',
             Light='街灯',Cat='屋顶橘猫',Mailbox='红邮筒',Plant='窗台盆栽',Bike='自行车',House='五层楼',
             Pen='铅笔',Letter='信纸',Frame='绿窗框',Eraser='橡皮',Computer='电脑',Carton='搬家箱',
             Meal='晚餐',Key='钥匙',Cloud='云朵',Letters='愿望信堆',Train='小火车',Fire='火罩',
             Plate='铜盘',Wind='风瓶',Paper='白纸',Snow='雪花',Stool='方凳',Glove='递雪的手套',Mirror='穿衣镜',
             Rack_hat='帽子',Rack_wig='白色假发',Rack_beard='胡子',Rack_glasses='眼镜',Rack_gloves='手套',Rack_coat='衣服',
             Rack_pants='裤子',Rack_boots='靴子')


# Keep each painted design board intact. Each prop has an individual viewport.
BOARDS = [
    (3, 3, 'Book Cup Bow Stocking Pen Letter Frame Eraser Stool'),
    (3, 3, 'Ladder Light Cat Mailbox Plant Bike House Carton Key'),
    (3, 3, 'Mirror Rack_hat Rack_glasses Rack_beard Rack_gloves Rack_coat Rack_pants Rack_boots Glove'),
    (5, 2, 'Computer Meal Letters Train Cloud Fire Plate Wind Paper Snow'),
]


def media(path):
    raw=path.read_bytes()
    key='media/'+sha256(raw).hexdigest()+path.suffix
    if not (ROOT/key).exists():
        (ROOT/key).write_bytes(raw)
    return key


def nodes(path):
    with (ROOT/path).open('rb') as fp:
        fp.seek(12)
        length,=struct.unpack('<I',fp.read(4))
        assert fp.read(4)==b'JSON'
        return {x.get('name') for x in json.loads(fp.read(length))['nodes']}


def build(figures, props):
    book=json.loads((ROOT/'screening.json').read_text())
    shots={f's{n:02}':s for n,s in enumerate(book['shots'])}
    shots.update({s['code'].lower():s for s in book['cutaways'].values()})
    parts={k:nodes(s['model']) for k,s in shots.items()}
    result={}
    for n,(key,name,group,note,node) in enumerate(PEOPLE,30):
        refs=[k for k in sorted(parts) if node in parts[k]]
        if key=='adult':refs=['s07','s07b']
        result[key]=dict(title=name,kind='person',group=group,note=note,refs=refs,source=n,
            targets={s:(['Edit_Hand','Edit_Hand.001'] if s=='s07' else node) for s in refs},
            image=media(figures/f'{n}.jpg'),art=media(ROOT/'art'/('cast-32-wig.png' if key=='santa' else f'cast-{n}.png')),model=media(figures/f'{n}.glb'))
    for key,name in NAMES.items():
        node='Edit_'+key
        refs=[k for k in sorted(parts) if node in parts[k]]
        assert refs,key
        # The receiving shot uses a glowing flake. Preview the sewn workshop
        # piece that matches the prop still and the downloadable source.
        if key=='Snow':refs.sort(key=lambda ref:ref!='s07')
        category=('圣诞装扮' if key.startswith('Rack_') or key=='Mirror' else
                  '街区' if 's01' in refs and key!='Stocking' else
                  '工坊' if any(s in refs for s in ('s05','s06','s07')) and 's00' not in refs else '家与信件')
        result['prop-'+key.lower()]=dict(title=name,kind='prop',group=category,refs=refs,node=node,
            image=media(props/(key+'.jpg')),model=shots[refs[0]]['model'])
    for n,(cols,rows,names) in enumerate(BOARDS,1):
        path=ROOT/'art'/f'props-{n}.png'
        width,height=struct.unpack('>II',path.read_bytes()[16:24])
        image=media(path)
        assert len(names.split())==cols*rows
        for i,name in enumerate(names.split()):
            left,right=[round(width*x/cols) for x in (i%cols,i%cols+1)]
            top,bottom=[round(height*y/rows) for y in (i//cols,i//cols+1)]
            # The roof aerial and the hood of the postbox sit near a row boundary.
            if n==2 and i//cols==1:bottom-=12
            if n==2 and i//cols==2:top-=12
            if n==3 and i//cols==1:bottom-=16
            if n==3 and i//cols==2:top-=16
            result['prop-'+name.lower()].update(art=image,frame=[left,top,right-left,bottom-top,width,height],
                variants=[dict(title='整组设定',image=image)])
    result['prop-rack_wig'].update(art=media(ROOT/'art'/'wig.png'),
        note='放在穿衣镜右侧最上层。蓬松的白色卷发盖住棕发，帽子和假发可分别取下。')
    assert all(v.get('art') for v in result.values())
    (ROOT/'studio-assets.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('Indexed',len(result),'independent entries')


if __name__=='__main__':
    build(Path(sys.argv[1]),Path(sys.argv[2]))
