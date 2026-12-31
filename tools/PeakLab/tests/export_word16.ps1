param([Parameter(Mandatory)][string]$Directory)
$ErrorActionPreference='Stop'
$folder=(Resolve-Path -LiteralPath $Directory).Path
$source=Join-Path $folder 'thesis.docx'
$pdf=Join-Path $folder 'thesis.pdf'
$check=Join-Path $folder 'word-check.json'
if((Test-Path -LiteralPath $pdf) -or (Test-Path -LiteralPath $check)){throw 'Choose a fresh output directory'}
$project=Get-Content (Join-Path $folder 'project.json') -Raw -Encoding UTF8|ConvertFrom-Json
if($project.items.Count -ne 1 -or $project.items[0].source.sample -ne 'SYN-16'){throw 'Expected the synthetic workflow specimen'}
$zip=[System.IO.Compression.ZipFile]::OpenRead($source)
try {
  foreach($e in $zip.Entries){
    if($e.FullName -match 'vbaProject|embeddings/|activeX/'){throw 'Unexpected active content'}
    if($e.FullName.EndsWith('.rels')){
      $reader=[IO.StreamReader]::new($e.Open())
      try { if($reader.ReadToEnd() -match 'TargetMode\s*=\s*["'']External'){throw 'Unexpected external relationship'} }
      finally {$reader.Dispose()}
    }
  }
} finally {$zip.Dispose()}
$app=$null
$doc=$null
try {
  $app=New-Object -ComObject Word.Application
  $app.Visible=$false
  $app.DisplayAlerts=0
  $app.AutomationSecurity=3
  $doc=$app.Documents.Open($source,$false,$true,$false)
  $doc.Repaginate()
  $shape=$doc.InlineShapes.Item(1)
  $alt=$shape.AlternativeText
  if($alt -ne $project.figures[0].alt){throw 'Word alt mismatch'}
  $links=@(foreach($h in $doc.Hyperlinks){$h.SubAddress})
  if($links -notcontains 'Fig1' -or $links -notcontains 'Table1'){throw 'Word hyperlinks not resolved'}
  foreach($link in $links){if(-not $doc.Bookmarks.Exists($link)){throw 'Word internal destination missing'}}
  $doc.ExportAsFixedFormat($pdf,17,$false,0,0,1,1,0,$false,$false,1,$true,$true,$false)
  $facts=[ordered]@{application='Microsoft Word';version=$app.Version;pages=$doc.ComputeStatistics(2);images=$doc.InlineShapes.Count;tables=$doc.Tables.Count;links=$links;alt=$alt;tags_requested=$true;source_sha256=(Get-FileHash -LiteralPath $source).Hash;pdf_sha256=(Get-FileHash -LiteralPath $pdf).Hash}
  [IO.File]::WriteAllText($check,($facts |ConvertTo-Json -Depth 4),[Text.UTF8Encoding]::new($false))
  Write-Output "Word $($facts.version) exported $($facts.pages) page(s). Checked $($links.Count) links and image description."
} finally {
  if($doc){$doc.Close(0)}
  if($app){$app.Quit(0)}
}
