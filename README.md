<img src="assets/toolbox.svg" width="100%" alt="Codex Toolbox · Small Tools. Big Productivity.">

<div align="center">

**Analyze materials data, transcribe recordings and turn subtitles into research notes on your computer.**

[![Stars](https://img.shields.io/github/stars/xxhuang50-afk/Codex-Toolbox?style=flat-square&color=126963)](https://github.com/xxhuang50-afk/Codex-Toolbox/stargazers)
[![MIT](https://img.shields.io/github/license/xxhuang50-afk/Codex-Toolbox?style=flat-square&color=275c91)](LICENSE)
[![Release](https://img.shields.io/github/v/release/xxhuang50-afk/Codex-Toolbox?style=flat-square&color=445787)](https://github.com/xxhuang50-afk/Codex-Toolbox/releases)
[![VideoNotes Windows](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-windows.yml/badge.svg?branch=main)](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-windows.yml)
[![VideoNotes Apple Silicon](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-macos-arm64.yml/badge.svg?branch=main)](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-macos-arm64.yml)
[![PeakLab](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/peaklab.yml/badge.svg?branch=main)](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/peaklab.yml)

[English](README.md) · [简体中文](README_zh-CN.md) · [Downloads](#downloads) · [Changelog](CHANGELOG.md) · [Feedback](https://github.com/xxhuang50-afk/Codex-Toolbox/issues/new/choose)

</div>

## Tool directory

Use **[PeakLab](#peaklab)** for materials analysis and figures or **[VideoNotes Local](#videonotes)** for transcription and notes. Both offer installers and portable builds for Windows x64 and Apple Silicon.

| Category | Task | What you need |
| --- | --- | --- |
| Materials science | [Analyze diffraction and spectroscopy data and export aligned figures with PeakLab](tools/PeakLab/) | Use the samples, a spreadsheet or a chart image. The desktop packages include Python. |
| Subtitles and knowledge management | [Export transcripts, find moments and collect extracts](tools/VideoNotes-Local/#example) | A demo or SRT, VTT, JSON, JSON3 or TXT file. Works offline. |
| Audio and video transcription | [Recognize speech locally with Whisper](tools/VideoNotes-Local/#speech) | Prepare speech once or transfer a trusted, complete model and runtime folder. |
| Local AI | [Review corrections and summarize](tools/VideoNotes-Local/#ai) | Optional Ollama installation and a downloaded local model. |

Published downloads are **PeakLab 2.0.0** and **VideoNotes Local 0.4.0**. Compare the VideoNotes [source version](tools/VideoNotes-Local/VERSION) and [changelog](tools/VideoNotes-Local/CHANGELOG.md). See [audit and test coverage](docs/AUDIT.md) and the [maintenance guide](docs/MAINTAINING.md).

<a id="downloads"></a>
<a id="peaklab"></a>
## PeakLab · Materials science workbench

| Platform | Installer | Portable | SHA-256 |
| --- | --- | --- | --- |
| Windows · x64 | [EXE](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_Setup_Windows_x64.exe) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_Windows_x64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_SHA256_Windows_x64.txt) |
| macOS · Apple Silicon | [DMG](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_macOS_arm64.dmg) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_macOS_arm64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_SHA256_macOS_arm64.txt) |

Run Setup or extract the whole Windows ZIP and open `PeakLab.exe`. On Apple Silicon, copy the app from the DMG to Applications. Python is included. Keep the controller open while working in your browser.

Check your platform’s [SHA-256 list](tools/PeakLab/desktop/README.md) before opening the download. Windows builds are unsigned. Mac builds use ad-hoc signing without Apple notarization.

[PeakLab 2.0.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/peaklab-v2.0.0) · [Quick start](tools/PeakLab/) · [Desktop builds](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/peaklab.yml) · [Methods and references](tools/PeakLab/peaklab/static/guide.html)

Drop in a workbook, text file or chart image. Compare denoising results and arrange two, four or six panels. Export PDF, SVG or high-resolution PNG. The Chinese interface includes simulated data under **导入**.

![PeakLab 2.0 · Four-panel workspace](tools/PeakLab/docs/studio.png)

<a id="videonotes"></a>
## Get VideoNotes Local

| Platform | Installer | Portable | SHA-256 |
| --- | --- | --- | --- |
| Windows · x64 | [EXE](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_Setup_Windows_x64.exe) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_Windows_x64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/SHA256SUMS_Windows_x64.txt) |
| macOS · Apple Silicon | [DMG](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_macOS_arm64.dmg) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_macOS_arm64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/SHA256SUMS_macOS_arm64.txt) |

[VideoNotes Local 0.4.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.4.0) · [Windows 0.3.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.3.0)

[Windows installation and source setup](tools/VideoNotes-Local/Windows/) · [macOS installation and source setup](tools/VideoNotes-Local/macOS/)

Download one package and its platform checksum list. In the download folder, compute the SHA-256 digest and compare it with the exact filename in the list. Substitute the ZIP name for a portable download. Stop on a mismatch.

- Windows PowerShell runs `Get-FileHash -Algorithm SHA256 .\VideoNotes_Setup_Windows_x64.exe`.
- macOS Terminal runs `shasum -a 256 VideoNotes_macOS_arm64.dmg`. The speech wheels require Apple Silicon and macOS 14 or later. The 0.4.0 release commit was tested on macOS 26. Other OS versions and individual chips need separate checks.

### From subtitles to notes

1. **Install** — On Windows, run Setup or extract the entire ZIP. On Mac, drag the app from the DMG into Applications or extract the ZIP.
2. **Import** — Choose the bundled sample or a local recording. Select a private output folder.
3. **Review** — Start with Extractive notes. Open results to compare TXT, SRT, JSON and Markdown.

![VideoNotes Local 0.4.0 · Windows](assets/videonotes-windows.png)
*Windows preview · the bundled demo contains three cues ending at 18 seconds.*

### VideoNotes languages and privacy

Five interfaces · 简体中文 / 繁體中文 / English / 日本語 / 한국어

Speech recognition offers auto-detection and 20 languages. AI notes have nine language settings. Some technical logs remain in Chinese or English.

Existing subtitles work offline without an account or API key. Prepare speech once to get verified components and Whisper weights. URL fetching needs per-run consent. Choose a private folder for transcripts and avoid sharing raw logs.

### VideoNotes FAQ

**Do I need Ollama?**
Only for AI summaries or correction. Extracts use the original words. Verify edits against the recording.

**Why does the OS warn me?**
Windows builds are unsigned. Mac builds use ad-hoc signing without Apple notarization. Verify checksums and keep system protections enabled.

## Roadmap and community

- [ ] Localize technical logs and improve keyboard navigation.
- [ ] Explore batch processing and research reference tools.

[Report a bug or request a feature](https://github.com/xxhuang50-afk/Codex-Toolbox/issues/new/choose) · [Contribute](CONTRIBUTING.md) · [Add a tool](docs/MAINTAINING.md) · [Security](SECURITY.md) · [MIT](LICENSE)
