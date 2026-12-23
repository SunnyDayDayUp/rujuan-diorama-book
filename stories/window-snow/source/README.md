# 《一扇窗的雪》建模源场景

这 62 份 Blender 文件保留灯光、毛毡与木纹材质节点、摄影机和造型零件。打开后按 F12 可重渲染当前镜头。用大纲视图搜索 `Edit_` 选择整个可移动组。想只调整一个零件，展开组再选择对应网格。原始文件中的相同形状可能共用网格数据，在编辑模式改变顶点前可先将需要单独改动的网格设为单用户。

| 用途 | 文件 |
| --- | --- |
| 独立全身造型 | [六岁的我](30.blend) · [二十年后的我](31.blend) · [圣诞老人](32.blend) · [妈妈](33.blend) |
| 人物特写 | [六岁的我](27.blend) · [查看成片](../previews/child.jpg) |
| 六岁，窗边接雪 | [递出雪花](23.blend) · [空掌底景](25.blend) |
| 二十年后，镜前换装 | [日常穿着](26.blend) · [圣诞装与八件陈列](24.blend) |
| 封面至投卡 | [封面](00.blend) · [放学](01.blend) · [写信](02.blend) · [投卡](03.blend) · [屋顶](15.blend) |
| 招聘和工坊 | [招聘信](04.blend) · [信桌](05.blend) · [铜盘](06.blend) · [撕纸](07.blend) · [街区](08.blend) |
| 四楼窗外 | [凳子](09.blend) · [送雪](10.blend) · [白卡](11.blend) |
| 垫凳动作 | [按](16.blend) · [晃](17.blend) · [探身](18.blend) · [横塞](19.blend) · [抽回](20.blend) · [转向](21.blend) · [按稳](22.blend) |
| 回到房间 | [贺卡](12.blend) · [写实冷杉](13.blend) |

## 七跨页素材

本轮重建了 35 份独立源文件，含 30–37 号的 8 个角色与 40–66 号的 27 个分页场景。新场景使用独立的 p 开头的条目标识。原试读使用 s，原来的摆位和分镜编号不变。

| 分组 | 源文件编号 |
| --- | --- |
| 角色三视图与独立模型 | [同桌](34.blend) · [驯鹿](35.blend) · [云上送礼人](36.blend) · [夜骑人](37.blend) |
| 第一跨页 | [教室](40.blend) · [放学](41.blend) · [妈妈的纸雪花](42.blend) |
| 第二跨页 | [写信](43.blend) · [卧室](44.blend) |
| 第三跨页 | [窗内看雪](45.blend) · [只露手套](46.blend) · [寄信](53.blend) · [补写](47.blend) |
| 第四跨页 | [钢门](48.blend) · [拆信](49.blend) · [按印](50.blend) |
| 第五跨页 | [云村](51.blend) · [手套车厢](52.blend) · [三个浅窝](54.blend) · [展开天空](55.blend) · [整装全景](66.blend) · [镜中手套](56.blend) |
| 第六跨页 | [街区入夜](57.blend) · [敲窗](58.blend) · [垫凳](59.blend) · [探头](60.blend) · [隔窗递雪](61.blend) |
| 第七跨页 | [鹿邮戳](62.blend) · [回信](63.blend) · [落雪](64.blend) · [封底新家与冷杉](65.blend) |

在场景库打开「教室 · 两张课桌」，切到「3D 模型」。选择部件可区分左右课桌。打开「拖动物件」可以拖动笔袋。人物库的「同桌」保留正侧背三视图和独立站姿，切到「分镜姿态」能看耳语动作。选择「细看发型」，可旋转查看同桌的贴头发底和外层短绒，以及送礼人帽檐下的白色卷发。工作台的保存只记录本书的调整，静帧、原画和源文件保留原样。

### 重建素材

在项目根目录使用 Blender 5。下面的脚本将预览图、模型与源文件生成到临时目录。中文使用 macOS 宋体生成字形网格，白信与回信优先使用手写体 Hannotate。缺少手写体时会回退到宋体，笔迹和宽度可能变化。查看成品无需安装字体。低于 850 像素可快速试渲染。先在副本检查各机位，再同步源文件与内容寻址的媒体。

```bash
book=stories/window-snow
work=$(mktemp -d)
blender -b --factory-startup --python-exit-code 1 -P "$book/spreads.py" -- 1200 "$work/models" 30 31 32 33 34 35 36 37 40 41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 57 58 59 60 61 62 63 64 65 66
blender -b --factory-startup --python-exit-code 1 -P "$book/turns.py" -- "$work/models" "$work/props"
blender -b --factory-startup --python-exit-code 1 -P "$book/prop_stills.py" -- "$work/props" --spreads "$work/models"
python3 "$book/spread_index.py" "$work/models" "$work/props"
```

索引脚本在本书目录写入 `spread-assets.json` 和新媒体，有 30–33 号成品时也更新 `studio-assets.json` 中四个角色的静帧与模型。源文件需另行从临时目录同步到本目录。分页原画通过书稿样张标识关联。换图后旧裁切框失效时工作台显示整张新图。S03C 的补写姿态保留专用的上一版参考图。

可用 [review_frames.py](../review_frames.py) 生成可离线查看的整书对照页。需要 Netpbm 及 JPEG 命令行工具。省略 `--previous` 可只对照当前版本和原画。旧版目录须保留当时的两个素材索引、书稿和媒体。对照页读取本书内建模型的静帧，不计工作台临时摆位和自定义素材。

```bash
python3 "$book/review_frames.py" "$work/compare.html" --previous /path/to/earlier/window-snow
```

## 如何保持跨页一致

在[本书工作台](../../../打开圣诞篇人物库.command)里查看人物、场景或道具，右栏底部可下载源文件。道具下载所在场景，单件模型可在三维画面下方导出 GLB。

共用造型在 [sculpt.py](../sculpt.py)。已导出的各场是独立快照。直接编辑其中一份不会改变其他场。

- 手模源在 [clay_hand.py](../../../shared-assets/clay_hand.py)。大纲里搜索 `Hand_`。后缀 R 和 L 按角色自身区分左右，`receive` 为掌心朝上、`rest` 为搭窗、`write` 为握笔、`hold` 为捧卡。搜索 `Pinched ear` 可调整左右耳廓。
- 妈妈的双手在大纲中保留 `Mother hand -1`（右手）和 `Mother hand 1`（左手）。在 33 号源文件中，两手使用自然垂放的 `relaxed`。在 03 号中，右手用 `support` 托住大腿，左手用 `steady` 扶住腰侧。腕部姿态由 `mother_arm` 控制，手指是固定造型。
- 在圣诞外套下搜索 `Waist belt`，可以查看独立的闭合带身。`waist_belt` 按外套的椭圆截面生成腰带和扣件，镜中和衣架共用造型。
- 角色细节在 [child.py](../child.py)。孩子共用 `face`、`hair`、`jacket`、`sleeve` 和 `palm`，衣料见[材质来源](../textures/README.md)。头发的随机种子单独固定，增减背景道具不会改变刘海。
- `visitor` 建立镜中人和窗外来客。`uniform` 生成服装，`racks` 定义衣架坐标。八件穿戴组为 `Wear_wig`、`Wear_hat`、`Wear_glasses`、`Wear_beard`、`Wear_gloves`、`Wear_coat`、`Wear_pants`、`Wear_boots`。
- 24 和 26 号共用一面开口拱镜。镜框和半透明玻璃在前，镜后放置左右翻转的 `Edit_Visitor` 和 `Reflected workshop`。编辑时可以透过玻璃选择角色。试穿时拖动镜面会让头部、假发、帽子、眉毛、眼镜与胡子一起转动。镜像由虚拟场景模拟，只还原设计好的工坊背景。
- 66 号和 56 号分别对应 S05B4 和 S05B5。前者保留八个衣架和日常装，后者腾空衣架，抬起一只手。近景用 `Edit_StarGlove`、`Raised mitten` 摆放手臂和镜中手套，`Reader wrist` 和 `Reflected wrist` 由工作台同步转动。翻掌是预览动作，不会写进读者进度。
- 24 号是便于核对造型的全套陈列。试读 GLB 额外含 `Base_` 日常穿着。`Base_wig` 是原来的棕发，与 `Wear_wig` 的白色卷发互斥。程序按各件穿戴状态切换镜中衣物，并隐藏架上的对应 `Edit_Rack_` 组。
- [set_felt.py](../set_felt.py) 管理布景的毛毡纹理、法线和长短绒。[sculpt.py](../sculpt.py) 里的 `sew`、`hem`、`embroidered_ring` 生成立体针脚。移动 `Edit_` 组时绒毛与缝线一起移动。
- `street`、`window`、`workshop` 和 `desk` 分别生成老楼、厨房、工坊和书桌。这里保存的是摄影机取景的场景。部分环视区域在导出 GLB 时补齐。
- 单独再生成 Blender 文件时，将[复现命令](../README.md#复现)中的 1440 改为 -1，输出到新的空目录。用 0 可以只导出模型与机位。保留源文件与旧版审阅记录。
