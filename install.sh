#!/usr/bin/env sh
# Installer 1-klik narra-motion untuk Antigravity (macOS / Linux):
# 1. Memasang skill narra-motion ke ~/.gemini/config/skills/narra-motion & ~/.agents/skills/narra-motion
# 2. Mengecek node, pnpm, ffmpeg, python3, git, dan paket Python audio/cutout
set -e

REPO_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

echo "=== 1. Pasang Skill narra-motion (Antigravity) ==="
for TARGET in "$HOME/.gemini/config/skills/narra-motion" "$HOME/.agents/skills/narra-motion"; do
  mkdir -p "$(dirname "$TARGET")"
  if [ "$REPO_DIR" != "$TARGET" ]; then
    rm -rf "$TARGET"
    ln -s "$REPO_DIR" "$TARGET"
    echo "  [OK] Symlink: $TARGET -> $REPO_DIR"
  else
    echo "  [OK] Sudah di $TARGET"
  fi
done

echo ""
echo "=== 2. Cek Tools & Modul Python ==="
for cmd in node pnpm ffmpeg python3 git; do
  if command -v "$cmd" >/dev/null 2>&1; then
    echo "  [OK] $cmd ditemukan"
  else
    echo "  [MISSING] $cmd belum ada di PATH"
  fi
done
if command -v python3 >/dev/null 2>&1; then
  python3 -c "import importlib.util; miss=[m for m in ('numpy','scipy','soundfile','soxr','PIL') if importlib.util.find_spec(m) is None]; print('  [OK] Paket Python lengkap' if not miss else '  [MISSING] pip install ' + ' '.join('pillow' if m=='PIL' else m for m in miss))"
fi
echo ""
echo "Selesai! Skill narra-motion siap dipakai di Antigravity (Remotion Studio + Openverse CC0 SFX)."
