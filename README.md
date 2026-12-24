# 入卷 · 一扇窗的雪

参加「圣诞空间奇境」征集赛

一部 24 幕的圣诞互动立体绘本。打开绘本，替住在四楼的孩子接住一片雪。第 12 幕可以走进极地工坊，也可以留在书页上。最后翻开贺卡，试着把树从纸上拉出来。

## 1.0.1 更新

校正窗边两人的站位和递雪动作，增强人物微动。回家时新增成年旁白，结尾的信直接悬浮在阅读者面前。修正回翻时遗留的雪和圣诞树。

## 构建

在工程根目录使用 JDK 17、Android SDK 35 和 Gradle Wrapper 8.13 运行 `./gradlew assembleRelease`。唯一的 Android 应用位于 `pico/app`，输出未签名的 Release APK，由 Vibe Lab 签名。单元测试使用 `./gradlew :app:testDebugUnitTest`。

提交版包含运行所需的书页、动画、配音、配乐及工坊资源。无需工作台、生成工具或服务密钥。头显需支持 PICO Spatial SDK 6.3.4 和 Android API 35。

圣诞树使用 [Aurora Noël](https://github.com/wdaaaa/aurora-noel/tree/4db1dd0a7652f74c269f4db8ba0ed29f7003b920) 的 MIT 版本导出并适配。保留[原作者许可](pico/app/src/main/assets/books/window-snow/Aurora-Noel-MIT.txt)。
