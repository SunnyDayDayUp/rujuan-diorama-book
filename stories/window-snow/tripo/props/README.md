# 一扇窗的雪 · 道具母件

两个项目索引合计 78 个键，每件对应 `../library/prop-键.glb` 和同名 JPEG，路径和局部坐标见 [catalog.json](catalog.json)。成品直接由几何体和材质构成。预览是对导出 GLB 的独立渲染，原作场景、概念图、人物和 Tripo 原始下载均保留。

## 本轮采用的版本

| 来源 | 件数 | 处理 |
|---|---:|---|
| Tripo 建模，校准位置和比例 | 25 | 保留贴图及原模型主体。包括卧姿橘猫、红邮筒、云、木椅、搪瓷杯和衣帽。 |
| Tripo 与本地结构组合 | 27 | 选用完整模型再调整细节，或保留合格的局部。涉及灯光、活动部件、服装左右件、纸箱文字和真实开口。 |
| 本地精修 | 26 | 保留原作局部或重做细节。含 2 件评估过 Tripo 备选的模型。 |

54 份云端结果里启用了 52 份。两项未采用的对照保留在 `../raw`，有具体的美术和摆放原因。

| 键 | Tripo 样品 | 最终母件 | 取舍 |
|---|---|---|---|
| treeline | [预览](raw-prop-treeline-front.jpg) | [预览](../library/prop-treeline.jpg) | 云端结果把枝叶连成几团。保留原作三株梨树、枝条和分片卷叶，沿叶片加暖色细脉。 |
| patchwork | [预览](raw-prop-patchwork-front.jpg) | [预览](../library/prop-patchwork.jpg) | 云端形体与孩子屈膝位置不合。沿床上原有曲面补格纹、纤维和回针，保证棉被贴腿。 |

### 场景与叙事部件

- **房子和绿窗**　`house` 的四楼绿窗可独立调光。去掉固定的花被，改成带晾衣栏的邻窗，二楼多余白印也已遮去。另有可单独放置的 `floralquilt`、`plant`、`cutout`。近景 `frame` 只取生成木条和黄铜角钉，去掉原来连在框上的袜子和窗花，保留两侧 `Hinged sash` 与玻璃。
- **修车棚和橘猫**　`cat` 采用卧姿，位置在修车棚上。沿 p01b、p06a 原锚点向下验算猫与棚顶的接触，用同一只猫检查两次转身。避免把卧猫重新拉伸到旧坐姿的包围盒。猫仍可单独移除。
- **工坊和镜子**　`lodge` 用生成的屋面积雪、烟囱与烟柱，保留可见的工作间、货架、打开的木门和独立门铃。阁楼背板封住通往远山的视线。穿衣镜去掉生成的地垫和实心暗面，用生成金框组合原有半透明镜片及反光带，留出倒影位置。金丝眼镜 `rack_glasses` 另加半透明弧面镜片、鼻托与铰链。
- **课桌、凳子和橡皮**　桌面摆平，铅笔按主轴转正并补金属尾箍，蓝笔补笔尖和挂夹。方凳三腿落地，右前腿有浅色记号，短约 0.125 个局部单位。橡皮沿断口切成 `短半 · 小洞和蓝线` 与 `长半 · 蓝纸套`，两侧都补了截面。
- **火车和纸件**　车头单独适配轨面，烟气沿用原有羊毛弧线。货车去掉生成网格上的两只手套，补铜底板，留给独立的手套节点。轨枕补压片与钉头。信堆保留红线和火漆，铜夹保留开口金属丝和红星，Tripo 只取金色浮雕。纸叠有可抽出的第一张纸。
- **新家**　纸箱里的成捆书册采用生成结果，沿用带「厨房」文字的原箱壳与可见的箱盖。绿书保留红带，黄铜钥匙保留红结。钢门补竖向拉丝和压边，门缝发光。黑板补粉笔擦痕、粉尘和板擦缝线。
- **其余功能细节**　单只手套去掉旁边的白色碎片，架上靴子和手套各自拆成左右件。冷风瓶将软木塞与瓶身分材质，玻璃火罩保留透明度，铜碟内沿补锤纹。窗雾另有水滴，雪花、雪点、窗花、云纸金线各自成件。

### 信件状态

| 键 | 可见内容 |
|---|---|
| exercise、card | 首张课堂画和最终贺卡共用向右伸出的树枝与未完成的金星。贺卡正文按分页计划分行，蓝笔两行，署名回到铅笔。六个大字和署名各有独立网格及 `extras.action`，用于后续交互接线。 |
| wish、curledwish | [第二页朝镜头的纸背](../library/prop-wish.jpg) 不透露内容。[翻开后的四行](check-prop-wish-back.jpg) 与第五页只露两行的卷边信纸分别制作。 |
| invitation、openmail、seal | 外封有侧瓣、封舌轴、内袋和浮雕王冠。拆开版有裂开的蜡片与蜡珠，回信卡背可单独抽出。金钩确认印与封蜡分开制作。第四页尚未露卡的镜头使用场景原有状态。 |
| contract | 招聘信、下方小字和署名沿纸张折线铺设。 |
| card、postmark | [回信卡背](check-prop-card-back.jpg) 写有「圣诞老人收」，倒贴鹿邮票并压上 12.25 邮戳。邮戳也保留独立母件，供单独展示。 |

这些文件是可复用静态模型。翻动、触发与镜头特例由装配和运行时负责。场景中有不同角度、开合状态或受手部约束的道具，装配时可以沿用专用姿态。

## 重建与核验

在 `stories/window-snow` 下运行。构建依赖 Python 和 NumPy，预览及重新生成字形使用 Blender。已附线条轮廓 `ink.npz`，日常构建无需安装字体或启动 Blender。构建和预览只访问本地文件。

```sh
python3 -B tripo/props/build.py
python3 -B tripo/props/verify.py
python3 -B tripo/props/contact.py
blender=/Applications/Blender.app/Contents/MacOS/Blender
"$blender" -b --factory-startup -t 2 --disable-autoexec --python-exit-code 1 -P tripo/props/render.py -- --width 640 --samples 6
python3 -B tripo/props/verify.py --proofs
```

单独重建在 `build.py` 后加键，例如 `python3 -B tripo/props/build.py house cloud cat`。只对比本地方案可以加 `--native`，它会改写选定键的成品，再运行不带该参数的构建即可恢复。模型变化后需重渲受影响键，避免展示旧预览。

```sh
python3 -B tripo/props/fit.py house cloud cat
"$blender" -b --factory-startup -t 2 --disable-autoexec --python-exit-code 1 -P tripo/props/render.py -- --raw house cloud cat
"$blender" -b --factory-startup -t 2 --disable-autoexec --python-exit-code 1 -P tripo/props/render.py -- house cloud cat
"$blender" -b --factory-startup -t 2 --disable-autoexec --python-exit-code 1 -P tripo/props/render.py -- --side back card wish
```

`verify.py` 对照两本索引、GLB 头、文件哈希、节点树、三角形索引、材质纹理坐标、法线、边界、信件字样和预览时效。字样有变更时，先更新 [inscriptions.json](inscriptions.json)，按上面的 Blender 命令将脚本替换为 `lettering.py` 且不传参数，再构建并渲染相关件。

## 接纳新的 Tripo 结果

1. 以相同的原始键保存静态、有内嵌贴图的 GLB 到 `../raw/prop-键.glb`。用上面的 `fit.py` 查看比例，用 `--raw` 看正面，并与 `../inputs/prop-键/front.png` 和原作母件对照。
2. 在 [placements.json](placements.json) 为审核通过的版本登记 `sha256`。换文件必须重新确认摘要，避免沿用旧网格专属的几何裁切规则。
3. `rotation` 是 glTF 坐标系欧拉角度，按 X、Y、Z 顺序旋转。常见 Tripo 正面在 +X，默认绕 Y 轴转 −90° 对准 +Z。默认 `fit=box` 对齐原包围盒，`contain` 等比放入，`x`、`y`、`z` 按单轴等比，`local` 直接使用指定坐标。可选 `scale`、`offset`、`anchor=base|center`。有局部改造时，在 [adapt.py](adapt.py) 注册 `adapt` 或 `after`。
4. 重建、复渲、执行带 `--proofs` 的检查后，刷新使用它的场景装配。模型根节点使用原 `Edit_*` 名称，变换为单位矩阵，子节点保持局部层级。原根变换记在 `catalog.json` 的 `transform`。嵌套的其他 `Edit_*` 不烘焙进母件，列表见 `externalChildren`。

