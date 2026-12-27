# VideoNotes Local · Changelog

## 0.4.1 · Unreleased / 未发布

- Keep comparison expressions, skip empty captions and WebVTT comments, report malformed JSON and honor forced speech with a broken sidecar. Bound long single-line AI summary chunks.
- Stop pre-cancelled work before link downloads, redact full HTTP(S) URLs in diagnostics and titles, and turn off ONNX telemetry events before speech detection. Report missing audio before loading Whisper weights.
- Use one source version for both app titles, Windows product resources, Inno Setup and Mac Info.plist. Lock macOS build dependencies with hashes. Check candidate ZIP contents, checksums and tag consistency.
- 修复空字幕、比较符、注释误读及无音轨提示。增加共用回归测试、双平台可选真实语音验收与发布前检查。现有下载仍是 0.4.0。

## [0.4.0 · Cross-platform edition](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.4.0)

- Add a native Apple Silicon port for M1–M5, CPU INT8 with FP32 fallback, writable per-user models and separate DMG and ZIP builds. No Rosetta dependency.
- Keep Windows x64 independent. Separate workflows test installed or mounted copies and portable archives. Keep original text and timestamps, download verified optional speech components separately.
- 双平台分别维护。Mac 使用用户目录保存模型，避免写入应用包或只读磁盘映像。

## [0.3.0 · International edition](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.3.0)

First published Windows build. Five display languages, automatic and manual speech selection for 20 languages, nine AI note languages and separate Chinese orthography conversion. Added offline regression checks and hash-pinned speech preparation.

## 0.2 · Local AI enhancement

The local update added contextual Ollama subtitle corrections, separate corrected text, review records and a fallback when correction fails. It retained the earlier summary pipeline. 本地更新版加入字幕纠错和原文对照。

## 0.1 · Initial local version

Local Whisper audio and video transcription, sidecar subtitles, TXT, SRT and JSON export, representative extracts and optional Ollama notes. 初版已包含知识摘录和本地总结。

The first two entries in chronological order are reconstructed from local source files. No public release dates are assigned.
