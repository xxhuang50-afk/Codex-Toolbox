# PeakLab 2.7.2 · DEV21 科研绘图

[简体中文](#第一次使用) · [English](#quick-start) · [原生构建记录 / Builds](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/workflows/peaklab.yml)

![合成 XRD 双峰的拟合曲线和残差，Windows 打包版界面](docs/plot-dev21.png)

## 第一次使用

本页介绍 Codex Toolbox 的科研绘图和组图模块。它包含 PeakLab 专业工作台，直接从绘图开始。Windows 总工具箱的「科研绘图」打开同一套编辑器。这里的 Mac 应用只打包科研模块。

1. **下载。** 进入上方构建记录，选择这个分支所对应的成功运行，在 Artifacts 中选择 `PeakLab-macOS-arm64`，解压外层 ZIP。下载构建产物需要登录 GitHub，保存期为 14 天。请以实际运行状态为准。旧版 2.0.0 的下载不包含这次新增的绘图功能。
2. **安装。** 在「关于本机」确认芯片为 Apple Silicon。打开 `PeakLab_macOS_arm64.dmg`，将 `PeakLab.app` 拖进「应用程序」。也可选择解压便携 ZIP，二选一。已有同名应用时请保留旧版。Windows 用户可选 `PeakLab-Windows-x64`，完整解压便携包后双击 PeakLab.exe。
3. **打开。** 双击 PeakLab，保留控制窗口，等待浏览器打开本机绘图页面。可以直接拖入 CSV，或者选择内置示例。系统默认浏览器连接本机回环服务，绘图无需云账户。
4. **处理。** 看 XRD 弱峰选「Y 轴对数」。需要新的数值列时，选「数据处理 → 变换 → log₁₀ → 应用」。保留原始文件，遇到非正值可取消或选择结果留空。批量比较可拖入多个文件，依次点「归一化」「堆叠」。
5. **保存。** 「保存工程」保留 .toolbox 文件。另从「导出」保存 Excel、SVG 或高分辨率 PNG。点「送去组图」排版。关闭前请保存工程。
6. **核对。** 双击离线包中的 Start.html 或点击控制窗口的「使用教程」。正式分析前请单独核对仪器单位、扫描轴、基线模型、峰形和波长。上图为合成示例。

Mac 构建使用临时签名，未使用 Apple Developer ID 签名和公证。请核对来源和校验文件。受管理的 Mac 可能阻止运行，无需也不建议关闭系统保护。在解压后的同一文件夹可用 `shasum -a 256 -c PeakLab_SHA256_macOS_arm64.txt` 核验 DMG 和 ZIP。

## Quick start

PeakLab is the scientific plotting and figure editor in Codex Toolbox. The Apple Silicon app includes the scientific workspace. For the preview, sign into GitHub and open a successful run for this branch. Download the **PeakLab-macOS-arm64** artifact, unzip the outer archive, then drag PeakLab.app from the disk image into Applications. Keep the control window open. Windows users can extract the entire portable archive from **PeakLab-Windows-x64** and run PeakLab.exe.

Drop a CSV on the canvas. The log-axis control changes the display. The transform menu creates a derived column. Save the editable project separately from the exported image. The screenshot above uses synthetic data in the Windows editor. Mac builds are ad hoc signed and have no Developer ID notarization. Check the SHA-256 file before opening a download.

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
