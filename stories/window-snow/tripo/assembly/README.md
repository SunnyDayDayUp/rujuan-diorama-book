# 《一扇窗的雪》分件装配

27 个分页场景从原舞台的空间、摄影机、编辑锚点和动作出发，挂入人物和道具母件。场景文件是可以脱机打开的 GLB 快照。在工作台保存模型调整后，引用它的新版场景会继承调整。从外部更新母件文件后，在素材库点「更新关联场景」，或者用下方命令重新装配。见[工作台联动](../../../../studio/SCENE_LINKS.md)。以下命令均从项目根目录运行。

## 更新模型

需要 Python 3、NumPy 和本项目的 `edition/mesh.py`。先准备 `tripo/library/{key}.glb` 和 `tripo/props/catalog.json`。人物以脚底为原点，Y 轴向上、正 Z 轴朝向读者，约 1 米高。道具在原 `Edit_` 节点局部空间内，根节点为单位变换，嵌套的其它编辑对象由装配时另行插入。

```sh
python3 -B stories/window-snow/tripo/assembly/build.py --changed
python3 -B stories/window-snow/tripo/assembly/verify.py
```

- 省略 `--changed` 会重算全部场景。指定 `p01b p06a` 等键可只处理这些场景。指定 `--output /private/tmp/snow-preview` 可另存 GLB 和清单。
- 装配会从 `spread-assets.json` 的原始 GLB 重新提取 `assembly/variants/`，并在写入前校验。切勿手改自动生成的变体或清单。
- 增量模式检查脚本、原场景、道具目录条目、母件、角度变体、局部调整和输出 GLB 的哈希。校验失败时不覆盖对应场景。文件按场景原子替换，同一批输出只运行一个装配进程。
- `assembly.json` 记录 `mounts`（锚点、母件键、用法）、`instances`（实际放置数）、`contacts`（角色和动作挂点）、`retained`（原场景部件）、`posedJoints`（调姿关节）和依赖摘要。母件实例数含远景小屋、云、松树及人物的分件。若有角色只能沿用旧模型，`poses` 会列出其锚点，正式校验会报错。
- 对已装配母件，可在 `adjustments.json` 按场景键、锚点名覆盖内部变换。例如 `{"p01b":{"Edit_Child":{"translation":[0,0,0.03]}}}`。这里用绝对局部值，原编辑锚点的坐标和方向保持不变。挂接用到矩阵时只覆盖 `matrix`，不可与平移、旋转、缩放字段混用。

## 缩略图与发布

需要可导入 glTF 的 Blender。下面的命令以原摄影机、补光灯和 Cycles 出图。S05B5 使用第二台摄影机拍摄镜中近景。将 `all` 换成单个或多个场景键，可单独出图。将输出目录换到临时目录并加上 `--orbit`，可从斜侧面检查轮廓。改变取样数或分辨率后，去掉 `--skip-fresh` 以重渲染。

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -t 2 --disable-autoexec --python-exit-code 2 -P stories/window-snow/tripo/assembly/preview.py -- stories/window-snow/tripo/library all --width 800 --samples 4 --skip-fresh
python3 -B stories/window-snow/tripo/publish.py
```

装配本身只写独立工作台版本，不修改原分页、读者版、演示版、旧索引或作者保存的编辑。发布和渲染是独立步骤。缩略图灯光与实时查看器可能有差异。

## 六岁孩子的动作

S01B 使用整个人物。另有 11 个需要与道具或其他人物接触的镜头，`child_poses.py` 从 `library/child.glb` 选择头、上衣、袖子、手和画面需要的腿脚部件，按分镜挂在原表演节点上。`puppet_chains.py` 为各部件保留局部骨骼、逆绑定矩阵和重新归一化的顶点权重。孩子母件仍有一副完整骨架。分镜中的头、躯干和肢体可以单独调姿，移动上臂不会自动带动压纸的手。

- 每只手有腕骨和 20 个指骨。左掌和右袖由同一母件的另一侧适配，翻转与关节名称均按动作调整。卷袖、袖口内衬、坐姿膝弯以及 S06B2 单袜、赤脚和蹲膝等保留原分镜部件，清单中按镜头列出。
- `writing.py` 的 `PENS` 逐镜保存笔尖偏移、笔杆倾角、手掌比例、握点高度、绕笔杆转角、笔长比例和笔径比例。右手跟随握点，各指按 `child-06/finger_rig.py` 的持笔姿态弯曲。改动笔或纸张后，`verify.py` 会在 S01A 作业纸、S02A 愿望单和 S03C-write 信纸的局部空间内，检查实际笔尖与纸面三角形的间距是否小于 0.001。
- S01A 的 `Whisper` 保留原 20 条轨道，新眼睛与眉毛跟随原动作。新增的 `Blink`、`Listen` 共用一条权重轨道，带动眼眉周围的皮肤。另有四条轨道控制同桌的头和手臂。S02B 与 S03C 的闭眼、S06B3 的笑容由脸部网格塑形。

若在临时目录试装全书，可用 `verify.py --library /private/tmp/snow-preview` 校验该目录。检查耳语时分别渲染眨眼和抬眉帧，输出目录分开，避免覆盖同名图片。

```sh
for frame in 30 48; do
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -t 2 --disable-autoexec --python-exit-code 2 -P stories/window-snow/tripo/assembly/preview.py -- "/private/tmp/snow-preview/frame-$frame" p01a --library /private/tmp/snow-preview --frame "$frame"
done
```

## 其他人物和微动

`guest_poses.py` 在原分镜锚点内放置同桌、妈妈、两个成年造型和收发礼物的配角。`tailor.py` 按落肘和手腕位置修正衣料，并保留关节和原来的 UV。妈妈弯腰时背部按信纸的平面约束修形。导出时剔除试摆产生的未使用缓冲区。

`idle.py` 把 S01A 同桌探头和抬手的节拍转到新版关节上，和孩子的眨眼、抬眉叠加后共 25 条轨道。S05A 的驯鹿及送礼人、S06A 的骑行人使用 6 秒 `FeltIdle` 循环。模型和分镜都能单独播放。对中立配角运行一次 `python3 -B stories/window-snow/tripo/assembly/idle.py` 即可添加微动，已有此动画的 GLB 会跳过。以下两项测试检查关节、形变曲线、循环起止、脚底、包裹和暂停恢复。

```sh
python3 -B stories/window-snow/tripo/verify_motion.py
node studio/desktop/test-felt-idle.mjs
```

## 分镜约束

- S01A 耳语时握笔手固定在纸上。S01B 孩子与同桌上街，孩子抬头看窗。S01C 妈妈摸孩子的头，孩子摊掌接雪。S02B 妈妈低头照顾孩子，双手落在被沿。S03C 妈妈托起孩子投信，S03C-write 孩子趴在妈妈背上写字。
- S01B 与 S06A 共用楼体和街道母件。夜间暗化墙体、点亮绿窗并放下修车铺卷帘门。猫可以单独移走，也跟随屋顶。花被外景为折叠版，室内保留长晾衣绳。投信时沿用有正确槽位的街角邮筒。
- S04C 的 86 处云朵按远近共享三个精度的网格。S05A 及 S05B1 至 S05B3 远景共用 `workshop/assets/village_ring.glb` 里的三种屋型和三种云座。新云也进入 S05A 中景和 S05B2 桌面。
- S05A 的驯鹿扭头看领航员。拿包裹的信使和 S06A 的骑行人，将同一母件上的包裹、白卷发、车架归回原来的可编辑锚点。接触处按现有三角面分配，适合本镜头摆放，移开单件可能露出切口。领航员与收件人共用已有红装，分别绑定送礼人母件的头部。
- S05B4 与 S05B5 分别挂常服成人与装扮后的成人。前景手套有星章，反射中显示掌心。S06B1 和 S06B3 用带蓝纸套的长半橡皮，S06B2 和 S07D 用有蓝线的短半。S07A 展示卡背和独立邮戳，S07B、S07C 展示卡面。
- `verify.py` 比较全部原编辑锚点和摄影机的世界变换，检查蒙皮、动画轨道、重复贴图、桌椅和云座的网格实例，并对楼体、信件、橡皮两半、火车与镜子做跨场景的顶点数据比对。报告未直接挂接的独立道具，便于取舍。
