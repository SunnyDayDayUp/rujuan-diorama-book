# 入卷共享素材库

[打开绘本工作台](../打开绘本工作台.command)后，点书库右上角「共享素材库」。编辑任意一本书时可点「素材库」，默认选中正在编辑的书。《一扇窗的雪》的独立试读里也可以从「分镜 → 素材库」进入。

![共享素材库](library.jpg)

## 给另一本书使用

1. 按名称、用途或来源搜索，选中素材，在右上角核对目标书名。手模可点「旋转手模」，切换左手、右手和双手。
2. 点「存入此书」。所有文件及来源信息都复制到 `stories/<书稿标识>/shared/<素材标识>/`。同名副本不会被覆盖。切到「本书已存」可下载该书的副本，其他分类下载共享原件。
3. 在 Blender 中用「文件 → 追加」打开副本里的 BLEND。材质选 Material 下的 `Little / cloth` 等项目。手模选 Object 下需要的一只或两只手。也可以将 [items](items) 加为 Blender 资产库。手模的 GLB 可直接导入其他三维软件。
4. 根据新书调整颜色、比例、手腕角度，另存场景。选用素材不会替换书中的角色或改变页面审核和打包状态。

「导入素材」支持单文件 BLEND、GLB、JPG、PNG、WebP，最大 32 MB。先将依赖打包，填写名称和来源。重复导入同一文件会选中已有条目。图片自动显示缩略图，导入的 BLEND 和 GLB 以文件类型标识，程序不会运行其中的脚本。共享范围是本项目目录下的书稿。

## 已备好的材料

- [五种毛毡](../stories/window-snow/previews/felt-library.jpg)沿用新版人物节点，包含肤色、栗棕、格纹、圣诞红与奶油白。另有[圈圈羊毛](items/boucle)的 1K 高度和 OpenGL 法线贴图。
- 早期七种角色材质仍保留。陶土和腮红用程序颗粒。格纹需要 UV，衣领和发束使用短绒。另有黑糖釉珠和焦糖纽扣。
- [摇粒绒](items/fleece)保留了 Poly Haven 的 1K 高度图与 OpenGL 法线图。[作者、CC0 许可、文件校验值](../stories/window-snow/textures/README.md)。
- 四种手势都由 [clay_hand.py](clay_hand.py) 生成。每只手从手腕到五指是一张独立闭合网格，左右镜像，原点在手掌。手势固定，未绑定骨骼。可使用建模脚本修改指尖路径后重新生成。

| 手势 | Blender | GLB |
| --- | --- | --- |
| 掌心接雪 | [接雪](items/hand-receive/hand-receive.blend) | [双手](items/hand-receive/hand-receive.glb) |
| 扶住窗沿 | [扶窗](items/hand-rest/hand-rest.blend) | [双手](items/hand-rest/hand-rest.glb) |
| 握住铅笔 | [握笔](items/hand-write/hand-write.blend) | [双手](items/hand-write/hand-write.glb) |
| 捧起卡片 | [捧卡](items/hand-hold/hand-hold.blend) | [双手](items/hand-hold/hand-hold.glb) |

![左右手旋转预览](hands.jpg)

## 维护

从仓库根目录运行。Blender 5.3.1 下验证。只重建本次毛毡时，给构建命令追加 `-- --felt-only`。完整重建会用当前人物节点刷新内置原件，用户导入项和已存的书内副本保持原样。使用已建好的 BLEND 和 GLB 不需要运行生成脚本。

```sh
blender -b --factory-startup --python-exit-code 1 -P shared-assets/build.py
blender -b --factory-startup --python-exit-code 1 -P shared-assets/verify.py
python3 -m unittest discover -s studio -q
```
