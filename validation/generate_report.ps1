param([string]$ResultsDir = ".\results", [string]$ReportsDir = ".\reports")
$ErrorActionPreference = "Continue"
New-Item -ItemType Directory -Force -Path $ReportsDir | Out-Null
$ReportFile = Join-Path $ReportsDir "validation_report.md"
$lines = New-Object System.Collections.Generic.List[string]
function L { param([string]$t) $lines.Add($t) }
function RJ { param([string]$p) if (Test-Path $p) { return Get-Content $p -Raw | ConvertFrom-Json } return $null }

$internal = RJ (Join-Path $ResultsDir "internal_validation.json")
$external = RJ (Join-Path $ResultsDir "external_validation.json")
$stat = RJ (Join-Path $ResultsDir "statistical_validation.json")

L "# QA(YD+SM) Validation Report"
L ""
L "**Date:** $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
L "**Version:** v0.5.1"
L ""
L "## 1. Internal Validation"
L ""
if ($internal) {
    L "| Test | Status | Details |"
    L "|---|---|---|"
    foreach ($k in @("xy4_identity","filter_function","kraus_completeness","density_matrix_positivity")) {
        if ($internal.$k) {
            $s = $internal.$k.status
            $d = ""
            if ($internal.$k.details) { $d = ($internal.$k.details | ConvertTo-Json -Compress -Depth 3) }
            if ($d.Length -gt 100) { $d = $d.Substring(0,100) }
            L "| $k | $s | $d |"
        }
    }
    if ($internal.summary) {
        L ""
        L "**Summary:** $($internal.summary.pass) PASS / $($internal.summary.fail) FAIL / $($internal.summary.error) ERROR / $($internal.summary.partial) PARTIAL"
    }
} else {
    L "No internal results."
}
L ""
L "## 2. External Validation (Qiskit Aer)"
L ""
if ($external -and $external.status -ne "SKIPPED") {
    L "| Circuit | Status | F_qiskit (%) | F_qayd (%) | Delta (%) |"
    L "|---|---|---|---|---|"
    foreach ($k in @("ghz_3q","ghz_5q","ghz_7q")) {
        if ($external.$k) {
            $s = $external.$k.status
            $d = $external.$k.details
            if ($d) {
                L "| $k | $s | $($d.f_qiskit_pct) | $($d.f_qayd_pct) | $($d.delta_pct) |"
            } else {
                L "| $k | $s | - | - | - |"
            }
        }
    }
    if ($external.summary) {
        L ""
        L "**Summary:** $($external.summary.pass) PASS / $($external.summary.fail) FAIL / $($external.summary.error) ERROR"
    }
} else {
    L "External validation skipped or not run."
}
L ""
L "## 3. Statistical Validation"
L ""
if ($stat) {
    L "| Metric | Value | Status |"
    L "|---|---|---|"
    if ($stat.confidence_interval.details) {
        $d = $stat.confidence_interval.details
        L "| Mean gain | $($d.mean_gain_pct)% | - |"
        L "| Std | $($d.std_gain_pct)% | - |"
        L "| 95% CI | [$($d.ci_95_low)%, $($d.ci_95_high)%] | $($stat.confidence_interval.status) |"
        L "| Includes zero | $($d.includes_zero) | - |"
        L "| Method | $($d.method) | - |"
        L "| Circuit | $($d.circuit) | - |"
    }
    if ($stat.effect_size.details) {
        $d = $stat.effect_size.details
        L "| Cohen's d | $($d.cohens_d) ($($d.interpretation)) | $($stat.effect_size.status) |"
    }
    if ($stat.significance_test.details) {
        $d = $stat.significance_test.details
        L "| t-stat | $($d.t_stat) (n=$($d.n)) | $($stat.significance_test.status) |"
        if ($null -ne $d.p_value) {
            L "| p-value | $($d.p_value) | $($stat.significance_test.status) |"
        }
    }
    if ($stat.summary) {
        L ""
        L "**Summary:** $($stat.summary.pass) PASS / $($stat.summary.fail) FAIL / $($stat.summary.partial) PARTIAL"
    }
} else {
    L "No statistical results."
}
L ""
L "## 4. Conclusions"
L ""
$allPass = $true
if ($internal -and $internal.summary -and $internal.summary.fail -gt 0) { $allPass = $false }
if ($external -and $external.summary -and $external.summary.fail -gt 0) { $allPass = $false }
if ($stat -and $stat.summary -and $stat.summary.fail -gt 0) { $allPass = $false }
if ($allPass) {
    L "READY: All tests passed (pending QPU validation)."
} else {
    L "NOT READY: Some tests failed. See sections above."
}
L ""
L "### Key Findings"
L ""
if ($internal) {
    L "- Internal validation: $($internal.summary.pass) PASS, $($internal.summary.fail) FAIL, $($internal.summary.partial) PARTIAL"
}
if ($external -and $external.summary) {
    L "- External validation (Qiskit Aer): $($external.summary.pass)/$($external.summary.total) PASS"
}
if ($stat -and $stat.confidence_interval.details) {
    L "- DD gain: $($stat.confidence_interval.details.mean_gain_pct)% (95% CI: [$($stat.confidence_interval.details.ci_95_low)%, $($stat.confidence_interval.details.ci_95_high)%])"
}
if ($stat -and $stat.significance_test.details -and $stat.significance_test.details.p_value) {
    L "- Statistical significance: p = $($stat.significance_test.details.p_value)"
}
L ""
L "---"
L "End of report."

$lines | Out-File -FilePath $ReportFile -Encoding UTF8
Write-Host "Report: $ReportFile" -ForegroundColor Green
