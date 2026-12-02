$ErrorActionPreference = 'Stop'
$reportPath = Join-Path $PSScriptRoot 'unified_pages.tmp.docx'
$qaPdfPath = Join-Path $PSScriptRoot '统一页面排版检查.pdf'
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

