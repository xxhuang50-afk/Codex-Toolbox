# Codex Toolbox · Changelog

## Unreleased · Toolbox

- Keep separate bilingual download tables for PeakLab and VideoNotes. Check each against its own release documentation.
- Check PeakLab version fields across Python and the desktop build scripts. Clarify variable names and clean up the sample generator and test imports.

## Unreleased · VideoNotes Local 0.4.1

- Fix subtitle parsing, forced speech, pre-cancelled requests and URL handling in both source trees. See the [tool changelog](tools/VideoNotes-Local/CHANGELOG.md).
- Add shared regressions, a Git object size guard, hash-locked Mac packaging and checks for native version metadata and candidate artifacts.
- [Audit results · 审计结果](docs/AUDIT.md) · [Release procedure · 发布流程](docs/MAINTAINING.md). VideoNotes downloads still point to 0.4.0.

## [PeakLab 2.0.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/peaklab-v2.0.0)

- Add the offline Chinese-language materials workbench and its [methods guide](tools/PeakLab/peaklab/static/guide.html). Analyze simulated or measured spectra, compare filters and export aligned figures.
- Package a Windows x64 installer, a native Apple Silicon disk image and portable ZIPs. [Build instructions](tools/PeakLab/desktop/) · [Tool changelog](tools/PeakLab/CHANGELOG.md).

## [VideoNotes Local 0.4.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.4.0)

- Separate [Windows x64](tools/VideoNotes-Local/Windows/) and [Apple Silicon](tools/VideoNotes-Local/macOS/) sources, builds, runtime checks and checksum files.
- Add a bilingual tool directory, a real Windows screenshot and a [maintenance guide](docs/MAINTAINING.md).

## [videonotes-v0.3.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/videonotes-v0.3.0)

First public repository release with the Windows installer and portable ZIP. [Initial commit](https://github.com/xxhuang50-afk/Codex-Toolbox/commit/9cf9ce3) and [UTF-8 test fix](https://github.com/xxhuang50-afk/Codex-Toolbox/commit/5e4edea).

## Before GitHub · 仓库建立前

Local VideoNotes v0.1 introduced transcription and notes. The v0.2 update added correction and review. Neither has a public repository tag. See [tool history](tools/VideoNotes-Local/CHANGELOG.md).
