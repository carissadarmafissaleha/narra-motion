"""Reusable Openverse CC0 SFX library and frame-accurate peak placer."""
import json
import math
import subprocess
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf

SOUNDS_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = SOUNDS_DIR / "manifest.json"
SR = 48000

SFX_SPECS = {
    "whoosh": dict(query="whoosh", min_ms=250, max_ms=1400, prefer=("swipe", "whoosh", "swosh"), exclude=("cartoon", "loop")),
    "click": dict(query="click", min_ms=40, max_ms=500, prefer=("ui", "button", "click"), exclude=("mouse click sounds", "loop")),
    "pop": dict(query="pop", min_ms=40, max_ms=500, prefer=("pop",), exclude=("bubble", "loop", "duffybro")),
    "impact": dict(query="impact", min_ms=150, max_ms=1800, prefer=("hit", "boom", "impact"), exclude=("squish", "metal")),
    "ding": dict(query="chime", min_ms=120, max_ms=1800, prefer=("chime", "notification", "ding"), exclude=("loop",)),
    "type": dict(query="typewriter", min_ms=40, max_ms=500, prefer=("single", "key", "type"), exclude=("bell", "ding", "return", "carriage", "snippet")),
    "swish": dict(query="swish", min_ms=100, max_ms=600, prefer=("swish",), exclude=("funny", "bamboo", "loop")),
    "paper": dict(query="paper flip", min_ms=120, max_ms=900, prefer=("paper", "flip"), exclude=("loop",)),
    "stone": dict(query="stone", min_ms=80, max_ms=1000, prefer=("hit", "dropping", "stone"), exclude=("footstep", "loop")),
    "rumble": dict(query="rumble", min_ms=400, max_ms=2500, prefer=("deep", "ambient", "rumble"), exclude=("stomach", "growl", "loop")),
    "water": dict(query="water drop splash", min_ms=120, max_ms=1500, prefer=("drop", "splash", "water"), exclude=("loop",)),
    "ice": dict(query="ice", min_ms=150, max_ms=1800, prefer=("ice",), exclude=("loop", "cube", "drink")),
    "beep": dict(query="beep", min_ms=60, max_ms=700, prefer=("computer", "space", "beep"), exclude=("outtake", "loop")),
    "tick": dict(query="tick", min_ms=30, max_ms=500, prefer=("tick", "metal"), exclude=("loop",)),
}


def load_manifest() -> dict:
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {}


def save_manifest(m: dict) -> None:
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(m, indent=2, ensure_ascii=False), encoding="utf-8")


def measure_peak_s(x: np.ndarray, sr: int = SR) -> float:
    win = max(1, int(0.005 * sr))
    rms2 = np.convolve(x.astype(np.float64) ** 2, np.ones(win) / win, mode="same")
    return float(int(np.argmax(rms2)) / sr)


def _rank_candidates(results: list[dict], min_ms: int, max_ms: int, prefer: tuple, exclude: tuple) -> list[dict]:
    cands = []
    for r in results:
        url = r.get("url")
        dur = r.get("duration") or 0
        title = (r.get("title") or "").lower()
        if not url or not (min_ms <= dur <= max_ms):
            continue
        if any(ex in title for ex in exclude):
            continue
        score = sum(1 for p in prefer if p in title)
        cands.append((score, -abs(dur - (min_ms + max_ms) / 2), r))
    cands.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [item[2] for item in cands]


def get_sfx(
    name: str,
    query: str | None = None,
    min_ms: int | None = None,
    max_ms: int | None = None,
    prefer: tuple[str, ...] | None = None,
    exclude: tuple[str, ...] | None = None,
) -> tuple[np.ndarray, float, dict]:
    manifest = load_manifest()
    if name in manifest:
        wav_path = SOUNDS_DIR / manifest[name]["file"]
        if wav_path.exists():
            x, sr = sf.read(wav_path, dtype="float32")
            if x.ndim > 1:
                x = x.mean(axis=1)
            return x, float(manifest[name]["peak_s"]), manifest[name]

    spec = SFX_SPECS.get(name, {})
    q = query or spec.get("query", name)
    lo = min_ms if min_ms is not None else spec.get("min_ms", 40)
    hi = max_ms if max_ms is not None else spec.get("max_ms", 2500)
    pref = prefer if prefer is not None else spec.get("prefer", ())
    excl = exclude if exclude is not None else spec.get("exclude", ("loop",))

    api_url = f"https://api.openverse.org/v1/audio/?q={urllib.parse.quote(q)}&license=cc0&page_size=20"
    req = urllib.request.Request(api_url, headers={"User-Agent": "narra-motion-sfx/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        results = json.loads(resp.read().decode("utf-8")).get("results", [])

    ranked = _rank_candidates(results, lo, hi, pref, excl)
    if not ranked:
        ranked = _rank_candidates(results, 30, 3000, (), ("loop",))
    if not ranked:
        raise RuntimeError(f"No Openverse CC0 audio found for '{name}' (query='{q}')")

    SOUNDS_DIR.mkdir(parents=True, exist_ok=True)
    dst_wav = SOUNDS_DIR / f"{name}.wav"
    last_err = None

    for cand in ranked:
        src_url = cand["url"]
        ext = cand.get("filetype") or "mp3"
        with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            dl_req = urllib.request.Request(src_url, headers={"User-Agent": "narra-motion-sfx/1.0"})
            with urllib.request.urlopen(dl_req, timeout=20) as r:
                tmp_path.write_bytes(r.read())
            subprocess.run(
                [
                    "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(tmp_path), "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", str(dst_wav),
                ],
                stdin=subprocess.DEVNULL, check=True,
            )
            x, _ = sf.read(dst_wav, dtype="float32")
            peak = float(np.max(np.abs(x))) if len(x) else 0.0
            if peak < 1e-4:
                raise ValueError("Silent audio candidate")
            x = (x * (0.90 / peak)).astype(np.float32)
            sf.write(dst_wav, x, SR, subtype="PCM_16")
            peak_s = measure_peak_s(x, SR)
            meta = {
                "id": cand.get("id"),
                "title": cand.get("title"),
                "creator": cand.get("creator"),
                "license": cand.get("license"),
                "url": src_url,
                "foreign_landing_url": cand.get("foreign_landing_url"),
                "query": q,
                "file": dst_wav.name,
                "duration_s": round(len(x) / SR, 4),
                "peak_s": round(peak_s, 6),
            }
            manifest[name] = meta
            save_manifest(manifest)
            return x, peak_s, meta
        except Exception as err:
            last_err = err
            if dst_wav.exists():
                dst_wav.unlink()
        finally:
            if tmp_path.exists():
                tmp_path.unlink()

    raise RuntimeError(f"Failed to download/decode any candidate for '{name}': {last_err}")


def place_at_peak(
    buf: np.ndarray,
    x: np.ndarray,
    peak_s: float,
    target_t: float,
    gain: float,
    pan: float = 0.0,
    sr: int = SR,
    fps: int = 30,
) -> None:
    frame = round(target_t * fps)
    t_exact = frame / fps
    start_sample = int(round((t_exact - peak_s) * sr))
    src = x
    if start_sample < 0:
        trim = -start_sample
        if trim >= len(src):
            return
        src = src[trim:]
        start_sample = 0
    end_sample = min(len(buf), start_sample + len(src))
    n = end_sample - start_sample
    if n <= 0:
        return
    ang = (max(-1.0, min(1.0, pan)) + 1.0) * math.pi / 4.0
    l_gain = math.cos(ang) * gain
    r_gain = math.sin(ang) * gain
    seg = src[:n]
    buf[start_sample:end_sample, 0] += seg * l_gain
    buf[start_sample:end_sample, 1] += seg * r_gain


if __name__ == "__main__":
    for sfx_name in SFX_SPECS:
        x, peak_s, meta = get_sfx(sfx_name)
        test_buf = np.zeros((SR * 3, 2), dtype=np.float32)
        place_at_peak(test_buf, x, peak_s, target_t=1.0, gain=1.0, pan=0.0, sr=SR, fps=30)
        measured = measure_peak_s(test_buf.mean(axis=1), SR)
        err = abs(measured - 1.0)
        assert err <= 0.002, f"{sfx_name}: peak landed at {measured:.6f}s (err={err:.6f}s)"
        print(f"OK {sfx_name:7s} -> {meta['file']} | dur={meta['duration_s']:.3f}s | peak={peak_s:.4f}s | placed={measured:.4f}s | '{meta['title']}'")
