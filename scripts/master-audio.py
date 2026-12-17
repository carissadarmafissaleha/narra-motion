"""narra-motion · master-audio.py — master audio & QC MP4 lintas platform (jalan di Windows tanpa sh).

  python scripts/master-audio.py <in.wav> <out.wav> [--lufs -14] [--tp -1.5]
      loudnorm dua-pass → WAV 48 kHz 24-bit (dipakai web <audio> dan export-frames.mjs)
  python scripts/master-audio.py --check <film.mp4|mix.wav>
      lapor loudness terintegrasi + true peak (ebur128), dan untuk video: frame hitam (blackdetect)

Hanya butuh ffmpeg di PATH (python apa pun, tanpa paket tambahan).
"""
import json, re, subprocess, sys
from pathlib import Path

def measure(src, flt):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af", flt + ":print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    s = r.stderr
    return json.loads(s[s.rfind("{"):s.rfind("}") + 1])

def master(src, dst, lufs=-14.0, tp=-1.5, lra=11.0):
    flt = f"loudnorm=I={lufs}:TP={tp}:LRA={lra}"
    j = measure(src, flt)
    if float(j["input_i"]) < -60:
        print("PERINGATAN: audio nyaris diam; tidak dinormalisasi."); return 1
    flt2 = (f"{flt}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
            f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-af", flt2,
                    "-ar", "48000", "-c:a", "pcm_s24le", str(dst)], check=True)
    k = measure(dst, flt)
    print(f"master → {dst}: {k['input_i']} LUFS, TP {k['input_tp']} dBTP (sebelum {j['input_i']} LUFS)")
    ok = abs(float(k["input_i"]) - lufs) <= 1.0 and float(k["input_tp"]) <= tp + 0.5
    if not ok: print("PERINGATAN: di luar target ±1 LU / true peak."); return 1
    return 0

def check(src):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", tail); p = re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)
    print(f"loudness: {i.group(1) if i else '?'} LUFS · true peak: {p.group(1) if p else '?'} dBTP (target −14 / ≤ −1)")
    if str(src).lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-vf", "blackdetect=d=0.08:pix_th=0.06", "-an", "-f", "null", "-"],
                           capture_output=True, text=True)
        bl = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)
        print("frame hitam:", "tidak ada" if not bl else ", ".join(f"{a}–{b}s" for a, b in bl))
    return 0

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit(2)
    if a[0] == "--check": sys.exit(check(a[1]))
    opt = lambda k, d: float(a[a.index(k) + 1]) if k in a else d
    sys.exit(master(a[0], a[1], opt("--lufs", -14.0), opt("--tp", -1.5)))
