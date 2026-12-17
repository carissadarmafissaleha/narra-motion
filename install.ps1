<#
.SYNOPSIS
  Installer 1-klik narra-motion untuk Antigravity (Windows):
  1. Memasang skill narra-motion ke ~/.gemini/config/skills/narra-motion & ~/.agents/skills/narra-motion
  2. Mengecek node, pnpm, ffmpeg, python, git, dan dependensi Python audio/cutout
#>

$ErrorActionPreference = "Stop"
$RepoDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "=== 1. Pasang Skill narra-motion (Antigravity) ===" -ForegroundColor Cyan
$SkillTargets = @(
  "$env:USERPROFILE\.gemini\config\skills\narra-motion",
  "$env:USERPROFILE\.agents\skills\narra-motion"
)
foreach ($Target in $SkillTargets) {
  $Parent = Split-Path -Parent $Target
  if (-not (Test-Path $Parent)) { New-Item -ItemType Directory -Force -Path $Parent | Out-Null }
  $ResolvedTarget = Resolve-Path $Target -ErrorAction SilentlyContinue
  if ($ResolvedTarget -and ((Resolve-Path $RepoDir).Path -eq $ResolvedTarget.Path)) {
    Write-Host "  [OK] Sudah di $Target"
    continue
  }
  if (Test-Path $Target) { Remove-Item -Recurse -Force $Target }
  try {
    New-Item -ItemType Junction -Path $Target -Target $RepoDir | Out-Null
    Write-Host "  [OK] Junction dibuat: $Target -> $RepoDir"
  } catch {
    Copy-Item -Recurse -Force $RepoDir $Target
    Write-Host "  [OK] Disalin ke: $Target"
  }
}

Write-Host "`n=== 2. Cek Tools & Modul Python ===" -ForegroundColor Cyan
foreach ($cmd in @("node", "pnpm", "ffmpeg", "python", "git")) {
  if (Get-Command $cmd -ErrorAction SilentlyContinue) {
    Write-Host "  [OK] $cmd ditemukan"
  } else {
    Write-Warning "  [MISSING] $cmd belum ada di PATH (wajib untuk Remotion Studio & mastering MP4)"
  }
}
if (Get-Command python -ErrorAction SilentlyContinue) {
  python -c "import importlib.util; miss=[m for m in ('numpy','scipy','soundfile','soxr','PIL') if importlib.util.find_spec(m) is None]; print('  [OK] Paket Python lengkap' if not miss else '  [MISSING] pip install ' + ' '.join('pillow' if m=='PIL' else m for m in miss))"
}
Write-Host "`nSelesai! Skill narra-motion siap dipakai di Antigravity (Remotion Studio + Openverse CC0 SFX)." -ForegroundColor Green
