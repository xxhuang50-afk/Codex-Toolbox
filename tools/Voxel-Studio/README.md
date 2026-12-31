# Voxel Studio · 3D 打印工作站

[使用说明 / Quick start](desktop/Start.txt) · [Mac 构建](desktop/build-mac.sh)

独立的本机建模与预览工具。无需启动科研工作台，也无需登录云端。Mac 和 Windows 版均将设计历史保存在用户目录。可查看 MP Voxel 的只读状态。没有配置设备时仍可完成建模和导出。

| 我想做什么 | 从哪里开始 |
| --- | --- |
| 检查现有文件 | 拖入 STL、OBJ 或单模型 3MF，预览尺寸，缩放或旋转，另存 STL |
| 建立新零件 | 点「建模」，选模板，输入尺寸，生成并另存新版本 |
| 写提示词 | 输入用途、材料和尺寸，点「生成提示词」并复制 |
| 继续修改 | 从「历史」打开原版本，下载 STL、SCAD、3MF 或任务包 |
| 检查设备 | 仅在本人设备授权范围内手动读取状态，默认断开 |

本地模板和提示词不依赖付费服务。额外的模型服务和试切片引擎需自行配置。试切片不代表可直接打印，软件没有发送、加热或启动打印入口。使用前在官方软件确认机型、材料、尺寸和路径。

## Development

With Node.js 24 from the project directory, run `node desktop/session.mjs --self-test` and `node --test tests/*.test.mjs`. The optional test for the vendor's offline engine requires a supported, separately installed binary. For macOS use `bash desktop/build-mac.sh` on Apple Silicon. Each app starts an isolated loopback session with a free port. No model, API key, printer address or user database is distributed.

The bundled geometry, compression and viewer libraries retain the licenses in [vendor/manifold](vendor/manifold/LICENSE), [vendor/fflate-LICENSE](vendor/fflate-LICENSE) and [static/vendor](static/vendor/LICENSE). Binary distributions include the Node.js license.
