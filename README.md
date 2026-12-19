# 入卷 · Diorama Book

**PICO 空间立体绘本 · 第一册《山月记》**

> 再走一百步，有座小丘。到了丘上，回头看我一眼。

前十一页，读者在书外看袁傪走进山中，听一位旧友隔着芒草讲述自己的一生。翻开最后一页，书从眼前消失。读者站在袁傪的位置，回过头，才看见山下那只虎。

[**下载 PICO 体验版 APK**](https://github.com/SunnyDayDayUp/rujuan-diorama-book/releases/download/v1.2.0/Rujuan-Sangetsuki-1.2-debug.apk) · [版本与校验文件](https://github.com/SunnyDayDayUp/rujuan-diorama-book/releases/tag/v1.2.0) · [阅读端操作说明](pico/README.md) · [桌面工作台](工作流.md)

| 第一页 · 趁月赶路 | 第十二页 · 回望残月 |
|:---:|:---:|
| ![月下，袁傪骑白马沿纸上山路而来](stories/sangetsuki-long/previews/night-road-v0.8.png) | ![读者从小丘回望，见虎在林缘仰首](stories/sangetsuki-long/previews/look-back-pano-v0.5.png) |
| 立体书页的美术样板 | 360° 三维场景的桌面预览 |

## 在 PICO 上试读

体验版使用 PICO Spatial SDK 6.3.4，面向支持该运行环境的 ARM64 设备，最低 Android API 35。调试包约 662 MiB，已内置书稿、模型、动画和朗读，安装后可离线阅读。

1. 在书柜中央捏住《山月记》的书脊，向外拉，再松手。点封面书名进入第一幕。
2. 允许手部追踪后，向左挥手翻到下一页，向右挥手返回。也可点箭头。双手拉开或收拢能调整书本大小。
3. 打开声音听分角色朗读，静音时看竖排字幕。第十一页听到「到了丘上，回头看我一眼」后，翻到末页。
4. **进入山林后，请回头往山下看。** 虎在空地徘徊一圈，仰首两次，驻足后隐入芒草。32 秒后回到纸上的空山。末页没有旁白或对白，头部追踪不可用时保留微缩书页。

没有头显时，可以用桌面工作台试读。选「山月记 · 十二页长版」→「3D 景观」→「回望残月」→「以袁傪视角试读」，拖动鼠标环视，或点「回头」。

## 从源码构建

仓库含可编辑的 Blender 工程和预先导出的 GLB，工作树约 3.4 GiB。普通构建直接读取随仓库提供的资源，无需重新建模或调用生成服务。

```sh
git clone --depth 1 https://github.com/SunnyDayDayUp/rujuan-diorama-book.git
cd rujuan-diorama-book
```

### PICO 阅读端

准备 JDK 21、Android SDK 35 和 Python 3，设置 `JAVA_HOME` 和 `ANDROID_HOME`。以下命令从仓库根目录执行。

```sh
cd pico
./gradlew :app:testDebugUnitTest :app:assembleDebug
python3 ../pipeline/verify_reader.py app/build/outputs/apk/debug/app-debug.apk
```

输出为 `pico/app/build/outputs/apk/debug/app-debug.apk`。校验脚本会逐页检查正文、语音、字幕时间轴、三维场景和动画时长。

### 桌面制作与审阅

准备 Node.js 22.12 或以上版本、npm 和 Python 3.9 或以上版本。在仓库根目录运行以下命令。macOS 也可双击 [打开绘本工作台.command](打开绘本工作台.command)。

```sh
cd studio
npm ci
npm start
```

工作台使用 Electron 和 Three.js，支持编辑分页、切换美术稿、预览人物动作和在三维场景中添加批注。`npm start` 会先构建预览器。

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
