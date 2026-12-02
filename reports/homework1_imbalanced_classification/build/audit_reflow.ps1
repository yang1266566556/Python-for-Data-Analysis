$ErrorActionPreference='Stop'
$root=$PSScriptRoot
$app=New-Object -ComObject Word.Application
$app.Visible=$false
$app.DisplayAlerts=0
try {
 $doc=$app.Documents.Open("$root\排版调整工作稿.docx",$false,$true)
 $doc.Repaginate()
 $records=@()
 foreach ($table in $doc.Tables) {
  $first=$table.Range.Duplicate
  $first.Collapse(1)
  $last=$table.Range.Duplicate
  $last.End=$last.End-1
  $last.Collapse(0)
  $records+=@{start=$first.Information(3);end=$last.Information(3);rows=$table.Rows.Count}
 }
 $records | ConvertTo-Json | Set-Content -LiteralPath "$root\重排表格分页核验.json" -Encoding UTF8
 Write-Output ("Tables: "+$records.Count+"; split: "+@($records | Where-Object {$_.start -ne $_.end}).Count)
 $doc.Close(0)
} finally {$app.Quit()}
