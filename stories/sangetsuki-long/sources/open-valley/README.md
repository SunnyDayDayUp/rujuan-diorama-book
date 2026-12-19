# 回望残月 V0.3 素材清单

本目录是第 12 页全景的离线输入。工作台和离线审阅页直接读取已打包的 GLB，无需连接素材站或调用生成服务。V0.2 的树仅供旧版使用。

## CC0 素材

- [Mint · Walking Tiger](https://mint.gg/free-3d-models/walking-tiger) 的下载页标注 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。保留 `walking-tiger.glb` 原始静态模型。导出器重新调整身体比例和站姿，制作蒙皮、骨骼、下颌、犬齿、四足步态和尾部动作。
- [Poly Haven 的资产许可](https://polyhaven.com/license)适用于以下 CC0 资产。全部选用 1K 资源。
  - [Pine Bark](https://polyhaven.com/a/pine_bark) 用于松皮。
  - [Forrest Ground 01](https://polyhaven.com/a/forrest_ground_01) 和 [Rock Path](https://polyhaven.com/a/rock_path) 用于林地与驿道。
  - [Rock Moss Set 01](https://polyhaven.com/a/rock_moss_set_01) 和 [Grass Medium 02](https://polyhaven.com/a/grass_medium_02) 提供苔石、草簇的 glTF 及纹理。两个源 glTF 的纹理路径已改为同目录。草簇的底色与透明度另打包为 `grass.png`，以便 glTF 直接读取透明通道。

如需重新合并草簇的两张通道图，请在此目录用 Netpbm 运行以下命令。

```sh
jpegtopnm grass_medium_02_diff_1k.jpg > "$TMPDIR/rujuan-grass.ppm"
pngtopam grass_medium_02_alpha_1k.png | pnmdepth 255 > "$TMPDIR/rujuan-grass.pgm"
pamstack -tupletype=RGB_ALPHA "$TMPDIR/rujuan-grass.ppm" "$TMPDIR/rujuan-grass.pgm" | pamtopng > grass.png
```

## MIT 项目

各项目的许可原文见同目录的 `*-LICENSE.txt`，同时嵌入 GLB 和离线 HTML。

- [fantasy-trees](https://github.com/petershk/fantasy-trees/tree/da690f5bb41f61f5011c5d6ee3cb9e539a0b0b5a) 的 Cloud-Pad Pine 生成树干和枝梢。三个固定种子的几何数据保存在 `pines.json.gz`。常规重建不需要外部依赖。如需改种子，在对应提交的独立检出目录执行 `npm ci --ignore-scripts --omit=dev`，再从绘本根目录运行 `node pipeline/panorama/grow-pine.mjs /path/to/fantasy-trees`。
- [EZ Tree](https://github.com/dgreenheck/ez-tree/tree/dcf309bd86bd521083d9c70f01f2de45fdc7c457/src/app/public/textures/leaves) 的 pine、ash、oak 三张透明贴图用于松针和灌木，文件名前加了 `ez-`。
- [Quick Grass](https://github.com/simondevyoutube/Quick_Grass/tree/6b56164272f213e353a4045d1439d071d5a968cd) 的分段草叶、二次弯曲、渐窄叶尖和远近分级思路改写为离线几何。芒花按簇在动画中摆动。

远山、云雾、残月由 `pipeline/panorama/moonlight.py` 在本机生成。路面、树木、芒草、灌木、岩石、虎均在三维空间。月光和雾的工作台效果见 `studio/desktop/night.mjs`，在通用 GLB 查看器中会受环境灯光影响。
