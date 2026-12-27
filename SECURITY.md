# Privacy and security · 隐私与安全

Use the latest published build for the affected tool. Compare release checksums before running a download. Windows packages may be unsigned. Keep system protections enabled.

For sensitive reports use **Security → Report a vulnerability** on GitHub if available. Otherwise open a minimal issue asking for a private contact channel. Do not include exploit details, private URLs, files, passwords, cookies, personal data, recordings or logs.

VideoNotes writes readable transcripts and notes to the selected folder. Use a private, non-synced folder for sensitive material. Clipboard history and third-party model servers are outside the app's control. Use trusted local model folders, inspect generated notes, and share only redacted examples.

请优先通过 GitHub 私密安全报告渠道反馈。若不可用，请仅公开请求私人联系方式。请勿上传漏洞细节、账号、日志原件、个人音视频或逐字稿。敏感资料建议保存于不自动同步的本地目录。

## VideoNotes trust boundaries · 信任边界

- Treat a prepared model directory as software. Frozen builds verify the platform wheels against their bundled lock before loading. The default model download checks a specific upstream revision and SHA-256 values. An already complete custom model is reused without proving its origin. Do not import unknown model folders.
- The URL option permits a network request for one run. It can contact additional hosts through yt-dlp. The app masks full HTTP(S) URLs in several diagnostics, but titles, filenames, downloaded content and third-party errors may still identify the source. Avoid confidential or signed links.
- Ollama requests go to loopback, refuse redirects and check for a local model. A process listening on the local port and any plugins remain part of the trust boundary. Keep authentication and network policy under your control. Review exported Markdown and AI suggestions before sharing them.
- The development branch requests that ONNX Runtime disable telemetry events before speech inference. A Python socket test cannot certify native libraries or external processes. Use OS-level network restrictions for sensitive offline work.
- Release checksums detect changes relative to the published list. They do not identify the signer. Verify both origin and digest. Builds are unsigned on Windows and ad-hoc signed without notarization on macOS.

模型目录含可执行依赖，请仅复用可信来源。下载摘要校验不能证明自定义模型或本地服务可信。部分错误、标题、下载内容和文件名仍可能暴露隐私。敏感材料优先使用本地文件与规则摘录，按需在操作系统层限制联网。

## PeakLab

Keep the local controller on loopback. Work with trusted documents and images. The browser can retain settings by origin. Avoid sensitive content in assistant prompts, especially when you enable the optional local model. Check [dependency findings](docs/AUDIT.md) before updating the desktop lock.

PeakLab 建议使用可信来源的实验文件。只在本机使用控制器，结束时退出服务。浏览器可保存参数方案。启用可选本地模型前，先从指令中移除敏感信息。
