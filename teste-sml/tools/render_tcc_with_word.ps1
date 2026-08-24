$ErrorActionPreference = "Stop"
$inputDocx = "\\wsl.localhost\Ubuntu-24.04\home\neilton\dev\tcc-sml\material-apoio\tcc\TCC_Neilton_MBA_USP_2026 - revisao-2026-08-16.docx"
$outputDir = "\\wsl.localhost\Ubuntu-24.04\home\neilton\dev\tcc-sml\teste-sml\artifacts\docx-qa\revision-2026-08-16"
$outputPdf = Join-Path $outputDir "TCC_Neilton_MBA_USP_2026-revisao.pdf"
$localDir = "C:\Users\work\Documents\Codex\2026-08-12\realtime-voice-chat\work\docx-render"
$localDocx = Join-Path $localDir "revision.docx"
$localPdf = Join-Path $localDir "revision.pdf"
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null
New-Item -ItemType Directory -Force -Path $localDir | Out-Null
Copy-Item -LiteralPath $inputDocx -Destination $localDocx -Force
Write-Output "STAGE copied-local $localDocx"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$word.AutomationSecurity = 3
Write-Output "STAGE word-created"
try {
    $doc = $word.Documents.Open($localDocx, $false, $true, $false)
    Write-Output "STAGE document-open"
    $doc.ExportAsFixedFormat($localPdf, 17)
    Write-Output "STAGE pdf-exported bytes=$((Get-Item -LiteralPath $localPdf).Length)"
    $doc.Close($false)
} finally {
    $word.Quit()
}
Copy-Item -LiteralPath $localPdf -Destination $outputPdf -Force
Write-Output "STAGE copied-back $outputPdf"
