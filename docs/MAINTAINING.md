# Maintain Codex-Toolbox · 维护手册

## Add a tool · 新增工具

1. Branch from updated `main` with `git switch -c add/my-tool`. Create `tools/My-Tool/` and choose a unique, lowercase release prefix such as `mytool`.
2. Include a README, changelog, license, dependency lock, tests and a harmless example. Describe inputs, platforms, languages, offline behavior, any network access and actual downloads.
3. Put CI under `.github/workflows/mytool.yml`. Restrict paths to that tool and its workflow. Set `defaults.run.working-directory` to the tool folder. Action inputs such as artifact paths use repository-relative paths. Use a unique tag filter `mytool-v*` and read-only build permissions.
4. Add a card to the root README and test it. Avoid future download links until assets are ready. Extend `.gitignore`. Stage only intended paths. Review with `git diff --cached --stat` and `git diff --cached`. Submit a pull request.
5. Keep other tools' release tags intact. Use tool-specific URLs instead of `releases/latest`.

每个工具占一个独立目录，使用自己的标签前缀和构建工作流。更新首页、说明、依赖锁与测试。工作流放仓库根目录，产物路径从仓库根目录计算。

## Update VideoNotes · 发布新版本

- Choose the version and update the title, installer, Build_Windows.ps1, Test-Windows.ps1, changelog, documentation and download links. Search with `git grep -n '0\.3\.0'`. Keep historical changelog entries intact. Never reuse a published tag.
- In a clean Windows account, run [the build](../tools/VideoNotes-Local/README.md). Rerun `Test-Windows.ps1` with a prepared speech model and the public fixture when speech or dependencies change. Verify the real GUI, sidecar text, millisecond timings, optional local AI and the install/uninstall cycle. Verify bundled notices. Inspect both archives for private files.
- Push the reviewed commit and require a successful Windows run. Confirm `gh api user --jq .login` and `git remote -v`. Tag the tested commit. Example commands below assume a future version 0.3.1, an authenticated CLI and repository root as the working directory.

```powershell
$tag = 'videonotes-v0.3.1'
$repo = 'xxhuang50-afk/Codex-Toolbox'
git tag -a $tag -m 'VideoNotes Local 0.3.1'
git push origin $tag
gh run list -R $repo --workflow videonotes-windows.yml --limit 5
```

Wait for the tag build. Compare its commit with `git rev-parse HEAD`. Use one tested pair and its matching checksums. Independent rebuilds can have different hashes. Prepare release notes from the changelog and attach all three assets to the draft.

```powershell
$path = 'tools/VideoNotes-Local/release'
$stem = "$path/VideoNotes-Local-0.3.1-Windows-x64"
gh release create $tag "$stem-Setup.exe" "$stem-Portable.zip" "$path/SHA256SUMS.txt" -R $repo --verify-tag --draft --title 'VideoNotes Local 0.3.1' --notes-file tools/VideoNotes-Local/CHANGELOG.md
gh release view $tag -R $repo --json assets,isDraft,url
```

Check filenames, sizes, SHA-256 hashes and the draft notes. **Only after all gates pass**, publish with `gh release edit $tag -R $repo --draft=false`. Test public downloads again and compare hashes. The workflow only builds and tests. It never publishes a release.

更新版本号和下载链接，提交前检查文件。等构建及实际运行通过后给同一提交打标签。将安装包、便携包和相应校验清单一起放进草稿，确认无误后再发布并重新下载核验。请勿将模型或用户测试内容放进附件。
