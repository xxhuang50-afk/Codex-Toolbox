# Maintain Codex Toolbox · 维护流程

## Add a tool · 新增工具

1. Branch from current main. Add `tools/My-Tool/README.md`, license, changelog, source, pinned dependencies, tests and a non-private demo. Split platform implementations when packaging differs.
2. Add one workflow per target under `.github/workflows/`. Set path filters and the run working directory. Artifact paths are relative to the repository root. Choose a tag prefix unique to that tool.
3. Update both homepages and the [repository changelog](../CHANGELOG.md). Review `git diff --cached` for private files. Push a development branch, inspect checks and merge reviewed changes.

新增工具时独立建目录、测试、工作流和标签前缀。主目录仅放公共文档及素材。禁止提交媒体、缓存、依赖环境、密钥及模型。

## Update VideoNotes · 双平台更新

- Update version references, app titles, Windows installer metadata, both guides and changelogs. Keep previous release links and tags intact. Check `git remote -v` and `gh api user --jq .login`.
- Test Windows from [Windows](../tools/VideoNotes-Local/Windows/) with `Build_Windows.ps1`. Test Apple Silicon from [macOS](../tools/VideoNotes-Local/macOS/) with `bash Build_macOS_arm64.sh` on a native Mac. Review the two root workflows. For a docs-only follow-up, check that each packaged source tree still matches its successful run.
- Download the two Actions artifacts separately using `gh run download RUN_ID -D OUTPUT_DIRECTORY`. Inspect the six files. On Windows use `Get-FileHash -Algorithm SHA256`. On Mac run `shasum -a 256 -c SHA256SUMS_macOS_arm64.txt`.
- Draft a fresh release tagged `videonotes-vX.Y.Z` targeting the reviewed full commit SHA. Include bilingual notes, known limits, signatures and both pairs of binaries and checksum lists. Compare remote digests. Publish only after maintainer confirmation. Check anonymous downloads and update the platform links on both homepages and the tool guide.

先构建，再核对两套安装程序和便携包的校验值。草稿指定完整提交编号，维护者审核同意后发布。发布后重新下载验证，并更新首页。不要移动历史标签。
