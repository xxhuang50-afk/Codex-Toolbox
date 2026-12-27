# Maintain Codex Toolbox · 维护流程

## Catalog and versions · 项目与版本

Add each independent project under `tools/<name>/` with a README, license, changelog, tests, example, dependency locks, target-specific workflows and a unique tag prefix. Describe optional integrations under their parent tool. Update [English](../README.md), [简体中文](../README_zh-CN.md) and the [repository changelog](../CHANGELOG.md) together.

VideoNotes uses [VERSION](../tools/VideoNotes-Local/VERSION) for the app title, Windows resources, Inno Setup and the Mac bundle. Keep all three numeric fields between 0 and 65535. Use a patch bump for compatible fixes, minor for compatible features and major for incompatible changes. During 0.x document any compatibility break explicitly. Record changes under Unreleased. A source bump does not make a version downloadable. Keep the last published links until new files have been verified.

每个独立工具单独维护版本和标签前缀。可选服务列入所属工具。VideoNotes 当前源码为 0.4.1 候选修订版，公开下载仍指向 0.4.0。禁止重用或移动历史标签。

## Before committing · 提交前

Use Python 3.13 for the repository and VideoNotes tests. Run from the repository root with a full clone. In Windows PowerShell use `py -3.13` for `python3`.

```sh
git status --short
git diff --cached
python3 scripts/check_git_size.py --staged
python3 scripts/check_git_size.py --base origin/main --head HEAD
python3 scripts/check_git_size.py --all
python3 -m unittest discover -s tests -v
```

The staged check reads the index. The range check examines all new Git blobs, including files removed in later commits. `--all` covers local refs including fetched tags. More than 10 MiB per uncompressed blob fails. Exit 1 means oversized data, 2 means the check could not run. If no hooks are configured, opt in locally with `git config --local core.hooksPath .githooks`. If hooks already exist, integrate the staged check there. Hooks can be skipped. GitHub Actions runs after push. A GitHub push ruleset limiting file size can enforce this earlier where available.

不要把安装包、模型、个人录音、密钥、开发环境或转录结果提交到 Git。检查失败时先停止推送。删除工作树文件不会清除已有历史。已共享的历史如需清理，应另行制定备份和协作方案。Git LFS 指针检查不覆盖其远端内容。

## PeakLab · 材料科学

Use a separate CPython 3.12 environment in [tools/PeakLab](../tools/PeakLab/). Follow the [desktop instructions](../tools/PeakLab/desktop/README.md) to install hashed wheels, run `python -m pip check`, then `python -m unittest discover -s tests -v`. Check the [release table](../tools/PeakLab/desktop/RELEASE.md) against both catalogs. Use the `peaklab-v` tag prefix. Keep the Python version metadata, Mac plist fields, Windows installer and executable versions in sync.

[PeakLab desktop](../.github/workflows/peaklab.yml) calls its own Windows and Mac jobs. Its existing 2.0.0 release job can write to Releases on a matching release commit pushed to main. PR runs skip that job. Keep the published tag unchanged. The six-file validator below is specific to VideoNotes. PeakLab 2.0.0 also distributes a source ZIP and its own checksum.

PeakLab 只在独立的 Python 3.12 环境运行桌面测试。请核查两个平台各自的三个附件，另行核对源码 ZIP 和源码摘要。原有工作流含主分支的发布条件，后续版本应单独审核，避免复用 2.0.0 的标签。

## VideoNotes tests and builds · 视频转录测试与构建

From each of [Windows](../tools/VideoNotes-Local/Windows/) and [macOS](../tools/VideoNotes-Local/macOS/) run the following commands in **separate processes**. Both trees use the same module names.

```sh
python -m unittest discover -v
python -m unittest discover -s ../tests -v
```

With the native source environment installed and a graphical session, run `python app.py --self-test report.json` with a new report path outside the checkout. Confirm success, five interface languages, three cues and a final end time of 18. Keep the report private. Native scripts also exercise installed or mounted packages and unpacked ZIPs.

| Workflow | Validation | Artifacts |
| --- | --- | --- |
| [Toolbox checks](../.github/workflows/checks.yml) | PR history, docs and release checks, shell lint and both offline source suites | None |
| [Windows x64](../.github/workflows/videonotes-windows.yml) | Windows Server 2025, x64 CPython 3.13, wheel imports, portable app, install and uninstall | VideoNotes-Windows-x64 |
| [Apple Silicon](../.github/workflows/videonotes-macos-arm64.yml) | macOS 26, ARM64 CPython 3.13, wheel imports, native architecture, ad-hoc signature, mounted DMG and portable app | VideoNotes-macOS-arm64 |

Native workflows run on relevant PR and main changes, manual dispatch and `videonotes-v*` tags. They cache pip downloads, never models. Ordinary PR builds skip the large model. Enable **speech** on both manual runs before approving a release. Matching tag builds also run full speech checks. Each job verifies the locked fixture, wheels and default model before the offline application test. Check both jobs against the same commit and retain the run URLs and exact Python patch versions. The read-only workflows retain artifacts for 14 days and cannot publish a release.

更新依赖时，用对应架构重新解析并核对 PyPI 文件名、SHA-256、Python ABI、安全公告、许可证和平台专用传递依赖。更新 requirements-core、requirements-build、requirements-speech 及第三方说明。构建环境与语音环境应分开。修改锁文件后从干净环境复验。需要保留原测试结果时，请使用单独的工作目录。

## VideoNotes GitHub Releases · 人工审核发布

1. Review the candidate commit on both platforms. For a future authorized release, select two successful **speech-enabled** runs at that exact commit. Confirm that the checkout matches the reviewed SHA and the version matches the proposed tag. The tag pattern is `videonotes-vX.Y.Z`.
2. Download each named artifact into the **same new, empty directory outside Git**. The following read-only example uses Bash environment variables for the two run IDs and candidate tag. Download the artifact contents rather than repackaging the outer Actions ZIP.

```bash
out="$(mktemp -d)"
gh run download "$WINDOWS_RUN" -n VideoNotes-Windows-x64 -D "$out"
gh run download "$MAC_RUN" -n VideoNotes-macOS-arm64 -D "$out"
python3 tools/VideoNotes-Local/verify_release.py --assets "$out" --tag "$CANDIDATE_TAG"
```

3. Require the exact six files below. The checker validates the file set, both checksum lists, ZIP integrity, required payloads, embedded versions and banned payload names. It does not run installers or authenticate the publisher. Inspect the native reports separately. This check expects the new VERSION resource and is not a validator for historical 0.4.0 archives.

| Target | Installer | Portable | Checksum list |
| --- | --- | --- | --- |
| Windows x64 | VideoNotes_Setup_Windows_x64.exe | VideoNotes_Windows_x64_Portable.zip | SHA256SUMS_Windows_x64.txt |
| Apple Silicon | VideoNotes_macOS_arm64.dmg | VideoNotes_macOS_arm64_Portable.zip | SHA256SUMS_macOS_arm64.txt |

4. Once authorized, create a draft targeting the reviewed full SHA. Attach only those six files. Include bilingual changes, OS requirements, offline and first-run network behavior, signing status and unverified features. Compare the draft downloads to the local SHA-256 values and the GitHub asset digests. Require explicit maintainer approval before publication.
5. After publication verify anonymous downloads and update the three download tables together. If a defect appears, document the affected release, direct users to a known good version and prepare a new patch. Preserve prior tags and checksums.

发布前人工核对同一提交的两套语音验收、六个附件和清单。草稿和公开发布是分开的授权操作。工作流没有创建标签、合并 PR 或上传到 Releases 的步骤。Windows 当前未签名，Mac 仅临时签名。将来若增加签名或公证，应在受保护环境完成，重新测试成品并重算摘要。
