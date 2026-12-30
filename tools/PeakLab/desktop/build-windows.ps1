# Build in a clean 64-bit CPython venv with desktop/requirements.txt installed.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot)
$env:PYTHONUTF8 = "1"
$env:MPLBACKEND = "Agg"
python desktop/check_versions.py
if ($LASTEXITCODE) { throw "Desktop version mismatch" }
$work = Join-Path ([IO.Path]::GetTempPath()) ("PeakLab-" + [guid]::NewGuid())
New-Item -Type Directory -Path $work | Out-Null
New-Item -Type Directory -Force -Path release | Out-Null
$compiler = Join-Path $work "compiler"
& "$PSScriptRoot\Get-InnoSetup.ps1" -Destination $compiler
python desktop/freeze.py
if ($LASTEXITCODE) { throw "Freezing failed" }
Copy-Item LICENSE,desktop/Start.txt,build/notices/THIRD_PARTY_NOTICES.txt dist/PeakLab/
$archive = "release/PeakLab_Windows_x64_Portable.zip"
python -c "import shutil;shutil.make_archive('release/PeakLab_Windows_x64_Portable','zip','dist','PeakLab')"
if ($LASTEXITCODE) { throw "Creating ZIP failed" }
$portable = Join-Path $work "Portable Test"
python -m zipfile -e $archive $portable
if ($LASTEXITCODE) { throw "Extracting ZIP failed" }
python desktop/check.py "$portable\PeakLab\PeakLab.exe"
if ($LASTEXITCODE) { throw "Portable launch failed" }
& "$compiler\ISCC.exe" /Qp "desktop\PeakLab.iss"
if ($LASTEXITCODE) { throw "Inno Setup failed" }
$exe = "release/PeakLab_Setup_Windows_x64.exe"
if (Test-Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{925ADD50-BB10-431B-973C-3EF7679D6B23}_is1') {
    throw "Test the installer on a clean build account without an installed PeakLab copy."
}
$destination = Join-Path $work "Install Test"
$p = Start-Process -FilePath $exe -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/SP-','/NORESTART','/NOICONS',('/DIR="'+$destination+'"')) -Wait -PassThru
if ($p.ExitCode) { throw "Installation failed" }
try {
    python desktop/check.py "$destination\PeakLab.exe"
    if ($LASTEXITCODE) { throw "Installed application failed" }
} finally {
    $p = Start-Process -FilePath "$destination\unins000.exe" -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART') -Wait -PassThru
    if ($p.ExitCode) { throw "Uninstall failed" }
}
@($exe,$archive) | ForEach-Object {
    (Get-FileHash -Algorithm SHA256 $_).Hash.ToLower() + "  " + (Split-Path -Leaf $_)
} | Set-Content -Encoding ascii release/PeakLab_SHA256_Windows_x64.txt
Get-Content release/PeakLab_SHA256_Windows_x64.txt
