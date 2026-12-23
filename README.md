# 入卷 · 《一扇窗的雪》PICO 真机联调

这个分支供真机测试、性能调优和修复。启动后停在书架。绿色书脊的《一扇窗的雪》可以取用，蓝色书脊的《山月记》挂灰锁。锁书只保留封面、书脊和封底，书页、录音、场景和书稿均不在分支内。调试包在本地构建，包名为 `com.rujuan.reader.snow`。

## 获取和运行

只拉取交付分支，避免下载完整书库的其他分支和历史。首次构建需要访问 Gradle、Android 和 PICO 依赖仓库。请准备 JDK 21、Android SDK 35、Build Tools 35、Platform Tools 及 Python 3 和 NumPy。将 `JAVA_HOME` 和 `ANDROID_HOME` 指向本机安装目录，确保 `python3`、`adb` 在 PATH 中。以下命令在 macOS 终端执行。

```sh
git clone --single-branch --depth 1 --branch handoff/window-snow-pico https://github.com/SunnyDayDayUp/rujuan-diorama-book.git rujuan-snow
cd rujuan-snow
python3 -c "import numpy"
./gradlew :app:testDebugUnitTest :app:assembleDebug
apk=pico/app/build/outputs/apk/debug/app-debug.apk
python3 -B stories/window-snow/snow-reader/verify.py "$apk"
"$ANDROID_HOME/build-tools/35.0.0/apksigner" verify --verbose "$apk"
```

若缺 NumPy，在工程外建虚拟环境并激活后运行 `python3 -m pip install numpy`，再从同一终端运行 Gradle。已包含本书排演配音，直接构建不需要本机语音库、Blender 或工作台。只有在确认目标为已授权的 PICO 设备后，才执行安装命令。设备需支持 PICO Spatial SDK 6.3.4、Android API 35 和 arm64-v8a。

```sh
adb devices -l
adb install -r "$apk"
adb shell am start -n com.rujuan.reader.snow/com.rujuan.reader.platform.LaunchActivity
```

本机调试签名可能与头显上已有的同包名版本不同。若提示签名冲突，先核对签名及需保留的本地花纹和进度，勿直接清除应用数据。

## 真机验收

| 入口 | 预期结果 |
| --- | --- |
| 冷启动与合书返回 | 两本书完整显示，静置不自动跳过书架。灰锁位于《山月记》书名下方。 |
| 灰锁书 | 捏住并外拉、点选、使用辅助功能均无法取书。不触发页面或配音加载。 |
| 《一扇窗的雪》 | 捏取、翻开、暂停、重播、字幕与静音切换、前后翻页、合书再取均可用。 |
| 跨页 1 至 4 | 检查教室耳语、投信、雪花及招聘信互动，记录切页丢帧和首次加载时间。 |
| 跨页 5 至 7 | 试走微缩和云上工坊两条路线，检查换装、镜像、敲窗、递雪、贺卡及树的彩蛋。 |
| 稳定性 | 反复进出全景、前后台切换、返回书架，关注手势命中、闪退、卡顿和持续增长的内存。 |

提交问题时带上分支提交号、头显型号和系统版本、页码或镜号、复现步骤、期望与实际表现。可用 `adb shell dumpsys meminfo com.rujuan.reader.snow` 记录内存。详细阅读路线见 [试读说明](stories/window-snow/snow-reader/README.md)，其中桌面模拟器的自动取书说明不适用于这个 PICO 书架。

## 工作台与打包范围

在仓库根目录执行 `cd studio && npm ci && npm start`。也可以在 `studio` 下执行 `npm run build && python3 -B server.py --open`。操作见[场景编辑](studio/SCENE_EDITING.md)。模型和源文件在 `stories/window-snow/`，公共材质在 `shared-assets/`。

当前版有 7 个跨页、27 段分镜和树的彩蛋。工作台保存的摆放与机位草稿不会直接替换真机书页。需要采用新版时，在场景库中对相应镜头执行「确认同步本镜」，检查 `stories/window-snow/tripo/confirmed.json`，再重建、验包和安装。没有确认清单时使用 `edition.json`。验包报告中的 `confirmedPages` 列出已采用的新版跨页。第五页独立全景沿用工坊资源。

交付版由 `pico/handoff.json` 选择唯一可读书，并在构建时生成书架。完整仓库可用 `./gradlew -PsnowBook=true :app:assembleDebug` 预览这套书架。用 Blender 复查 APK 内书架和书脊坐标的命令如下。输出是离线预览，实际光照、交互和性能仍以真机为准。

```sh
blender -b --factory-startup --python-exit-code 1 -P pipeline/preview_shelf.py -- "$apk" /tmp/rujuan-shelf.png
```

## 维护者如何增加锁书

在完整仓库的 `pico/shelves/` 新建一个配置，指定当前可读书的目录名。在 `locked` 中按显示顺序添加书的 ID 和名称。每本锁书只需要 `cover.glb`、`spine.glb`、`back.glb`。优先提供 `pico/shells/<ID>/`，也可使用 `stories/<ID>/reader/` 下的装帧。《山月记》兼容完整仓库原来的装帧路径。书架每排最多五本，锁具共用一个模型。

```json
{
  "reader": "window-snow",
  "locked": {
    "sangetsuki-long": "山月记",
    "next-book": "下一本书"
  }
}
```

如需分发另一套书架，请从完整工作区导出到仓库外的空目录。示例使用独立历史，确保其他书的旧提交不会随新分支带入。先准备好所选书的可读版资源，再执行以下命令。新书若使用定制阅读器，还需在 Gradle 和导出脚本中接入该阅读器。

```sh
git worktree add --orphan -b handoff/next-shelf ../next-shelf
python3 -B pipeline/handoff.py --profile pico/shelves/next-shelf.json --out ../next-shelf
cd ../next-shelf
./gradlew :app:testDebugUnitTest :app:assembleDebug
git add -A
git diff --cached --stat
```

检查 `stories/` 只有所选书，`pico/shells/` 每本锁书仅三件装帧，再提交和推送。单书分支与完整仓库的分支历史独立。请将后续修复做成单独提交，回迁时按修复提交挑选，避免把完整分支的历史合并进来。同仓库的其他分支仍受原有仓库权限控制。
