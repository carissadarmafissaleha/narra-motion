"""Generate per-frame VO lip-sync strings ('0'=closed, '1'=talk_half, '2'=talk_wide) for Remotion mascot overlays."""

import argparse
import wave
from pathlib import Path
import numpy as np
from scipy.ndimage import median_filter


def encode_wav_lipsync(wav_path: Path, fps: int, total_frames: int | None) -> str:
    """Quantize normalized per-frame RMS amplitude of a 16-bit PCM WAV into '0'/'1'/'2' states."""
    with wave.open(str(wav_path), "rb") as wf:
        n_ch = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        sr = wf.getframerate()
        n_frames = wf.getnframes()
        raw = wf.readframes(n_frames)

    assert sampwidth == 2, f"Expected 16-bit PCM in {wav_path}, got {sampwidth * 8}-bit"
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if n_ch > 1:
        samples = samples.reshape(-1, n_ch).mean(axis=1)

    target_frames = total_frames if total_frames is not None else round((n_frames / sr) * fps)
    spf = sr / fps
    rms = np.zeros(target_frames, dtype=np.float32)
    for f in range(target_frames):
        s0 = int(round(f * spf))
        s1 = int(round((f + 1) * spf))
        seg = samples[s0:min(len(samples), max(s0 + 1, s1))]
        if len(seg) > 0:
            rms[f] = float(np.sqrt(np.mean(seg * seg)))

    speaking = rms[rms > 0.008]
    ref = float(np.percentile(speaking, 90)) if len(speaking) > 0 else 0.1
    norm = rms / max(ref, 1e-4)

    levels = np.zeros(target_frames, dtype=np.int32)
    levels[norm >= 0.16] = 1
    levels[norm >= 0.58] = 2
    levels = median_filter(levels, size=3)

    out = "".join(str(int(v)) for v in levels)
    assert len(out) == target_frames
    assert any(ch in out for ch in ("1", "2")), f"No speech frames detected in {wav_path.name}"
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate VO lip-sync envelopes for Remotion mascot overlay")
    ap.add_argument("--vo", default="sound/vo.wav", help="Path to main YouTube VO WAV")
    ap.add_argument("--reels-vo", default="sound/vo_reels.wav", help="Optional Reels VO WAV")
    ap.add_argument("--fps", type=int, default=30, help="Composition frame rate")
    ap.add_argument("--yt-frames", type=int, default=None, help="Override YouTube frame count")
    ap.add_argument("--reels-frames", type=int, default=None, help="Override Reels frame count")
    ap.add_argument("-o", "--output", default="mascot-lipsync.ts", help="Output TypeScript module path")
    args = ap.parse_args()

    vo_path = Path(args.vo)
    assert vo_path.exists(), f"Missing VO WAV: {vo_path}"
    yt_str = encode_wav_lipsync(vo_path, args.fps, args.yt_frames)

    reels_path = Path(args.reels_vo)
    reels_str = encode_wav_lipsync(reels_path, args.fps, args.reels_frames) if reels_path.exists() else ""

    ts = (
        "// Auto-generated per-frame VO lip-sync levels ('0'=closed, '1'=talk_half, '2'=talk_wide).\n"
        f'export const VO_LIPSYNC_YT = "{yt_str}";\n'
        f'export const VO_LIPSYNC_REELS = "{reels_str}";\n'
    )
    out_path = Path(args.output)
    out_path.write_text(ts, encoding="utf-8")
    print(f"Wrote {out_path} (yt={len(yt_str)}f, reels={len(reels_str)}f)")


if __name__ == "__main__":
    main()
