# 入卷 · Diorama Book

**PICO 空间立体绘本 · 多书制作工作台与阅读器**

双击 [打开绘本工作台.command](打开绘本工作台.command)，从书库新建书稿或继续某本书的制作。工作台、测试包与正式包的书目可以不同。详见[新书制作与打包](工作流.md#创建下一本书)。

书库右上角的[共享素材库](shared-assets/README.md)可选用材质、贴图和左右手模。进入书稿后点「素材库」，选中素材，再点「存入此书」即可保存独立副本。

| 书稿 | 工作台 | 测试包 | 正式包 |
| --- | --- | --- | --- |
| [《一扇窗的雪》圣诞特别篇](stories/window-snow/README.md) | [人物、场景、道具](打开圣诞篇人物库.command) · [全书美术](stories/window-snow/全书美术.html) · [互动试读](打开一扇窗的雪.command) · 七跨页十三场，另含接雪和试装 | 不包含 | 不包含 |
| 《山月记》十二页长版 | 可优化 | ✓ | ✓ |
| [《纸舟》两页原创样书](stories/paper-boat/book.json) | 可制作 | ✓ | 默认不包含 |
| 《山月记》结尾样章 | 可对照 | 不包含 | 不包含 |

默认打包范围由 [library.json](library.json) 决定。圣诞篇有[独立的 PICO 试读包构建步骤](stories/window-snow/snow-reader/README.md#制作与重建)，使用 `-PsnowBook=true`，打开后默认静音，可切换排演配音。[逐镜对照页](stories/window-snow/snow-reader/review.html)可下载到本地打开。

在书柜拿取一本书，点封面阅读。切换书籍时，点「合书」再点「回书柜」。每排最多五本，更多书籍通过「换一排」选择。

## 第一册《山月记》

> 再走一百步，有座小丘。到了丘上，回头看我一眼。

前十一页，读者在书外看袁傪走进山中，听一位旧友隔着芒草讲述自己的一生。翻开最后一页，书从眼前消失。读者站在袁傪的位置，回过头，才看见山下那只虎。

[阅读端操作说明](pico/README.md) · [桌面工作台](工作流.md) · [构建与校验](#从源码构建)

| 第一页 · 趁月赶路 | 第十二页 · 回望残月 |
|:---:|:---:|
| ![月下，袁傪骑白马沿纸上山路而来](stories/sangetsuki-long/previews/night-road-v0.8.png) | ![读者从小丘回望，见虎在林缘仰首](stories/sangetsuki-long/previews/look-back-pano-v0.5.png) |
| 立体书页的美术样板 | 360° 三维场景的桌面预览 |

## 在 PICO 上试读

阅读端使用 PICO Spatial SDK 6.3.4，面向支持该运行环境的 ARM64 设备，最低 Android API 35。安装包已内置书稿、模型、动画和朗读，安装后可离线阅读。

1. 在书柜捏住《山月记》的书脊，向外拉，再松手。点封面书名进入第一幕。
2. 允许手部追踪后，向左挥手翻到下一页，向右挥手返回。也可点箭头。双手拉开或收拢能调整书本大小。
3. 打开声音听分角色朗读，静音时看竖排字幕。第十一页听到「到了丘上，回头看我一眼」后，翻到末页。
4. **进入山林后，请回头往山下看。** 虎在空地徘徊一圈，仰首两次，驻足后隐入芒草。32 秒后回到纸上的空山。末页没有旁白或对白，头部追踪不可用时保留微缩书页。

没有头显时，可以用桌面工作台试读。选「山月记 · 十二页长版」→「3D 景观」→「回望残月」→「以袁傪视角试读」，拖动鼠标环视，或点「回头」。

## 从源码构建

仓库含可编辑的 Blender 工程和预先导出的 GLB，此分支工作树约 6.85 GiB。普通构建无需重新建模或调用生成服务。

```sh
git clone --depth 1 --branch codex/multi-book https://github.com/SunnyDayDayUp/rujuan-diorama-book.git
cd rujuan-diorama-book
```

### 重建本地排演配音

《纸舟》和《一扇窗的雪》的系统合成试音保留在本机。首次构建测试包或试读之前，在装有中文系统语音、Python 3.11 及以上版本和 NumPy 的 macOS 上运行下方命令。脚本使用本机的 `say` 和 `afconvert`，只补缺失的录音。仅构建《山月记》正式包可跳过此步。

```sh
python3 -B pipeline/prepare_local_voices.py
```

只准备默认测试包可加 `--book paper-boat`，只准备圣诞篇可加 `--book window-snow`。

### PICO 阅读端

准备 JDK 21、Android SDK 35 和 Python 3，设置 `JAVA_HOME` 和 `ANDROID_HOME`。以下命令从仓库根目录执行。

```sh
./gradlew :app:testDebugUnitTest :app:assembleDebug :app:assembleRelease
python3 pipeline/verify_reader.py pico/app/build/outputs/apk/debug/app-debug.apk
python3 pipeline/verify_reader.py pico/app/build/outputs/apk/release/app-release-unsigned.apk
```

云端构建从仓库根目录运行，发布签名交给平台。本地调试可执行 `./gradlew :app:assembleDebug`。校验脚本会逐页检查正文、语音、字幕时间轴、三维场景和动画时长。

### 桌面制作与审阅

准备 Node.js 22.12 或以上版本、npm 和 Python 3.9 或以上版本。在仓库根目录运行以下命令。macOS 也可双击 [打开绘本工作台.command](打开绘本工作台.command)。

```sh
cd studio
npm ci
npm start
```

书库中的每张书卡都有「人物库」「场景库」「道具库」。书内编辑记录保存在各自的 `stories/<书稿标识>/book-assets.json`。跨书复用的材质、纹理和手模在[共享素材库](shared-assets/README.md)。

工作台使用 Electron 和 Three.js，支持编辑分页、切换美术稿、预览人物动作和在三维场景中添加批注。`npm start` 会先构建预览器。

工作台截图和界面回归默认在本地副本中[无窗口运行](studio/qa/README.md)。圣诞篇可在 `studio/` 目录执行 `npm run test:headless -- --all --gallery`，检查模型、拖动、试穿与分镜。这个命令不会启动 Electron。

更新《山月记》长版的书页或全景模型后，先在根目录执行 `python3 pipeline/prepare_spatial.py`，提交更新后的 `pico/spatial/`。Gradle 直接使用预处理后的姿态和林地模型。

## 项目导航

| 入口 | 内容 |
| --- | --- |
| [pico](pico/) | Kotlin 阅读端、手势识别、书柜与绘本窗口、全景播放 |
| [stories/sangetsuki-long/book.json](stories/sangetsuki-long/book.json) | 十二页正文、分角色台词、时长、模型引用及审阅记录 |
| [studio](studio/) | 桌面工作台，以及供阅读端使用的场景烘焙工具 |
| [pipeline](pipeline/README.md) | Blender 建模、动画生成、导出、配音和打包校验脚本 |
| [stories/sangetsuki-demo](stories/sangetsuki-demo/) | 早期三页样章，保留供制作对照 |

## 改编与素材

- 故事改编自中岛敦《山月记》。参阅[十二页分页稿](山月记-十二页分页稿.md)和[空间叙事设计](项目构想.md)。
- 李徵与草中人的 47 条对白使用 MiniMax 合成，其他角色使用 macOS 系统语音。播放时使用[分轨混合后的音频和字幕](pico/app/src/main/assets/narration/)。
- 第十二页使用 Mint 的虎模型、Poly Haven 的林地素材，以及 fantasy-trees、EZ Tree 和 Quick Grass 的相关资源。作者、来源、改动与许可文件见[全景素材清单](stories/sangetsuki-long/sources/open-valley/README.md)。早期松树样板使用 PICO SGS。
