<img src="assets/toolbox.svg" width="100%" alt="Codex Toolbox · Small Tools. Big Productivity.">

<div align="center">

**在本机分析材料实验数据，或把录音、视频和字幕整理成研究笔记。**

[![Stars](https://img.shields.io/github/stars/xxhuang50-afk/Codex-Toolbox?style=flat-square&color=126963)](https://github.com/xxhuang50-afk/Codex-Toolbox/stargazers)
[![MIT](https://img.shields.io/github/license/xxhuang50-afk/Codex-Toolbox?style=flat-square&color=275c91)](LICENSE)
[![Release](https://img.shields.io/github/v/release/xxhuang50-afk/Codex-Toolbox?style=flat-square&color=445787)](https://github.com/xxhuang50-afk/Codex-Toolbox/releases)
[![VideoNotes Windows](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-windows.yml/badge.svg?branch=main)](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-windows.yml)
[![VideoNotes Apple Silicon](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-macos-arm64.yml/badge.svg?branch=main)](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-macos-arm64.yml)
[![PeakLab](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/peaklab.yml/badge.svg?branch=main)](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/peaklab.yml)

[English](README.md) · [简体中文](README_zh-CN.md) · [下载](#downloads) · [更新日志](CHANGELOG.md) · [反馈](https://github.com/xxhuang50-afk/Codex-Toolbox/issues/new/choose)

</div>

## 工具目录

**[PeakLab](#peaklab)** 用于材料科学分析和绘图，**[VideoNotes Local](#videonotes)** 用于转录和笔记。两款工具均提供 Windows x64 和 Apple Silicon 安装包及便携版。

| 分类 | 任务 | 准备工作 |
| --- | --- | --- |
| 材料科学 | [用 PeakLab 分析 XRD、XRR、摇摆曲线和 NMR，导出多联图](tools/PeakLab/) | 内置示例，也可导入实验表格、Excel 或谱图。桌面版已包含 Python。 |
| 字幕与知识管理 | [导出逐字稿、按时间定位、摘录原文](tools/VideoNotes-Local/#example) | 直接使用示例或 SRT、VTT、JSON、JSON3、TXT，无需联网 |
| 音视频转录 | [在本机用 Whisper 识别音轨](tools/VideoNotes-Local/#speech) | 首次准备语音组件和模型，或拷入可信的完整离线目录 |
| 本地 AI | [校对建议和摘要](tools/VideoNotes-Local/#ai) | 可选功能，需要另行安装 Ollama 并下载本地模型 |

公开下载为 **PeakLab 2.0.0** 和 **VideoNotes Local 0.4.0**。VideoNotes [源码版本](tools/VideoNotes-Local/VERSION) 的变更见[更新记录](tools/VideoNotes-Local/CHANGELOG.md)。[审计与验证范围](docs/AUDIT.md) · [维护与发布](docs/MAINTAINING.md)

<a id="downloads"></a>
<a id="peaklab"></a>
## PeakLab · 材料科学工作台

| 平台 | 安装包 | 便携版 | 校验文件 |
| --- | --- | --- | --- |
| Windows · x64 | [EXE](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_Setup_Windows_x64.exe) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_Windows_x64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_SHA256_Windows_x64.txt) |
| macOS · Apple Silicon | [DMG](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_macOS_arm64.dmg) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_macOS_arm64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_SHA256_macOS_arm64.txt) |

Windows 运行安装程序，或完整解压便携包后双击 `PeakLab.exe`。Apple Silicon Mac 打开 DMG 并把应用拖入「应用程序」。无需单独安装 Python。工作台会在默认浏览器中打开，请保留控制窗口。

运行前请按[校验说明](tools/PeakLab/desktop/README.md)核对同平台的 SHA-256 清单。Windows 版未签名，Mac 版使用临时签名且未经 Apple 公证。

[PeakLab 2.0.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/peaklab-v2.0.0) · [快速上手](tools/PeakLab/) · [桌面构建](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/peaklab.yml) · [方法与参考文献](tools/PeakLab/peaklab/static/guide.html)

将 Excel、CSV 或谱图拖入工作台，选择数据列，预览去噪前后的差异，导出带标注的 PDF、SVG 或高分辨率 PNG。点击「导入」即可体验模拟数据。

![PeakLab 2.0 · 四联图及绘图设置](tools/PeakLab/docs/studio.png)

<a id="videonotes"></a>
## 下载 VideoNotes Local

| 平台 | 安装包 | 便携版 | SHA-256 |
| --- | --- | --- | --- |
| Windows · x64 | [EXE](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_Setup_Windows_x64.exe) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_Windows_x64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/SHA256SUMS_Windows_x64.txt) |
| macOS · Apple Silicon | [DMG](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_macOS_arm64.dmg) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_macOS_arm64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/SHA256SUMS_macOS_arm64.txt) |

[VideoNotes Local 0.4.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.4.0) · [Windows 0.3.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.3.0)

[Windows 安装和源码运行](tools/VideoNotes-Local/Windows/) · [macOS 安装和源码运行](tools/VideoNotes-Local/macOS/)

下载与系统匹配的一个安装包或便携包，再下载同一行的校验清单。安装前，在下载目录计算所选文件的 SHA-256，与清单中同名文件逐字符核对。以下示例使用安装包，选择 ZIP 时替换文件名。摘要不一致时不要运行。

- Windows PowerShell 运行 `Get-FileHash -Algorithm SHA256 .\VideoNotes_Setup_Windows_x64.exe`。
- macOS 终端运行 `shasum -a 256 VideoNotes_macOS_arm64.dmg`。要求 Apple Silicon，语音组件的 wheel 至少要求 macOS 14。0.4.0 的发布提交在 macOS 26 上测试过，其他系统版本及各款芯片尚未逐一验证。

### 从字幕到笔记

1. **安装** — Windows 运行 EXE 或完整解压 ZIP。Mac 打开 DMG 将应用拖入「应用程序」，也可解压 ZIP。
2. **导入** — 选择随附的示例字幕或本地录音，指定私密输出目录。
3. **复核** — 选择规则摘录并开始处理，打开结果查看 TXT、SRT、JSON 和 Markdown。

![VideoNotes Local 0.4.0 · Windows](assets/videonotes-windows.png)
*Windows 0.4.0 实拍 · 示例字幕有 3 条，末条结束于 18 秒。*

### VideoNotes 的语言与隐私

五种界面 · 简体中文 / 繁體中文 / English / 日本語 / 한국어

语音支持自动检测及 20 种语言，AI 笔记提供 9 种语言选项。部分技术日志仍为中英文。

已有字幕无需账号、模型或 API 密钥即可离线处理。语音识别首次需准备组件及 Whisper 模型。视频链接每次单独授权。请将逐字稿保存在私密目录，分享前清理日志。

### VideoNotes 常见问题

**必须安装 Ollama 吗？**
只有 AI 总结和纠错需要本地 Ollama，规则摘录直接引用原文。请对照音频核查修改建议。

**为何系统显示警告？**
Windows 包未签名。Mac 使用临时签名，未经 Apple 公证。请核对校验值并保留系统防护。

## 路线图与社区

- [ ] 进一步翻译日志并改善键盘导航。
- [ ] 探索批量处理及科研文献整理工具。

[问题与建议](https://github.com/xxhuang50-afk/Codex-Toolbox/issues/new/choose) · [贡献指南](CONTRIBUTING.md) · [新增工具](docs/MAINTAINING.md) · [安全](SECURITY.md) · [MIT](LICENSE)
