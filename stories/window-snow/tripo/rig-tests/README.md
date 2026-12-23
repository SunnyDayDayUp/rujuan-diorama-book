# 《一扇窗的雪》人物绑定复核

本页对应 [六岁的我](../library/child.glb)、[妈妈](../library/mother.glb) 和 [同桌](../library/deskmate.glb)。三份 GLB 都以米为单位、脚底着地、正面朝 +Z，保留 4096 × 4096 内嵌纹理。各自的 Blender 工程可从人物库打开。

| 角色 | 蒙皮网格 | 骨骼数 | 三角面数 | 身高 |
| --- | ---: | ---: | ---: | ---: |
| 六岁的我 | 41 | 65 | 221002 | 1.00000 m |
| 妈妈 | 1 | 65 | 47266 | 0.98041 m |
| 同桌 | 1 | 65 | 46664 | 0.98071 m |

## 孩子的手指

原指骨集中在腕心。本版按十指的掌指关节和指间关节重新设置 40 根指骨的静止位置、骨轴和逆绑定矩阵。其余 25 根骨骼含两侧手腕的静止变换均未改变。手指以圆润的独立网格连接在掌部，沿用原手部物件和肤色贴图。每指前三根用于屈伸，第四根标记末端。已保存的工程和 GLB 均为中立姿势，测试图使用临时摆姿。

| 手势 | 右手 | 左手 |
| --- | --- | --- |
| 开掌 | ![右手开掌](right-open.jpg) | ![左手开掌](left-open.jpg) |
| 屈指 | ![右手屈指](right-curl.jpg) | ![左手屈指](left-curl.jpg) |

![握住项目铅笔](right-pencil.jpg)
![握笔俯视](right-pencil-top.jpg)

握笔测试导入实际的 [项目铅笔](../library/prop-pen.glb)，按 0.155 缩放。右手与铅笔各网格的三角面相交为 0。拇指、食指、中指、无名指和小指最近采样顶点到铅笔表面的距离依次为 0.269、0.512、0.352、0.491、0.505 mm。这些距离描述图中的握法。换笔型、笔径或姿态时需要重新检查。

在 Blender 里导入 [finger_rig.py](../child-06/finger_rig.py) 后，调用 `pose(arm, 'Right', 'pencil')` 设置握笔手势。双手也可使用 `open` 和 `curl`。中立人物使用 `fit_pen(pencil_root)` 设定铅笔位置。人物已摆姿时，把笔的中立矩阵左乘手腕变换 `arm.matrix_world @ wrist.matrix @ wrist.bone.matrix_local.inverted()`。若笔已挂至手腕，避免重复施加变换。

直接操作 GLB 时，手指局部旋转遵循 `rest @ Rz(spread) @ Rx(flex)`。各角度和左右手方向见脚本中的 `POSITIONS` 与 `pose`。局部增量直接沿用 Blender 骨轴。场景世界坐标仍需从 Blender 的 (x, y, z) 转换到 glTF 的 (x, z, −y)。

## 妈妈和同桌的袖子

重新铺设衣身与袖子相接的曲面、UV 和法线，保留原人物的全部 65 根骨骼及逆绑定矩阵。妈妈重建 2917 面，同桌重建 3876 面。生成时按衣身左右侧分别检查面朝向，重建区域反向面数均为 0。下图在双臂抬高 55° 时渲染。侧片沿用衣物原有布纹，极近距离下可见侧片与前片的织纹方向差异。

| 角色 | 右侧 | 左侧 |
| --- | --- | --- |
| 妈妈 | ![妈妈右侧](motherR.png) | ![妈妈左侧](motherL.png) |
| 同桌 | ![同桌右侧](deskmateR.png) | ![同桌左侧](deskmateL.png) |

## 验证和复现

在 `stories/window-snow/tripo` 目录内用 Blender 5.3 执行。验证会重新导入三份 GLB，检查骨骼、蒙皮、UV、纹理、身高、脚底、30 次独立肢体摆姿及 30 次独立指节摆姿。最后检查孩子持笔的距离和穿插。完整实测数据见 [results.txt](results.txt)。

```sh
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 2 -P rig-tests/verify.py -- .
```

重建脚本在新目录中生成模型和试摆图。孩子脚本默认读取当前工程，检测到新版手指后跳过重复建模。完全重建时，先按 [refine_child.py](../child-06/refine_child.py) 文件开头的说明生成 41 部件的基础工程，再把基础工程路径追加到第一条命令末尾。妈妈和同桌脚本从 `raw` 读取原始模型，从人物库读取摄影棚。

```sh
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 2 -P child-06/finger_rig.py -- . new-child
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 2 -P refine_cast.py -- . new-cast
```

