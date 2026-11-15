# Install the wporg-plugin-submit skill into a Claude skills directory.
#
# Usage:
#   ./install.ps1                       # -> %USERPROFILE%\.claude\skills\wporg-plugin-submit
#   ./install.ps1 -DestRoot C:\skills   # -> C:\skills\wporg-plugin-submit
param(
    [string]$DestRoot = (Join-Path $env:USERPROFILE '.claude\skills')
)
$ErrorActionPreference = 'Stop'

$SkillName = 'wporg-plugin-submit'
$Src  = Split-Path -Parent $MyInvocation.MyCommand.Path
$Dest = Join-Path $DestRoot $SkillName

New-Item -ItemType Directory -Force -Path $Dest | Out-Null
foreach ($item in 'SKILL.md', 'EXAMPLES.md', 'README.md', 'LICENSE', 'references', 'scripts', 'data', 'examples', 'evals') {
    $p = Join-Path $Src $item
    if (Test-Path $p) { Copy-Item -Recurse -Force -Path $p -Destination $Dest }
}

Write-Host "OK  installed $SkillName -> $Dest"
Write-Host "    Claude Code: invoke with /$SkillName"
