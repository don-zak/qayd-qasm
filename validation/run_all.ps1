# ============================================================
# run_all.ps1 - تشغيل كل اختبارات التحقق وإنشاء التقرير
# الاستخدام: .\run_all.ps1 -ProjectPath "C:\Users\zaksam\Desktop\qayd-qasm-public"
# ============================================================

param(
    [string]$ProjectPath = "C:\Users\zaksam\Desktop\qayd-qasm-public"
)

$ErrorActionPreference = "Continue"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ResultsDir = Join-Path $ScriptDir "results"
$ReportsDir = Join-Path $ScriptDir "reports"

New-Item -ItemType Directory -Force -Path $ResultsDir | Out-Null
New-Item -ItemType Directory -Force -Path $ReportsDir | Out-Null

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "QA(YD+SM) Validation Suite" -ForegroundColor Cyan
Write-Host "Project: $ProjectPath" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# 1. التحقق الداخلي
Write-Host "`n[1/3] Running internal validation..." -ForegroundColor Yellow
& (Join-Path $ScriptDir "run_internal_validation.ps1") -ProjectPath $ProjectPath

# 2. التحقق الخارجي (Qiskit Aer)
Write-Host "`n[2/3] Running external validation (Qiskit Aer)..." -ForegroundColor Yellow
& (Join-Path $ScriptDir "run_external_validation.ps1") -ProjectPath $ProjectPath

# 3. التحقق الإحصائي
Write-Host "`n[3/3] Running statistical validation..." -ForegroundColor Yellow
& (Join-Path $ScriptDir "run_statistical_validation.ps1") -ProjectPath $ProjectPath

# 4. إنشاء التقرير
Write-Host "`n[Report] Generating validation report..." -ForegroundColor Yellow
& (Join-Path $ScriptDir "generate_report.ps1") -ResultsDir $ResultsDir -ReportsDir $ReportsDir

Write-Host "`n==========================================" -ForegroundColor Cyan
Write-Host "Validation complete." -ForegroundColor Green
Write-Host "Report: $(Join-Path $ReportsDir 'validation_report.md')" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
