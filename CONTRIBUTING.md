# Contributing · 贡献指南

Thanks for helping improve these tools. Start with a small issue or a focused change to one tool.

1. Check [existing issues](https://github.com/xxhuang50-afk/Codex-Toolbox/issues). Mention the tool, version, platform, steps, expected result and observed result. Use synthetic text or the bundled demo.
2. Fork the repository and work on a short-lived branch. Keep each tool's code and tests together under `tools/`. Workflows live in `.github/workflows/`.
3. With Python 3.13 at the repository root run `python -m unittest discover -s tests -v`. For VideoNotes, test [Windows](tools/VideoNotes-Local/Windows/README.md) and [Apple Silicon](tools/VideoNotes-Local/macOS/README.md) separately. Run both `python -m unittest discover -v` and `python -m unittest discover -s ../tests -v` inside each platform folder. For PeakLab use its own [CPython 3.12 environment and test commands](tools/PeakLab/desktop/README.md). State which platforms you actually ran.
4. Update the README and changelog when behavior changes. Explain new dependencies, redistribution terms, network requests and any stored data.
5. Run `python scripts/check_git_size.py --staged`. See the [optional hook and history check](docs/MAINTAINING.md). Review `git diff --cached` and open a pull request describing the change, tests and limitations. Never include private media, model files, environment folders, tokens or user paths.

请先说明工具名称、版本、重现步骤和期望结果。每个拉取请求集中解决一个问题，补充测试并更新文档。请仅使用脱敏示例。安全问题请先阅读 [SECURITY.md](SECURITY.md)。

Contributions to the original code are made under the [MIT license](LICENSE). Keep all applicable third-party notices.
