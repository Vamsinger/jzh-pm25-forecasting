$ErrorActionPreference = "Stop"

$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path
$PythonExe = if ($env:PYTHON) { $env:PYTHON } else { "python" }

Push-Location $ProjectRoot
try {
    & $PythonExe "E/交付材料/generate_report.py"
    if ($LASTEXITCODE -ne 0) { throw "实验报告生成失败" }

    & $PythonExe "E/交付材料/generate_presentation.py"
    if ($LASTEXITCODE -ne 0) { throw "答辩幻灯片核验与发布失败" }

    Copy-Item -LiteralPath "E/交付材料/实验报告.pdf" -Destination "实验报告.pdf" -Force
}
finally {
    Pop-Location
}

Write-Host "已生成实验报告，并将正式 PDF/PPTX 发布到仓库根目录"
