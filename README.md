# Voxel Studio · 3D 打印工作站

[**Mac 安装包 · Apple Silicon**](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/downloads/voxel-studio-1/Voxel-Studio-AppleSilicon.dmg)　|　[Windows 便携 ZIP](https://raw.githubusercontent.com/xxhuang50-afk/Codex-Toolbox/downloads/voxel-studio-1/Voxel-Studio-Windows-x64.zip)　|　[SHA-256](SHA256SUMS.txt)

![Voxel Studio · 加载四孔板并生成建模提示词](voxel.png)

## 从第一块板开始

1. Mac 需 Apple Silicon、macOS 14 或以上。双击磁盘映像，把 Voxel Studio 拖入「应用程序」，推出映像后打开。Windows 请完整解压并双击 Start.cmd。
2. 保留控制窗口。点「建模 → 四孔固定板 → 生成模型」。拖动模型可以检查孔位和朝向。
3. 修改尺寸，点「保存为新版本」。从「历史」查看之前的方案，导出 STL、SCAD、3MF 或任务包。
4. 已有模型可直接拖进「导入模型」。也可填写用途和材料，点「生成提示词」后复制到你的建模工具。

本地处理，无需安装 Node。安装包不含用户模型、账号、密钥、切片引擎或 AI 权重。设备默认断开，只支持读取状态。试切片仅用于预览。Mac 使用临时签名，没有 Apple 公证。系统可能阻止启动，请保留系统安全保护。

[源码与第三方许可](https://github.com/xxhuang50-afk/Codex-Toolbox/tree/codex/dev21-voxel/tools/Voxel-Studio) · [安装说明](Start.txt) · [Mac 构建和挂载测试](https://github.com/xxhuang50-afk/Codex-Toolbox/actions/runs/52892191475)

## Quick start

On an Apple Silicon Mac, drag Voxel Studio into Applications. On Windows, unzip the whole archive and run Start.cmd. Keep the local controller open. Choose a template or import an STL, OBJ or single-model 3MF. Size changes can be saved as a new version. No printer, account or paid AI is required. The app does not send a print job to a device.
