"""Reusable RGBA studio cutout extractor for GeoMotion 3D paper-craft/clay assets.

Uses gradient-gated studio backdrop + neutral cast-shadow flood-fill connected to
outer edges (`scipy.ndimage.label`) so soft grey studio gradients and floor shadows
(`RGB 165..235`) are cleanly removed without erasing warm cream `#F2E6D0` clay
or snowy diorama details. Also removes enclosed pure-white gaps and crops tight.

Usage:
  python cutout_geomotion.py --raw media/raw --out media
"""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, label


def cutout_rgba(src_path: Path, dst_path: Path, pad: int = 6) -> None:
    im = Image.open(src_path).convert("RGBA")
    rgba = np.array(im)
    rgb = rgba[:, :, :3].astype(np.float32)
    h, w = rgb.shape[:2]

    sm = gaussian_filter(rgb, sigma=(1.0, 1.0, 0.0))
    gx = np.abs(np.diff(sm, axis=1, prepend=sm[:, :1, :])).max(axis=2)
    gy = np.abs(np.diff(sm, axis=0, prepend=sm[:1, :, :])).max(axis=2)
    grad = np.maximum(gx, gy)

    min_c = rgb.min(axis=2)
    max_c = rgb.max(axis=2)
    chroma = max_c - min_c
    lum = rgb.mean(axis=2)

    is_bg_cand = (
        ((min_c >= 234) & (chroma <= 18))
        | ((min_c >= 175) & (chroma <= 14) & (grad <= 4.5))
    )

    lbl, _ = label(is_bg_cand)
    border_ids = set(np.unique(np.concatenate([lbl[0, :], lbl[-1, :], lbl[:, 0], lbl[:, -1]])))
    border_ids.discard(0)
    bg = np.isin(lbl, list(border_ids))

    for _ in range(3):
        near_bg = binary_dilation(bg, iterations=2) & (~bg)
        extra = near_bg & (min_c >= 165) & (chroma <= 13) & (grad <= 3.5)
        if not np.any(extra):
            break
        bg |= extra

    # Clean enclosed pure-white gaps without touching warm cream-sand #F2E6D0 surfaces
    pure_white = (min_c > 240) & (chroma < 14) & (~bg)
    lbl2, n2 = label(pure_white)
    if n2 > 0:
        sizes = np.bincount(lbl2.ravel())
        hole_ids = np.where((sizes >= 140) & (sizes <= int(h * w * 0.05)))[0]
        hole_ids = hole_ids[hole_ids != 0]
        if len(hole_ids) > 0:
            bg |= np.isin(lbl2, hole_ids)

    fg = ~bg
    dist_fg = distance_transform_edt(fg)
    alpha = np.where(fg, 255.0, 0.0)
    edge_band = fg & (dist_fg <= 1.8) & (lum > 205) & (chroma < 20)
    alpha[edge_band] = np.clip((dist_fg[edge_band] / 1.8) * 255.0, 0.0, 255.0)
    rgba[:, :, 3] = alpha.astype(np.uint8)

    ys, xs = np.where(rgba[:, :, 3] > 16)
    if len(xs) > 0 and len(ys) > 0:
        x0 = max(0, int(xs.min()) - pad)
        y0 = max(0, int(ys.min()) - pad)
        x1 = min(w, int(xs.max()) + 1 + pad)
        y1 = min(h, int(ys.max()) + 1 + pad)
        rgba = rgba[y0:y1, x0:x1]

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    out = Image.fromarray(rgba)
    out.save(dst_path)
    trans_pct = 100.0 * float(np.mean(rgba[:, :, 3] < 16))
    assert trans_pct >= 2.0, f"Cutout {dst_path.name} has suspiciously low transparency ({trans_pct:.1f}%)"
    print(f"OK {dst_path.name:36s} <- {src_path.name[:24]:24s} | {out.width:4d}x{out.height:<4d} (trans={trans_pct:4.1f}%)")


def main() -> None:
    ap = argparse.ArgumentParser(description="Studio-shadow gradient-gated RGBA cutout for GeoMotion assets.")
    ap.add_argument("--raw", type=Path, default=Path("media/raw"))
    ap.add_argument("--out", type=Path, default=Path("media"))
    args = ap.parse_args()
    exts = {".png", ".jpg", ".jpeg", ".webp"}
    files = sorted(p for p in args.raw.iterdir() if p.is_file() and p.suffix.lower() in exts)
    assert files, f"No image files found in {args.raw}"
    for src in files:
        cutout_rgba(src, args.out / f"{src.stem}.png")


if __name__ == "__main__":
    main()
