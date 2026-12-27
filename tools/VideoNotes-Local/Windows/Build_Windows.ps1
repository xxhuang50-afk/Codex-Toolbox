param([string]$Iscc, [string]$Python, [string]$SpeechModel, [string]$SpeechFixture)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (!$Iscc) { $Iscc = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Inno Setup 6\ISCC.exe' }
if (!(Test-Path -LiteralPath $Iscc)) { throw 'Run Get-InnoSetup.ps1 and pass -Iscc with the compiler path.' }
$Iscc = (Resolve-Path -LiteralPath $Iscc).Path
if (!$Python) {
    if (Get-Command py -ErrorAction SilentlyContinue) { $Python = & py -3.13 -c "import sys;print(sys.executable)" }
    else { $Python = (Get-Command python).Source }
}
& $Python -c "import platform, sys; assert sys.version_info[:2] == (3,13) and platform.machine().upper()=='AMD64' and sys.maxsize>2**32, 'Use CPython 3.13 x64'"
if ($LASTEXITCODE) { throw 'CPython 3.13 x64 is required.' }
$py = Join-Path $PSScriptRoot '.buildvenv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $py)) {
    & $Python -m venv .buildvenv
    if ($LASTEXITCODE) { throw 'Build virtual environment creation failed.' }
}
function Invoke-BuildPython {
    & $py @args
    if ($LASTEXITCODE) { throw "Python task failed: $args" }
}
Invoke-BuildPython -c "import platform, sys, tkinter; assert sys.version_info[:2]==(3,13) and platform.machine().upper()=='AMD64' and sys.maxsize>2**32"
$version = Invoke-BuildPython ..\verify_release.py
Invoke-BuildPython -m pip install --disable-pip-version-check --require-hashes -r requirements-build.txt
Invoke-BuildPython -m pip check
Invoke-BuildPython -m unittest discover -v
Invoke-BuildPython -m unittest discover -s ..\tests -v
Invoke-BuildPython collect_notices.py (Split-Path -Parent $Iscc)
Invoke-BuildPython freeze.py
Copy-Item -LiteralPath 'README.md','LICENSE','THIRD_PARTY.md','THIRD_PARTY_NOTICES.txt','demo.srt','CHANGELOG.md' -Destination 'dist\VideoNotes'
& .\Test-Windows.ps1 -AppDir 'dist\VideoNotes'
New-Item -ItemType Directory -Path release -Force | Out-Null
$zip = Join-Path $PSScriptRoot "release\VideoNotes_Windows_x64_Portable.zip"
Add-Type -AssemblyName System.IO.Compression.FileSystem
if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip }
[IO.Compression.ZipFile]::CreateFromDirectory((Resolve-Path -LiteralPath 'dist\VideoNotes').Path,$zip)
& $Iscc /Qp "/DAppVersion=$version" installer.iss
if ($LASTEXITCODE) { throw 'Inno Setup failed.' }
if ($env:VIDEONOTES_TEST_SPEECH -eq '1') {
    $speech = Join-Path $env:TEMP ("videonotes-speech-" + [guid]::NewGuid())
    try {
        Invoke-BuildPython ..\prepare_smoke.py Windows $speech
        & .\Test-Windows.ps1 -SpeechModel "$speech\model" -SpeechFixture "$speech\jfk.flac"
    } finally {
        if (Test-Path -LiteralPath $speech) { Remove-Item -LiteralPath $speech -Recurse -Force }
    }
} else {
    & .\Test-Windows.ps1 -SpeechModel $SpeechModel -SpeechFixture $SpeechFixture
}
$lines = foreach ($item in "VideoNotes_Setup_Windows_x64.exe","VideoNotes_Windows_x64_Portable.zip") {
    $hash = (Get-FileHash -LiteralPath "release\$item" -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  $item"
}
$lines | Set-Content -LiteralPath 'release\SHA256SUMS_Windows_x64.txt' -Encoding ascii
$lines
Invoke-BuildPython ..\verify_release.py --assets release --target Windows
