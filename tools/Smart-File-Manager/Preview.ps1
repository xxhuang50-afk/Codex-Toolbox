#requires -Version 7.0
[CmdletBinding()]
param([Parameter(Mandatory)][string]$Folder,[string]$Search='',[switch]$Draft)
$ErrorActionPreference='Stop'
$rules=Get-Content -LiteralPath (Join-Path $PSScriptRoot '第一阶段/分类规则.json') -Encoding utf8 -Raw | ConvertFrom-Json
$types=@{}
foreach($item in $rules.types){foreach($ext in $item.extensions){$types[$ext.ToLowerInvariant()]=$item.name}}
$only=@('.py','.ps1','.psm1','.js','.ts','.bat','.cmd','.sh','.html','.htm','.blend','.blend1','.json')
$root=Get-Item -LiteralPath $Folder -Force
if(-not $root.PSIsContainer -or -not $root.Parent -or $root.FullName -eq $HOME){throw '请选择独立的收件箱子目录'}
$protected=@($env:SystemRoot,$env:ProgramFiles,$env:ProgramData)
if(-not $IsWindows){$protected+=@('/System','/etc','/proc','/dev','/bin','/usr','/sys','/var','/Library','/Applications')}
for($dir=$root;$dir;$dir=$dir.Parent){
    if(($dir.Attributes -band ([IO.FileAttributes]::ReparsePoint -bor [IO.FileAttributes]::Offline)) -or
        $dir.Name -in $rules.excludedNames -or $dir.FullName -in $protected){throw '拒绝系统目录、链接和脱机占位符'}
}
if($Draft){
    [pscustomobject]@{schema='preview-draft/1';enabled=$false;mode='read-only';schedule='21:00 local';platform=[System.Environment]::OSVersion.Platform.ToString();registered=$false}
    return
}
function Get-NormalName([string]$Name){$Name.Normalize([Text.NormalizationForm]::FormC).ToLowerInvariant()}
$term=Get-NormalName $Search
$cutoff=[datetime]::UtcNow.AddMinutes(-10)
$files=@(Get-ChildItem -LiteralPath $root.FullName -Force)
$collision=@{}
foreach($f in $files){$key=Get-NormalName $f.Name;$collision[$key]=1+$collision[$key]}
# The rule file mixes literal names and glob patterns such as *.sln and *.blend.
$project=$false
:markers foreach($marker in $rules.projectMarkers){
    $pattern=Get-NormalName $marker
    foreach($entry in $files){
        if((Get-NormalName $entry.Name) -like $pattern){
            $project=$true
            break markers
        }
    }
}
foreach($f in ($files|Sort-Object Name)){
    $key=Get-NormalName $f.Name
    if(-not $key.Contains($term)){continue}
    $ext=$f.Extension.ToLowerInvariant()
    $reason=if(($f.Attributes -band ([IO.FileAttributes]::ReparsePoint -bor [IO.FileAttributes]::Offline)) -or $f.Name -in $rules.excludedNames){'排除'}
    elseif($collision[$key] -gt 1){'同名冲突'}
    elseif($project -or $f.PSIsContainer){'保持结构'}
    elseif($ext -in $rules.excludedExtensions -or $f.Name -like '~$*'){'排除'}
    elseif($ext -in $only){'只索引'}
    elseif(-not $types.ContainsKey($ext)){'人工确认'}
    elseif($f.LastWriteTimeUtc -gt $cutoff){'等待十分钟'}
    else{'候选归档'}
    [pscustomobject]@{Name=$f.Name;Category=$types[$ext];Review=$reason;ReadOnly=$true}
}
