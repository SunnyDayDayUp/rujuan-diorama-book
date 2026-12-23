# 工作台后台截图

工作台的页面截图、3D 预览和交互回归默认走无界面 Chromium。脚本只使用临时浏览器上下文，通过工作台的 Python 读取接口获取本地资产，拒绝写入真实书稿和外站请求。它不启动 Electron，不监听端口，不使用作者的浏览器存档。若缺少依赖，命令会失败，不会自动打开窗口。

教室取景可在项目根目录用 `node studio/qa/camera.cjs /tmp/rujuan-camera-proof` 复测。测试脚本单独把取景接口指向临时书稿，用相同的 Python 处理器保存并重读机位。截图包括拖动相机与目标、应用机位和在场景库重新读取的结果。

用 `node studio/qa/camera-render.cjs /tmp/rujuan-render-proof` 在临时书稿检查成片预览、下载和调回机位。加 `--cancel` 时点按钮启动本机 Blender 后台渲染，重新进入取景，至少出一帧后取消。加 `--complete` 则完整渲染 48 帧，预计需要数分钟。添加 `--take=/绝对目录/loop.webp` 可读取指定任务的成片及同目录 request.json。脚本始终把精渲写入请求导向临时目录。

在本地测试副本的 `studio/` 目录中运行。主项目需先安装构建依赖，测试工具另装在 qa 下。首次安装用前两行。已有对应版本的 Chromium Headless Shell 可跳过第二行。

```sh
npm ci --prefix qa --ignore-scripts
qa/node_modules/.bin/playwright install --only-shell chromium
npm run build
npm run test:headless
npm run test:headless -- --all --gallery
```

最后两条分别跑抽查与全量。命令会打印截图文件夹。可以在末尾添加一个单独的输出目录。

- 默认检查圣诞篇三库、十件道具、同桌三视图和耳语姿态，验证 S01A 教室的物件关联与笔袋拖动复位。另检查全书对照、灰度、原画跳转、霜窗后的凳子拖动、镜中翻掌和原试读。S05B4 另测中途退出，以及最后补戴假发后进入 S05B5。
- `--all` 逐一打开 78 件道具、8 个角色和 43 个场景，检查 WebGL 画面。
- `--gallery` 额外检查试读分镜中的 15 个模型，验证顺序跳过 S11，再从场景库链接单独打开保留的 S11 模型。计时含加载、软件渲染与截图。
- 这个入口检查网页和资源。Electron 原生菜单、窗口激活、文件保存对话框和头显仍需单独验证。手动打开工作台的方式保持原样。
