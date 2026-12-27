# VideoNotes Local changelog · 版本记录

## 0.4.1 · Unreleased

See the [shared changelog](../CHANGELOG.md). Use the shared VERSION for the EXE, Inno Setup and UI. Verify the installed and portable product versions and check both hashes before uploading artifacts.

## 0.4.0 · Released

Dedicated Windows directory, build and download names. The 0.3.0 packages remain available.

## 0.3.0 · First public package

- Process SRT, VTT, JSON/JSON3 and TXT locally. Read matching sidecars and preserve repeated lines, UTF-16 input and millisecond timings.
- Offer five interface languages, automatic speech detection, twenty speech languages, two Chinese writing systems and nine AI note languages.
- Keep original transcripts, normalized text and AI corrections in separate files. Log rejected changes and fall back to extracts when local AI fails.
- Require consent for each link and for speech preparation. Pin Windows wheels and the default Whisper model. Keep native speech packages and models out of the public binaries.
- Build a per-user installer and portable ZIP. Test both copies through the Tk interface and generate SHA-256 checksums.

首次公开打包版。支持五语界面、已有字幕提取、按需本地语音识别、简繁转换、可复核的字幕纠错和本地笔记。修正短字幕时间戳变长、一次联网授权沿用及打包后 Python 稳定 ABI 库缺失等问题。
