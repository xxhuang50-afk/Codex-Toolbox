# VideoNotes Local · Apple Silicon

[Downloads · 下载](../README.md) · [Changelog · 更新记录](../CHANGELOG.md) · [Third-party notices](THIRD_PARTY.md)

## Install · 安装

Use a native ARM64 Mac. Check `uname -m` in a native Terminal. The locked PyAV and ONNX Runtime wheels require macOS 14 or later. The previous release was tested on macOS 26. Earlier systems and individual Apple chips need separate validation. CPU inference selects INT8 when supported and otherwise FP32. This build has no CUDA option.

1. Download the DMG **or** the portable ZIP, plus `SHA256SUMS_macOS_arm64.txt`, from the same release. In the download folder run `shasum -a 256 VideoNotes_macOS_arm64.dmg` or `shasum -a 256 VideoNotes_macOS_arm64_Portable.zip`. Compare with the matching line before opening it.
2. Open the DMG and drag VideoNotes to Applications, or expand the ZIP. Keep the demo and notices. Packages include Python and use an ad-hoc signature without Apple notarization. Gatekeeper may block them. Follow [Apple guidance](https://support.apple.com/en-us/102445) and keep protections enabled.
3. Open the app, select the bundled `demo.srt` beside the app in the mounted image or unpacked folder, choose a private output directory and start extractive notes. Expect three cues ending at 18 seconds.

选择适用于 Apple Silicon 的 DMG 或 ZIP 并核对同一版本的校验清单。DMG 内将应用拖入「应用程序」，ZIP 请完整解压。当前采用临时签名，未经 Apple 公证。若系统阻止启动，请保留系统防护。可先用随附示例离线试用。

**Prepare speech** downloads verified wheels and Whisper small to a writable model directory. The default is `~/Library/Application Support/VideoNotes Local/models/whisper-small`. Keep the hidden `.videonotes` folder. Ollama is optional for correction and summaries.

语音组件与模型保存在用户目录。不要选用只读磁盘映像或应用包内部。若迁移，连同隐藏目录一起复制到相同平台。AI 校对与摘要需要单独安装本地 Ollama 模型，原稿会保留。

## Build from source · 源码运行和构建

Clone the complete repository. In this macOS directory use a native CPython 3.13 with Tk. If needed, set `VIDEONOTES_PYTHON` to its absolute path. The first install uses PyPI. Run the following commands separately.

```bash
python3.13 -c 'import platform, tkinter; print(platform.machine(), tkinter.TkVersion)'
bash Start_macOS.command
.runvenv/bin/python -m unittest discover -v
.runvenv/bin/python -m unittest discover -s ../tests -v
bash Build_macOS_arm64.sh
```

The launcher creates `.runvenv`. Close the app before running tests. Packaging uses a separate `.buildvenv`, checks the mounted DMG and extracted ZIP and writes three files to `release/`. Use an empty release directory. To include the full packaged speech test, set `VIDEONOTES_TEST_SPEECH=1` for the build. This downloads approximately 600 MB into a temporary directory.

请保留完整项目目录及上级 VERSION 文件。在原生终端运行上述命令。更新解释器后请使用新的虚拟环境。构建使用哈希锁定依赖并检查两种包内的签名、版本和界面导出。详见[维护流程](../../../docs/MAINTAINING.md)。
