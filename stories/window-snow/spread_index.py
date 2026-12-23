"""Library addendum for the annotated spreads. Never writes story text, artwork or approval state."""
import json
import struct
from pathlib import Path
from studio_index import ROOT, media, nodes

# Left, top, right, bottom in percent. A replaced painting is shown in full
# until the crop has been checked against the new composition.
PEOPLE=[
    (34,'deskmate','同桌','童年','Deskmate','01a',(9,9,52,73),'两层深色短绒贴着耳际和后颈，姜黄麻花毛衣。坐在左桌，右手挡在嘴边，把悄悄话说给我听。'),
    (35,'reindeer','驯鹿','云上工坊','Reindeer','05a',(0,39,19,94),'浅色口鼻、红色鼻带、分杈鹿角和黄铜铃。站在雪橇前方。'),
    (36,'courier','云上送礼人','云上工坊','Courier','05a',(26,49,46,88),'白色卷发从帽檐延伸到后颈。一个坐在橇上，一个在旁边递包裹。'),
    (37,'cyclist','夜骑人','街区','Cyclist','06a',(58,68,79,93),'蓝帽、黄围脖，骑着亮灯的自行车。连车带人低于单元门。'),
]
# A second angle at the postbox preserves the gesture without revealing the reply.
SCENES=[
    ('01a',40,'教室 · 两张课桌','同桌从左边凑过来。画纸朝着孩子，笔尖停在倒向镜头的小树上。'),
    ('01b',41,'放学 · 没有烟囱的楼','孩子站在右侧路灯旁，仰看楼顶。左边修车铺的矮檐上蹲着橘猫，脚下只铺一层砖。'),
    ('01c',42,'厨房 · 妈妈的纸雪花','妈妈拍拍我的头。掌心托起一朵薄纸花，六支松针边缘利落。'),
    ('02a',43,'愿望信 · 被子挡住了天','窗外挂了花被，桌上留下两半橡皮和碎屑。愿望的内容暂不露出。'),
    ('02b',44,'卧室 · 穿着呢','床边掀起拼布被。透过门口可看见绿窗边红袜里的纸角。'),
    ('03a',45,'窗内 · 四楼才有的雪','从肩后平视对楼的空栏杆，雪只落在眼前这一扇窗。邻居家的花被在画外。'),
    ('03b',46,'窗外 · 能给我一片吗','从窗外朝里看，红袖口越过右侧窗框，孩子摊开手接住雪花。'),
    ('03c',53,'街角 · 第二天去寄信','妈妈把我抱高，卡片背面朝外，伸到邮筒口。'),
    ('03c-write',47,'邮筒旁 · 还得加两行','妈妈弯下腰，孩子把卡片垫在她的背上，用蓝笔补上两行。对照图保留补写动作的上一版草图。'),
    ('04a',48,'新家 · 门缝底下','贴地看钢门底部，门把手高出画面。红火漆信封从门缝下滑过一线暖光。'),
    ('04b',49,'拆信 · 小字也念出来了','信纸摊开，确认印留在信封下方。啼笑皆非的备注也印上去了。'),
    ('04c',50,'确认 · 按印出发','右手食指按下确认印，手腕自然放平。两道金光从纸上卷起，接到云端的雪橇滑轨。'),
    ('05a',51,'云村 · 云上的平安夜','驯鹿、雪橇和忙碌的送礼人。右侧小屋的门留着一条缝，门廊挂着铃铛。'),
    ('05b1',52,'工坊 · 一封卷边的白信','五堆愿望信，铜夹和卷边薄纸。小火车的车轮落在两条轨道上，车厢载着红手套。'),
    ('05b2',54,'工坊 · 三个浅窝','云、冷风、火和白纸摆在铜盘后面。'),
    ('05b3',55,'工坊 · 把天空展开','从蓝袖口之间看见纸心和屋顶的六边形天窗。'),
    ('05b4',66,'灯镜 · 还差些什么呢','镜子里的自己穿着日常装。左、右架合计八件，包含白色假发。'),
    ('05b5',56,'灯镜 · 手套上也有一颗星','镜里的人穿齐八件衣物。翻过手掌，看缺角的星星从手背转到镜子里。'),
    ('06a',57,'入夜 · 同一条街','沿用放学时的机位。橘猫蜷在修车铺的矮檐上，骑车人从门前经过，四楼绿窗亮着。'),
    ('06b1',58,'窗外 · 第三下窗响','绣着缺角星的红手套敲在起雾的玻璃上，留下三枚小印。'),
    ('06b2',59,'窗内 · 那半块橡皮','带蓝线的半块橡皮垫在短腿下。'),
    ('06b3',60,'窗外 · 探出小脑袋','孩子两手扶着台沿往外看。'),
    ('06c1',61,'窗内 · 同一扇窗','两个年纪的我第一次出现在同一幅画里。'),
    ('07a',62,'新家 · 外封里还有一封','落在旧绘本上的贺卡背面印着倒贴的鹿邮票和 12.25 邮戳。'),
    ('07b',63,'回信 · 蓝笔补上的两行','下方是第一张课桌上的小树，右枝长了一截。回信要求到这里才看清。'),
    ('07c',64,'新家 · 从「西」字落下的雪','纸卡留在一旁，雪从字旁飘到屋里。'),
    ('07d',65,'封底 · 把歪树拉出来','二十年后的我伸手碰到写实冷杉。半块橡皮垫在树脚下，贺卡还飘在半空。'),
]
PROPS={
    '教室':[
        (40,'Desk','木课桌',(0,67,44,100)),(40,'Chair','木靠背椅',(0,37,23,71)),
        (40,'Blackboard','黑板与粉笔',(0,0,53,45)),(40,'PencilCase','蓝布拉链笔袋',(0,61,24,86)),
        (40,'Crayons','红铁盒蜡笔',(78,62,100,88)),(40,'Exercise','画着歪树的纸',(48,61,88,98)),
        (40,'Scarf','红围巾',(49,39,91,64))],
    '放学路上':[
        (41,'RepairShop','修车铺',(6,45,32,83)),(41,'TreeLine','街边树冠',(0,0,29,49)),
        (41,'Satchel','斜挎书包',(62,68,78,89)),(57,'Roadster','带灯的自行车',(56,68,80,93)),
        (47,'BluePen','蓝圆珠笔',(13,39,53,72))],
    '童年的家':[
        (42,'Cutout','六支松针纸雪花',(35,54,51,76)),(42,'Onions','葱与长盘',(60,73,96,100)),
        (43,'FloralQuilt','窗外的红花被',(0,8,54,61)),(43,'Sink','厨房水槽',(75,1,100,63)),
        (43,'Wish','未写完的愿望信',(37,70,85,94)),(44,'Patchwork','拼布被',(41,66,100,100)),
        (44,'Lamp','床头灯',(0,38,26,80)),(44,'SockWish','脚上的红袜',(50,38,69,70)),
        (45,'Flurry','一窗小雪',(35,9,65,60)),(58,'Mist','起雾的玻璃与指印',(28,14,75,61))],
    '云上工坊':[
        (51,'Lodge','亮灯的小木屋',(60,15,100,82)),(51,'Bell','门廊小铃',(75,37,95,69)),
        (51,'Sleigh','金边雪橇',(10,53,43,91)),(51,'Parcel','扎丝带的包裹',(37,58,55,86)),
        (52,'Wagon','装红手套的车厢',(64,32,87,64)),(52,'Track','桌边双轨',(51,47,99,65)),
        (52,'Clip','夹信的铜夹',(62,60,83,82)),(52,'CurledWish','卷边薄纸',(20,49,73,96))],
    '二十年后的家':[
        (48,'SteelDoor','入户钢门',(0,0,38,84)),(48,'Sofa','灰布沙发',(30,21,61,63)),
        (48,'GlobeLamp','圆球落地灯',(50,2,69,48)),(48,'Invitation','红火漆招聘信封',(11,66,51,93)),
        (49,'Contract','两折招聘信',(28,5,78,63)),(49,'Seal','确认印',(37,67,62,91)),
        (50,'GoldenPath','通往云层的金光',(32,0,86,84)),(62,'OpenMail','拆开的厚信封',(6,40,68,93)),
        (62,'Postmark','倒贴的鹿邮票与邮戳',(44,19,67,46)),(63,'Card','最喜欢的东西 · 贺卡',(25,3,74,87))],
}


def stills():
    result={}
    for props in PROPS.values():
        for n,name,*_ in props:
            result[n]=result.get(n,'')+' '+name
    return result


# Retained for the second pose, before the postal illustration switched
# to the mother lifting the child. Do not pull this crop from the new pose.
POST_SCRIPT='media/e69587d75f8b9c5fe0034121edcc3d4857c688861d625d1850926fca4bf10800.png'


def build(models,props):
    samples=json.loads((ROOT/'book.json').read_text())['samples']
    assets=json.loads((ROOT/'studio-assets.json').read_text())
    # Refresh just the four portraits. Their original turnarounds and
    # reader bindings remain intact, including the legacy cutaways.
    for actor in assets.values():
        n=actor.get('source')
        if actor['kind']=='person' and n in range(30,34) and (models/f'{n}.glb').exists():
            actor.update(image=media(models/f'{n}.jpg'),model=media(models/f'{n}.glb'))
    items,parts,links,ids={},{},{},{}
    def art(code,bounds=None):
        ref='ref-snowart'+code
        result=(dict(art=POST_SCRIPT) if code=='03c-write' else
                dict(sample=ref,art=samples[ref]['image']))
        if bounds:
            with (ROOT/result['art']).open('rb') as f:
                assert f.read(8)==b'\x89PNG\r\n\x1a\n'
                f.seek(16)
                w,h=struct.unpack('>II',f.read(8))
            x,y,u,v=[round(a*b/100) for a,b in zip(bounds,(w,h,w,h))]
            result['frame']=[x,y,u-x,v-y,w,h]
        return result
    def refs(name):
        return [key for key,group in parts.items() if 'Edit_'+name in group]
    for code,n,title,note in SCENES:
        key=ids[n]='p'+code
        item=items[key]=dict(kind='scene',code='S'+code.split('-')[0].upper(),title=title,
            group=f'第 {int(code[:2])} 跨页',source=n,note=note,**art(code))
        item.update(image=media(models/f'{n}.jpg'),model=media(models/f'{n}.glb'),
                    **json.loads((models/f'{n}.json').read_text()))
        parts[key]=nodes(item['model'])
    for n,key,name,group,part,code,box,note in PEOPLE:
        targets={k:'Edit_'+part for k in refs(part)}
        items[key]=dict(kind='person',title=name,group=group,note=note,refs=list(targets),
            targets=targets,source=n,image=media(models/f'{n}.jpg'),model=media(models/f'{n}.glb'),
            variants=[dict(title='三视图',image=media(props/f'cast-{n}.jpg'))],**art(code,box))
    for group,entries in PROPS.items():
        for n,part,title,box in entries:
            key=ids[n]
            assert key in refs(part),part
            targets=[key]+[ref for ref in refs(part) if ref!=key]
            items['prop-'+part.lower()]=dict(kind='prop',title=title,group=group,refs=targets,
                node='Edit_'+part,source=n,image=media(props/(part+'.jpg')),model=items[key]['model'],
                **art(key[1:],box))
    for key,actor in assets.items():
        node=actor.get('node')
        if node:
            targets={k:node for k in refs(node[5:])}
        elif key in ('child','mother'):
            name=key.title()
            targets={k:'Edit_'+name for k in refs(name)}
        elif key=='adult':
            targets={k:'Edit_Adult' for k in refs('Adult')}
            for k in refs('Hand'):
                targets[k]=sorted(name for name in parts[k] if name and name.split('.')[0]=='Edit_Hand')
            targets[ids[66]]='Edit_Visitor'
        elif key=='santa':
            targets={ids[61]:'Edit_Visitor',ids[56]:'Edit_Visitor'}
        else:continue
        if targets:links[key]=targets
    for item in items.values():item['spreadAsset']=True
    (ROOT/'studio-assets.json').write_text(json.dumps(assets,ensure_ascii=False,indent=2)+'\n')
    (ROOT/'spread-assets.json').write_text(json.dumps(dict(items=items,links=links),ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    import sys
    build(*map(Path,sys.argv[1:]))
