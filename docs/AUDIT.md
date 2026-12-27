# Toolbox 审计记录 · PeakLab 与 VideoNotes Local

本次分两阶段核对。VideoNotes 修复开始时仓库只有一个项目。随后主分支加入 PeakLab，已按 [c4e8fe2](https://github.com/xxhuang50-afk/Codex-Toolbox/commit/c4e8fe2a666d3edb6ba9e5ef23014fd97cb71b42) 更新目录和测试。此时主分支有 134 个跟踪文件，历史中 154 个不同文件对象，最大 251,789 字节。两款工具独立管理版本。本 PR 的最新构建状态和日志见[检查页](https://github.com/xxhuang50-afk/Codex-Toolbox/pull/1/checks)。

## PeakLab 2.0.0 与双项目目录

- 首次保留两个项目的下载链接后，原检查因 12 个链接超过固定的 6 个而失败。现按项目分别核对中英文首页与各自发布说明，新增 Python、Windows 和 Mac 版本一致性检查。当前仓库测试 18 项，VideoNotes 两套源码合计 84 次，PeakLab 37 项，共 139 次。
- 在隔离的 Linux x86_64、CPython 3.12.14 环境按桌面锁文件和 SHA-256 安装，`pip check` 通过。37 项测试通过。运行源码桌面自测，验证回环服务、Excel、图片、硅晶格、PCA、SVG/PDF/PNG 导出及退出。CLI 用模拟 XRD 文件批量导出到含中文和空格的路径，ZIP 完整性检查通过。未在 Linux 启动原生控制窗口。
- Ruff E4/E7/E9/F 发现两个含糊的单字母名、一个赋给变量的 lambda 和两个未使用的测试导入，已清理并复测。六个工作流通过 actionlint。Starlette 提示其测试客户端未来将停用当前 httpx 适配，升级前需复测。
- 查阅 53 个锁定版本的 PyPI 记录。Pillow 13.0.0 有一条未撤回的 [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)，检查时未列修复版。未发现项目直接调用公告涉及的 ImageMath 接口，未排除间接使用。仅处理可信输入，跟进上游修复并重新锁定和测试。不能据此认定全部依赖安全。
- 核对 [PeakLab 2.0.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/peaklab-v2.0.0) 已有的八个附件，GitHub 摘要、三份清单、三个 ZIP 的 CRC 和发布源码与主分支下的项目文件均一致。未运行下载的历史二进制。其原有主分支发布作业具有写权限，本 PR 不触发。未验证实际科研数据、全部文档格式、所有系统版本或可选 Ollama 服务。

## VideoNotes Local 0.4.1 候选版

初始审计基线为 [main 的 91980a8](https://github.com/xxhuang50-afk/Codex-Toolbox/commit/91980a828fc15f06699849bd16286e5e60a563fd)。基线有 72 个跟踪文件、一个独立工具和两套平台源码。Ollama 是可选集成。当时 VideoNotes 的公开标签为 0.3.0 与 0.4.0。复核对象包括入口、引擎、语言表、语音下载器、测试、依赖、打包配置、许可文本、文档及工作流。

**Scope.** Linux source tests include offline Whisper inference. GitHub Actions verified Windows x64 and Apple Silicon packages at [2f04025](https://github.com/xxhuang50-afk/Codex-Toolbox/commit/2f0402524516e1438bff28763f07c1479c72f6b0). Packaged speech inference still needs a full run on both targets. The 0.4.1 artifacts are candidates only. No new release was published.

### 发现和处理

| 优先级 | 复现或证据 | 候选版处理 |
| --- | --- | --- |
| 高 | 空 SRT 条目会把下一条序号当作文本。比较式 `3 < 5 and 6 > 4` 被导出为 `3 4`。VTT 注释中的时间行会产生假字幕 | 先拆分字幕块，跳过空条目及注释，只清理字幕标记与行内时间戳。保留毫秒、重复语句和比较式 |
| 高 | 在调用前已取消，获授权链接仍进入下载函数。模拟下载器把完整 URL 回显到日志、错误或标题 | 在创建结果目录前检查取消状态，遮盖诊断和标题中的完整 HTTP(S) URL。已在执行的外部调用仍可能等到返回或超时 |
| 高 | macOS 的构建依赖缺少哈希且间接版本会漂移。旧版便携包内 Mac 的 CFBundleShortVersionString 为 0.0.0，Windows 主程序无版本资源 | 锁定 Mac 构建环境，统一使用 VERSION，检查原生版本、标签、六个附件及 ZIP 内嵌版本。原生包验证结果见下表 |
| 中 | JSON 结构错误会抛出内部异常。损坏的外挂字幕会阻止强制语音识别。无音轨视频先加载整个模型 | 统一结构错误提示，强制模式记录并跳过不可读字幕，先检查音轨再加载权重。减少整段波形转换时的临时副本 |
| 中 | 单行万字 TXT 能绕过摘要分块大小。Mac 小幅滚轮事件经整除后变为零 | 限制每个摘要输入块的字符数，保留完整内容。Mac 使用原生滚动增量，触控板手感待实机确认 |
| 中 | 历史中先加入再删除的文件在最终差异中不可见。原 Mac 工作流每次下载整个模型，Windows 没有对等的打包语音测试 | 提供可选提交钩子和历史对象检查。普通 PR 运行免模型测试，标签及手动完整模式对两套包验证语音 |
| 中 | Linux 导入 ONNX Runtime 时提示设备标识无法持久化 | 在创建语音检测会话前调用关闭遥测事件的接口。导入阶段行为和原生网络流量没有独立验证 |

### 初始阶段已执行的验证

测试环境为 Linux x86_64，CPython 3.13.5，Git 2.56.1，FFmpeg 7.1.5。按[维护流程](MAINTAINING.md)可复跑测试。共享用例对两套源码分别执行，以下数字是执行次数。

| 范围 | 结果 |
| --- | --- |
| 原始基线 | Windows 树 27 项和 macOS 树 31 项均通过。新增的 10 个处理流程回归用例在两套原始实现都能触发错误或断言失败 |
| 候选版单测 | 仓库 17 项，Windows 树 27 + 13 项，macOS 树 31 + 13 项，共 101 次通过。附件校验使用合成包，下载失败和 Ollama 异常使用替身 |
| Tk 界面和真实语音 | 两套 app.py 在隔离的 Linux X 显示上执行自测。五种语言、OpenCC、yt-dlp 初始化及 TXT、SRT、JSON、笔记导出通过。示例共 3 条，末尾 18 秒。按仓库 SHA-256 核对公开测试语音及 Whisper small，两个 CPU 自测各产生 22 个逐词时间记录 |
| 媒体边界 | 两套源码都处理了中文及空格路径的语音 MP4、静音 MP4、无音轨 MP4、内嵌 SRT 的 MKV。语音 MP4 命中预期短语，静音无有效文本，无音轨报错明确，内嵌字幕与示例一致 |
| 依赖 | 对两平台分别下载 CPython 3.13 的核心、语音及构建 wheel，核对哈希。按冻结程序的加载路径分别解包并复查各 24 个语音 wheel。未在 Linux 加载异平台动态库。Linux 运行测试使用对应 Linux wheel，传递依赖可与原生锁不同 |
| 公告和敏感文件 | 查询 33 个不同的锁定包版本，PyPI 当时没有返回未撤回的漏洞公告。基线历史的常见私钥和令牌模式检查未命中。这些检查无法排除未知问题、原生库风险或其他格式的密钥 |
| 仓库和发布附件 | git fsck 通过。基线所有本地引用中有 87 个不同 blob，最大 58,441 字节。实际下载 0.4.0 六个附件，四个安装或便携文件均与清单匹配，两个 ZIP 的 CRC 通过。只检查现有包，未执行其二进制文件 |
| 静态检查 | actionlint 1.7.12、ShellCheck 0.12.0、PowerShell 7.7.1 解析器、Ruff 0.17.8 的 E4/E7/E9/F/B 规则通过。Windows 版本结构可用 PyInstaller 序列化和回读，Linux 测试未调用 Windows API |

### GitHub Actions 原生验收

[草稿 PR #1](https://github.com/xxhuang50-afk/Codex-Toolbox/pull/1) 的三项检查均已在代码提交 `2f04025` 上通过。以下结果与上方 Linux 源码验证分开记录。

| 工作流 | 已验证内容 |
| --- | --- |
| [Toolbox checks](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52084836254) | 提交范围大文件检查、仓库测试、ShellCheck、双平台离线单测 |
| [Windows x64](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52084836215) | windows-2025、CPython 3.13.17、依赖安装与导入、40 次单测、Inno Setup、便携版与安装版界面导出、卸载及三文件产物上传 |
| [macOS ARM64](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52084836222) | macos-26、原生 ARM64 CPython 3.13.17、依赖安装与导入、44 次单测、临时签名验证、挂载 DMG 与解压 ZIP 的应用自测及三文件产物上传 |

独立下载上述两份 Actions 归档，各自的 SHA-256 与 GitHub 记录一致。将六个候选附件放在同一目录，运行 `verify_release.py` 并用 `sha256sum` 复核，两份清单的四个文件摘要均匹配。两个便携包的语音锁文件与源码一致。读取 Windows PE 头和版本资源确认 x64、0.4.1.0，读取 Mac Mach-O 头及 Info.plist 确认 arm64、两个版本字段均为 0.4.1。Actions 临时产物保留 14 天，没有上传到 Releases。

文档提交 `4664d95` 的[仓库检查](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52085297469)、[Windows](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52085297383) 和 [macOS](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52085297355) 也已通过。Mac 第一次因托管机器容量不足未能启动，重试成功。再次下载并核对两套归档的摘要、六个文件、架构、版本和语音锁文件。

### 发布前仍需验证

- 普通 PR 构建未下载模型。发布前需按[维护流程](MAINTAINING.md)在两台原生 runner 上启用 speech 选项，用打包后的应用执行真实 Whisper 语音验收。Linux 下的成功推理无法覆盖打包后的动态库加载。
- 干净用户设备上的首次下载、系统信任提示与触控板行为仍需人工确认。Windows 未进行代码签名，Mac 只使用临时签名，未进行 Apple 公证。
- 未用真实第三方视频站点、Ollama 服务、CUDA 或每一种语种做质量评测。未测长视频内存峰值、全部芯片、全系统断网或所有 OS 版本。语音仍需将解码波形放入内存。
- 平台源码刻意分开，存在后续漂移风险。修改共同逻辑时同步运行共用回归，并复核跨平台差异。第三方许可说明已检查是否存在，重新分发仍须核对具体版本的授权条件。
