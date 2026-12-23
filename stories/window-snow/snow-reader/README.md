# 一扇窗的雪 · 入卷模拟器试读版

在这台 Mac 上双击 [打开一扇窗的雪模拟器.command](../../../打开一扇窗的雪模拟器.command)。已有模拟器应用的名称是「入卷 · 一扇窗的雪」。打开后从书柜自动取出这一册，停在封面。轻点书名或「翻开《一扇窗的雪》」。回到书柜后，再点书脊可以重读。

[逐镜看概念图和模拟器画面](review.html)　／　[验包记录](checks.json)　／　[构建本地调试 APK](#制作与重建)

## 阅读

- 每次从书柜取出这本书时默认静音。上方从右向左排旁白和对白，下方一直保留正文。点话筒可以切换到本地合成的排演配音，切换不中断进度。「重播」会把当前页的表演和台词一起复位。进入全景后，可在「更多」里开关声音。
- 可以按箭头或左右划动书页翻页，也可用加减号缩放，用「调整」转动书。剧情进行时可按暂停。碰到需要动手的地方会停下来，下方出现相应按钮。用箭头可以提前跳页。
- 正文 7 个跨页、27 段分镜。微缩时间表合计 403 秒。全景由读者决定停留时间，含换页、互动等待、重试和彩蛋的实际时长会更长。

| 跨页 | 可以做什么 |
| --- | --- |
| 01 没有烟囱 | 听完同桌的悄悄话，摸摸修车铺上面的橘猫。等一会儿它也会自己动。 |
| 02 只有一只袜子 | 擦掉字，等孩子改好信，再放进窗边红袜。 |
| 03 四楼的雪与邮筒 | 点「接住雪花」。孩子把雪夹进小书，第二天补完蓝字，等你把卡投进邮筒。 |
| 04 招聘信 | 捡信、读完小字、按红印，看云路从纸上展开。 |
| 05 走进云上工坊 | 「走进云上工坊」进入两个全景。「看微缩演示」保留桌面的完整排演路线。 |
| 06 四楼窗外 | 敲窗三次，让出窗前位置，转动短橡皮。选点头、摇头或碰掌，也可以安静等五秒。托住雪、选花纹，最后递给小手。 |
| 07 今年的礼物 | 翻开贺卡。等读完蓝字，点「最喜欢的东西」再看房间落雪。拉出树枝，连按两次树干，垫上楔子，第三次按稳。可收回或合书。 |

## 逐镜对照

[书的封面](review.html#1-4)　／　[教室耳语和静音切换](review.html#1-1)　／　[把雪夹在书里](review.html#7-1)　／　[云村全景](review.html#14)　／　[镜前整装](review.html#18)　／　[窗边的问答](review.html#24)　／　[房间里的雪](review.html#27-1)　／　[点亮歪树](review.html#28)

点同一镜下面的按钮切换不同动作。右上角可切换特写、书页和完整房间。下方展开正文与字幕，核对角色、字句和分支。分镜提示来自排演计划，右侧是逐次试玩截取的画面。部分镜头的时长跨过一句话的起止位置，前后两镜都会列出同一句话。

## 云上工坊

点进小屋，抽卷边白信，夹好后在三个浅窝里放入云、冷风、白纸。点已放入的材料可取回，试试加入火。折好纸后选花纹，也可以沿纸边划动。自由撕纸由方向和长度映射到 24 种纸样。展开后能重做。

到镜前点架上的物件，或展开「选衣服」。白假发、眼镜、胡子、帽子、上衣、裤子、手套和靴子都要穿上，可以任意排序、取下再戴。举手、翻掌、出发，再点「去四楼窗外」。镜像按选中的物件和翻掌状态驱动。中途想离开可点「更多 → 回到书页」。

第六页会提供自己做过的纸样。送出后只在本应用本地保存花纹和两次敲击间隔，下一次读第三页能看到上一回的花纹。第七页在点字后用亮点回放敲击节奏。冷杉和雪使用书本附近的三维空间，位置以书为参照，未检测实际房间的家具或地面。

## 制作与重建

打包时，`prepare.py` 优先使用本书 `tripo/confirmed.json` 中的 `edition.items`。没有确认记录时使用原 `edition.json`。已确认的微缩跨页与彩蛋来自[书页编译](../edition/README.md#确认快照与增量试编)，第五页的独立全景继续使用原模型。仅保存摆放草稿不会更新调试包。

每个带动作的页模型记录源 GLB 与 `.motion` 的 SHA-256。撤回确认、重新选用旧版或动作文件损坏时会重建相关页。验包时比对这两项，确认 APK 与当前快照相符。更新工作台记录后需重新生成并安装调试包，已安装的应用不会直接读取 Mac 上的书稿。

可在同一书稿的隔离副本中先验证资源。将 `book` 指向具备 `edition.json`、`media` 和确认清单的目录。以下第一条命令只准备资源，第二条校验已用相同资源构建的 APK。

```sh
book=stories/window-snow
work="$(mktemp -d)"
python3 -B stories/window-snow/snow-reader/prepare.py "$work/snowReader" --book "$book"
python3 -B stories/window-snow/snow-reader/verify.py pico/app/build/outputs/apk/debug/app-debug.apk --book "$book"
```

[分页计划](../分页计划.md)和 [book.json](../book.json) 提供正文、角色、台词。模型与时码来自 [edition.json](../edition.json) 和 [微缩制作脚本](../edition/README.md)。全景复用[分层工坊](../workshop/README.md)。编辑场景库单件后，先更新排演快照再构建。试读包独立于工作台的人工通过状态。

- [prepare.py](prepare.py) 从七页和单独彩蛋的 GLB 读取关键帧，在调试包中拆出 12 帧每秒的动作轨，保留独立关节。原模型不变。
- [lamplight.py](lamplight.py) 根据镜头布光并烘焙局部遮蔽。[keepsake.py](keepsake.py) 生成红线小书，[winter.py](winter.py) 生成分层飘雪、歪冷杉、灯、楔子和两种亮度的星星。
- [score.py](score.py) 核对单句字幕和分页台词。[voice.py](voice.py) 使用 macOS 的 say 和 afconvert 离线合成调试配音。更换台词后在本目录执行 `python3 -B voice.py voice`。播放时每个角色按对应片段切换。
- [SnowTimeline.kt](../../../pico/app/src/snow/java/com/rujuan/reader/content/SnowTimeline.kt) 定义互动停表位置。[SnowApplication.kt](../../../pico/app/src/snow/java/com/rujuan/reader/content/SnowApplication.kt) 连接入卷阅读器、分支和工坊。[WinterRoom.kt](../../../pico/app/src/snow/java/com/rujuan/reader/content/WinterRoom.kt) 管理纸样和书外特效。

已有 Android 与 PICO Spatial 6.3.4 开发环境、JDK 21、Python 3.11 或更新版本和 NumPy 时，从项目根目录运行以下命令。首次检出时，先在 macOS 上用系统中文语音生成本机排演配音。建议使用独立副本，避免替换现有 debug 输出。

```bash
python3 -B pipeline/prepare_local_voices.py --book window-snow
./gradlew -PsnowBook=true :app:testDebugUnitTest :app:assembleDebug
python3 -B stories/window-snow/snow-reader/verify.py pico/app/build/outputs/apk/debug/app-debug.apk
mkdir -p pico/app/build/outputs/apk/snow
cp pico/app/build/outputs/apk/debug/app-debug.apk pico/app/build/outputs/apk/snow/rujuan-window-snow.apk
```

包名为 `com.rujuan.reader.snow`。启动脚本只选已有的 PICO 6.3 模拟器。不带上述属性时仍使用原书柜，独立工坊继续使用 `-PcloudWorkshop=true`。正式发布继续走既有审核流程。

## 验证范围

在模拟器中用阅读器实际公布的按钮逐页测试。对照页可切换截图特写、书页局部与完整画幅。原始渲染链接对应工作台单镜，和运行时的缩景透视、光照不同。配音为临时合成。人物使用关键帧和程序动作，细微表情与逐字口型、每一段转场的细节、实体设备的触碰精度、手势、帧率和双眼舒适性还需要继续复核。
