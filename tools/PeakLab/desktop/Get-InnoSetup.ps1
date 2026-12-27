# Pinned official portable compiler. No system-wide install or PATH changes.
param([Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference = 'Stop'
$directory = [IO.Path]::GetFullPath($Destination)
[IO.Directory]::CreateDirectory($directory) | Out-Null
$exe = Join-Path $directory 'compiler-6.7.4.exe'
$url = 'https://github.com/jrsoftware/issrc/releases/download/is-6_7_4/innosetup-6.7.4.exe'
Invoke-WebRequest $url -OutFile $exe -UseBasicParsing
if ((Get-FileHash -LiteralPath $exe).Hash -ne 'a549929319f9120716677c685535ca4671e4b937b5fdc87e2585f32d8eb30e8c') {
    throw 'Inno Setup checksum mismatch'
}
$sig = Get-AuthenticodeSignature $exe
if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Pyrsys B.V.') {
    throw 'Unexpected Inno Setup signature'
}
$argsList = @('/CURRENTUSER','/PORTABLE=1','/VERYSILENT','/SUPPRESSMSGBOXES','/SP-','/NORESTART','/NOICONS',('/DIR="'+$directory+'"'))
$p = Start-Process -FilePath $exe -ArgumentList $argsList -WindowStyle Hidden -PassThru -Wait
if ($p.ExitCode -or !(Test-Path -LiteralPath (Join-Path $directory 'ISCC.exe'))) { throw 'Compiler setup failed' }
