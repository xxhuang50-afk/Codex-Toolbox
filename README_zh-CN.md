> **DEV21 科研绘图 · PeakLab 2.7.2**　[下载 Mac 版 ZIP · Apple Silicon](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/560a873f8d0d65727ac296972cdeaf8dac42a990/PeakLab-2.7.2-AppleSilicon.zip)　·　[SHA-256](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/downloads/peaklab-2.7.2-arm64/SHA256SUMS.txt)　·　[Mac / Windows 安装与教程](tools/PeakLab/PLOT-DEV21.md)

<img src="assets/toolbox.svg" width="100%" alt="Codex Toolbox · Small Tools. Big Productivity.">

<div align="center">

**一个持续更新的个人开源效率工具箱，专注于科研、学习、知识管理、自动化与本地 AI 工具。**

[![Stars](https://img.shields.io/github/stars/xxhuang50-afk/Codex-Toolbox?style=flat-square&color=126963)](https://github.com/xxhuang50-afk/Codex-Toolbox/stargazers)
[![MIT](https://img.shields.io/github/license/xxhuang50-afk/Codex-Toolbox?style=flat-square&color=275c91)](LICENSE)
[![Release](https://img.shields.io/github/v/release/xxhuang50-afk/Codex-Toolbox?style=flat-square&color=445787)](https://github.com/xxhuang50-afk/Codex-Toolbox/releases)
[![Windows](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-windows.yml/badge.svg?branch=main)](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-windows.yml)
[![Apple Silicon](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-macos-arm64.yml/badge.svg?branch=main)](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-macos-arm64.yml)

[English](README.md) · [简体中文](README_zh-CN.md) · [下载](#downloads) · [更新日志](CHANGELOG.md) · [反馈](https://github.com/xxhuang50-afk/Codex-Toolbox/issues/new/choose)

</div>

## 工具目录

| 分类 | 工具 | 功能 |
| --- | --- | --- |
| 材料科学 | **[PeakLab](tools/PeakLab/)** | 分析 XRD、XRR、摇摆曲线与 NMR，处理 Excel、图片和实验表格，导出对齐的多联图。 |
| 学习与知识管理 | **[VideoNotes Local](tools/VideoNotes-Local/)** | 从视频中定位片段、导出字幕并整理笔记。 |
| 本地 AI | [VideoNotes Local · Ollama](tools/VideoNotes-Local/#ai) | 逐条复核原稿与 AI 校对建议，生成本地摘要。 |

<a id="downloads"></a>
## PeakLab · 材料科学工作台

拖进 CSV 即可预览。切换对数轴、扣背景、拟合 XRD 双峰或批量叠图，保存可编辑工程和高分辨率图件。

**DEV21 科研绘图 · PeakLab 2.7.2**　[下载 Mac 版 ZIP · Apple Silicon](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/560a873f8d0d65727ac296972cdeaf8dac42a990/PeakLab-2.7.2-AppleSilicon.zip)　·　[SHA-256](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/downloads/peaklab-2.7.2-arm64/SHA256SUMS.txt)　·　[Mac / Windows 安装与教程](tools/PeakLab/PLOT-DEV21.md)

![PeakLab · DEV21 · Synthetic XRD](tools/PeakLab/docs/plot-dev21.png)

### 历史版本 · 2.0.0

| 平台 | 安装包 | 便携版 | 校验文件 |
| --- | --- | --- | --- |
| Windows · x64 | [EXE](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_Setup_Windows_x64.exe) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_Windows_x64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_SHA256_Windows_x64.txt) |
| macOS · Apple Silicon | [DMG](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_macOS_arm64.dmg) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_macOS_arm64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_SHA256_macOS_arm64.txt) |

Windows 运行安装程序，或完整解压便携包后双击 `PeakLab.exe`。Apple Silicon Mac 打开 DMG 并把应用拖入「应用程序」。无需单独安装 Python。工作台会在默认浏览器中打开，请保留控制窗口。

Windows 版未签名，Mac 版使用临时签名且未经 Apple 公证。

[PeakLab 2.0.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/peaklab-v2.0.0) · [快速上手](tools/PeakLab/) · [桌面构建](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/peaklab.yml) · [方法与参考文献](tools/PeakLab/peaklab/static/guide.html)

将 Excel、CSV 或谱图拖入工作台，选择数据列，预览去噪前后的差异，导出带标注的 PDF、SVG 或高分辨率 PNG。点击「导入」即可体验模拟数据。

![PeakLab 2.0 · 四联图及绘图设置](tools/PeakLab/docs/studio.png)

## 下载 VideoNotes Local

| 平台 | 安装包 | 便携版 | SHA-256 |
| --- | --- | --- | --- |
| Windows · x64 | [EXE](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_Setup_Windows_x64.exe) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_Windows_x64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/SHA256SUMS_Windows_x64.txt) |
| macOS · Apple Silicon | [DMG](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_macOS_arm64.dmg) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_macOS_arm64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/SHA256SUMS_macOS_arm64.txt) |

[VideoNotes Local 0.4.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.4.0) · [Windows 0.3.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.3.0)

面向 M1–M5 系列。Mac 版采用原生 ARM64 CPU 推理。已在 macOS 26 上验证该发布提交，未逐一实测所有芯片。

### 从字幕到笔记

1. **安装** — Windows 运行 EXE 或完整解压 ZIP。Mac 打开 DMG 将应用拖入「应用程序」，也可解压 ZIP。
2. **导入** — 选择随附的示例字幕或本地录音，指定私密输出目录。
3. **复核** — 选择规则摘录并开始处理，打开结果查看 TXT、SRT、JSON 和 Markdown。

![VideoNotes Local 0.4.0 · Windows](assets/videonotes-windows.png)
*Windows 候选版实拍 · 示例字幕有 3 条，末条结束于 18 秒。*

## 语言与隐私

五种界面 · 简体中文 / 繁體中文 / English / 日本語 / 한국어

语音支持自动检测及 20 种语言，AI 笔记提供 9 种语言选项。部分技术日志仍为中英文。

已有字幕无需账号、模型或 API 密钥即可离线处理。语音识别首次需准备组件及 Whisper 模型。视频链接每次单独授权。请将逐字稿保存在私密目录，分享前清理日志。

## 常见问题

**必须安装 Ollama 吗？**
只有 AI 总结和纠错需要本地 Ollama，规则摘录直接引用原文。请对照音频核查修改建议。

**为何系统显示警告？**
Windows 包未签名。Mac 使用临时签名，未经 Apple 公证。请核对校验值并保留系统防护。

## 路线图与社区

- [ ] 进一步翻译日志并改善键盘导航。
- [ ] 探索批量处理及科研文献整理工具。

[问题与建议](https://github.com/xxhuang50-afk/Codex-Toolbox/issues/new/choose) · [贡献指南](CONTRIBUTING.md) · [新增工具](docs/MAINTAINING.md) · [安全](SECURITY.md) · [MIT](LICENSE)
