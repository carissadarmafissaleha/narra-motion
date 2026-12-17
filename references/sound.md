# Suara — separuh film

> Beberapa prinsip penyutradaraan suara diadaptasi dengan lisensi **CC BY-NC 4.0** (nonkomersial, © Lemomo / LemoLab).
>
> **Standar Default (`style geomotion` / Remotion Studio):** Gunakan `assets/sound/sfx_lib.py` (14 SFX CC0 Openverse peak-aligned di folder `sounds/` bersama, lihat `references/remotion-studio.md` §2 #7) dan `assets/sound/mix_geomotion.py` (**VO + SFX saja tanpa musik latar atau ambience drone**, 100% mandiri tanpa pustaka audio eksternal).

Gambar di `narra-motion` mengikuti hukum `bang-motion`; suaranya memastikan setiap gerakan punya bobot. Penonton memaafkan gambar yang biasa saja, tapi tidak memaafkan suara yang tipis. Urutan penilaian film: **suara, ritme, kamera, penyutradaraan**.

```text
remotion.tsx (timeline NEW[] & REELS_NEW[] + SCENES[])
   ├─► visual : Remotion Studio (frame-pure 30 fps dari useCurrentFrame())
   ├─► VO     : Gemini TTS / rekaman user → sound/prepare_vo.py → sound/vo.wav
   └─► mix_core.py (assets/sound/mix_geomotion.py) + sounds/sfx_lib.py
                 └─ master −14 LUFS / TP −2.8 → <slug>/media/mix.wav & mix_reels.wav
                      ├─ studio : <Audio src={staticFile(`${assetPrefix}/${audioFile}`)} />
                      └─ MP4    : pnpm exec remotion render ... + master-audio.py --check
```

## 1. Prasyarat (100% Mandiri)

- Cukup **Python 3** (`numpy`, `scipy`, `soundfile`, `soxr`) + **`ffmpeg`** di PATH — tanpa repositori/venv audio eksternal apa pun.
- Mesin DSP (`norm`, `compress`, `limit`, `add`, `room`) terpasang langsung di `assets/sound/mix_geomotion.py`, dan SFX CC0 diambil otomatis via `assets/sound/sfx_lib.py` ke `sounds/`.
- Cek cepat paket Python: `python -c "import numpy,scipy,soundfile,soxr"`.

## 2. Setiap aksi yang terlihat punya suara

- Mendarat, kertas dibalik, kartu dikocok, klik UI, pop highlight, kamera whip, maskot melompat/menggerakkan sayap — semuanya punya SFX yang cocok materialnya.
- Pada mode Remotion Studio (`style geomotion`), `parse_edit_timelines()` di `assets/sound/mix_geomotion.py` membaca `NEW`, `REELS_NEW`, `SCENES`, dan `REELS_SCENES` langsung dari `<slug>/remotion.tsx` lalu menyelaraskan puncak RMS 5 ms tiap SFX (`place_at_peak()`) ke frame 30 fps yang tepat (`generate_events()`).
- Untuk fallback HTML/GSAP (`index.html`), tulis `cue(at, jenis, {gain, pan, ...})` **di baris yang sama** dengan tween aksinya supaya retime animasi otomatis mere-time suara.

## 3. Lapisan suara & ducking

| Lapis | Isi | Aturan |
|---|---|---|
| Foley | `sounds/sfx_lib.py` (14 SFX CC0 Openverse) | gerak kamera/UI (`whoosh`, `swish`, `paper`, `click`, `pop`, `tick`, `type`) + maks 2 aksen tematik (`impact`, `ding`, `rumble`, `ice`, `water`, `stone`, `beep`) |
| Maskot | `add_mascot()` di `mix_geomotion.py` | `pop` saat mendarat, `swish` saat `wing_point` / `wing_explain` yang dibaca dari `mascot-lipsync.ts` (bukan ditebak) |
| Voice-over | `sound/vo.wav` & `sound/vo_reels.wav` | dikompres, ekor akustik pendek + room ringan; SFX otomatis di-duck di bawah VO keras (`1 - 0.25 * env`) |

## 4. Ritme & jeda antar-adegan

- Cut adegan jatuh di **jeda senyap VO** dengan panjang **7,00–10,00 detik per adegan** (Reels 9:16 maksimal 175 detik).
- Pastikan tempo membaca nyaman (`directing.md` §7): teks selesai diketik sebelum `unsayStart` agar ada napas sebelum transisi kamera berikutnya.

## 5. Mix & master

- **Bebas white-noise statis ("TV rusak"):** gunakan SFX CC0 nyata dari Openverse (bukan noise bandpass mentah).
- **VO + ekor akustik pendek:** kompres VO (`compress(norm(vx, 0.9), thr=0.2, ratio=4.0)`) lalu tambah ekor akustik 8–38 ms + `room(vb, size=0.20, mix=0.08)` agar jeda konsonan plosif 10 ms tidak terdengar putus patah.
- **Master & True Peak aman AAC:** pre-master limit ke `0.55` lalu two-pass `ffmpeg loudnorm` ke **`-14.0 LUFS`** dan **`tp=-2.8`** (`LRA=11.0`), sehingga setelah encode AAC (`-b:a 256k` pada MP4) true peak tetap aman di sekitar `-2.6 dBTP` (jauh di bawah batas `<= -1.0 dBTP`).
- **Deterministik:** tanpa pengeditan suara di DAW luar — sumber kebenarannya hanya `<slug>/remotion.tsx` + `<slug>/sound/mix_core.py`.

## 6. Voice-over & pembersihan tag TTS

1. Naskah `vo-script.md` memakai format tag ekspresi Gemini TTS **dengan kurung sudut `<...>` (dilarang memakai kurung siku `[...]` agar tidak terbaca di TTS)** tanpa penomoran/heading Markdown:
   - Ekspresi: `<curious, upbeat>`, `<conversational>`, `<amazed>`, `<cheerful, playful>`, `<surprised, energetic>`, `<warm, friendly>`, `<sad>`, `<serious>`, `<dramatic>`.
   - Reaksi/jeda: `<giggle>`, `<chuckle>`, `<sigh>`, `<pause>`, `<short pause>`, `<long pause>`, `<breath>` (hemat saja).
   - Angka dieja dengan kata di teks TTS, ditulis digit di layar.
2. Generate atau simpan rekaman user ke `sound/vo.wav` (16-bit PCM WAV).
3. Dengarkan & jalankan `sound/prepare_vo.py` untuk memangkas tag TTS yang sempat ikut terbaca serta mengunci jeda antar-adegan **7–10 detik** di batas hening `<-38 dB` (fade kosinus `15 ms`) **sebelum** menjalankan `gen-mascot-lipsync.py` dan `sound/mix*.py`.

## 7. Urutan perintah (Windows PowerShell)

```powershell
$SK = "$env:USERPROFILE\.agents\skills\narra-motion"
python "$SK\scripts\gen-mascot-lipsync.py" --vo .\sound\vo.wav --reels-vo .\sound\vo_reels.wav -o .\mascot-lipsync.ts
Copy-Item "$SK\assets\sound\mix_geomotion.py" .\sound\mix_core.py
python .\sound\mix.py          # → .\media\mix.wav (−14 LUFS)
python .\sound\mix_reels.py    # → .\media\mix_reels.wav (−14 LUFS)
python "$SK\scripts\master-audio.py" --check ..\output-youtube.mp4
```

Ubah timeline di `<slug>/remotion.tsx` → jalankan ulang `mix.py` / `mix_reels.py` (lalu re-mux cepat `ffmpeg -c:v copy` bila visual tidak berubah).

## 8. Kredit

Catat sumber SFX CC0 Openverse (dicetak otomatis oleh `mix_geomotion.py` dari `sounds/manifest.json`), model/suara TTS, font, dan aset gambar di `<slug>/CREDITS.md`.
