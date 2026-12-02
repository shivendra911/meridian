# ============================================================
#  Meridian — Run All Tests
#  Runs Scrapper tests, Life API tests, guard check, and build
#  Usage:  .\run_tests.ps1
# ============================================================

$REPO         = "c:\Users\shive\projects\mongoca2"
$SCRAPPER_DIR = "c:\Users\shive\projects\Scrapper"
$VENV         = "$SCRAPPER_DIR\.venv\Scripts"

$passed = 0
$failed = 0

function Run-Test {
    param($label, $cmd)
    Write-Host "`n--- $label ---" -ForegroundColor Cyan
    Invoke-Expression $cmd
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  PASSED: $label" -ForegroundColor Green
        $script:passed++
    } else {
        Write-Host "  FAILED: $label (exit $LASTEXITCODE)" -ForegroundColor Red
        $script:failed++
    }
}

Set-Location $REPO

# 1. Placeflow guard (must always pass — R2 constraint)
Run-Test "Placeflow Guard (R2)" "python life/scripts/check-placeflow-clean.py origin/main"

# 2. Scrapper tests (56 tests)
Run-Test "Scrapper Test Suite (56)" "& '$VENV\pytest.exe' '$SCRAPPER_DIR\tests' -v --tb=short"

# 3. Life API tests (17 tests)
$env:PYTHONPATH = "life/api"
Run-Test "Life API Test Suite (17)" "& '$VENV\pytest.exe' life/api/tests -v --tb=short"

# 4. Life Web TypeScript build
Run-Test "Life Web Build (0 TS errors)" "npm --prefix life/web run build"

# Summary
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  TEST SUMMARY: $passed passed, $failed failed"            -ForegroundColor $(if ($failed -eq 0) { "Green" } else { "Red" })
Write-Host "============================================================" -ForegroundColor Cyan

exit $(if ($failed -eq 0) { 0 } else { 1 })
