# 圣诞篇的毛毡材质

人物与布景使用 Poly Haven 的 [Wool Boucle](https://polyhaven.com/a/wool_boucle) 和 [Polar Fleece](https://polyhaven.com/a/polar_fleece)，由 colormass 拍摄，Rico Cilliers 处理，以 [CC0](https://polyhaven.com/en/license) 发布。本目录保留四张原始 1K JPG，未使用网站预览图。

| 本地文件 | 用途 | SHA-256 |
| --- | --- | --- |
| [高度图](polar_fleece_disp_1k.jpg) | Blender 用非颜色数据、立方投射和凹凸节点表现短绒。[原文件](https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/polar_fleece/polar_fleece_disp_1k.jpg) | e07f9a007ead0e463b5f2e522a1aebd02e8fdcc41c8d68cb57ae4d5b6af533e4 |
| [OpenGL 法线图](polar_fleece_nor_gl_1k.jpg) | GLB 自带贴图，跟随发束与衣片的纹理坐标。[原文件](https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/polar_fleece/polar_fleece_nor_gl_1k.jpg) | 2c698788b2586445419a5473404abfac2c8778001b7164e399e6ab17772f5558 |
| [圈圈羊毛高度图](wool_boucle_disp_1k.jpg) | 肤色、发束和服装。[原文件](https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/wool_boucle/wool_boucle_disp_1k.jpg) | d3c4a5dc4869cb63a57a38839879c992666531d32d2b3a5676a2b13f292c0239 |
| [圈圈羊毛 OpenGL 法线图](wool_boucle_nor_gl_1k.jpg) | GLB 内嵌。[原文件](https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/wool_boucle/wool_boucle_nor_gl_1k.jpg) | 2cc13a2be4d0bb942a59a86d613665c0d24ff201560daa4d841cee597af0c752 |

## 道具和布景

[set_felt.py](../set_felt.py) 用圈圈羊毛的高度图控制绒面起伏，叠加不均匀的染色和柔光。按零件尺寸分配纹理坐标，木色布景保留顺向纹理。小火车的锅炉用环绕投影，两端切换为平面投影。

[小火车](../previews/prop-train.jpg)的车窗和轮缘、书封、信封、红袜与老楼的针脚都是网格。云朵和红袜用蓬松的表层，[工坊白纸](../previews/stage-S06.jpg)用压实短绒。玻璃罩、铜扣和窗灯单独处理。道具库显示工坊的白色毛毡雪花，窗边接雪时雪花会发光。

Blender 源文件保存完整绒毛和高度贴图。GLB 内嵌法线贴图，按固定顺序保留十分之一的布景绒毛，用于旋转、摆放和试读。极细的杆件只用贴图。两种渲染的灯光、毛边密度与阴影会略有不同。写实结尾沿用原来的材质。

## 同机位试片

工作台「全书美术 → 风格基准」保留 [原版](studies/base.jpg)、[圈圈羊毛](studies/wool.jpg)、[摇粒绒](studies/fleece.jpg)、[毛巾布](studies/terry.jpg)、[Fabric032](studies/weave.jpg) 以及 [最终混合材质](../previews/child.jpg)。五张初试使用同一台相机、820 像素宽、6 次采样。最终画面采用 1440 像素宽、40 次采样，另有道具和灯光微调。初试用于检视纹路，未标为人工通过。

- 圈圈羊毛的细密颗粒适合脸颊，把明暗起伏减到第一轮的约三分之一。发束沿纵向拉长纹路，衣领与袖口保留原有的双线格纹。
- 摇粒绒的不规则卷曲适合白发、胡须和奶油色绒边。较深的颗粒用在脸颊上会显脏。
- [Terry Cloth](https://polyhaven.com/a/terry_cloth) 的毛圈过重。[ambientCG Fabric032](https://ambientcg.com/view?id=Fabric032) 的规则经纬线容易让脸颊像织布娃娃。仅保留试渲图。

[child.py](../child.py) 为四个人物生成共用节点。Blender 用非颜色数据和立方投影控制染色、凹凸和绒面反光，在表面另铺有弯折的短纤维。GLB 内嵌法线、格纹和简化后的绒毛网格。桌面[材质着色器](../../../studio/web/window-snow/felt.js)在模型坐标里补充细微色差。外部 GLB 查看器不会加载这层着色器，仍可使用内嵌材质。

## 七跨页的硬质材料与纸张

[miniature.py](../miniature.py) 用固定种子生成打蜡木纹、红漆磨损和纸纤维，色彩图与切线法线贴图随源场景和 GLB 保存。教室和工坊用同一套木纹生成方法，桌面颜色和上蜡程度各自调整。贺卡的毛边由轮廓网格生成。课桌和回信里的树来自同一套蜡笔笔触。

[spreads.py](../spreads.py) 的 `mist_pane` 把凝结水、指印与擦过的边缘写进透明纹理。工作台可穿过 S06B2 的玻璃选中凳子，要移动玻璃本身请用部件列表。铜器与打蜡桌面在工作台用程序生成的灯箱反射，外部 GLB 查看器的环境会改变高光。静帧包含 Cycles 景深、间接光和更多细绒，实时编辑器保留可转动的几何与简化灯光。
