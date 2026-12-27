# VideoNotes Local

**Turn recordings into searchable notes on your own computer.**

在本机提取字幕、转录音轨并整理笔记。

[Windows x64](Windows/) · [macOS ARM64](macOS/) · [Changelog](CHANGELOG.md) · [Releases](https://github.com/xxhuang50-afk/Codex-Toolbox/releases)

**Published downloads · 已发布下载** — 0.4.0. Check [VERSION](VERSION) for the development tree. See [audit results](../../docs/AUDIT.md) for the distinction between native and source tests.

| Platform | Installer | Portable | SHA-256 |
| --- | --- | --- | --- |
| Windows · x64 | [EXE](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_Setup_Windows_x64.exe) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_Windows_x64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/SHA256SUMS_Windows_x64.txt) |
| macOS · Apple Silicon | [DMG](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_macOS_arm64.dmg) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_macOS_arm64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/SHA256SUMS_macOS_arm64.txt) |

[VideoNotes Local 0.4.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.4.0) · [Windows 0.3.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.3.0)

Use the [Windows guide](Windows/README.md) or [Apple Silicon guide](macOS/README.md) for installation, checksum verification and Python development. Both desktop packages include the interpreter. A source checkout must retain this directory, including VERSION, the platform folder and shared tests.

安装程序和便携版都自带 Python。使用源码时请保留本项目完整目录，避免单独复制平台文件夹。Mac 的语音组件要求 macOS 14 或更新版本，原生验证环境为 macOS 26。

![Windows desktop running the sample](../../assets/videonotes-windows.png)

<a id="example"></a>
## Try the example · 体验示例

Select `demo.srt`, choose a private output folder, leave **Extractive notes** selected and press **Start**. Open the results to see three cues with start times of 0, 5 and 12 seconds. The last cue ends at 18 seconds. Text without timing produces no SRT.

选择示例字幕，保持规则摘录，点击开始。查看 `transcript.txt`、`transcript.json`、`transcript.srt` 和 `notes.md`。每次创建独立结果目录。媒体旁有同名外挂字幕时优先读取，强制识别可另存音轨转录稿。

<a id="speech"></a>
## Local speech · 本地识别

Choose **Prepare speech** once to fetch the pinned PyPI packages and Whisper small. Choose the same writable folder later. The speech wheels and weights are separate from the application. Allow about 600 MB of downloads plus space for unpacking. Move a prepared folder only between machines with matching systems and architectures. The Mac default is `~/Library/Application Support/VideoNotes Local/models/whisper-small`. Keep `.videonotes` with the model.

五种界面包括简体中文、繁體中文、English、日本語、한국어。识别支持自动检测及 20 种语言。普通话简繁使用相同的 zh 识别码，OpenCC 转换结果单独保存。技术日志可能仍为中文或英文。

<a id="ai"></a>
## AI and privacy · 纠错与隐私

Optional summaries and corrections use a downloaded Ollama model on `127.0.0.1:11434`. Choose one of nine AI note languages. Review `corrected.*` and `correction_review.json` against the original. If the model fails, the transcript remains available. No GPT key is needed. Fetching a URL requires consent. Avoid private URLs and sensitive clipboard content.

规则摘录无需联网。AI 纠错和摘要需另行安装 Ollama 与本地模型，不能替代听音核实。原稿、校对稿和简繁转换稿分别保存。请勿上传含隐私的结果目录。

## Troubleshooting · 排查问题

| Symptom · 现象 | Next step · 处理方式 |
| --- | --- |
| No audio stream · 没有音轨 | Check the recording has an audio track. For a silent presentation, select a subtitle file directly. 检查音轨，或直接导入字幕。 |
| Speech preparation fails · 准备失败 | Confirm free space and write access. Keep custom models separate. Retry into a fresh folder if a digest fails. 检查空间和权限，保留原模型，改用新的空目录重试。 |
| No timed exports · 没有时间轴 | Plain text has no timing. Import timed captions or transcribe audio. 纯文本无时间戳，请选择带时间轴的字幕或识别音轨。 |
| Local AI fails · AI 不可用 | Check `ollama list` for the exact local name. Read the original transcript or extractive notes. 核对模型名称，原稿与摘录可独立使用。 |

[Windows notices](Windows/THIRD_PARTY.md) · [Mac notices](macOS/THIRD_PARTY.md) · [Report a problem](https://github.com/xxhuang50-afk/Codex-Toolbox/issues/new/choose)
