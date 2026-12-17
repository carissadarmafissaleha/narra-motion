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
├─ LICENSE                          MIT + pengecualian CC BY-NC (lihat bagian Lisensi)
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

## Lisensi — baca ini, cakupannya tidak seragam

Repo ini **bukan MIT penuh**. Rinciannya ada di `LICENSE`.

| Cakupan | Lisensi |
| --- | --- |
| Semua kode & aset, **kecuali** dua file di bawah | **MIT** — © 2026 Bang Tutorial (bagian turunan [bang-motion](https://github.com/bangtutorial/bang-motion) 1.19.0) dan © 2026 carissadarmafissaleha (tambahan asli narra-motion) |
| `references/directing.md`<br>`references/sound.md` | **CC BY-NC 4.0** — © Lemomo / LemoLab. Memuat adaptasi sebagian teks mereka. **Nonkomersial, dan tidak disublisensikan sebagai MIT.** |

Artinya:

- Boleh pakai, ubah, dan komersialkan **kode dan asetnya** (starter HTML, script Python/Node, pipeline suara, integrasi Remotion Studio).
- **Tidak boleh** memakai `references/directing.md` dan `references/sound.md` untuk keperluan komersial. Keduanya tetap tunduk pada [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/legalcode) — lihat baris atribusi di bagian atas masing-masing file.
- Atribusi MIT bang-motion di header `assets/starter-*.html` wajib dipertahankan.

Kedua file CC BY-NC itu **sengaja tetap disertakan** karena `SKILL.md` merujuknya 29 kali sebagai acuan kerja (Hukum #5, langkah `0b`/`5b`/`6b`, `sound.md §2 §5 §6 §8`, `directing.md §6 §7 §9`). Mengeluarkannya akan membuat skill tidak bisa menjalankan pipeline suara dan penyutradaraannya.
