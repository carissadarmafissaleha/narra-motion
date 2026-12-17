# narra-motion

Skill agent (format Agent Skills) mandiri yang menggabungkan:

- **Gambar & edit** dari [bang-motion](https://github.com/bangtutorial/bang-motion) 1.19.0 (Bang Tutorial, MIT):
  hukum anti-PPT, timeline deterministik, starter opener/explainer, teknik, AE bridge, generator Google.
- **Suara mandiri (Openverse CC0 SFX + VO)**:
  `assets/sound/mix_geomotion.py` + `assets/sound/sfx_lib.py` (VO + 14 Openverse CC0 SFX peak-aligned 30 fps, master `-14 LUFS`, nol musik latar dan tanpa pustaka audio eksternal).
- **Preview & Render dengan Remotion Studio bersama**:
  satu `node_modules` terpusat di root workspace (`studio/GeomotionBase.tsx`, `studio/Root.tsx`), tiap judul video terisolasi di `<slug>/remotion.tsx` + `<Folder name="<slug>">` (append-only, tidak pernah menimpa proyek lama), bisa diakses lokal maupun LAN.

Lokasi instalasi global: `~/.agents/skills/narra-motion` (dan `~/.gemini/config/skills/narra-motion`).

## Isi

```text
narra-motion/
├─ SKILL.md                         instruksi utama (bang-motion + suara mandiri + Remotion Studio)
├─ README.md
├─ LICENSE                          MIT (dual notice: Bang Tutorial + carissadarmafissaleha)
├─ requirements.txt                 dependency Python
├─ install.ps1 / install.sh         installer 1-klik (menautkan ke ~/.agents & ~/.gemini)
├─ references/
│  ├─ remotion-studio.md            panduan Remotion Studio bersama (anti-timpa, junction media, render MP4/PNG)
│  ├─ sound.md                      pipeline suara mandiri (VO + 14 Openverse CC0 SFX peak-aligned, -14 LUFS)
│  ├─ directing.md                  benchmark, treatment, kamera, performa, waktu baca, review
│  └─ (anti-ppt, techniques, opener-konsep, explainer, kartun-panggung, architecture, ae-bridge, roadmap)
├─ assets/
│  ├─ starter-*.html                starter bang-motion HTML/GSAP (fallback satu-berkas)
│  ├─ cutout_geomotion.py           cutout studio bersih untuk diorama 3D matte clay/paper-craft
│  ├─ brand.css                     templat font lokal Stack Sans Notch, Inter Variable, JetBrains Mono
│  ├─ sound/mix_geomotion.py        peracik suara mandiri (VO + Openverse CC0 SFX, -14 LUFS)
│  ├─ sound/sfx_lib.py              auto-fetch & cache Openverse CC0 + place_at_peak() 30 fps
│  └─ TREATMENT-template.md
└─ scripts/
   ├─ gen-mascot-lipsync.py         kuantisasi energi VO -> string lip-sync maskot 30 fps
   ├─ export-events.mjs             window.EV -> sound/events.json (mode HTML/GSAP)
   ├─ check-layout.mjs              cek overlap teks/shape & overflow
   ├─ master-audio.py               loudnorm dua-pass + --check
   └─ (export-frames, snap, google-gen, vo-pauses, serve, kepala-ekspresi, ae/bridge)
```

## Ketergantungan

- **Menonton hasil HTML fallback:** hanya browser modern.
- **Produksi Video Mode Standar (Remotion Studio / `style geomotion`):**
  - `node` + `pnpm` + `ffmpeg` di PATH
  - Python 3 + `numpy`, `scipy`, `soundfile`, `soxr`, `pillow`:
    ```sh
    pip install -r requirements.txt
    ```
  - Mesin DSP ringkas terpasang langsung di `assets/sound/mix_geomotion.py`, dan SFX diambil otomatis (CC0) lewat `assets/sound/sfx_lib.py`.
- **`scripts/kepala-ekspresi.py` dan `scripts/google-gen.py`:** butuh `opencv-python` (sudah termasuk di `requirements.txt`).
- **AE bridge (`scripts/ae/bridge/`) saja:** butuh `npm install` di folder itu — `puppeteer` akan mengunduh Chromium sendiri (~150 MB).
- **`scripts/google-gen.py`:** butuh paket `google-genai` (sudah termasuk di `requirements.txt`) + variabel lingkungan `GEMINI_API_KEY` (atau `GOOGLE_API_KEY`). Kunci **tidak pernah** disimpan di repo; script berhenti kalau variabelnya kosong.

### Dependensi skill lain

- **[`aistudio`](https://github.com/carissadarmafissaleha/aistudio-skills)** — dipakai untuk generate gambar/maskot lewat Google Flow (`/batch` → `Original size`). Skill ini mengemudikan Chrome lewat CDP, jadi tidak bergantung pada plugin tertentu. Tanpa `aistudio`, jalur Flow di `references/remotion-studio.md` §2 #9 tidak tersedia — fallback-nya tetap jalan: kirim `visual-prompts.md` siap salin ke user.
- **`ffmpeg`** dipakai oleh `mix_geomotion.py`, `master-audio.py`, dan `export-frames.mjs`.

### Catatan portabilitas

`SKILL.md` masih merujuk permukaan tool **Google Antigravity** (`ask_question`, `invoke_subagent`, subagent `image-generator`, **Google Veo**) di beberapa bagian — total ~46 rujukan di 6 file. Skill ini tetap berjalan di agent lain karena setiap jalur punya fallback lokal (`scripts/google-gen.py`, prompt batch siap salin), tapi untuk port penuh ke Qoder/Claude Code bagian-bagian itu perlu dipetakan ulang ke tool yang setara.

## Memasang di Perangkat Baru (Antigravity / `agy`)

Clone repo ini lalu jalankan installer 1-klik agar skill otomatis tertaut ke `~/.agents/skills/narra-motion` & `~/.gemini/config/skills/narra-motion`:

**Windows (PowerShell):**
```powershell
git clone https://github.com/carissadarmafissaleha/narra-motion.git "$env:USERPROFILE\.agents\skills\narra-motion"
Set-Location "$env:USERPROFILE\.agents\skills\narra-motion"
.\install.ps1
```

**macOS / Linux:**
```sh
git clone https://github.com/carissadarmafissaleha/narra-motion.git ~/.agents/skills/narra-motion
cd ~/.agents/skills/narra-motion
sh install.sh
```

## Lisensi

**MIT untuk seluruh repo** — lihat `LICENSE`. Hak cipta dibagi dua:

| Pemegang | Cakupan |
| --- | --- |
| © 2026 Bang Tutorial | Bagian turunan [bang-motion](https://github.com/bangtutorial/bang-motion) 1.19.0 (MIT): hukum anti-PPT & timeline deterministik, `assets/starter-*.html`, AE bridge, generator Google, materi referensi visual |
| © 2026 carissadarmafissaleha | Tambahan asli narra-motion: pipeline suara mandiri Openverse CC0, integrasi Remotion Studio, dan workflow `SKILL.md` yang menggabungkan keduanya |

Boleh dipakai, diubah, dan dikomersialkan. Satu kewajiban: **atribusi MIT bang-motion di header `assets/starter-*.html` harus dipertahankan.**

### Tidak ada materi nonkomersial di repo ini

`references/directing.md` dan `references/sound.md` sebelumnya memuat adaptasi docs Lemo-Opuscar (Lemomo / LemoLab) berlisensi **CC BY-NC 4.0**, yang tidak kompatibel dengan MIT dan melarang pemakaian komersial. Keduanya **sudah ditulis ulang sebagai dokumentasi asli narra-motion** dan kini MIT seperti sisanya.

Yang dipertahankan dari versi lama: penomoran section (§1–§10 dan §1–§8) karena `SKILL.md` merujuknya 29 kali sebagai acuan kerja (`sound.md §2 §4 §5 §6 §8`, `directing.md §6 §7 §9`), seluruh fakta teknis tentang kode skill ini (nama fungsi, parameter DSP, target LUFS, urutan perintah), dan semua tautan silang ke tool sendiri.
