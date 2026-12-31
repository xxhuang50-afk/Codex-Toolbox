# Codex Toolbox

[English](README.md)　 / 　**简体中文**　 · 　[使用教程](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/codex/dev21-plot-macos/tools/PeakLab/PLOT-DEV21.md)　 · 　[更新记录](CHANGELOG.md)　 · 　[反馈](https://github.com/xxhuang50-afk/Codex-Toolbox/issues/new/choose)

选一项工作，下载对应的应用。科研绘图、3D 打印和视频笔记可以各自安装、单独运行。

<a id="downloads"></a>
## 下载安装

| 用途 | Mac · Apple Silicon | Windows · x64 | 校验与说明 |
| --- | --- | --- | --- |
| **学术 · PeakLab 2.7.2**　科研绘图、组图与论文 | [下载 DMG · 93 MB](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/770e74ce0dd4141702f85d1480b584dc9f96e8a4/PeakLab_macOS_arm64.dmg) | [安装 EXE](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/770e74ce0dd4141702f85d1480b584dc9f96e8a4/PeakLab_Setup_Windows_x64.exe) | [SHA-256](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/770e74ce0dd4141702f85d1480b584dc9f96e8a4/SHA256SUMS.txt) · [教程](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/codex/dev21-plot-macos/tools/PeakLab/PLOT-DEV21.md) |
| **生活 · Voxel Studio**　3D 建模与打印准备 | [下载 DMG · 45 MB](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/68863ecebdc7f20be59553bb4a49dfedc0570c15/Voxel-Studio-AppleSilicon.dmg) | [便携 ZIP](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/68863ecebdc7f20be59553bb4a49dfedc0570c15/Voxel-Studio-Windows-x64.zip) | [SHA-256](https://github.com/xxhuang50-afk/Codex-Toolbox/blob/68863ecebdc7f20be59553bb4a49dfedc0570c15/SHA256SUMS.txt) · [入门](https://github.com/xxhuang50-afk/Codex-Toolbox/tree/downloads/voxel-studio-1) |
| **生活 · VideoNotes Local**　听写、字幕与笔记 | [下载 DMG](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_macOS_arm64.dmg) | [安装 EXE](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/download/videonotes-v0.4.0/VideoNotes_Setup_Windows_x64.exe) | [校验与教程](tools/VideoNotes-Local/) |

**Mac 安装**　打开 DMG，将应用拖进「应用程序」，推出磁盘映像后双击应用。已有同名应用时可保留两份。Voxel Studio 需要 macOS 14 或更高版本。按需选择 [PeakLab 离线便携 ZIP](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/560a873f8d0d65727ac296972cdeaf8dac42a990/PeakLab-2.7.2-AppleSilicon.zip)。

**Windows 安装**　运行对应的 EXE，或将 3D 便携包完整解压再双击 `Start.cmd`。已有本地 Toolbox 的用户可以继续用原快捷方式。下载包不包含私人项目。

Mac 应用使用临时签名，未经 Apple Developer ID 签名或公证。Windows 安装程序未签名。请核对校验值并保留系统安全保护。

## 学术工具

### PeakLab　从表格到科研图

拖入 CSV 或仪器文本即可预览。「Y 轴对数」只改变显示，数值变换可以单独生成派生列。用自动拟合检查峰位和残差，保存可编辑工程后再导出 Excel、SVG 或高分辨率 PNG。

![实际绘图界面，使用已知峰位 26° 和 34° 的合成 XRD 示例](assets/dev21/peaklab.png)

### Figure Studio　把图排成一页

点击「送去组图」，或拖入多张图片。调整布局、间距、编号、画幅和 DPI。控制窗口还提供分析工作台、研究与论文及离线帮助。

![四幅由绘图编辑器导出的 SVG，在组图界面中排成两行两列](assets/dev21/figure.png)

[2.7.2 原生测试记录](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52853700829) · [便携版自检](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52853691588) · [对应版本源码](https://github.com/xxhuang50-afk/Codex-Toolbox/tree/25b3ea51bd8245200035e7e95e05737015226714/tools/PeakLab) · [历史版 2.0.0](https://github.com/xxhuang50-afk/Codex-Toolbox/releases/tag/peaklab-v2.0.0)

## 生活工具

### Voxel Studio　3D 打印工作站

已有 STL、OBJ 或单模型 3MF 时，直接导入预览。也可以从四孔板等模板开始，根据尺寸生成模型，保存不同版本并导出 STL、SCAD、3MF 或任务包。需要建模提示词时，填用途、尺寸、材料后点「生成提示词」。

![从四孔固定板导入 STL，核对 80 × 50 × 5 mm 并生成建模提示词](assets/dev21/voxel.png)

设备默认断开。可手动读取受支持设备的状态。工作站不传输打印任务或启动设备。厂商切片引擎及可选 AI 模型需单独准备。

[3D 独立源码](https://github.com/xxhuang50-afk/Codex-Toolbox/tree/codex/dev21-voxel/tools/Voxel-Studio) · [Mac 窗口和磁盘映像实测](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52892191475)

### VideoNotes Local　从字幕到笔记

有字幕时可以离线处理，音频听写需要本地语音模型。VideoNotes 负责转录和导出字幕。已安装 Windows Toolbox 的用户可将 SRT、VTT 或 TXT 拖入「文字提炼」，整理段落、提炼要点，导出 Word 或 Markdown。

![Windows Toolbox 配套的文字提炼界面，示例内容为四孔板建模说明](assets/dev21/notes.png)

[VideoNotes 独立版与示例](tools/VideoNotes-Local/) · [语音设置](tools/VideoNotes-Local/Windows/) · [Mac 指南](tools/VideoNotes-Local/macOS/)

## 验证和隐私

四张截图均来自当前应用在 Windows 中运行的实际界面，使用合成谱线、模板几何与自制字幕。科研软件的 Windows 和 Apple Silicon 构建分别通过 119 项测试。两款新 DMG 均完成原生挂载和应用启动检查。自动化验证不涵盖所有显示器、现场打印或实验仪器。首次安装前请核对文件来源。

[贡献说明](CONTRIBUTING.md) · [维护指南](docs/MAINTAINING.md) · [安全](SECURITY.md) · [MIT](LICENSE)
