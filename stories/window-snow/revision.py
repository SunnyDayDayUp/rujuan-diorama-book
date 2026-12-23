"""Compose the two additional sequences before editorial review."""
from pathlib import Path
import json

def add_mirror(root,base,data,book,save):
    shots=data['shots']
    def insert(n,code,title,spread,scene,sound):
        return dict(code=code,title=title,spread=spread,scene=scene,sound=sound,seconds=0,voice=[],
                    art=save(root/'art'/('S07B-mirror.png' if code=='S07B' else 'S03A-wig.png')),still=save(base/f'{n}.jpg'),model=save(base/f'{n}.glb'),
                    **json.loads((base/f'{n}.json').read_text()))
    receive=insert(23,'S03A','窗前接雪',3,'绿窗外站着圣诞老人，红帽下露出雪白的卷发。点他的手心，六岁的我接过雪花，再把它夹进书里。','熟悉的三下窗响。指尖碰到雪时，一声玻璃轻响。')
    dress=insert(24,'S07B','镜前整装',5,'雪做好了。镜子里是穿蓝毛衫的我。拖动镜面侧身或点头，拖两旁转头。点衣架试穿白色假发、帽子、胡子、眼镜、手套、衣服、裤子和靴子。镜中的我逐渐变成那年窗外的圣诞老人。','每多穿一件，铃音升一级。最后三声响起，想起当年那扇窗。')
    dress['before']=save(base/'26.jpg')
    data['extra']['openHand']=save(base/'25.jpg')
    data['extra']['portrait']=save(base/'27.jpg')
    data['cutaways']=dict(receive=receive,dress=dress)
    for i,s in enumerate(shots[:13]):
        s['model']=save(base/f'{i:02}.glb')
        if i in (1,2,3,7,8,9,10,11):s['still']=save(base/f'{i:02}.jpg')
    data['extra']['stool']=[save(base/f'{i}.jpg') for i in range(16,23)]
    data['extra']['roof']=save(base/'15.jpg')
    shots[3]['scene']='S03A　'+receive['scene']+'次晨投卡。补写的两行蓝字暂时保密。'
    shots[5]['scene']='小火车把手套捎到衣架旁。五堆信都能抽，一封卷边白信会把桌面换成实验台。'
    shots[7]['scene']=shots[7]['scene'].split('\n')[0]+'\nS07B　'+dress['scene']
    pages={p['id']:p for p in book['pages']}
    pages['post']['scene']=shots[3]['scene']
    pages['cloud']['scene']='\n'.join(f'S{i:02}　'+shots[i]['scene'] for i in range(5,9))
    pages['cloud']['panorama']='云上工坊。做雪后移到灯镜前，两侧衣架都在近处。穿齐八件后看街区。'
    pages['cloud']['sound']='\n'.join(shots[i]['sound'] for i in range(5,8))+'\n'+dress['sound']+'\n'+shots[8]['sound']
    for key,i in [('roof-mini',1),('sock-mini',2),('post-mini',3),('seal-mini',4),
                  ('cloud-mini',8),('cloud-pano',5),('window-mini',10),('window-pano',9),('reply-mini',12)]:
        asset=book['assets'][key]
        shot=receive if i==3 else shots[i]
        asset['model']=shot['model']
        if key!='roof-mini':asset['prototypePreview']=shot['still']
        if i==3:asset['image']=shot['art']
    add_studies(root,data,book,save)
    for name,obj in [('screening.json',data),('book.json',book)]:
        (Path(root)/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')

def add_studies(root,data,book,save):
    """Seed full-book art with references, without confirming a review."""
    samples=book.setdefault('samples',{})
    def put(key,title,asset,**fields):
        samples.setdefault('ref-'+key,dict(title=title,image=asset,**fields))
    put('felt','毛毡定格 · 六岁的我',data['extra']['portrait'])
    put('reflection','镜中整装 · 毛毡概念图',data['cutaways']['dress']['art'])
    for tag,label in [('base','原版'),('wool','圈圈羊毛'),('fleece','摇粒绒'),('terry','毛巾布'),('weave','Fabric032 织布')]:
        path=root/'textures'/'studies'/(tag+'.jpg')
        if path.is_file():put(tag,'同机位试片 · '+label,save(path))
    for n,title in enumerate(('六岁的我','二十年后的我','圣诞老人','妈妈'),30):
        path=root/'art'/('cast-32-wig.png' if n==32 else f'cast-{n}.png')
        put('cast'+str(n),title,save(path),kind='cast',approved=False,caption='人物三视图')
    for key,shot in data['cutaways'].items():
        put(key,shot['code']+' · '+shot['title'],shot['art'],kind='setting',approved=False,caption=shot['scene'])
    for n,shot in enumerate(data['shots']):
        put('scene'+str(n),f'S{n:02} · '+shot['title'],shot['art'],kind='setting',approved=False,caption=shot['scene'])

