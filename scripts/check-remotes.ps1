# 推送前安全闸：检查 remote 配置，防止误推向原始上游。
$ErrorActionPreference = 'Stop'
$git = 'D:\tools\git\cmd\git.exe'
if (-not (Test-Path $git)) { $git = 'git' }

function Get-RemoteUrl([string]$name) {
    try { return (& $git remote get-url --push $name 2>$null) } catch { return '' }
}

$remotes = & $git remote
if ($LASTEXITCODE -ne 0) { throw 'not a git repo' }

$bad = @()
foreach ($r in $remotes) {
    $u = Get-RemoteUrl $r
    if ($u -match 'github\.com[:/]yb-zhai/agent-memory') {
        $bad += "$r -> $u"
    }
    if ($r -eq 'origin' -and $u -notmatch 'agent-memory-integration') {
        $bad += "origin 不是本仓私有远端: $u"
    }
}
if ($bad.Count -gt 0) {
    Write-Host 'PUSH GUARD FAILED:' -ForegroundColor Red
    $bad | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
    exit 1
}
Write-Host 'PUSH GUARD OK' -ForegroundColor Green
exit 0
