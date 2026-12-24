<p align="center">
  <img src="assets/toolbox.svg" alt="Codex-Toolbox · Local AI, research and everyday automation" width="100%">
</p>

<p align="center">
  <strong>Make useful things run on your own computer.</strong><br>
  用 Codex 构建实用工具，让数据尽量留在本机。
</p>

<p align="center">
  <a href="https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-windows.yml"><img alt="VideoNotes Windows build" src="https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-windows.yml/badge.svg?branch=main"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-20645b?style=flat-square"></a>
  <a href="tools/VideoNotes-Local/"><img alt="Windows x64" src="https://img.shields.io/badge/Windows-x64-195aa6?style=flat-square"></a>
  <a href="tools/VideoNotes-Local/i18n.py"><img alt="Five interface languages" src="https://img.shields.io/badge/interface-5_languages-525487?style=flat-square"></a>
</p>

<p align="center">
  <a href="#tools">Tools 工具</a> &nbsp; · &nbsp;
  <a href="#demo">Try it 体验</a> &nbsp; · &nbsp;
  <a href="#updates">Updates 更新</a> &nbsp; · &nbsp;
  <a href="#feedback">Feedback 反馈</a>
</p>

A growing collection of practical, privacy-focused tools built with Codex — from local AI and video transcription to research and everyday productivity automation.

这是一个长期维护的个人工具集合。每个工具拥有独立的使用说明、测试、版本记录和下载入口。

<a id="tools"></a>
## Tools · 工具箱

### 01 &nbsp; VideoNotes Local

Turn existing subtitles into searchable text and timestamped notes. For recordings without subtitles, prepare Whisper once and transcribe locally. Compare suggested edits with the original, line by line.

从字幕提取文字与时间戳，或用本地 Whisper 识别音轨。需要时，可让 Ollama 生成摘要和校对建议，原稿单独保留。

**[Download installer · 安装版](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.3.0/VideoNotes-Local-0.3.0-Windows-x64-Setup.exe)** &nbsp; / &nbsp; **[Portable ZIP · 便携版](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.3.0/VideoNotes-Local-0.3.0-Windows-x64-Portable.zip)** &nbsp; / &nbsp; [Project guide · 使用说明](tools/VideoNotes-Local/) &nbsp; / &nbsp; [Release & checksums](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.3.0)

| Platform 平台 | Built with 开发语言 | Interface 界面 | Speech 语音 | AI notes 总结 |
| :--- | :--- | :--- | :--- | :--- |
| Windows x64 | Python · Tk | 简体中文 · 繁體中文 · English · 日本語 · 한국어 | Auto + 20 languages | 9 language options |

| Choose a task · 使用场景 | Preparation · 准备工作 | Output · 结果 |
| :--- | :--- | :--- |
| Read existing subtitles · 已有字幕 | Works offline immediately · 开箱离线使用 | TXT, JSON, timed SRT and Markdown excerpts |
| Transcribe audio · 识别音轨 | Download speech components and a model once · 一次准备 | Transcript and optional word timestamps |
| Review and summarize · 校对总结 | Local Ollama and a downloaded model · 需本地模型 | Corrections, review log and Markdown notes |
| Import a URL · 视频链接 | Explicit permission and a supported site · 每次授权 | Available captions or audio |

<a id="demo"></a>
## Try it offline · 离线体验

1. Run the **Setup EXE** or fully extract the **Portable ZIP** and open `VideoNotes.exe`. 两个版本均自带运行环境。
2. Open the bundled [demo.srt](tools/VideoNotes-Local/demo.srt) and pick an output folder. 选择示例字幕和输出目录。
3. Keep **Extractive notes / 规则摘录**, press **Start / 开始处理**, then **Open results / 打开结果**. No model or account is needed.

**Actual excerpts from `notes.md`** &nbsp; · &nbsp; 示例字幕生成的原文摘录

```text
[00:00:00] 本示例用于离线测试字幕解析。学习新工具时，应首先了解任务需求。
[00:00:05] 第二步，选择一个小项目验证方法，并保留结果。
[00:00:12] 最后检查失败原因，调整下一次的学习计划。
```

> [!NOTE]
> The Windows files are unsigned. Verify their SHA-256 hashes on the [release page](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.3.0). AI suggestions can be wrong. Keep the original for comparison.<br>
> 软件未签名，请核对校验值。模型输出可能出错，请保留原文并核对音频。

<a id="updates"></a>
## Updates & roadmap · 更新与计划

**[VideoNotes Local 0.3.0](tools/VideoNotes-Local/CHANGELOG.md)** — Multilingual Windows desktop app, subtitle export, optional local speech recognition and reviewable corrections. 首个工具，支持字幕导出与可选的本地语音识别和校对。

Planned work · 待开发

- [ ] Improve multilingual diagnostics and keyboard navigation. 完善多语言错误提示和键盘操作。
- [ ] Add more subtitle-format test cases. 扩展字幕兼容性测试。
- [ ] Explore a research workflow tool based on user feedback. 根据反馈选择下一个科研效率工具。

<a id="feedback"></a>
## Feedback & contributions · 反馈与贡献

[Report a bug or request a feature](https://github.com/xxhuang50-afk/Codex-Toolbox/issues/new/choose) · [Contributing](CONTRIBUTING.md) · [Adding and releasing a tool](docs/MAINTAINING.md) · [Privacy and security](SECURITY.md)

Please reproduce issues with sample data. Never post recordings, private links, credentials or unredacted logs. 提交问题时请使用公开示例，移除个人路径、账号和隐私信息。

[MIT](LICENSE) for original code. [Third-party notices](tools/VideoNotes-Local/THIRD_PARTY.md) apply to dependencies. This is an independent personal project.
