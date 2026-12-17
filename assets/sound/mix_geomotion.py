"""SFX-only + VO mixer for GeoMotion ID (Remotion `.tsx`, YouTube & Reels).

Uses cached Openverse CC0 SFX from shared `sounds/sfx_lib.py`, aligned so each
sound's loudest 5 ms RMS peak lands on the exact video frame (30 fps) of the
motion/hit in `remotion.tsx`. No background music or drone ambience.

Maskot: `add_mascot()` menambah aksen untuk tiap gerakan maskot (mendarat,
angkat sayap, bentang sayap) dengan ambang frame dari `mascot-lipsync.ts`
lewat `parse_lipsync()` — kirim `levels=` dari runner.
"""
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "sounds"))

from sfx_lib import get_sfx, load_manifest, place_at_peak  # noqa: E402

SR = 48000


def norm(x: np.ndarray, p: float = 1.0) -> np.ndarray:
    m = float(np.abs(x).max()) if len(x) else 0.0
    return x * (p / m) if m > 0 else x


def compress(x: np.ndarray, thr: float = 0.25, ratio: float = 3.5, att: float = 0.004, rel: float = 0.08) -> np.ndarray:
    env = np.zeros_like(x)
    a, r = math.exp(-1.0 / (att * SR)), math.exp(-1.0 / (rel * SR))
    e = 0.0
    ax = np.abs(x)
    for i in range(len(x)):
        c = float(ax[i])
        e = a * e + (1.0 - a) * c if c > e else r * e + (1.0 - r) * c
        env[i] = e
    g = np.where(env > thr, (thr + (env - thr) / ratio) / np.maximum(env, 1e-9), 1.0)
    return (x * g).astype(np.float32)


def limit(x: np.ndarray, ceil: float = 0.9, look: float = 0.005) -> np.ndarray:
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    n = max(1, int(look * SR))
    m = maximum_filter1d(np.abs(x), size=2 * n + 1)
    g = np.minimum(1.0, ceil / np.maximum(m, 1e-9))
    g = uniform_filter1d(g, size=n)
    return (x * g).astype(np.float32)


def add(buf: np.ndarray, x: np.ndarray, at: float, gain: float = 1.0, pan: float = 0.0) -> None:
    s = int(at * SR)
    if s >= len(buf) or s + len(x) <= 0:
        return
    if s < 0:
        x = x[-s:]
        s = 0
    e = min(len(buf), s + len(x))
    ang = (pan + 1.0) * math.pi / 4.0
    l_g, r_g = math.cos(ang) * 1.414, math.sin(ang) * 1.414
    buf[s:e, 0] += x[:e - s] * (gain * l_g)
    buf[s:e, 1] += x[:e - s] * (gain * r_g)


def room(x: np.ndarray, size: float = 0.5, mix: float = 0.2, predelay: float = 0.015, damp: float = 0.5, seed_: int = 3) -> np.ndarray:
    from scipy.signal import butter, fftconvolve, sosfilt
    x = np.asarray(x, np.float32)
    st = x if x.ndim == 2 else np.stack([x, x], 1)
    rt = 0.4 + 3.0 * size
    n = max(1, int(rt * SR))
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed_)
    out = np.zeros_like(st)
    sos = butter(1, 9000.0 * (1.0 - 0.75 * damp) + 1500.0, "low", fs=SR, output="sos")
    fade_n = min(n, max(1, int(0.004 * SR)))
    pre = np.zeros(int(predelay * SR), np.float32)
    for c in range(2):
        w = rng.standard_normal(n)
        lp_ = sosfilt(sos, w)
        k = np.clip(t / rt, 0.0, 1.0) ** 0.6
        ir = (w * (1.0 - k) + lp_ * k * 1.4) * np.exp(-6.9 * t / rt)
        ir[:fade_n] *= np.linspace(0.0, 1.0, fade_n)
        ir = np.concatenate([pre, ir])
        ir /= math.sqrt(float(np.sum(ir ** 2))) + 1e-9
        out[:, c] = fftconvolve(st[:, c], ir)[:len(st)] * 0.5
    return (st * (1.0 - mix) + out * (mix * 2.2)).astype(np.float32)


def parse_edit_timelines(edit_tsx_path: Path) -> tuple[list[dict], list[float], list[dict], list[float]]:
    src = edit_tsx_path.read_text(encoding="utf-8")

    def parse_num_array(name: str) -> list[float]:
        m = re.search(rf"export const {name}\s*=\s*\[(.*?)\];", src, re.S)
        assert m, f"{name} not found in {edit_tsx_path}"
        return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", m.group(1))]

    new_yt = parse_num_array("NEW")
    new_reels = parse_num_array("REELS_NEW")

    def parse_scene_block(block: str) -> dict:
        hl_m = re.search(r'headline:\s*"([^"]+)"', block)
        hw_m = re.search(r'hlWord:\s*"([^"]+)"', block)
        headline = hl_m.group(1) if hl_m else ""
        hl_word = hw_m.group(1) if hw_m else ""
        pos = max(0, headline.lower().find(hl_word.lower())) if hl_word else 0
        words = headline.split()
        cur, hl_idx = 0, 0
        for wi, w in enumerate(words):
            p = headline.find(w, cur)
            cur = p + len(w)
            if p >= pos:
                hl_idx = wi
                break
        vals = []
        for field in ("name", "headline", "hand", "cardKicker", "cardBadge", "cardBody", "img"):
            fm = re.search(rf'{field}:\s*"([^"]+)"', block)
            if fm:
                vals.append(fm.group(1))
        return {
            "dark": bool(re.search(r"\bdark:\s*true\b", block)),
            "ocean": bool(re.search(r"\bocean:\s*true\b", block)),
            "forest": bool(re.search(r"\bforest:\s*true\b", block)),
            "hl_idx": hl_idx,
            "text_lc": " ".join(vals).lower(),
        }

    m_sc = re.search(r"(?:export\s+)?const SCENES:\s*SceneSpec\[\]\s*=\s*\[(.*?)\n\];", src, re.S)
    assert m_sc, "SCENES not found"
    scenes_yt = [parse_scene_block(block) for block in re.findall(r"\{([^{}]+)\}", m_sc.group(1))]

    m_rl = re.search(r"(?:export\s+)?const REELS_SCENES:\s*SceneSpec\[\]\s*=\s*\[(.*?)\n\];", src, re.S)
    assert m_rl, "REELS_SCENES not found"
    scenes_rl = []
    for line in m_rl.group(1).splitlines():
        idx_m = re.search(r"\.\.\.SCENES\[(\d+)\]", line)
        if not idx_m:
            if "{" in line and "}" in line:
                scenes_rl.append(parse_scene_block(line))
            continue
        base = dict(scenes_yt[int(idx_m.group(1))])
        if re.search(r"\bdark:\s*true\b", line):
            base["dark"] = True
        elif re.search(r"\bdark:\s*false\b", line):
            base["dark"] = False
        if re.search(r"\bocean:\s*true\b", line):
            base["ocean"] = True
        if re.search(r"\bforest:\s*true\b", line):
            base["forest"] = True
        hl_m = re.search(r'headline:\s*"([^"]+)"', line)
        hw_m = re.search(r'hlWord:\s*"([^"]+)"', line)
        if hl_m or hw_m:
            hl = hl_m.group(1) if hl_m else ""
            hw = hw_m.group(1) if hw_m else ""
            pos = max(0, hl.lower().find(hw.lower())) if hw else 0
            words = hl.split()
            cur, hl_idx = 0, 0
            for wi, w in enumerate(words):
                p = hl.find(w, cur)
                cur = p + len(w)
                if p >= pos:
                    hl_idx = wi
                    break
            if words:
                base["hl_idx"] = hl_idx
            base["text_lc"] = (base["text_lc"] + " " + hl.lower()).strip()
        scenes_rl.append(base)

    return scenes_yt, new_yt, scenes_rl, new_reels


def parse_lipsync(ts_path: Path) -> dict[str, list[int]]:
    """Baca array level lip-sync maskot (per frame) dari mascot-lipsync.ts."""
    src = ts_path.read_text(encoding="utf-8")
    out: dict[str, list[int]] = {}
    for key in ("VO_LIPSYNC_YT", "VO_LIPSYNC_REELS"):
        m = re.search(rf'export const {key}\s*=\s*"([0-9]+)"', src)
        out[key] = [int(c) for c in m.group(1)] if m else []
    return out


def generate_events(
    scenes_meta: list[dict],
    timeline: list[float],
    fps: int = 30,
    levels: list[int] | None = None,
) -> dict:
    ev = []

    def add_ev(t_sec: float, kind: str, gain: float, pan: float = 0.0) -> None:
        frame = round(t_sec * fps)
        ev.append({
            "t": round(frame / fps, 4),
            "frame": frame,
            "type": kind,
            "gain": round(gain, 3),
            "pan": round(pan, 3),
        })

    def lvl_at(frame: int) -> int:
        if not levels:
            return 0
        return levels[min(max(0, frame), len(levels) - 1)]

    def first_frame(from_sec: float, to_sec: float, pred) -> int | None:
        f0 = int(math.floor(from_sec * fps))
        f1 = int(math.ceil(to_sec * fps))
        for f in range(f0, f1 + 1):
            if f / fps < from_sec - 1e-9:
                continue
            if pred(f):
                return f
        return None

    def add_mascot(t_base: float, hop_land: float, pan: float) -> None:
        """SFX tiap gerakan maskot: mendarat setelah lompat, angkat sayap, bentang sayap.

        Ambang pose HARUS sama dengan OwlMascotOverlay: wing_point saat lt 1.6..3.2
        dan level >= 1, wing_explain saat lt 4.2..6.2 dan level == 2.
        """
        add_ev(t_base + hop_land, "pop", 0.16, pan)
        f_point = first_frame(t_base + 1.6, t_base + 3.2, lambda f: lvl_at(f) >= 1)
        if f_point is not None:
            add_ev(f_point / fps, "swish", 0.12, pan)
        f_explain = first_frame(t_base + 4.2, t_base + 6.2, lambda f: lvl_at(f) == 2)
        if f_explain is not None:
            add_ev(f_explain / fps, "swish", 0.10, -pan)

    for i, s in enumerate(scenes_meta):
        t0 = timeline[i]
        t1 = timeline[i + 1]
        dur = t1 - t0
        t_home = 1.25
        t_out = dur - 0.55
        unsay_start = t_out - 0.28
        t_hand = t_home + 0.85
        t_card = t_home + 1.35
        t_source = min(t_card + 1.90, unsay_start - 1.65)
        pan_side = -0.14 if i % 2 == 0 else 0.14

        add_ev(t0 + 0.14, "whoosh" if i % 2 == 0 else "swish", 0.26 if i % 2 == 0 else 0.28, pan_side)
        add_ev(t0 + 0.58, "swish", 0.14, -pan_side)

        # Maksimal 2 aksen tematik per scene agar tetap jernih & tidak ramai
        txt = s.get("text_lc", "")
        accents = 0
        has_env_sfx = False
        if s["dark"] and accents < 2:
            add_ev(t0, "impact", 0.46, 0.0)
            accents += 1
        if accents < 2 and any(k in txt for k in ("lempeng", "tumbukan", "lipatan", "sesar", "orogenesa", "gunung api", "magma", "perut bumi", "terangkat")):
            add_ev(t0 + 0.30, "rumble", 0.32, 0.0)
            accents += 1
            has_env_sfx = True
        if accents < 2 and any(k in txt for k in ("gletser", "salju", "es ", "membekukan", "khatulistiwa", "albedo")):
            add_ev(t0 + 0.32, "ice", 0.28, -pan_side)
            accents += 1
            has_env_sfx = True
        if accents < 2 and (s["ocean"] or any(k in txt for k in ("fosil", "kerang", "koral", "laut", "samudra", "foraminifera"))):
            add_ev(t0 + 0.34, "water", 0.30, pan_side)
            accents += 1
            has_env_sfx = True
        if accents < 2 and (s["ocean"] or s["forest"]):
            add_ev(t0 + 0.52, "ding", 0.24, 0.10)
            accents += 1
        if accents < 2 and not has_env_sfx and any(k in txt for k in ("batu", "gamping", "karst", "tebing", "carstensz", "monumen")):
            add_ev(t0 + 0.36, "stone", 0.30, -pan_side)
            accents += 1
        if accents < 2 and any(k in txt for k in ("bmkg", "satelit", "kompas", "mesin waktu", "menghitung hari", "ambang", "el nino", "1988", "tersisa")):
            add_ev(t0 + 0.42, "beep", 0.22, 0.12)
            add_ev(t0 + 0.92, "tick", 0.18, -0.12)
            accents += 1

        # Beat 1: scene.name + highlight word pop
        for k, dt in enumerate((0.08, 0.34, 0.60)):
            add_ev(t0 + t_home + dt, "type", 0.15, 0.06 if k % 2 == 0 else -0.06)
        hl_t = t0 + t_home + 0.10 + s["hl_idx"] * 0.042 + 0.30
        add_ev(hl_t, "pop", 0.40, -0.12 if i % 2 == 0 else 0.12)

        # Beat 2: scene.hand
        add_ev(t0 + t_hand + 0.04, "tick", 0.18, 0.08 if i % 2 == 0 else -0.08)
        for k, dt in enumerate((0.30, 0.72, 1.14)):
            add_ev(t0 + t_hand + dt, "type", 0.15, -0.06 if k % 2 == 0 else 0.06)

        # Beat 3: CutBCard masuk, berhenti, badge, & body typing
        card_pan = 0.16 if i % 2 == 0 else -0.16
        add_ev(t0 + t_card + 0.06, "paper", 0.34, card_pan)
        add_ev(t0 + t_card + 0.34, "click", 0.28, card_pan)
        add_ev(t0 + t_card + 0.88, "tick", 0.22, -card_pan * 0.6)
        for k, dt in enumerate((1.55, 2.05, 2.55)):
            t_type = t0 + t_card + dt
            if t_type < t0 + unsay_start - 0.50:
                add_ev(t_type, "type", 0.14, 0.08 if k % 2 == 0 else -0.08)

        # Beat 4: Sumber footer & text exit
        for k, dt in enumerate((0.15, 0.75)):
            add_ev(t0 + t_source + dt, "type", 0.12, -0.06 if k % 2 == 0 else 0.06)
        add_ev(t0 + unsay_start + 0.02, "swish", 0.16, -pan_side)
        add_ev(t1 - 0.22, "whoosh", 0.42, 0.15 if i % 2 == 0 else -0.15)

        # Maskot: lompat-mendarat, angkat sayap, bentang sayap (tiap gerakan)
        add_mascot(t0, 0.5 if i == 0 else 0.75, 0.10 if i % 2 == 0 else -0.10)

    outro_f = round(timeline[-2] * fps)
    add_ev((outro_f + 4) / fps, "paper", 0.30, 0.0)
    add_ev((outro_f + 14) / fps, "ding", 0.38, 0.0)
    for k, dt_f in enumerate((12, 22, 32, 42)):
        add_ev((outro_f + dt_f) / fps, "type", 0.15, 0.06 if k % 2 == 0 else -0.06)
    for pf, pan in ((40, -0.20), (66, 0.0), (82, 0.20)):
        add_ev((outro_f + pf - 2) / fps, "tick", 0.14, pan)
        add_ev((outro_f + pf) / fps, "pop", 0.40, pan)
    add_mascot(timeline[-2], 0.5, 0.08)

    ev.sort(key=lambda item: (item["frame"], item["type"]))
    return {"dur": round(timeline[-1], 2), "fps": fps, "ev": ev}


def envelope(st: np.ndarray, win: float = 0.18) -> np.ndarray:
    from scipy.ndimage import uniform_filter1d
    sq = np.maximum(0.0, uniform_filter1d((st.mean(axis=1) ** 2), size=max(1, int(win * SR))))
    e = np.sqrt(sq)
    return e / (e.max() + 1e-9)


def master_to(src: Path, dst: Path, lufs: float = -14.0, tp: float = -2.8, lra: float = 11.0):
    dst.parent.mkdir(parents=True, exist_ok=True)
    flt = f"loudnorm=I={lufs}:TP={tp}:LRA={lra}"
    r = subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(src), "-af", flt + ":print_format=json", "-f", "null", "-"],
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
    )
    j = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    flt2 = (
        f"{flt}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
        f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
    )
    subprocess.run(
        ["ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-af", flt2, "-ar", str(SR), "-c:a", "pcm_s24le", str(dst)],
        stdin=subprocess.DEVNULL, check=True,
    )
    r = subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(dst), "-af", flt + ":print_format=json", "-f", "null", "-"],
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
    )
    k = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    print(f"master -> {dst}  ({k['input_i']} LUFS, TP {k['input_tp']} dBTP; sebelum {j['input_i']} LUFS)")


def build_mix(
    events_path: Path,
    vo_path: Path,
    out_wav_path: Path,
    work_dir: Path,
    fps: int = 30,
):
    evj = json.loads(events_path.read_text(encoding="utf-8"))
    dur = float(evj["dur"])
    ev = evj["ev"]
    n_samples = int(np.ceil((dur + 0.05) * SR))

    def buf():
        return np.zeros((n_samples, 2), np.float32)

    # 1. Openverse CC0 Foley (peak-aligned to exact video frames; zero background music)
    sfx_cache: dict[str, tuple[np.ndarray, float]] = {}
    F = buf()
    for e in ev:
        kind = e["type"]
        if kind not in sfx_cache:
            x, peak_s, _ = get_sfx(kind)
            sfx_cache[kind] = (x, peak_s)
        x, peak_s = sfx_cache[kind]
        place_at_peak(F, x, peak_s, target_t=e["t"], gain=e.get("gain", 0.5), pan=e.get("pan", 0.0), sr=SR, fps=fps)

    # 2. Voice-over
    V = None
    if vo_path.exists():
        vx, sr = sf.read(vo_path, dtype="float32")
        if vx.ndim > 1:
            vx = vx.mean(axis=1)
        if sr != SR:
            import soxr
            vx = soxr.resample(vx, sr, SR).astype(np.float32)
        vx = compress(norm(vx, 0.9), thr=0.2, ratio=4.0)
        tail = np.zeros_like(vx)
        for d_ms, g in [(8, 0.22), (16, 0.16), (26, 0.11), (38, 0.07)]:
            sh = int(d_ms * 0.001 * SR)
            if sh < len(vx):
                tail[sh:] += vx[:-sh] * g
        vx = norm(vx + tail, 0.9).astype(np.float32)
        vb = buf()
        add(vb, vx, 0.0, gain=1.0, pan=0.0)
        V = room(vb, size=0.20, mix=0.08).astype(np.float32)
        # Gentle ducking on SFX under loud VO so hits stay crisp without overpowering speech
        F *= 1.0 - 0.25 * np.clip(envelope(V, win=0.18) * 2.2, 0.0, 1.0)[:, None]

    stems = dict(
        foley=F * 0.55,
        voice=V * 1.05 if V is not None else None,
    )
    stems_dir = work_dir / "stems"
    stems_dir.mkdir(parents=True, exist_ok=True)
    for old_stem in ("ambience.wav", "music.wav"):
        p = stems_dir / old_stem
        if p.exists():
            p.unlink()

    mix = buf()
    for k, s in stems.items():
        if s is None:
            continue
        sf.write(stems_dir / f"{k}.wav", s, SR)
        mix += s

    for ch in range(2):
        mix[:, ch] = limit(mix[:, ch], 0.55)
    raw_mix = work_dir / "mix_raw.wav"
    sf.write(raw_mix, mix, SR)
    master_to(raw_mix, out_wav_path)
    manifest = load_manifest()
    print("SFX credits:", ", ".join(f"{k}='{manifest[k]['title']}' ({manifest[k]['creator']})" for k in sorted(sfx_cache)))
