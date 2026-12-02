$ErrorActionPreference = 'Stop'
$buildDir = $PSScriptRoot
$reportPath = Join-Path $buildDir '..\刘阳_有监督不平衡分类作业报告_审阅版.docx'
$qaPdfPath = Join-Path $buildDir '报告排版检查.pdf'
$wordReport = New-Object -ComObject Word.Application
$wordReport.Visible = $false
$wordReport.DisplayAlerts = 0
try {
    $reportDoc = $wordReport.Documents.Open($reportPath, $false, $false)
    $reportDoc.Fields.Update() | Out-Null
    foreach ($toc in $reportDoc.TablesOfContents) { $toc.Update() }
    $reportDoc.Repaginate()
    foreach ($toc in $reportDoc.TablesOfContents) { $toc.UpdatePageNumbers() }
    $reportDoc.Save()
    $reportDoc.ExportAsFixedFormat($qaPdfPath,17)
    Write-Output 'Word fields refreshed and internal layout PDF exported.'
    $reportDoc.Close(0)
} finally { $wordReport.Quit() }
