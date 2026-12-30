# Codex Toolbox · PeakLab 2.7.2

**科研绘图和组图 · macOS 14 及以上 · Apple Silicon（M 系列）**

[**下载 Mac 便携版 ZIP · 99.3 MB**](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/downloads/peaklab-2.7.2-arm64/PeakLab-2.7.2-AppleSilicon.zip)　|　[使用教程](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/codex/dev21-plot-macos/tools/PeakLab/PLOT-DEV21.md)　|　[SHA-256](SHA256SUMS.txt)　|　[Toolbox 源码](https://github.com/xxhuang50-afk/Codex-Toolbox/tree/codex/dev21-plot-macos)

![使用合成 XRD 双峰数据演示拟合及残差，Windows 版工作区](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/2ede0e39ea40da63706a4587a71863b934d21f9c/tools/PeakLab/docs/plot-dev21.png)

## 第一次使用

1. 核对「关于本机」显示 Apple M 系列芯片。点击上方下载链接，解压后将 **PeakLab.app** 拖进「应用程序」。如果已经有旧版，请保留两份。
2. 双击 PeakLab，保留控制窗口。默认浏览器会打开本机绘图工作区。无需安装 Python，也无需账户。
3. 拖入 CSV 或选择示例。查看弱峰时点「Y 轴对数」。要得到新列，点「数据处理 → 变换 → log₁₀ → 应用」。遇到非正值时可取消或留空。
4. 点「保存工程」保存可编辑文件，点「导出」生成 SVG、PNG 或 Excel。点「送去组图」可以继续排版。解压后可随时双击 **Start.html** 看图文教程。

## 适用范围和校验

这是 Toolbox 的科研模块，包含绘图、组图、专业工作台和研究与论文入口。此包面向 Apple Silicon，不适用于 Intel。为便于试用，在 Windows 上用相同的[公开源码](https://github.com/xxhuang50-afk/Codex-Toolbox/tree/2ede0e39ea40da63706a4587a71863b934d21f9c/tools/PeakLab)及已锁定的 ARM64 依赖交叉打包。已核对 ZIP、程序执行位、332 个原生文件的 ARM64 代码页、动态库路径和 6,835 个资源文件。原生构建记录见 [PR #3](https://github.com/xxhuang50-afk/Codex-Toolbox/pull/3)。仓库构建的 DMG 与此便携包分开验证。

本包仅有 ad hoc 临时签名，未经 Apple Developer ID 签名或公证。系统可能阻止首次打开。请勿关闭系统保护。若系统拒绝打开，请保留提示信息并等待已验证的适用版本。未验证实体 Mac 显示、下载后首次打开及实际仪器数据。示例使用合成数据。

```text
SHA-256  730954223de45a4ba87197496978bc22e932b273dd8bd723a87b8441d361c87c
```

## Quick start

[Download PeakLab for Apple Silicon](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/downloads/peaklab-2.7.2-arm64/PeakLab-2.7.2-AppleSilicon.zip) on macOS 14 or later. Unzip, copy **PeakLab.app** to Applications, then double-click it. Keep the controller open. Drop a CSV into the local browser window and use **Save project** before exporting. Open **Start.html** for the offline guide.

This cross-assembled preview uses ad hoc signing. It has no Apple Developer ID signature or notarization. Verify the SHA-256 digest. Keep macOS security protections enabled. Native build records are available in the [pull request](https://github.com/xxhuang50-afk/Codex-Toolbox/pull/3).

[Components and licenses](COMPONENTS.md) · [Portable build and verification](build/README.md) · [MIT](LICENSE)
