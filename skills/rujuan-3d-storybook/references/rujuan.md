# 在入卷里定位资产与复现案例

从当前产品仓库根目录查找，遵守工作区和目标项目的指引。以下路径和数值来自《一扇窗的雪》的样板，先确认当前版本仍使用这些入口。新书按自己的书目、比例和设计取值。

## 哪一份数据控制什么

| 要改的内容 | 先核对 |
| --- | --- |
| 书稿与跨页 | `stories/<书名>/book.json`、分页批注、当前使用的场景索引。圣诞篇另有 `分页计划.md` 与 `spread-assets.json` |
| 人物、道具、材质 | 书内角色与道具记录、`source/` 和 `media/`。跨书公用素材从 `shared-assets/` 取书内副本 |
| 书页排演 | 圣诞篇 `edition.json` 与 `edition/`。独立试读 `screening.json` 有另一套编号和时间，名称相似也要核实绑定 |
| 渲染与相机 | 当次提交的机位、源工程、帧率、成片路径。工作台预览中移动过的物件不一定写回 Blender |
| PICO 样板 | `workshop/assets/` 与 `pico/app/src/workshop/`。正式书柜另查 `library.json` 和实际包内容 |

## 案例一　教室耳语

前景是一对坐在窗边的孩子，后排为复用的桌椅组合。书附着桌面，包附着椅子。滑动一桌一椅应分别带走正确的道具。桌面是源工程的 Z=0。微缩版只取表演组和少量短墙窗框，动作直接沿用完整场景的局部姿势。

在 `stories/window-snow/classroom/` 查看 `acting.py` 的节奏、`rig.py` 的节点映射、`render_loop.py` 的镜头和插值端点。入口为「打开教室耳语」或场景库里第一跨页的教室。固定机位精渲、实时近景、斜侧、全教室和书页可在同一时刻比较。改变机位后需从该镜头重新渲染。独立循环 0 至 4 秒对应书页 2 至 6 秒。

## 案例二　云上工坊

先看 `stories/window-snow/workshop/review.html` 的空屋、样件和六幕对照，再核查实际模型。用「立体书排演 → 工坊分层」环视、切换图层、拖动和撤销。试摆关闭即还原。需要持久编辑时，另存 `云上工坊-分层.blend`。共享集合的变化会影响同一个工程中的其他镜头，GUI 与 PICO 读取的 GLB 仍需更新。

- `cabin_shell.py` 控制空屋，`furniture.py` 管理家具，`village_kit.py` 用三个云母件和三个屋母件在 27 处布置主村落。近处落脚、桥桩、门洞可单独复核。
- `stations.py` 从原分镜挑出互动件，复用同一间屋和长桌。glTF 眼位为原点，+Y 向上，−Z 向前，地板 −1.43 米，桌面 −0.266 米。其他场景不要照搬数值。镜柜在右墙，收起或穿戴时同步更新衣架和镜像。
- `render_layers.py` 出离线检视图，`assemble_blend.py` 组织共享集合，`check_layers.py` 检查索引、复用、桌面和双手，`verify.py` 对照包内资源。重建会覆盖部分派生文件，先看本目录说明并使用副本。

## 在现有样板上只读复查

把第一个变量设为实际安装的 Skill 根目录。命令从产品仓库根目录执行。直接读取当前书的索引，避免固化旧文件哈希。

```sh
CHECK="${CODEX_HOME:-$HOME/.codex}/skills/rujuan-3d-storybook/scripts/scene_check.py"
python3 -B - "$CHECK" <<'PY'
import json, math, subprocess, sys
from pathlib import Path
book = Path('stories/window-snow')
item = next(p for p in json.loads((book/'edition.json').read_text())['items'] if p['slot']=='roof-mini')
room = item['classroom']
cut = next(c for c in item['cuts'] if c['source']=='p01a')
start, end = cut['loop']
if not (cut['start'] <= start < end <= cut['end'] and
        math.isclose(end-start, room['frameCount']/room['frameRate'], abs_tol=1e-6)):
    raise SystemExit('请核对分镜区间、循环长度和帧率')
def check(*args):
    subprocess.run([sys.executable, '-B', sys.argv[1], *args], check=True)
check('inspect', book/room['model'], '--shared', 'Edit_Table_=1', '--shared', 'Edit_Seat_=1')
check('loop', book/room['model'], '--clip', 'Whisper',
      '--frames', str(room['frameCount']), '--fps', str(room['frameRate']),
      '--fixed', 'Edit_Pen', '--fixed', 'Hand_write_R',
      '--compare', book/item['model'], '--compare-clip', 'Scene', '--compare-start', str(start))
check('inspect', book/'workshop/assets/village_ring.glb',
      '--shared', 'Cottage =3', '--shared', 'Cloud =3')
PY
python3 -B stories/window-snow/workshop/check_layers.py
```

需要桌面验证时先读 `studio/qa/README.md`。在独立副本用 `node studio/qa/classroom.cjs` 或 `node studio/qa/workshop.cjs` 加临时输出目录检查。取景、渲染、运行到设备按当前请求选择，不自动启动前台窗口或替换已安装的包。
