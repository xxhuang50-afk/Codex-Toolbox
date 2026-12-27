PeakLab 2.0.0 brings a Chinese-language materials science workbench to Codex Toolbox. The desktop downloads include Python, the numerical libraries, sample data and an offline methods guide.

## 下载安装 · Downloads

| Platform | Recommended | Portable | SHA-256 |
| --- | --- | --- | --- |
| Windows x64 | [安装程序 EXE](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_Setup_Windows_x64.exe) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_Windows_x64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_SHA256_Windows_x64.txt) |
| macOS · Apple Silicon | [磁盘映像 DMG](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_macOS_arm64.dmg) | [ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_macOS_arm64_Portable.zip) | [TXT](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/peaklab-v2.0.0/PeakLab_SHA256_macOS_arm64.txt) |

1. Windows 运行安装程序，或完整解压便携 ZIP，双击其中的 PeakLab.exe。Apple Silicon Mac 打开 DMG，将应用拖到「应用程序」。无需另装 Python。
2. 工作台会在默认浏览器中打开。请保留 PeakLab 控制窗口。点击「导入」试用内置 Excel、模拟谱线和拉曼曲线取数。
3. 在刷新或退出前导出图形、数据和参数。使用完毕后在控制窗口点击「退出」。

The app serves the workbench on 127.0.0.1. Leave the controller open, export your work before closing, then select 退出 to stop the service. Analysis runs locally. The optional Ollama model is a separate installation. The bundled assistant uses local rules.

Windows 文件未做代码签名。Mac 应用使用临时签名，未经 Apple 公证。请核对校验值，保留系统安全保护。Windows files are unsigned. The Apple Silicon app is ad-hoc signed and has no Apple notarization.

[Source and documentation · 源码与说明](https://github.com/xxhuang50-afk/Codex-Toolbox/tree/peaklab-v2.0.0/tools/PeakLab) · [MIT](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/peaklab-v2.0.0/tools/PeakLab/LICENSE)
