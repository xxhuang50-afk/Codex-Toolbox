# Codex Toolbox

**English**　 / 　[简体中文](README_zh-CN.md)　 · 　[Quick start](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/codex/dev21-plot-macos/tools/PeakLab/PLOT-DEV21.md)　 · 　[Changelog](CHANGELOG.md)　 · 　[Feedback](https://github.com/xxhuang50-afk/Codex-Toolbox/issues/new/choose)

Choose the app for the job. Plot research data, prepare 3D models or turn recordings into notes. Each app runs independently on your computer.

<a id="downloads"></a>
## Downloads

| App | Mac · Apple Silicon | Windows · x64 | Details |
| --- | --- | --- | --- |
| **Research · PeakLab 2.7.2**　Plots and figures | [Download DMG · 93 MB](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/770e74ce0dd4141702f85d1480b584dc9f96e8a4/PeakLab_macOS_arm64.dmg) | [Setup EXE](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/770e74ce0dd4141702f85d1480b584dc9f96e8a4/PeakLab_Setup_Windows_x64.exe) | [SHA-256](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/770e74ce0dd4141702f85d1480b584dc9f96e8a4/SHA256SUMS.txt) · [Guide](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/codex/dev21-plot-macos/tools/PeakLab/PLOT-DEV21.md) |
| **Everyday · Voxel Studio**　3D print preparation | [Download DMG · 45 MB](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/68863ecebdc7f20be59553bb4a49dfedc0570c15/Voxel-Studio-AppleSilicon.dmg) | [Portable ZIP](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/68863ecebdc7f20be59553bb4a49dfedc0570c15/Voxel-Studio-Windows-x64.zip) | [SHA-256](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/68863ecebdc7f20be59553bb4a49dfedc0570c15/SHA256SUMS.txt) · [Guide](https://github.com/xxhuang50-afk/Codex-Toolbox/tree/downloads/voxel-studio-1) |
| **Everyday · VideoNotes Local**　Subtitles and notes | [Download DMG](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_macOS_arm64.dmg) | [Setup EXE](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_Setup_Windows_x64.exe) | [Checksums and help](tools/VideoNotes-Local/) |

**Mac**　Open the disk image, drag the app to Applications, eject the image and open the copy. Preserve any earlier version. Voxel Studio requires macOS 14 or later. A [standalone PeakLab ZIP](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/560a873f8d0d65727ac296972cdeaf8dac42a990/PeakLab-2.7.2-AppleSilicon.zip) is also available.

**Windows**　Run Setup or fully extract the 3D ZIP and double-click `Start.cmd`. Existing local Toolbox projects stay in their original workspaces.

The Mac apps use ad hoc signatures and have no Apple Developer ID notarization. The Windows installers are unsigned. Verify the checksums and keep system security protections enabled.

## Research

### PeakLab　Drop a table to plot it

Import a CSV or instrument text file. Use a logarithmic axis to see weaker features or create a transformed column to change the numbers. Inspect the fit residuals, save the editable project, then export Excel, SVG or high-resolution PNG.

![PeakLab fitting a synthetic XRD doublet at 26 and 34 degrees](assets/dev21/peaklab.png)

### Figure Studio　Assemble a panel

Send a chart to the figure editor or drop multiple images onto it. Adjust layout, labels, spacing, canvas dimensions and resolution. The PeakLab controller also opens the full workbench, research and writing tools, and an offline guide.

![A two-by-two layout made from four SVG exports in the figure editor](assets/dev21/figure.png)

[Native tests](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52853700829) · [Portable ZIP test](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52853691588) · [2.7.2 source](https://github.com/xxhuang50-afk/Codex-Toolbox/tree/25b3ea51bd8245200035e7e95e05737015226714/tools/PeakLab) · [Previous 2.0.0 release](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/peaklab-v2.0.0)

## Everyday tools

### Voxel Studio　Prepare a 3D model

Import an STL, OBJ or single-model 3MF. You can also generate a part from a template, change dimensions, save another revision and export STL, SCAD, 3MF or a task ZIP. Describe a part to generate an editable modeling prompt locally.

![Voxel Studio with an 80 by 50 by 5 mm mounting plate, mesh checks and a modeling prompt](assets/dev21/voxel.png)

Printer connections are off by default. Supported devices have read-only status checks. The app never transfers print jobs or starts hardware. Vendor slicing software and optional AI weights are separate.

[3D source](https://github.com/xxhuang50-afk/Codex-Toolbox/tree/codex/dev21-voxel/tools/Voxel-Studio) · [Mac controller and mounted image checks](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52892191475)

### VideoNotes Local　From subtitles to notes

Extract existing subtitles offline. Speech recognition needs a local model. VideoNotes can export a transcript to SRT. Windows Toolbox users can open SRT, VTT or TXT in the companion text editor to clean up paragraphs, extract key points and export Word or Markdown.

![The Windows Toolbox companion text editor showing a sample transcript about 3D modeling](assets/dev21/notes.png)

[VideoNotes and sample](tools/VideoNotes-Local/) · [Windows](tools/VideoNotes-Local/Windows/) · [macOS](tools/VideoNotes-Local/macOS/)

## Verification and privacy

The four screenshots show actual Windows app sessions with synthetic spectra, template geometry and original sample subtitles. The scientific app passed 119 tests on each of Windows and Apple Silicon. Both new disk images passed native mount and app startup checks. Hardware printing, physical displays and real instrument data require separate validation. Personal projects are excluded from the downloads.

[Contribute](CONTRIBUTING.md) · [Maintenance](docs/MAINTAINING.md) · [Security](SECURITY.md) · [MIT](LICENSE)
