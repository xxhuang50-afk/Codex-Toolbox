<img src="assets/toolbox.svg" width="100%" alt="Codex Toolbox · Small Tools. Big Productivity.">

<div align="center">

**A growing collection of practical, privacy-friendly tools for research, learning, automation, and everyday productivity.**

[![Stars](https://img.shields.io/github/stars/xxhuang50-afk/Codex-Toolbox?style=flat-square&color=126963)](https://github.com/xxhuang50-afk/Codex-Toolbox/stargazers)
[![MIT](https://img.shields.io/github/license/xxhuang50-afk/Codex-Toolbox?style=flat-square&color=275c91)](LICENSE)
[![Release](https://img.shields.io/github/v/release/xxhuang50-afk/Codex-Toolbox?style=flat-square&color=445787)](https://github.com/xxhuang50-afk/Codex-Toolbox/releases)
[![Windows](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-windows.yml/badge.svg?branch=main)](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-windows.yml)
[![Apple Silicon](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-macos-arm64.yml/badge.svg?branch=main)](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-macos-arm64.yml)

[English](README.md) · [简体中文](README_zh-CN.md) · [Downloads](#downloads) · [Changelog](CHANGELOG.md) · [Feedback](https://github.com/xxhuang50-afk/Codex-Toolbox/issues/new/choose)

</div>

## Tool directory

| Category | Tool | Use it for |
| --- | --- | --- |
| Learning & knowledge management | **[VideoNotes Local](tools/VideoNotes-Local/)** | Find a moment in a recording, export subtitles and collect notes. |
| Local AI | [VideoNotes Local · Ollama](tools/VideoNotes-Local/#ai) | Review proposed corrections alongside the original transcript. |

<a id="downloads"></a>
## Get VideoNotes Local

| Platform | Installer | Portable | SHA-256 |
| --- | --- | --- | --- |
| Windows x64 · 0.3.0 | [EXE](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.3.0/VideoNotes-Local-0.3.0-Windows-x64-Setup.exe) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.3.0/VideoNotes-Local-0.3.0-Windows-x64-Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.3.0/SHA256SUMS.txt) |
| macOS · Apple Silicon | [DMG status](tools/VideoNotes-Local/macOS/) | [ZIP build](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/videonotes-macos-arm64.yml) | Pending release |

Version 0.4.0 is in review. The macOS package targets M1–M5, with native ARM64 CPU inference. Check the [release list](https://github.com/xxhuang50-afk/Codex-Toolbox/releases) for published packages.

### From subtitles to notes

1. **Install** — On Windows, run Setup or extract the entire ZIP. On Mac, drag the app from the DMG into Applications or extract the ZIP.
2. **Import** — Choose the bundled sample or a local recording. Select a private output folder.
3. **Review** — Start with Extractive notes. Open results to compare TXT, SRT, JSON and Markdown.

![VideoNotes Local 0.4.0 · Windows](assets/videonotes-windows.png)
*Windows preview · the bundled demo contains three cues ending at 18 seconds.*

## Languages and privacy

Five interfaces · 简体中文 / 繁體中文 / English / 日本語 / 한국어

Speech recognition offers auto-detection and 20 languages. AI notes have nine language settings. Some technical logs remain in Chinese or English.

Existing subtitles work offline without an account or API key. Prepare speech once to get verified components and Whisper weights. URL fetching needs per-run consent. Choose a private folder for transcripts and avoid sharing raw logs.

## Common questions

**Do I need Ollama?**
Only for AI summaries or correction. Extracts use the original words. Verify edits against the recording.

**Why does the OS warn me?**
Windows builds are unsigned. Mac builds use ad-hoc signing without Apple notarization. Verify checksums and keep system protections enabled.

## Roadmap and community

- [ ] Localize technical logs and improve keyboard navigation.
- [ ] Explore batch processing and research reference tools.

[Report a bug or request a feature](https://github.com/xxhuang50-afk/Codex-Toolbox/issues/new/choose) · [Contribute](CONTRIBUTING.md) · [Add a tool](docs/MAINTAINING.md) · [Security](SECURITY.md) · [MIT](LICENSE)
