# Suara — separuh film

> **Dokumen asli narra-motion.** Ditulis untuk pipeline suara skill ini; tidak memuat teks pihak ketiga. Lisensi: MIT (lihat `LICENSE`).
>
> **Standar Default (`style geomotion` / Remotion Studio):** Gunakan `assets/sound/sfx_lib.py` (14 SFX CC0 Openverse peak-aligned di folder `sounds/` bersama, lihat `references/remotion-studio.md` §2 #7) dan `assets/sound/mix_geomotion.py` (**VO + SFX saja tanpa musik latar atau ambience drone**, 100% mandiri tanpa pustaka audio eksternal).

Visual skill ini mengikuti hukum `bang-motion`. Dokumen ini mengurusi sisi lainnya:
membuat setiap gerakan terdengar punya massa. Gambar yang kurang menarik masih
ditoleransi penonton; campuran audio yang tipis membuat mereka menutup video
sebelum mereka bisa menjelaskan kenapa. Karena itu audio diperiksa lebih dulu,
lalu ritme, lalu kamera, lalu penyutradaraan.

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

Pipeline ini sengaja tidak bergantung pada DAW, plugin, atau repositori audio luar.

- **Python 3** dengan `numpy`, `scipy`, `soundfile`, `soxr`, plus **`ffmpeg`** di PATH.
- Seluruh mesin DSP (`norm`, `compress`, `limit`, `add`, `room`) hidup di dalam `assets/sound/mix_geomotion.py`. SFX CC0 ditarik otomatis oleh `assets/sound/sfx_lib.py` ke `sounds/`.
- Cek cepat sebelum mulai: `python -c "import numpy,scipy,soundfile,soxr"`. Kalau ini gagal, hentikan di sini — `pip install -r requirements.txt`.

## 2. Setiap aksi yang terlihat punya suara

Aturan kerjanya satu: kalau mata melihat sesuatu bergerak, telinga harus
mendengar sesuatu terjadi. Mendarat, kertas dibalik, kartu dikocok, klik UI,
pop highlight, whip kamera, maskot yang melompat atau mengepakkan sayap —
masing-masing butuh SFX yang materialnya cocok. Aksi besar yang bisu terdengar
seperti bug, bukan seperti pilihan artistik.

Cara skill ini menegakkannya:

- **Mode Remotion Studio (`style geomotion`)** — `parse_edit_timelines()` di `assets/sound/mix_geomotion.py` membaca `NEW`, `REELS_NEW`, `SCENES`, dan `REELS_SCENES` langsung dari `<slug>/remotion.tsx`. `generate_events()` lalu menempatkan puncak RMS 5 ms tiap SFX ke frame 30 fps yang tepat lewat `place_at_peak()`. Karena sumbernya timeline itu sendiri, suara tidak bisa bergeser dari gambar.
- **Fallback HTML/GSAP (`index.html`)** — tulis `cue(at, jenis, {gain, pan, ...})` **di baris yang sama** dengan tween aksinya. Menempelkannya ke tween berarti me-retime animasi otomatis me-retime suara; memisahkannya ke blok lain berarti keduanya pasti berpisah saat revisi.

## 3. Lapisan suara & ducking

Tiga lapis, masing-masing dengan tugas yang tidak boleh saling tumpang:

| Lapis | Isi | Aturan |
|---|---|---|
| Foley | `sounds/sfx_lib.py` (14 SFX CC0 Openverse) | gerak kamera/UI (`whoosh`, `swish`, `paper`, `click`, `pop`, `tick`, `type`) + maks 2 aksen tematik (`impact`, `ding`, `rumble`, `ice`, `water`, `stone`, `beep`) |
| Maskot | `add_mascot()` di `mix_geomotion.py` | `pop` saat mendarat, `swish` saat `wing_point` / `wing_explain` yang dibaca dari `mascot-lipsync.ts` (bukan ditebak) |
| Voice-over | `sound/vo.wav` & `sound/vo_reels.wav` | dikompres, ekor akustik pendek + room ringan; SFX otomatis di-duck di bawah VO keras (`1 - 0.25 * env`) |

Ducking dihitung dari envelope VO, bukan dijadwalkan manual — jadi VO selalu
menang tanpa ada yang perlu mengingat di mana VO berada.

## 4. Ritme & jeda antar-adegan

- Cut adegan jatuh di **jeda senyap VO**, bukan di tengah kata. Panjang **7,00–10,00 detik per adegan**; Reels 9:16 maksimal 175 detik.
- Tempo membaca harus nyaman (rumus dan cara ceknya di `directing.md` §7): teks selesai diketik sebelum `unsayStart`, supaya ada napas sebelum transisi kamera berikutnya.

## 5. Mix & master

Empat keputusan yang menentukan apakah hasilnya terdengar profesional atau amatir:

- **Jangan pakai white-noise statis.** Noise bandpass mentah terdengar seperti TV rusak. Ambil SFX CC0 nyata dari Openverse.
- **VO dapat ekor akustik, bukan dibiarkan kering.** Kompres dulu (`compress(norm(vx, 0.9), thr=0.2, ratio=4.0)`), lalu tambah ekor akustik 8–38 ms dan `room(vb, size=0.20, mix=0.08)`. Tanpa ini, jeda konsonan plosif 10 ms terdengar putus patah.
- **Master aman untuk AAC.** Pre-master limit ke `0.55`, lalu two-pass `ffmpeg loudnorm` ke **`-14.0 LUFS`**, **`tp=-2.8`**, `LRA=11.0`. Setelah encode AAC (`-b:a 256k` pada MP4) true peak mendarat sekitar `-2.6 dBTP` — jauh di bawah batas `<= -1.0 dBTP`.
- **Deterministik.** Tidak ada pengeditan suara di DAW luar. Sumber kebenaran hanya `<slug>/remotion.tsx` + `<slug>/sound/mix_core.py`, sehingga render ulang selalu menghasilkan mix yang sama.

## 6. Voice-over & pembersihan tag TTS

1. Naskah `vo-script.md` memakai tag ekspresi Gemini TTS **dengan kurung sudut `<...>`**. Jangan pakai kurung siku `[...]` — kurung siku ikut terbaca keras oleh TTS. Jangan pakai penomoran atau heading Markdown.
   - Ekspresi: `<curious, upbeat>`, `<conversational>`, `<amazed>`, `<cheerful, playful>`, `<surprised, energetic>`, `<warm, friendly>`, `<sad>`, `<serious>`, `<dramatic>`.
   - Reaksi/jeda: `<giggle>`, `<chuckle>`, `<sigh>`, `<pause>`, `<short pause>`, `<long pause>`, `<breath>` — pakai hemat.
   - Angka **dieja dengan kata** di teks TTS, tapi **ditulis digit** di layar.
2. Generate, atau simpan rekaman user, ke `sound/vo.wav` sebagai 16-bit PCM WAV.
3. **Dengarkan hasilnya dulu**, lalu jalankan `sound/prepare_vo.py`. Tugasnya memangkas tag TTS yang sempat ikut terbaca dan mengunci jeda antar-adegan **7–10 detik** pada batas hening `<-38 dB` (fade kosinus `15 ms`). Langkah ini wajib **sebelum** `gen-mascot-lipsync.py` dan `sound/mix*.py` — kalau VO berubah setelahnya, lip-sync dan mix harus diulang dari awal.

## 7. Urutan perintah (Windows PowerShell)

```powershell
$SK = "$env:USERPROFILE\.agents\skills\narra-motion"
python "$SK\scripts\gen-mascot-lipsync.py" --vo .\sound\vo.wav --reels-vo .\sound\vo_reels.wav -o .\mascot-lipsync.ts
Copy-Item "$SK\assets\sound\mix_geomotion.py" .\sound\mix_core.py
python .\sound\mix.py          # → .\media\mix.wav (−14 LUFS)
python .\sound\mix_reels.py    # → .\media\mix_reels.wav (−14 LUFS)
python "$SK\scripts\master-audio.py" --check ..\output-youtube.mp4
```

Ubah timeline di `<slug>/remotion.tsx` → jalankan ulang `mix.py` / `mix_reels.py`, lalu re-mux cepat dengan `ffmpeg -c:v copy` bila visualnya tidak berubah.

## 8. Kredit

Catat di `<slug>/CREDITS.md`: sumber SFX CC0 Openverse (dicetak otomatis oleh `mix_geomotion.py` dari `sounds/manifest.json`), model dan suara TTS, font, serta aset gambar. SFX CC0 tetap butuh pencatatan sumber meski tidak butuh izin — itu yang membuat klaim "100% mandiri" bisa dipertanggungjawabkan.
