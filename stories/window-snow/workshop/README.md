# 第五跨页 · 云上工坊

这是《一扇窗的雪》第五跨页独立 PICO Spatial 样板。打开就到纸云和门，保留原阅读器与书柜。包名为 `com.rujuan.reader.workshop.layers`，启动器显示「入卷 · 云上工坊 Ⅱ」。[对照设定图和模拟器截图](review.html)可直接在浏览器里查看。

## 查看和调整分层

- 打开[圣诞篇立体书](../../../打开圣诞篇立体书.command)，点顶部「工坊分层」。也可以从这本书的场景库打开 05A 或 05B 的任一分镜，点「工坊分层」进入对应镜头。已开着旧版工作台时，重新打开即可。
- 空屋可以单独隐藏门窗墙体、地板或屋梁。切换到添置家具，查看信架、吊灯、座钟、窗边椅、长桌和地毯。再看抽信、配料、撕纸或右墙的衣帽镜。云村可独立查看主屋、驯鹿与雪橇、房子、灯桥、云层和夜空。右栏的 14 个单件可以绕看。
- 拖动画面环视，滚轮调节镜头。「移动物件」用于临时试摆，按住 Shift 在水平面移动。可撤销，关闭分层窗口后还原。切换设定图和原渲染用于构图对照。
- [分层 Blender 工程](云上工坊-分层.blend) 含八个场景，默认打开抽信。切换右上角场景菜单可看空屋、陈设、云村和各互动镜头。室内共用的集合指向同一批对象。编辑共享柜架或长桌会同步更新多个镜头。建议另存工作版本。这里的修改保存在 Blender 工程内，PICO 和工作台读取导出的 GLB，当前没有自动回写。
- [本次分层与六幕对照](review.html)汇集 13 个离线机位、两组独立模型与 17 张本次模拟器截图。[首版对照](review-v1.html)和首版 APK 保留。两版应用包名不同。

[场景库入口](proofs/entry.jpg) · [桌面分层](proofs/studio.jpg) · [云村分层](proofs/studio-village.jpg) · [检查数据](proofs/checks.json)

## 试读

本机双击 [打开云上工坊模拟器.command](../../../打开云上工坊模拟器.command)。入口使用已有的 PICO 6.3 模拟器，安装或更新独立测试包。退出体验后可以关闭模拟器。头显使用 [测试 APK](../../../pico/app/build/outputs/apk/workshop/rujuan-cloud-workshop-v2.apk)，需要兼容 PICO Spatial SDK 6.3.4 和 Android API 35 的 arm64 环境。

1. 点「确认」后进云村。点右边门缝透光的小屋。
2. 点桌上五堆信中的任一堆。纸狗和鱼可以放回，再抽同一堆会找到白信。也可以直接选卷边的白信。听完孩子的话后，点「夹好信」。
3. 按任意顺序点选材料。点已放入的物品将它取回。先试加火，再换成云、冷风、白纸。配齐会见到六道冰纹。
4. 折好纸后选择花纹，或者从纸上划出一道。按方向和距离映射到 24 种切口变化。点纸心或做双手放大手势展开，可以重做。
5. 点「去镜前」，视角转到右墙的镜柜。左架为帽子、圆眼镜、白胡子和手套，右架为白色假发、衣服、裤子和靴子。再点原格可以放回。「选取」提供备用按钮，「回正」把当前画面放到正前方。
6. 八件穿齐后举手，点手套触发镜中同步翻掌。点「出发」回到夜街书页。到这里可以重读或合书。

## 内容和边界

- 将原来逐镜重复的墙、桌面与窗外布景分离。手动版在进屋时加载空屋、家具、工作台和镜柜，换桌面互动时继续沿用。窗外能看见云村。室外按三类小屋和三类棉云组合出 27 处村落，附属小屋和云堆使用共享网格。空屋眼高 1.43 米，桌面低于眼位 0.266 米。
- 镜像由程序同步服装和手套动作，无全身捕捉。材料、衣服和翻掌可点选。撕纸按照 24 种切口变化生成纸样。配音和拟音为本地临时版本。第六跨页保留夜街过渡，原书柜和审批状态不变。
- 本机 PICO 6.3 模拟器完成三轮从进入到重读的回归，最终轮 86 秒，含脚本等待和截屏。测试副本调用交互函数，手动版去掉触发脚本后单独构建、验包、安装并检查入口。20 项 JVM 测试通过。工作台无窗口回归覆盖两个入口、图层、移动撤销、原图切换和独立模型。
- Blender 与移动端采用不同的光照和透明材质。实体设备的双眼视差、裸手选取、双手缩放、帧率、显存和舒适度待验证。

## 重建与复查

在项目根目录执行。默认构建仍读原书柜，此选项只对 debug 生效。独立样板会使用同一 Gradle 模块的 debug 输出，所以需要保留其他版本的 debug APK 时请在副本中构建。

```bash
./gradlew -PcloudWorkshop=true :app:testDebugUnitTest :app:assembleDebug
python3 stories/window-snow/workshop/verify.py pico/app/build/outputs/apk/debug/app-debug.apk
mkdir -p pico/app/build/outputs/apk/workshop
cp pico/app/build/outputs/apk/debug/app-debug.apk pico/app/build/outputs/apk/workshop/rujuan-cloud-workshop-v2.apk
```

- `assets/` 已含可打包文件。需要从本书重新生成时，先运行 `python3 stories/window-snow/workshop/build.py`，依赖 NumPy、Node、已安装的 studio/node_modules/three、本书的 edition 代码、分页模型与 screening.json。该命令重建衍生资产，不写回书稿。独立语音和拟音可在安装相应中文语音的 macOS 上用 `sound.py` 重建。
- 主流程在 `pico/app/src/workshop/java/com/rujuan/reader/content/`。状态机、三维呈现、输入和界面分别在 WorkshopState、WorkshopWorld、WorkshopApplication。对应测试在 `pico/app/src/testWorkshop/`。
- 截图复核先检查按钮是否在桌沿前、白信字迹是否清楚，再核对每个服装灯、冰纹与开窗的时序，以及两次翻掌后能否离开。

### 单独构建

在本目录执行，前三个命令彼此独立。`kit/` 是工作台检查用单件和参考图清单，`assets/` 是运行时资产。打包只取后者。渲染和导出使用 Blender 5.3.1 验证。最后一条会重新生成同名工程，请先另存自己的编辑。

```bash
python3 build.py shell
python3 build.py furniture
python3 build.py village
python3 build.py stations
python3 check_layers.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P render_layers.py -- desk mix sky
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P assemble_blend.py
```

- `cabin_shell.py` 控制建筑。`furniture.py` 与 `furniture_mesh.py` 控制可复用陈设。`village_kit.py` 的 HAMLETS、BRIDGES、DRIFTS 控制云村布局。`stations.py` 提取并安放互动件，`details.py` 负责门后陈设与玻璃高光，`finish.py` 烘焙局部阴影及毛毡纹理。
- 工作台后台回归在项目根目录执行 `node studio/qa/workshop.cjs /tmp/rujuan-workshop-proof`。可用 `WIDTH=1440 SAMPLES=14` 调整离线出图参数，省略 `-- desk mix sky` 则生成全部机位。
