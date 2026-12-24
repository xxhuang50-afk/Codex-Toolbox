# VideoNotes Local 0.4.0 · Apple Silicon

Native ARM64 for M1–M5. Build validation targets macOS 26. Earlier systems require separate testing. CPU inference selects INT8 when supported and otherwise FP32. No Rosetta or GPT key required.

Open the DMG and drag VideoNotes to Applications, or expand the portable ZIP and open the app. This build uses ad-hoc signing without Apple notarization. Gatekeeper may block it. Verify the SHA-256 checksum and follow [Apple guidance](https://support.apple.com/en-us/102445). Keep system protections enabled.

Choose demo.srt and Start for offline notes. Prepare speech downloads verified wheels and Whisper small into ~/Library/Application Support/VideoNotes Local/models/whisper-small. Use a trusted writable folder. Keep the hidden .videonotes directory. Ollama is optional for correction and summaries. Review AI changes against the original.

开发者可在原生 ARM64 终端使用带 Tk 的 Python 3.13，运行 bash Start_macOS.command 或 bash Build_macOS_arm64.sh。打包使用独立环境，测试挂载后的 DMG 和解压后的 ZIP。详见[使用说明](../README.md)。
