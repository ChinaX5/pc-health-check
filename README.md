# 电脑配置检测与兼容性助手（问答版）

拿到任意一台电脑都能用的硬件体检工具：**检测配置 → 问答式判断系统/软件能不能装**。

> 命名说明：程序、界面、文档与可执行文件名统一为「电脑配置检测与兼容性助手」——一眼看出既能**检测硬件配置**，又能**判断系统与软件能不能装**（兼容性判断），而不是选购选型推荐。

## 一、快速开始

### Windows（推荐，无需安装任何东西）
双击 **`电脑配置检测与兼容性助手.exe`**（64 位）或 **`电脑配置检测与兼容性助手_32位.exe`**（32 位，也兼容 64 位系统）→ 浏览器自动打开 → 开始提问。

> 独立 exe 已内嵌界面和软件库，**不需要 Python、不需要其他文件**，拷到 U 盘带到任何 Windows 电脑都能用。支持 **Windows 7 / 10 / 11**（兼容版用 Python 3.8 打包，Win7 下检测脚本自动回退到 WMI 接口）。硬件检测与内置软件判断**完全离线可用**；联网检索为可选增强（需联网），不联网时自动降级到内置库。
>
> **更新提醒**：启动后静默查询 GitHub 最新 Release，有新版本时顶部显示一条提示（可「查看更新」或「稍后提醒」）；离线或查询失败不会报错，也不影响任何本地功能。页脚也可手动「检查更新」。

### Linux / macOS
从落地页下载对应平台的封装包，**双击即用**（无需敲命令）：

| 平台 | 下载 | 用法 |
|---|---|---|
| macOS | `电脑配置检测与兼容性助手_macOS.zip` | 解压后双击「电脑配置检测与兼容性助手.app」；也可双击「命令行启动.command」 |
| Linux | `电脑配置检测与兼容性助手_Linux.zip` | 解压后双击「电脑配置检测与兼容性助手.desktop」；或双击「启动助手.sh」选"在终端运行" |

若系统提示"来自身份不明的开发者"/"不受信任"，右键选"打开"即可（未签名的正常提示）。若双击无反应，终端执行 `chmod +x 对应脚本` 恢复执行权限。两平台都需系统自带 Python 3（绝大多数已预装）。包内「使用说明.txt」有完整步骤。

源码方式（等价）：确保系统有 Python 3，运行 `chmod +x 启动_Linux_macOS.sh && ./启动_Linux_macOS.sh`，或直接 `python3 电脑配置检测与兼容性助手.py`。

> 封装包源文件在 `dist_packages/`：macOS 为标准 `.app` bundle（含 Info.plist、launcher、icns 图标），Linux 为 `.desktop` + 启动脚本。单文件 py 完全自包含，封装只做"双击启动"这一层，不改动检测核心。

### 通用启动脚本
- Windows：`启动_Windows.bat`（优先用 exe，没有则找 Python）
- Linux/macOS：`启动_Linux_macOS.sh`

启动后访问 `http://127.0.0.1:8765`（只监听本机，不联网）。

## 二、怎么用（问答式）

打开后直接在输入框提问，或点快捷问题。**问什么答什么**：

| 你想问 | 可以这么问 |
|---|---|
| Windows 能不能装 | 能装 Win11 吗？/ Win10 能装吗？ |
| Linux / macOS 能不能装 | 能装 Linux 吗？/ Ubuntu 行不行？/ 能装 macOS 吗？ |
| 某个软件能不能装 | 能装微信吗？PS 能用吗？CAD 能装吗？Docker 跑得动吗？剪映能用吗？ |
| 联网核实软件要求 | 联网查 Photoshop 官网要求 / 联网查 Pr 最新系统要求 |
| 未收录的软件 | 能装 Final Cut Pro 吗？能装 XX 吗？（会自动联网检索） |
| 看配置 | 这台电脑什么配置？ |

回答会给出：**结论**（推荐安装 / 可安装 / 不满足最低要求 / 不建议新装）、不满足的最低要求、以及**流畅 / 可用 / 吃力**三档版本与场景参考。最低要求决定能不能装，推荐配置只影响体验分档，不会把"未达推荐值"误报成"谨慎安装"。

**默认只提供 Windows 系列建议**（"系统建议"页只显示 Win11 / Win10）；Linux、macOS 只有在你问到时才会评估反馈。

## 三、三个页签

1. **智能问答**：核心入口，提问并得到针对性判断
2. **硬件配置**：性能评分一行卡片 + 基本信息 / 详细配置卡片（CPU、主板、内存、显卡、存储、显示器、固件、安全启动、TPM、BIOS 等），检测时间单独提示
3. **系统建议**：默认仅 Windows 系列（Win11、Win10）的逐项检查；蓝色为要求值、青色为实测值，不满足时标红，对比直观
4. **页脚**：二维码在上、品牌文字「小百出品 · 必是精品」在下居中排布，无独立底色条、与页面背景融为一体；二维码已内嵌进页面，离线也能正常显示

## 四、支持的系统与判断依据

- **Windows 11**：CPU 支持列表、TPM 2.0、安全启动、UEFI、4GB 内存、64GB 存储、DirectX 12 —— 依据微软官方最低要求
- **Windows 10**：硬件门槛检查，并提示其已于 2025-10-14 停止支持
- **Linux**（被问到时）：Ubuntu / Mint / Debian / Fedora / 轻量发行版
- **macOS**（被问到时）：仅在苹果硬件上可用
- **软件**：内置 **99 款**常见软件（浏览器、办公、通讯、开发、设计、AI、虚拟机、娱乐、工具、安全、教育科研等），按需查询门槛并给出适配意见
- **联网检索**：问到未收录的软件，或明确说"联网查 XX 最新要求"时，会联网搜索其系统要求并附上来源链接供核实；搜索引擎/官网可能反爬或不含精确数字，此时会如实提示并给出来源，不臆造配置。断网时自动降级，内置库照常可用

硬件检测通过系统自带命令实现：Windows 用 PowerShell/CIM，Linux 用 `/proc`、`lspci`、`dmidecode`，macOS 用 `system_profiler`、`sysctl`。已处理虚拟显卡过滤、SSD 识别、TPM/安全启动权限兜底等实际问题。

## 五、文件说明

| 文件 | 用途 |
|---|---|
| `电脑配置检测与兼容性助手.exe` | **Windows 64 位独立版**，双击即用，拷走就能跑 |
| `电脑配置检测与兼容性助手_32位.exe` | **Windows 32 位独立版**，32 位系统专用，64 位系统也能运行 |
| `电脑配置检测与兼容性助手.py` | 自包含单文件源码（内嵌界面与数据库），Python 环境通用 |
| `启动_Windows.bat` / `启动_Linux_macOS.sh` | 各平台一键启动脚本 |
| `hardware.py` / `advisor.py` / `qa.py` / `websearch.py` / `updatecheck.py` / `app.py` | 模块化源码（硬件采集 / 评估 / 问答 / 联网检索 / 更新检查 / 服务） |
| `index.html` / `software_db.json` | 界面与软件需求库源文件 |
| `build.py` | 重新生成单文件（改了源码后运行 `python build.py`） |
| `build_exe.bat` | 重新打包 exe（需先 `pip install pyinstaller`） |
| `release/` | **线上发布目录**：落地页 + 供下载的 exe，见「七、线上发布」 |

## 六、线上发布

`release/` 是下载落地页的源目录，已发布为静态站点（分享链接见发布记录）。

| 文件 | 说明 |
|---|---|
| `index.html` | 落地页：功能介绍、两个下载按钮、三步上手、常见问题、二维码 |
| `PcHealthCheck.exe` | 64 位版 exe（ASCII 名保证链接稳定，下载时自动改回中文名） |
| `PcHealthCheck_win32.exe` | 32 位版 exe（兼容 32 位 Win7 及 64 位系统） |
| `PcHealthCheck_macOS.dat` | macOS 封装包（实际是 zip，因平台禁 .zip 用 .dat；下载时保存为 `电脑配置检测与兼容性助手_macOS.zip`） |
| `PcHealthCheck_Linux.dat` | Linux 封装包（同上，保存为 `电脑配置检测与兼容性助手_Linux.zip`） |
| `preview.png` / `qr.png` | 界面预览图 / 公众号二维码 |

**更新线上版本的流程**（改了程序后）：

```bash
python build.py
# 64 位兼容版（tools\py38 为随项目附带的 Python 3.8 打包环境）
tools\py38\python.exe -m PyInstaller --onefile --icon="电脑配置检测与兼容性助手.ico" --name "电脑配置检测与兼容性助手" --clean --noconfirm "电脑配置检测与兼容性助手.py"
copy dist\电脑配置检测与兼容性助手.exe 电脑配置检测与兼容性助手.exe
copy 电脑配置检测与兼容性助手.exe release\PcHealthCheck.exe
# 32 位兼容版
tools\py38-32\python.exe -m PyInstaller --onefile --icon="电脑配置检测与兼容性助手.ico" --name "电脑配置检测与兼容性助手_32位" --clean --noconfirm "电脑配置检测与兼容性助手.py"
copy dist\电脑配置检测与兼容性助手_32位.exe 电脑配置检测与兼容性助手_32位.exe
copy 电脑配置检测与兼容性助手_32位.exe release\PcHealthCheck_win32.exe
```

**必须用 Python 3.8 + PyInstaller 5.13.2 打包**：Python 3.9 起官方放弃 Win7，较新的 python3xx.dll 会调用 Win7 / 早期 Win10 缺失的系统 API（报错 `api-ms-win-core-path-l1-1-0.dll` 或 `PssQuerySnapshot`）。`tools/` 下已备好两个绿色版打包环境与 pip 组件。

然后重新发布 `release/` 目录，线上链接不变、内容被覆盖。

注意事项：
- 站点是纯静态托管，靠 `release/` 里的文件直接分发；**exe 必须手动同步**，否则线上还是旧版本
- 平台会给访问者下发 30 天有效的访问 cookie；**纯直链（不带 sharecode）会 403**。因此落地页的下载脚本会自动从当前地址读取 `sharecode` 并附加到两个 exe 链接上，使下载**不依赖 cookie**、点开即下（`index.html` 底部的 `withCode()` 逻辑）。重新发布后 sharecode 若变化，无需手改链接
- 落地页另有「点了没反应 / 被拦截？」提示区与两个「复制链接」按钮，应对浏览器或内置窗口拦截 exe 的场景：复制后的直链已含 sharecode，粘贴到浏览器地址栏即可下载
- exe 未做代码签名，首次运行会触发 SmartScreen「已保护你的电脑」，落地页 FAQ 里已写明「更多信息 → 仍要运行」的处理方式
- **平台禁止分发 `.zip` 文件（403，whitelist 限制）**：Linux/macOS 封装包在 `release/` 里用 `.dat` 后缀存放（`PcHealthCheck_macOS.dat` / `PcHealthCheck_Linux.dat`），页面下载链接的 `download` 属性把它保存为正确的 `.zip` 名。用户拿到的是合法 zip。更新封装时务必保持 `.dat` 后缀，别改回 `.zip`
- 文件名用 ASCII（如 `PcHealthCheck_*`）：平台对中文文件名的资源同样返回 403；中文名只放在 `download` 属性里给用户看

## 七、稳定性与故障排查

- 首次打开会显示"正在读取硬件信息"，硬件检测约需 10~15 秒属正常现象；程序在后台预读，之后均为秒开
- 前端请求带 30 秒超时与自动重试；若提示"无法连接检测服务"，说明程序进程已退出，请关闭后重新双击 exe
- 端口自动选择 8765~8805 中第一个空闲端口；若全部占用会在目录写入 `启动失败.txt` 说明原因
- 若某个页签显示"读取失败"，点右上角「重新检测」即可重试，失败原因会直接显示，不再是空白
- exe 为完全独立的单文件，不依赖同目录其他文件；同目录的 `.py`/`.json` 仅用于二次开发

## 八、注意事项

- 检测结果仅供参考，软件/系统要求以官方最新说明为准
- 内置软件库的需求是常见版本参考值，可在 `software_db.json` 中增删修改，改完重新 build
- 联网检索结果仅供参考，配置数字由搜索文本自动提取，可能不完整；判断以软件官网为准
- 部分检测项（如显存）在集成显卡上为共享内存，实际性能可能低于标称
- 服务仅监听 `127.0.0.1`，不对外网开放；硬件信息绝不上传，仅联网检索软件要求时访问搜索引擎

## 九、GitHub 发布

本仓库同时通过 GitHub 分发：

| 渠道 | 地址 | 内容 |
|---|---|---|
| 下载落地页（GitHub Pages） | https://ChinaX5.github.io/pc-health-check/ | `docs/` 目录，功能介绍 + 四平台下载按钮 |
| 安装包下载（Releases） | https://github.com/ChinaX5/pc-health-check/releases | Windows 32/64 位 exe、macOS / Linux 双击封装 zip |
| 源码 | 本仓库 | 模块化源码 + 自包含单文件 + 构建脚本 |

下载直链（指向最新 Release 资产，无需带 sharecode）：

- Windows 64 位：https://github.com/ChinaX5/pc-health-check/releases/latest/download/PcHealthCheck.exe
- Windows 32 位：https://github.com/ChinaX5/pc-health-check/releases/latest/download/PcHealthCheck_win32.exe
- macOS：https://github.com/ChinaX5/pc-health-check/releases/latest/download/PcHealthCheck_macOS.zip
- Linux：https://github.com/ChinaX5/pc-health-check/releases/latest/download/PcHealthCheck_Linux.zip

其中 `https://github.com/ChinaX5/pc-health-check/releases/latest/download` 形如 `https://github.com/<用户名>/<仓库名>/releases/latest/download`。

**仓库目录说明**：

- `docs/`：GitHub Pages 落地页源文件（`index.html` + 预览图 + 二维码），由 `tools/make_gh_pages.py` 从 `release/index.html` 生成
- `_gh_release/`：待上传到 Releases 的四个安装包（不入库，仅本地暂存）
- `.gitignore`：排除 `tools/`、`build/`、`dist/`、`release/`、根目录 exe 等构建产物与大文件

**更新流程**：改完源码 → `python build.py` 重新生成单文件 → 重新打包 exe / 封装包 → 把新包放进 `_gh_release/` → `gh release upload <tag> _gh_release/* --clobber` 覆盖资产；落地页无需改动（直链指向 latest 资产，自动跟随新版本）。
