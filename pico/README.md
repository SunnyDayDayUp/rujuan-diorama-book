# 入卷 · PICO 阅读端 1.2

这是基于 PICO Spatial SDK 6.3.4 的 Android 工程，包名为 `com.rujuan.reader`。桌面工作台仍用于编辑书稿。APK 包含《山月记》十二页长版正文、前十一页新版纸景动画和分角色离线朗读、第十二页的山林全景和回程微缩纸景。

## 阅读

1. 看向想读的书脊。测试包默认包含《山月记》和两页原创样书《纸舟》。单手捏住往外拉，松手后书会转到正面，停在阅读窗口里。
2. 默认开启旁白。封面下方的话筒按钮可以切换静音，不使用麦克风。轻点封面正中的书名开始阅读。
3. 首次取书时，允许 PICO 的手部追踪权限即可张手翻页。面向书本，左手或右手从右向左划过书前，翻到下一页。从左向右划回上一页。没有授权时仍可捏住书页横划或点箭头。
4. 在工具条点「调整」，用「左右」和「俯仰」滑块转动封面或书页。每个方向可从 −180° 调到 180°。点「回正」恢复正面。「工具条间距」默认 3 厘米，可在 1 至 20 厘米之间调节，松手后生效并记住设置。极端角度时靠近窗口边界会限制间距。点「完成」返回阅读。双手拉开或收拢可缩放到 75% 至 135%，点百分比恢复 100%。
5. 静音时，书上方逐句显示竖排旁白和对白，从右向左阅读。切换声音保留当前进度，点「重播」从本页开头再听或再读一次。下方正文在两种模式中都保留。
6. 「合书」会让封面转回正面，再展开从第一页开始。点「回书柜」可换书。按住系统圆点拖动整个窗口，点按可显示窗口操作。关闭绘本回到书柜，关闭书柜退出。

## 构建

首次构建默认测试包前，请先[生成《纸舟》的本地排演配音](../README.md#重建本地排演配音)。圣诞篇有[独立试读包](../stories/window-snow/snow-reader/README.md#制作与重建)，在调试构建时使用 `-PsnowBook=true`。

在仓库根目录配置 JDK 21、Python 3 和 Android SDK 35 后运行以下命令。Gradle 按根目录 `library.json` 选择书籍。`debug` 仅进测试包，`release` 进入测试包和正式包。新书请先阅读[制作步骤](../工作流.md#创建下一本书)。

```sh
./gradlew :app:testDebugUnitTest :app:assembleDebug
```

输出位于 `pico/app/build/outputs/apk/debug/app-debug.apk`。日常构建直接使用已生成的资源。

### 《山月记》长版专用资源

- 如需重建封面、封底、书脊和书柜的 GLB，用绘本管线的 Blender Python 运行 `../pipeline/reader_binding.py`。立体书名使用 macOS 宋体，可通过 `RUJUAN_SONG` 指定本地字体。
- 修改书稿的 `voice` 后，在 Mac 上用 Python 3 运行 `../pipeline/reader_voice.py`。该脚本优先读取 `../stories/sangetsuki-long/audio/voice/lizheng/v0.1/` 中的李徵和草中人录音，其余台词使用本机普通话合成声。播放时间轴按动作节拍和录音重新计算。修改对白行数时，请同时检查 `beats` 的入句时间。正式录音和字幕需同步更新 `assets/narration/timeline.json` 和 `studio/web/reading.json` 中的起止毫秒数、说话人和原文。
- 书柜和绘本各用一个 Volumetric 窗口。Mixed Stage 承接跨窗口动画。书目从 APK 内的 `assets/library.json` 读取，每个书位独立判断命中。每本书的装帧、模型、配音和时间轴均位于 `assets/books/<标识>/`。
- 在 `../studio` 运行 `npm run build`，再运行 `node_modules/.bin/electron bake/run.cjs`，可把前 11 页的编辑器场景烘焙到 `stories/sangetsuki-long/build/reader`。可追加页面 ID 单独更新，例如 `bake/run.cjs riverside night-eyes`。运行 `node_modules/.bin/electron bake/check.cjs` 渲染并检查导出的动画。PICO 使用书页本身的三维位置，保留人物和道具的运动。水面、雪色、山色用了离线材质，网页的体积雾、实时反射和粒子未逐帧移植。
- 第 11 页开始预载书稿登记的全景。第 12 页沿读者面朝的方向对准来路，播放 32 秒，回到微缩纸景。翻回上一页或合书会提前释放全景。头部追踪或模型不可用时仍可读微缩版。第 12 页没有朗读，PICO 包未加入工作台的环境音。

更新 GLB 后，从仓库根目录执行 `python3 pipeline/prepare_spatial.py` 并提交 `pico/spatial/`。预处理时，`reader_poses.py` 将 PICO 无法绑定的变形动作换成按时间切换的姿态。`reader_valley.py` 只处理 APK 中的山林副本，为虎身加入行走根骨，并将松针转成几何面。片尾的微缩空山作为静景保留。可在本目录运行 `python3 ../pipeline/verify_reader.py app/build/outputs/apk/debug/app-debug.apk` 校验打包后的页面、动画、字幕和语音文件。
