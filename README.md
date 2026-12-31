# PeakLab 2.7.2 · 科研绘图与组图

[**下载 Mac DMG · M 系列**](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/downloads/peaklab-2.7.2-arm64/PeakLab_macOS_arm64.dmg)　|　[Windows x64 安装包](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/downloads/peaklab-2.7.2-arm64/PeakLab_Setup_Windows_x64.exe)　|　[Mac 便携 ZIP](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/560a873f8d0d65727ac296972cdeaf8dac42a990/PeakLab-2.7.2-AppleSilicon.zip)　|　[SHA-256](SHA256SUMS.txt)

[图文入门](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/codex/dev21-plot-macos/tools/PeakLab/PLOT-DEV21.md) · [科研模块源码](https://github.com/xxhuang50-afk/Codex-Toolbox/tree/25b3ea51bd8245200035e7e95e05737015226714/tools/PeakLab) · [构建测试](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52853700829) · [便携 ZIP 测试](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52853691588)

![PeakLab · 合成 XRD 双峰拟合和残差](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/25b3ea51bd8245200035e7e95e05737015226714/tools/PeakLab/docs/plot-dev21.png)

## 第一次打开

- **Mac**　在「关于本机」确认芯片为 Apple M 系列。打开下载的 DMG，将 PeakLab 拖到「应用程序」，推出磁盘映像，然后从「应用程序」打开。已有同名应用请保留两份。也可在 macOS 14 或更高版本上选用单独的便携 ZIP。
- **Windows**　下载上方安装程序，选择单独目录。已有完整 Toolbox 的用户可以继续使用「科研绘图」快捷方式。
- 保留控制窗口，浏览器会自动打开本机编辑器。无需安装 Python 或注册账户。试用时点「用示例试一试」，或拖入 CSV。「Y 轴对数」只改变显示。要得到新列，点「数据处理 → 变换 → log₁₀ → 应用」。
- 点「保存工程」保留可编辑文件。导出 SVG、PNG、Excel 或「送去组图」。帮助见磁盘映像中的 Start.html。

## 验证与限制

Apple Silicon 和 Windows 的构建各通过 119 项单元测试。原生 Mac 版还测试了压缩包解压、DMG 完整性、挂载、应用签名和两份应用各自的启动自检。上方便携 ZIP 采用独立的离线运行库，在 Apple Silicon 主机另行验证。测试使用合成数据。物理屏幕、首次从互联网下载的系统提示和真实仪器仍需分别确认。

Mac 使用 ad hoc 临时签名，未使用 Apple Developer ID，未经公证。Windows 安装文件无发布者签名。系统可能阻止打开。请核对来源和校验值，保留系统安全保护。

## Quick start

Choose [Apple Silicon DMG](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/downloads/peaklab-2.7.2-arm64/PeakLab_macOS_arm64.dmg) or [Windows x64 Setup](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/downloads/peaklab-2.7.2-arm64/PeakLab_Setup_Windows_x64.exe). On a Mac, open the disk image, drag **PeakLab.app** into Applications, eject the image and open the copy. Keep the control window open and drop a CSV into the local browser editor. Save the editable project before exporting. The Mac app is ad hoc signed without Apple notarization. The Windows installer is unsigned.

[Offline ZIP components](COMPONENTS.md) · [Portable ZIP build](build/README.md) · [License](LICENSE)
