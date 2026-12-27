param([string]$AppDir, [string]$SpeechModel, [string]$SpeechFixture)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if ([bool]$SpeechModel -ne [bool]$SpeechFixture) { throw 'Pass both speech arguments or neither' }

function Invoke-TestProcess([string]$File, [string]$Arguments) {
    if (!(Test-Path -LiteralPath $File -PathType Leaf)) { throw "Missing $File" }
    $proc = Start-Process -FilePath $File -ArgumentList $Arguments -WindowStyle Hidden -PassThru
    if (!$proc.WaitForExit(240000)) {
        $proc.Kill()
        throw "Timeout testing $File"
    }
    if ($proc.ExitCode) { throw "Process exited with $($proc.ExitCode) in $File" }
}

function Test-Application([string]$Directory) {
    foreach ($file in 'VideoNotes.exe','_internal\python3.dll','demo.srt','LICENSE','THIRD_PARTY_NOTICES.txt','README.md','THIRD_PARTY.md') {
        if (!(Test-Path -LiteralPath (Join-Path $Directory $file))) { throw "Missing $file" }
    }
    $expected = (Get-Content -LiteralPath "$PSScriptRoot\..\VERSION" -Raw).Trim()
    $exe = Get-Item -LiteralPath (Join-Path $Directory 'VideoNotes.exe')
    if ($exe.VersionInfo.ProductVersion -ne $expected) { throw 'Incorrect Windows product version' }
    $forbidden = Get-ChildItem -LiteralPath $Directory -File -Recurse -Force | Where-Object {
        $_.Name -match '(?i)\.(bin|gguf|onnx|pt|safetensors|mp4|mp3|wav|flac|whl|pem|key|pfx)$|^av(codec|util|format)-|^libx26[45]|^cookies\.(txt|json)$|^\.env'
    }
    if ($forbidden) { throw "Unexpected payload: $($forbidden.Name)" }
    $report = Join-Path $env:TEMP ("videonotes-" + [guid]::NewGuid() + ".json")
    $arguments = '--self-test "' + $report + '"'
    if ($SpeechModel) { $arguments += ' --speech-model "' + $SpeechModel + '" --speech-fixture "' + $SpeechFixture + '"' }
    try {
        Invoke-TestProcess (Join-Path $Directory 'VideoNotes.exe') $arguments
        $check = Get-Content -LiteralPath $report -Raw -Encoding utf8 | ConvertFrom-Json
        if (!$check.success -or $check.cues -ne 3 -or $check.last_end -ne 18 -or $check.interfaces.Count -ne 5) { throw 'Invalid test report' }
        if ($SpeechModel -and $check.speech_words -le 0) { throw 'No speech word timestamps' }
        Write-Host "Passed $Directory"
    } finally {
        if (Test-Path -LiteralPath $report) {
            Get-Content -LiteralPath $report -Raw -Encoding utf8 | Write-Host
            Remove-Item -LiteralPath $report
        }
    }
}

if ($AppDir) { Test-Application (Resolve-Path -LiteralPath $AppDir).Path; return }
$packages = Join-Path $PSScriptRoot 'release'
$root = Join-Path ([IO.Path]::GetFullPath($env:TEMP)) ("videonotes-check-" + [guid]::NewGuid())
$portable = Join-Path $root 'Portable copy'
$installed = Join-Path $root 'Installed copy'
$uninstallKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{AB45580A-4CFA-4BF3-B103-07DA913A7731}_is1'
if (Test-Path -LiteralPath $uninstallKey) { throw 'An installation already exists. Use a separate Windows runner for the installer test.' }
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::ExtractToDirectory("$packages\VideoNotes_Windows_x64_Portable.zip", $portable)
Test-Application $portable
try {
    Invoke-TestProcess "$packages\VideoNotes_Setup_Windows_x64.exe" ('/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /NOICONS /SP- /TASKS="" /DIR="' + $installed + '"')
    Test-Application $installed
    if (!(Test-Path -LiteralPath "$installed\unins000.exe")) { throw 'Uninstaller missing' }
} finally {
    if (Test-Path -LiteralPath "$installed\unins000.exe") {
        Invoke-TestProcess "$installed\unins000.exe" '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART'
    }
}
if ((Test-Path -LiteralPath "$installed\VideoNotes.exe") -or (Test-Path -LiteralPath $uninstallKey)) { throw 'Uninstall incomplete' }
Write-Host 'Portable, installation, GUI export and uninstall checks passed.'
$actual = (Resolve-Path -LiteralPath $root).Path
if ($actual -eq $root -and (Split-Path -Leaf $actual) -match '^videonotes-check-[\da-f-]{36}$') {
    Remove-Item -LiteralPath $actual -Recurse -Force
}
