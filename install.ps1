<#
.SYNOPSIS
    Install one or all OpenVideoEngine skills locally into your agent skills directory.
.EXAMPLE
    .\install.ps1 -Skill vello-dsl-video
    .\install.ps1 -All -Target "$HOME\.agents\skills"
    .\install.ps1 -Skill shader-takumi-hybrid -Target ".\.agents\skills"
#>
param(
    [string]$Skill,
    [switch]$All,
    [string]$Target = "$HOME\.agents\skills"
)

$ErrorActionPreference = "Stop"
$SkillsRoot = Join-Path $PSScriptRoot "skills"

if (-not $All -and -not $Skill) {
    Write-Host "Available OpenVideoEngine skills:" -ForegroundColor Cyan
    Get-ChildItem $SkillsRoot -Directory | Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") } | ForEach-Object {
        Write-Host "  - $($_.Name)"
    }
    Write-Host "`nUsage: .\install.ps1 -Skill <name> [-Target <path>]  OR  .\install.ps1 -All [-Target <path>]"
    exit 0
}

New-Item -ItemType Directory -Force -Path $Target | Out-Null

$skills = if ($All) {
    Get-ChildItem $SkillsRoot -Directory | Where-Object { Test-Path (Join-Path $_.FullName "SKILL.md") }
} else {
    $p = Join-Path $SkillsRoot $Skill
    if (-not (Test-Path (Join-Path $p "SKILL.md"))) {
        throw "Skill '$Skill' not found under $SkillsRoot"
    }
    @(Get-Item $p)
}

foreach ($s in $skills) {
    $dest = Join-Path $Target $s.Name
    if (Test-Path $dest) { Remove-Item $dest -Recurse -Force }
    Copy-Item $s.FullName $dest -Recurse -Force
    Write-Host "Installed $($s.Name) -> $dest" -ForegroundColor Green
}

Write-Host "`nDone! Inside any installed skill folder, run scripts\setup.ps1 to install its isolated dependencies." -ForegroundColor Cyan
