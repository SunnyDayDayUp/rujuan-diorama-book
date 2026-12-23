# S01A · 窗边的悄悄话

[打开教室耳语](../../../打开教室耳语.command)　／　[四秒循环](../previews/whisper.webp)　／　[全景](../previews/whisper-room.jpg)　／　[斜侧近景](../previews/whisper-side.jpg)　／　[Blender 工程](../source/40.blend)

![窗边的悄悄话](../previews/whisper.webp)

## 拖动相机取景

![同桌耳语的取景框与机位俯视图](../previews/camera-desk.jpg)

从上方的「打开教室耳语」进入，点画面左上角「相机取景」。也可在本书场景库打开「教室 · 两张课桌」，点标题旁的同名按钮。进入取景时会停在当前姿势。场景库用当前摆放的模型，排演用出片时的模型。

1. 在右侧俯视图拖金色相机决定站在哪里，拖青色圆心决定看向哪里。选中任一标记后按方向键微移，按住 Shift 可以加大步幅。
2. 在左侧取景框拖动可绕目标旋转，右键拖动平移，滚轮推拉，双击物件把取景目标移到物件表面。可用滑杆调整焦距、角度和高度。「原机位」能找回 56 毫米的正面构图。
3. 拖下方的时间条逐帧检查手、脸和笔尖，或点「循环耳语」检查整个动作。导出画面得到当前实时 3D 取景框中的 PNG，九宫格不入画。
4. 「使用此机位」把当前构图带回实时视图。「取消」或 Esc 返回先前的视角与姿势。要跨窗口保留，请点「保存到 A / B / C」。点上排机位回看，「更新」只覆盖对应格。已经保存的机位不会随取消而撤回。

机位文件在本书的 camera-views 目录中，按场景与 GLB 版本分开保存。eye 和 look 使用 glTF 坐标，lens 是以毫米计的焦距。机位只记录构图，不含播放帧。调整实时机位不会覆盖 Blender 工程、精渲帧、书页模型和审阅状态。

## 从当前机位精渲四秒循环

在「相机取景」中调好镜头，点右上角「精渲循环」。工作台立即记录相机位置、目标点和焦距，不需要先保存到 A、B 或 C。之后可以继续调镜头或关闭取景面板。已经提交的任务仍按点击时的机位在本机后台运行。

- 进度条显示已完成帧数。两个工作台入口共享同一个任务，同一模型每次渲染一个机位。重新进入取景面板可查看进度。点「取消精渲」后，Blender 会在当前帧完成时停止并清理临时帧。
- 完成后点「查看成片」，按时间和焦距选择版本。在成片窗口可以「调出此机位」或「下载 WebP」。任务失败或取消会保留以前的成片。
- 渲染使用 [Blender 源场景](../source/40.blend) 的模型、服装、布光与动画，镜头取自实时取景。仅在工作台调整的模型位置或材质不会自动写回 Blender。独立成片不会替换第一跨页的默认精渲和书页模型。
- 使用本机 Blender 与 img2webp。程序会搜索 PATH、Homebrew 目录和标准的 Blender.app 位置。成片在本书的 camera-renders 目录，按场景、GLB 版本和任务分开。每个任务保留 request.json、progress.json、blender.log 和成功生成的 loop.webp。
- 出片规格为 1088 × 680、48 帧、每秒 12 帧、无限循环 WebP。第 49 帧只供插值，不重复出片。

[查看 52 毫米侧前方精渲样片](../previews/whisper-52mm.webp)　／　[工作台后台精渲进度](../previews/camera-render.jpg)　／　[查看成片与调回机位](../previews/camera-render-result.jpg)

## 在工作台看同一帧

打开《一扇窗的雪》→ 场景库 → 第 1 跨页 → 教室 · 两张课桌。点「耳语精渲」直接循环。也可以在立体书排演选 01，点「循环耳语 · 4 秒」。暂停后切换视角，动作停在同一帧。第一镜在跨页的 0 至 10 秒，循环取其中的 2 至 6 秒。

| 视角 | 用途 |
| --- | --- |
| [精渲](../previews/whisper-film.jpg) | Blender Cycles 固定机位，56 毫米，1088 × 680。48 张独立渲染，每秒 12 帧。 |
| [实时 3D](../previews/whisper-live.jpg) | 用鼠标转动和缩放模型。工作台用实时阴影、窗光、绒面材质和景深近似离线灯光。 |
| 斜侧 | 从同桌的肩后看耳边的手和纸上的笔尖。 |
| 全教室 | 三排三列，每组两座。窗边第一组是细节较多的前景，其他八组复用桌椅网格。 |
| 书页 | 按统一比例缩小两名孩子和前景桌椅，用短墙与窗框收边。 |

想移动物件时，关闭排演，选「3D 模型」。部件菜单按排数和距窗的组数标记。可以移一组桌椅、单张桌子或椅子，后排的书随桌子移动，书包随椅子移动。点「耳语微动」在编辑视图预演。「复位部件」撤销该部件的调整。保存修改作用于场景库，导出 GLB 保留 Whisper 动画。排演用的是出片时的快照，工作台编辑不会自动重渲精渲帧或重建书页。

## 制作方式

[源文件](../source/40.blend) 中有教室和窗廊、桌椅和书包、窗边两个孩子、机位和灯四个分组。场景包含正面、斜侧近景和全教室相机。回放第 1 至 48 帧。第 49 帧是与第 1 帧相同的插值端点。改姿势或构图前建议另存工程。

[acting.py](acting.py) 控制两句耳语、靠近、一次眨眼和稍晚的抬头。笔、握笔的手、扶桌的手和作业本固定。[rig.py](rig.py) 将 13 个节点的局部姿势写入完整教室，并把相同的 20 条动画轨道放进第一跨页。台面高度是 Blender 的 Z = 0。程序重建的起点为 [旧场景](original.blend) 和原先导出的前景 GLB，手工编辑最终文件后不要直接重跑装配覆盖它。

## 在独立副本复现

从项目根目录执行。使用 Blender 5.3、NumPy、Netpbm、libjpeg、libwebp 和现有的工作台依赖。下列步骤会更新副本的源文件、场景索引和第一跨页候选。其余镜头仍使用原来的绑定。已确认书稿需要先在副本中处理版本差异。

```sh
work="$(mktemp -d)"
room=stories/window-snow/classroom
edition=stories/window-snow/edition
blender -b -t 6 --factory-startup --python-exit-code 1 "$room/original.blend" -P "$room/classroom.py" -- "$work/build" check export render
pngtopnm "$work/build/hero.png" | cjpeg -quality 97 >"$work/build/hero.jpg"
python3 -B "$room/plates.py" "$work"
python3 -B "$room/rig.py" "$work/build"
python3 -B "$room/publish.py" "$work" room
blender -b --factory-startup --python-exit-code 1 -P "$edition/binding.py" -- "$work/binding"
python3 -B "$edition/assembly.py" "$work" roof-mini
python3 -B "$edition/animate.py" "$work" roof-mini
python3 -B "$room/publish.py" "$work" page
python3 -B -m unittest discover -s studio -q
node studio/qa/classroom.cjs "$work/desk"
node studio/qa/camera.cjs "$work/camera"
node studio/qa/volume.cjs "$work/book"
```

在 build 目录中按顺序复核空教室、桌椅、坐姿、耳语和抬头，再检查工作台的正面、斜侧、全景和书页。精渲纹理仅供桌面审片，未计入 PICO 运行预算。
