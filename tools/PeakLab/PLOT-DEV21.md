# PeakLab 2.7.2 · 科研绘图

[**下载安装 · Apple Silicon DMG**](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/770e74ce0dd4141702f85d1480b584dc9f96e8a4/PeakLab_macOS_arm64.dmg)　·　[Windows x64 安装程序](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/770e74ce0dd4141702f85d1480b584dc9f96e8a4/PeakLab_Setup_Windows_x64.exe)　·　[Mac 便携 ZIP](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/560a873f8d0d65727ac296972cdeaf8dac42a990/PeakLab-2.7.2-AppleSilicon.zip)　·　[SHA-256](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/770e74ce0dd4141702f85d1480b584dc9f96e8a4/SHA256SUMS.txt)

![实际科研绘图界面与合成双峰](../../assets/dev21/peaklab.png)

## 第一次使用

1. **Mac 安装**　在「关于本机」确认芯片为 Apple M 系列。打开 DMG，把 PeakLab 拖入「应用程序」，推出映像后打开应用。保留已有旧版。另有 macOS 14 及以上可用的便携 ZIP。
2. **Windows 安装**　运行上方安装程序并选择独立目录。已有完整 Toolbox 的用户可以继续使用桌面「科研绘图」。
3. **开始绘图**　保留控制窗口。拖入 CSV 或选择示例。遇到多列文件先核对程序选定的横轴和单位。
4. **看弱峰**　选择「Y 轴对数」切换显示。要得到新数值列，点「数据处理 → 变换 → log₁₀ → 应用」。非正值可取消或留空。不要覆盖原始数据。
5. **多文件对比**　拖入多个文件，依次点「归一化」「堆叠」。在 XRD 分析中点「自动拟合」查看残差。正式分析前核实扫描轴、仪器单位、基线、峰形和波长。
6. **保存和组图**　点「保存工程」保留可编辑的 .toolbox 文件。点「导出」保存 Excel、SVG 或 PNG，或点「送去组图」调整画幅、间距和 DPI。

![四幅合成谱线图的排版](../../assets/dev21/figure.png)

[原生验证](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52853700829) 覆盖 119 项测试、ZIP 解压、DMG 挂载和两份应用各自的启动自检。[单独下载的便携 ZIP](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52853691588) 也已在 Apple Silicon 上复核。Mac 包使用临时签名，未经 Apple Developer ID 签名和公证。Windows 包未签名。系统可能阻止打开，请保留系统安全保护。

## Quick start

Download the DMG above, drag PeakLab into Applications and launch it from there. Keep the controller open. Drop a table into the local browser window. The log-axis control changes the display. The transform menu creates a derived column. Save the editable project before exporting an image. The new screenshots use synthetic data. Both native builds passed automated startup tests. Physical displays and first-open security prompts still need separate verification.

## Build and verify

Use a clean checkout of the whole repository including `tools/SharedUI`. On a native Apple Silicon Mac with CPython 3.12 and Tk, run the following in the repository root.

```bash
cd tools/PeakLab
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --require-hashes --only-binary=:all: -r desktop/requirements.txt
python -m pip check
python -m unittest discover -s tests -v
bash desktop/build-macos.sh
```

The packaging script checks ARM64, signature integrity, ZIP extraction, mounting the DMG and running the frozen application from both copies. It tests local CSV import, log-domain masks, normalization, Bragg conversion and workbook export. These automated checks cannot certify Gatekeeper behavior on a downloaded copy, physical Retina displays or a real instrument.
