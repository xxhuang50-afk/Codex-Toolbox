# 文件分类预览 · Read-only folder preview

这是生活工具中的可选命令行组件。需要 PowerShell 7。仅查看所选文件夹的顶层文件，保留工程结构、原名和文件内容。草案默认禁用，未注册计划任务。

```powershell
./Preview.ps1 -Folder './inbox'
./Preview.ps1 -Folder './inbox' -Search '报告'
./Test-Preview.ps1
```

Checks the top level of a chosen folder without moving files. The test uses its own temporary examples, compares their hashes, and checks Unicode search, project markers and disabled drafts.
