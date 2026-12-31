#requires -Version 7.0
$ErrorActionPreference='Stop'
$folder=Join-Path ([IO.Path]::GetTempPath()) ('dev06 文件 '+[guid]::NewGuid())
New-Item -ItemType Directory -Path $folder |Out-Null
$cmd=Join-Path $PSScriptRoot Preview.ps1
foreach($name in @('论文 CAFÉ.PDF','演示.py','临时.tmp','待确认.abc','新建.txt')){
 $p=Join-Path $folder $name
 [IO.File]::WriteAllText($p,'preview only')
 if($name -ne '新建.txt'){[IO.File]::SetLastWriteTimeUtc($p,[datetime]::UtcNow.AddMinutes(-11))}
}
function Get-TestHashes { (Get-ChildItem -LiteralPath $folder -File|Get-FileHash).Hash -join ',' }
$before=Get-TestHashes
$rows=@(& $cmd $folder)
if($rows.Count -ne 5 -or ($rows|Where-Object {-not $_.ReadOnly})){throw 'unexpected output'}
foreach($v in @('候选归档','人工确认','等待十分钟','排除','只索引')){if($v -notin $rows.Review){throw $v}}
$hit=@(& $cmd $folder -Search "cafe$([char]0x301)")
if($hit.Count -ne 1 -or $hit[0].Category -ne 'PDF'){throw 'NFC search'}
$draft=& $cmd $folder -Draft
if($draft.enabled -or $draft.registered){throw 'not disabled'}
if($before -ne (Get-TestHashes)){throw 'mutated'}
[IO.File]::WriteAllText((Join-Path $folder 'pyproject.toml'),'')
if((& $cmd $folder -Search '论文').Review -ne '保持结构'){throw 'structure'}
$refused=$false
try{& $cmd ([IO.Path]::GetPathRoot($folder))}catch{$refused=$true}
if(-not $refused){throw 'root'}
foreach($name in @('方案.SLN','零件.BlEnD','model.blend1','工具.CsPrOj','普通.sln.txt')){
 $case=New-Item -ItemType Directory -Path (Join-Path $folder $name.Replace('.','_'))
 [IO.File]::WriteAllText((Join-Path $case.FullName $name),'')
 $data=Join-Path $case.FullName '说明.PDF'
 [IO.File]::WriteAllText($data,'preview')
 [IO.File]::SetLastWriteTimeUtc($data,[datetime]::UtcNow.AddMinutes(-15))
 $expect=if($name -eq '普通.sln.txt'){'候选归档'}else{'保持结构'}
 if((& $cmd $case.FullName -Search '说明').Review -ne $expect){throw $name}
}
'PS7 OK · five categories, NFC, mixed case, immutable, four glob markers, negative suffix, root, disabled draft'
