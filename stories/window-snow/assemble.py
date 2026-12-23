"""Build the seven editorial spreads and a separate immutable screening manifest.
Run before starting editorial review. Existing review work must not be replaced.
"""
from pathlib import Path
from hashlib import sha256
import subprocess,sys,json,wave
from voices import dialogue,root
from tempfile import TemporaryDirectory
base=Path(sys.argv[1])
if (root/'book.json').exists():
    raise SystemExit('书稿已存在。请将新版本输出至独立副本，保留已有批注。')
def save(path):
    raw=path.read_bytes()
    name='media/'+sha256(raw).hexdigest()+path.suffix
    if not (root/name).exists():(root/name).write_bytes(raw)
    return name
def tile(sheet,index):
    with TemporaryDirectory() as tmp:
        src=root/'art'/f'{sheet:02}.png'
        width=1536 if sheet==4 else 512 if sheet==7 else 768
        cols=3 if sheet==7 else 2
        x=index%cols*width;y=index//cols*512
        ppm=subprocess.check_output(['pngtopam',src])
        tile=subprocess.check_output(['pamcut',str(x),str(y),str(width),'512'],input=ppm)
        jpg=Path(tmp)/'tile.jpg'
        jpg.write_bytes(subprocess.check_output(['cjpeg','-quality','97'],input=tile))
        return save(jpg)
def dump(name,obj):
    (root/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
titles='一根红线 没有烟囱 只有一只袜子 四楼的雪与邮筒 招聘信 一桌子的愿望 三个浅窝 撕开天空 下一页 玻璃的另一面 让我挑一片 明天我去寄 收到了 一棵歪树'.split()
spreads=[0,1,2,3,4,5,5,5,5,6,6,6,7,8]
duration=[10,25,35,45,55,30,35,40,5,45,45,35,45,0]
scenes=[
'深绿布封皮透出一扇窗。逆着飘的雪停在红线旁，解开纸签。',
'课桌上有人说了一个秘密。放学后绕到楼下，屋顶只有橘猫。四楼绿窗贴上松针纸雪。',
'一床花被子挡住了半边天。擦掉「整座城」，粉红橡皮断成两半。把折好的信藏进右脚的袜子。',
'平安夜的三声窗响，两声凳响。雪只下在绿窗前。夹好雪，次晨投卡。补写的两行蓝字暂时保密。',
'空信箱接到电脑里的回信。外卖、钥匙、搬家纸箱。旧书掉出厚信，读完小字再按红印。',
'站到云上的长桌前。小火车运来手套。五堆信都能抽，一封卷边白信会把桌面换成实验台。',
'试配云、冷风、火和白纸。让冰粒碰到白纸，六道冰纹才会亮起来。',
'循着妈妈的折痕，撕出月牙、六支松针或六角星。把纸心展开，屋顶天窗也跟着展开。',
'回到整栋五层楼前。修车铺在左，邮筒在右。点楼的任意一层，都翻到四楼窗前。',
'翻开求雪信下沿。擦雾、敲窗，等他挪凳子，用带蓝线的半块橡皮垫稳短腿。第三次按下没有声音。',
'解开云上的结，让雪慢下来。选一片送到孩子手里，他把雪夹进书里，又偷看了一眼。',
'孩子看着你空空的手，想了三秒。白卡挡住了脸，只有铅笔画的树影透出一点来。',
'旧绘本露出一角绿印。抽出贺卡，等你亲手点「最喜欢的东西」。先飘出送过的那片雪，再落满房间。',
'从铅笔画里拉出歪树，摆好、垫稳树脚，点亮缺角星。也可以让这棵树留在卡纸上。']
sounds=['玻璃音、放学铃','椅腿擦地，剪纸两声','水槽、铅笔和轻微的断裂声','三下窗响、两下咯噔、圆珠笔和落信声','两声回信，翻纸，笑','汽笛、铜夹和翻信声','冷风瓶和铜盘轻响','撕纸两声，天窗松开','一声翻书','回应自己的节奏，第三下凳响留空','风声、车铃和合书声','问句后留三秒，铅笔画树','原节奏回敲，等蓝字读完再答','再响两下，第三下安静，灯光熄灭']
text=['下雪的时候再拆。','六岁那年，有人告诉我一个秘密。\n我决定亲自查一查。','今年的愿望，我谁也没告诉。\n我要一样爸爸买不到，妈妈也猜不出来的东西。','那天晚上，有人敲了敲我家的窗户。\n我家住四楼。','二十年后的平安夜。\n今天的晚饭，还是没放葱。','亲爱的圣诞老人：\n我想看一次真的雪。','一场雪，得放哪三样？','妈，你撕的那种……也能下。','下一页。','一扇窗那么大就好了。\n隔壁阿婆明天要用那床被子。','你能下慢一点吗？我想挑一片。','那你的圣诞礼物呢？','写“收到了”就行。','那一年，我们俩都收到了圣诞礼物。']
spans=[(0,0),(1,6),(7,12),(13,17),(18,22),(23,25),(26,27),(28,28),(0,0),(29,33),(34,36),(37,40),(41,45),(0,0)]
lines=dialogue()
for k,row in lines.items():
    with wave.open(str(root/'voice'/f'{k}.wav')) as wav:row.append(round(wav.getnframes()/wav.getframerate(),3))
shots=[]
for i,(sheet,index) in enumerate([(1,0),(1,1),(1,2),(1,3),(2,0),(5,2),(2,2),(2,3),(5,3),(3,1),(3,2),(3,3),(4,0),(4,2)]):
    code=f'{i:02}'
    shots.append(dict(title=titles[i],text=text[i],spread=spreads[i],scene=scenes[i],sound=sounds[i],seconds=duration[i],
                      voice=[k for k in lines if spans[i][0]<=int(k[:2])<=spans[i][1]],
                      art=tile(sheet,index),still=save(base/(code+'.jpg')),model=save(base/(code+'.glb')),
                      **json.loads((base/(code+'.json')).read_text())))
extras=dict(school=tile(5,0),eve=tile(5,1),room=save(root/'art'/'room.png'),tree=save(base/'fir.png'),roof=save(base/'15.jpg'))
extras.update(wishes=[tile(7,i) for i in range(6)],inserts=[tile(6,i) for i in range(4)],stool=[save(base/f'{i}.jpg') for i in range(16,23)])
data=dict(shots=shots,lines=lines,extra=extras)
book=dict(title='一扇窗的雪',edition='圣诞特别篇',source='入卷原创 · 互动分镜剧本 04',style='针毡定格动画。脸颊用细密短绒，发束和睡衣保留不同走向的纤维，白发、胡子和滚边用蓬松摇粒绒。红袜、小火车与信封有针脚，老楼和工坊铺短绒，云朵用长绒。玻璃、灯光和金属保留光泽。冬夜蓝衬暖黄窗灯。回到现实房间后，雪和冷杉采用写实材质。',pages=[],checked=[],approved=False,assets={})
for n,pid in enumerate(['roof','sock','post','seal','cloud','window','reply'],1):
    ids=[i for i,s in enumerate(spreads) if s==n]
    hero=[1,2,3,4,8,10,12][n-1]
    page=dict(id=pid,title={5:'走进云上工坊',6:'四楼窗外',7:'今年的礼物'}.get(n,titles[hero]),
              text=text[ids[0]],voice='\n'.join('｜'.join(lines[k][:2]) for i in ids for k in shots[i]['voice']),
              seconds=sum(duration[i] for i in ids),scene='\n'.join(f'S{i:02}　'+scenes[i] for i in ids),
              sound='\n'.join(sounds[i] for i in ids),panorama={5:'云上工坊，转身可见壁炉，抬头看天窗。',6:'绿窗外，回望是夜色中的街道。'}.get(n,''),
              note={1:scenes[0],7:scenes[13]+'\n封底　'+text[13]}.get(n,''))
    book['pages'].append(page)
    for suffix,idx in [('mini',hero)]+([('pano',5 if n==5 else 9)] if page['panorama'] else []):
        shot=shots[idx]
        book['assets'][pid+'-'+suffix]=dict(image=shot['art'],model=shot['model'],prototypePreview=shots[0 if n==1 else idx]['still'],approved=False)
from revision import add_mirror
add_mirror(root,base,data,book,save)

