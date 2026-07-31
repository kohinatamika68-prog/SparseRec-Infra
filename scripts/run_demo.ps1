$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Push-Location $ProjectRoot
try {
    python -m unittest discover -s tests -v
    python -m sparserec_infra demo `
        --scenario negative-transfer `
        --seed 20260730 `
        --out evidence/demo_negative_transfer
    python -m sparserec_infra verify `
        --run evidence/demo_negative_transfer
}
finally {
    Pop-Location
}
