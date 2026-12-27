# VideoNotes Local · Windows x64

**From subtitles to searchable notes on Windows.** &nbsp; 本地字幕整理、语音转录与笔记提炼

[Windows downloads](https://github.com/xxhuang50-afk/Codex-Toolbox/releases) · [Changelog](CHANGELOG.md) · [Licenses](THIRD_PARTY.md) · [Report an issue](https://github.com/xxhuang50-afk/Codex-Toolbox/issues/new/choose)

## Get started · 快速开始

| Windows x64 | How to run · 使用方式 |
| --- | --- |
| [Setup EXE](https://github.com/xxhuang50-afk/Codex-Toolbox/releases) | Install for your Windows user. Select a writable folder. 可自选安装目录，无需管理员权限。 |
| [Portable ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases) | Extract the **whole** archive. Run `VideoNotes.exe` next to `_internal`. 完整解压后运行，保留同目录文件。 |

See the [verified downloads table](../README.md) for the current published filenames. Both packages include the Python runtime. These builds are unsigned. Compare `Get-FileHash -Algorithm SHA256 .\VideoNotes_Windows_x64_Portable.zip` with [SHA256SUMS_Windows_x64.txt](https://github.com/xxhuang50-afk/Codex-Toolbox/releases). For the installer, substitute its filename. Keep Windows protection enabled.

两个版本均自带运行环境，未进行代码签名。请从本项目发布页下载，用 PowerShell 计算对应文件的 SHA-256 并核对校验清单。

### A first run without a network connection · 无需联网的首次体验

1. Open VideoNotes and pick **English** in the first menu, or keep **简体中文**. Choose **Browse / 选择文件** and open the bundled [demo.srt](demo.srt).
2. Pick a private output folder. Leave URL access, forced speech recognition and AI correction unchecked. Choose **Extractive notes / 规则摘录**.
3. Click **Start / 开始处理** and **Open results / 打开结果**. Expect three cues ending at `00:00:18,000`. The original file stays in place.

可直接选择安装目录中的示例字幕，指定输出目录，保留默认规则摘录，点击「开始处理」后打开结果。每次运行创建独立的 `Notes_…` 目录。字幕模式无需账号、密钥、模型或 Python 安装。

| Files | What they contain · 输出内容 |
| --- | --- |
| `transcript.txt` · `transcript.json` · `transcript.srt` | Original text, cue data and timed subtitles. Plain TXT input has no timing and produces no SRT. 纯文本没有时间信息。 |
| `platform_subtitles.*` · `words.json` | Existing subtitles, plus optional word timings from speech recognition. 原有字幕与可选逐词时间。 |
| `normalized.*` · `corrected.*` | Separate copies for script conversion and AI suggestions. 简繁转换与纠错结果单独保存。 |
| `correction_review.json` · `correction_review.md` | JSON includes accepted and rejected proposals. Markdown shows accepted edits. 复核建议时请保留原稿。 |
| `notes.md` · `GPT_prompt.txt` · `source.txt` | Notes, an optional prompt for manual use and source information. Copying the prompt can expose the transcript through the clipboard. 复制提示词会将文字放入剪贴板。 |

### Local speech · 本地识别

- For media with matching `.srt`, `.vtt`, `.json3` or supported `.json` beside it, VideoNotes tries the existing text first. It can also try the first embedded text track if an external FFmpeg is on PATH. Embedded or image-based captions are not guaranteed.
- For audio, choose a trusted writable **Whisper model folder**, then **Prepare speech**. With your confirmation the app gets SHA-256-pinned Windows wheels from PyPI (about 96 MB), plus multilingual Whisper small (about 486 MB) from Hugging Face if needed. Allow extra disk space for unpacking. Keep the hidden `.videonotes` folder and model files together. Select the same folder on later launches.
- Existing local Faster Whisper folders containing `model.bin`, `config.json` and `tokenizer.json` can be reused. For offline transfer between your own computers prepare the folder once and copy it in full. Choose **CPU** first. CUDA requires compatible separately installed NVIDIA components. Long media needs RAM for decoded audio.
- Use **Transcribe audio even when subtitles exist** to compare the speech transcript with the original subtitles. Choose **Word timestamps JSON** for word-level speech timing.

同名外挂字幕优先。需要识别音轨时，先选可信且可写的模型目录，点击「准备语音识别」。确认后从 PyPI 获取组件，缺少模型时从 Hugging Face 下载。已有完整模型可复用。之后指定同一目录即可离线识别，换机时连同隐藏的 `.videonotes` 一起复制。默认使用 CPU。

### Notes and correction · 笔记与纠错

Extractive notes quote representative lines in their original language. For AI notes or subtitle corrections, install [Ollama](https://ollama.com/) separately, download a **local** model such as `ollama pull qwen3:1.7b`, start Ollama and enter that exact model name. The app uses the loopback API on `127.0.0.1:11434`. Prefer a local-only Ollama configuration. Model behavior and accuracy vary. Always compare suggested edits with the audio before relying on names, figures or claims. A failed correction leaves a diagnostic. Failed AI notes fall back to extracts.

规则摘录保留原文，不做翻译。若使用本地 AI，请自行安装 Ollama 并准备本地模型，在软件中填写对应名称。纠错属于模型建议，不能证明音频内容。模型不可用时，原稿仍保留，总结会回退为摘录。

**Privacy.** Local subtitle processing needs no network. Public video links use yt-dlp only with per-run permission. Use links you have permission to access. Some sites require external tools or reject downloads. Downloaded material stays in the result folder. Keep links, inputs, outputs, models and logs private.

**隐私。** 视频链接仅在本次授权后获取，部分站点可能不可用。不要输入含有登录信息或私密参数的链接。下载内容、结果目录及日志可能含敏感信息。

### Languages · 语言

- **Interface** — 简体中文 · 繁體中文 · English · 日本語 · 한국어. Technical logs and errors may use Chinese or English.
- **Speech** — automatic detection or 20 languages including Chinese, English, Japanese, Korean, Spanish, French, German, Portuguese, Italian, Russian, Arabic, Hindi, Vietnamese, Thai, Indonesian, Turkish, Dutch, Polish, Ukrainian and Filipino. Both Mandarin options use `zh`. OpenCC controls written Chinese output.
- **AI notes** — the five interface languages plus Spanish, French, German and Portuguese. Extractive headings fall back to English for those four.

界面、识别语言和总结语言可分别选择。简繁是书写转换选项，使用相同的普通话识别码。不同语种和模型的实际质量会有差异。

## Build and test · 开发与测试

Use **Windows x64 and CPython 3.13 x64** with Tcl/Tk. The Windows lock uses a `cp313-win_amd64` PyAV wheel and refuses source builds. Use a clean virtual environment after changing Python. Clone the whole repository so the parent VERSION file and shared tests are present. From this folder in PowerShell run

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m unittest discover -s ..\tests -v
.\.venv\Scripts\python.exe app.py
```

For subtitles and URL import alone you can install `requirements-core.txt` in place of `requirements.txt`. Source-mode speech requires the full lock. Downloads of model weights remain separate.

To produce both packages, use an isolated Windows account with no previous installation. The test installs a temporary copy, opens its UI, checks exports, and uninstalls it.

```powershell
.\Get-InnoSetup.ps1 -Destination "$env:TEMP\VideoNotesInno"
.\Build_Windows.ps1 -Iscc "$env:TEMP\VideoNotesInno\ISCC.exe"
```

Use a clean `release/` directory. The installer, ZIP and checksum file are checked by `..\verify_release.py`. The helper reads the same VERSION used by the window title, EXE resources and installer. The [Windows workflow](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-windows.yml) uses the same build script. For a fuller offline run, pass `-SpeechModel` with a prepared folder and `-SpeechFixture` with the [Whisper JFK fixture](https://github.com/openai/whisper/blob/main/tests/jfk.flac) to `Test-Windows.ps1`. These optional inputs stay outside the repository.

维护者应在干净环境构建及测试。工作流只生成可供检查的构建产物，正式发布另行执行。请勿提交模型、测试音频或用户数据。
