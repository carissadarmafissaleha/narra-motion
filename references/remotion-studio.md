# Remotion Studio Bersama (`.tsx`, Anti-Timpa Multi-Proyek)

Mode **Remotion Studio** adalah jalur utama di `narra-motion` untuk membangun, mempratinjau secara *live* (lokal & jaringan LAN), dan merender video MP4 serta thumbnail PNG dengan **satu `node_modules` terpusat** di root workspace — mandiri penuh dengan Openverse CC0 SFX + VO.

---

## 1. Struktur Workspace & Aturan Wajib Anti-Timpa (Append-Only)

```text
root-workspace/
├─ package.json              # remotion, @remotion/cli, @remotion/fonts, @remotion/media, react
├─ pnpm-workspace.yaml       # allowBuilds: { esbuild: true }
├─ remotion.config.ts        # Config.setEntryPoint("studio/index.ts")
├─ tsconfig.json             # include: ["studio/**/*", "*/remotion*.tsx"]
├─ studio/
│  ├─ index.ts               # registerRoot(RemotionRoot)
│  ├─ fonts.ts               # loadFont() lokal: Stack Sans Notch, Inter Variable, JetBrains Mono
│  ├─ GeomotionBase.tsx      # mesin bersama style geomotion (SceneSpec, WorldTimeline, OwlMascotOverlay, OutroScene)
│  └─ Root.tsx               # daftar semua proyek dalam <Folder name="<slug>"> terpisah (APPEND-ONLY)
├─ public/
│  ├─ <slug-lama> -> ../<slug-lama>/media   # NTFS junction (Windows) / symlink (macOS/Linux)
│  └─ <slug-baru> -> ../<slug-baru>/media   # nol duplikasi file media
├─ mascot/                   # 12 sprite PNG transparan maskot narator bersama (owl_{left,right}_*.png)
├─ sounds/                   # Library SFX CC0 Openverse bersama (dipakai ulang lintas proyek)
│  ├─ sfx_lib.py
│  └─ manifest.json + *.wav
└─ <slug>/                   # folder terisolasi per judul video
   ├─ TREATMENT.md           # brief, shot list, cue map, desain suara
   ├─ FACTS.md               # fakta bersumber (explainer)
   ├─ vo-script.md           # naskah Gemini TTS
   ├─ CREDITS.md             # atribusi aset, SFX CC0 Openverse & font
   ├─ mascot-lipsync.ts      # VO_LIPSYNC_YT & VO_LIPSYNC_REELS dari scripts/gen-mascot-lipsync.py
   ├─ remotion.tsx           # NEW, REELS_NEW, SCENES, REELS_SCENES + 4 komponen (YT, Reels, Thumb YT/Reels)
   ├─ media/                 # c01-*.png, mix.wav, mix_reels.wav, mascot/owl_*.png
   ├─ out/                   # hasil render final per judul: <slug>-{youtube,reels}.mp4, <slug>-thumb-{youtube,reels}.png & <slug>-judul-deskripsi.md
   └─ sound/
      ├─ prepare_vo.py       # bersihkan tag TTS terucap & kunci batas senyap 7–10 dtk
      ├─ events.json / events_reels.json
      ├─ mix_core.py         # salinan assets/sound/mix_geomotion.py (mandiri)
      └─ mix.py / mix_reels.py
```

**Hukum Anti-Timpa saat membuat judul baru (`<slug>`):**
1. **Jangan buat `node_modules` baru** di dalam folder `<slug>/` — pakai workspace Remotion root bersama.
2. **Jangan pernah menimpa atau menghapus `<Folder>` lama di `studio/Root.tsx`.** Selalu **tambahkan (append)** blok `<Folder name="<slug>">` baru (hanya huruf, angka, dan tanda hubung `-`, tanpa spasi) berisi 4 entri unik:
   - `<Composition id="<slug>-youtube" width={1920} height={1080} fps={30} ... />`
   - `<Composition id="<slug>-reels" width={1080} height={1920} fps={30} ... />`
   - `<Still id="<slug>-thumb-yt" width={1920} height={1080} ... />`
   - `<Still id="<slug>-thumb-reels" width={1080} height={1920} ... />`
3. **Tautkan aset tanpa salin ganda:** buat junction/symlink `public/<slug>` → `<slug>/media`:
   - Windows PowerShell: `cmd /c mklink /J "<root>\public\<slug>" "<root>\<slug>\media"`
   - macOS/Linux: `ln -s "<root>/<slug>/media" "<root>/public/<slug>"`
   Lalu semua `staticFile(...)` di `<slug>/remotion.tsx` wajib memakai prefix `<slug>/...` (`assetPrefix="<slug>"`, `staticFile("<slug>/c01-....png")`).
4. **Gunakan `studio/GeomotionBase.tsx` bersama:** impor `F, FONT_MAIN, FONT_MONO, GeomotionRemotionPiece, SceneSpec` dari `../studio/GeomotionBase` dan `VO_LIPSYNC_YT, VO_LIPSYNC_REELS` dari `./mascot-lipsync`.
5. **Lindungi junction:** **jangan pernah** menjalankan penghapusan rekursif (`Remove-Item -Recurse` / `rm -rf`) ke dalam `public/` karena akan menghapus isi `<slug>/media` aslinya.
6. **Bersihkan junction mati saat menghapus proyek lama:** jika folder `<slug>/` dihapus manual, lepas junction `public\<slug>` (`cmd /c rmdir "public\<slug>"`) dan hapus import-nya dari `studio/Root.tsx` agar bundler Remotion tidak gagal `ENOENT: realpath`.

---

## 2. Standar Video & Aturan Inti `style geomotion`

1. **Frame-pure:** Semua animasi membaca `useCurrentFrame()` + `interpolate(..., { extrapolateLeft: "clamp", extrapolateRight: "clamp" })`. Dilarang memakai `useState`, `useEffect`, `setInterval`, `Date.now()`, atau `Math.random()`.
2. **Background Hitam & Putih + Gradasi Radial Dual-Orb Hidup:** Dasar kanvas tetap `#FFFFFF` (terang) dan `#000000` (gelap) untuk grid, kartu, badge, dan Outro, dilapisi **gradasi radial dual-orb** di belakang grid (persis gaya glow thumbnail) yang bergerak pelan secara deterministik dari `tSec` — memakai warna `accent` scene aktif + komplemen (`#2A8C9E` / `#E5A93C`) dengan intensitas lembut di latar terang (`0.16`/`0.13`) dan lebih dramatis di latar gelap (`0.34`/`0.26`), serta dual-orb lembut di `OutroScene` agar latar selalu terasa hidup tanpa mengganggu kontras teks maupun tepi cutout.
3. **Tipografi (`Stack Sans Notch` + `JetBrains Mono`) & Title Case:**
   - `headline` besar `58px` (portrait) / `62px` (landscape) / `72px` (`topPanorama`), `scene.name` `24px`, `scene.hand` `32/33px` memakai `Stack Sans Notch`.
   - `CutBCard` ringkas (`640×162` landscape / `640×148` portrait), `cardBody` `23/24px`, `cardKicker` & `PillBadge` `18/19px` + footer `Sumber:` `22px` & watermark `GeoMotion ID` memakai `JetBrains Mono`.
   - Wajib `toTitleCase()` dengan daftar akronim tetap kapital (`LGM`, `BMKG`, `BIG`, `BRIN`, `NOAA`, `USGS`, `ESDM`, `EV`, `MDPL`, `VEI`, `SO₂`, `NTB`, `PVMBG` — tambah akronim baru di `studio/GeomotionBase.tsx` jika topik membutuhkannya).
4. **Animasi Typing Bertahap 4 Beat (`tHome = 1.25s`):**
   - Beat 1: `scene.name` + kata `headline` (highlight wipe `scaleX` `0 → 1` dengan moat `6px 18px`)
   - Beat 2: `scene.hand` (`tHome + 0.85`)
   - Beat 3: `CutBCard` (`tHome + 1.35`, bersih tanpa garis loading/progres, `PillBadge` outline) mengetik berurutan `cardKicker` → `cardBadge` → `cardBody`
   - Beat 4: Footer `Sumber:` (`tCard + 1.90`), keluar bersih sebelum push-through (`unsayEnd = tOut - 0.02`).
5. **Ilustrasi Diorama 3D *Paper-Craft / Layered Matte Clay* Tanpa Box:**
   - Gaya seragam dengan maskot burung hantu GeoMotion ID (kontur topografi krem `#F2E6D0`, palet `#3B4D61`, `#2A8C9E`, `#E06A4B`, `#E5A93C`), objek tunggal di atas latar putih `#FFFFFF` polos, tanpa teks/label/bingkai/burung hantu di adegan.
   - Klausul prompt baku:
     > `Tactile 3D paper-craft and layered matte clay diorama illustration in the signature GeoMotion mascot style, rounded geometric layered forms with subtle cream topographic contour line engravings, harmonious palette of slate-navy (#3B4D61), teal-cyan (#2A8C9E), warm coral-orange (#E06A4B), golden-ochre (#E5A93C), and cream-sand (#F2E6D0), soft studio ambient occlusion and gentle rim lighting, single isolated die-cut diorama centered on a pure solid flat white background (#FFFFFF) with generous white margin around all edges, NO owl character, NO text, NO labels, NO numbers, NO borders.`
   - Cutout latar terang memakai `assets/cutout_geomotion.py` (flood-fill tepi + gerbang gradien agar bayangan studio bersih di babak `#000000` tanpa memakan bagian terang/salju).
   - `cutA` selalu di belakang teks (`zIndex: 2`, `CutBCard: 10`, teks: `20`, maskot: `30`) tanpa kotak/border.
6. **Durasi, Jeda Transisi, & Dua Versi:**
   - YouTube (`16:9`, `1920×1080`) **minimal 3 menit** mengikuti VO penuh; wajib dibuka hook kuat tanpa AI slop (contoh: *"Bayangkan..."*, *"Pernahkah kamu membayangkan..."*, *"Di sebuah dunia..."*, *"Mari kita telusuri..."*) dan menjaga retensi penonton.
   - **Perpindahan scene (`NEW` / `REELS_NEW`) wajib memotong di awal jeda kalimat/klausa (`a + 0.15s..mid`, RMS `< -36 dB`)** — jangan memotong di jeda mikro (`< 0.25s`) bila ada jeda kalimat besar (`>= 0.50s`) di dekatnya — supaya kamera `GeomotionBase` (`tOut = dur - 0.55` → `tHome = 1.25`) meluncur selama jeda senyap dan mendarat tepat saat narator memulai kalimat baru.
   - Jika kalimat CTA Outro terlalu pendek (`< 7.00s`), tambahkan padding hening di akhir `vo.wav` lewat `prepare_vo.py` agar Outro mulai tepat pada jeda sebelum CTA tanpa menyeret kalimat konten sebelumnya.
   - Verifikasi 1:1 bahwa setiap `headline`, `hlWord`, `hand`, `cardBody`, dan `img` pada `[t0, t1]` sesuai kata yang benar-benar diucapkan VO di interval tersebut (khususnya Reels: jangan menyalin topik YouTube yang tidak diucapkan di VO Reels).
   - Reels (`9:16`, `1080×1920`) **minimal 120 detik dan maksimal 175 detik**; dialog/VO 100% sinkron dengan visual & teks di layar.
7. **Suara 100% Mandiri — VO + 14 SFX CC0 Openverse Peak-Aligned (Nol Musik Latar):**
   - Seluruh aset mentah dari user (VO `youtube.wav`, `reels.wav` & gambar mentah) ditaruh di `<slug>/media/raw/` — selalu cek `<slug>/media/raw/` terlebih dahulu saat perakitan. Bersihkan tag TTS terucap (`<dramatic>`, `<pause>`, dll.) sebelum lip-sync/mix lewat `sound/prepare_vo.py`.
   - Jalankan `assets/sound/mix_geomotion.py` + `sounds/sfx_lib.py` (`mix.py` & `mix_reels.py` wajib membaca `PROJ / "remotion.tsx"`, bukan `core.tsx`; peak-aligned 30 fps via `place_at_peak()`, master `-14.0 LUFS`, `TP <= -2.5 dBTP`).
8. **Maskot Narator GeoMotion:**
   - 12 sprite PNG transparan (`owl_{left,right}_{closed,talk_half,talk_wide,blink,wing_explain,wing_point}.png`) di `<slug>/media/mascot/`.
   - Bangkitkan `mascot-lipsync.ts` via `python <skill>/scripts/gen-mascot-lipsync.py --vo sound/vo.wav --reels-vo sound/vo_reels.wav -o mascot-lipsync.ts`.
   - Slot tetap per layout portrait (`w` 362–460 px, drift ≤ 24 px, aman dari safe area Reels `x > 940` dan `y > 1600`), plus SFX `pop`/`swish` yang dibaca dari array lip-sync yang sama.
9. **Generate Gambar via Google Flow (skill `aistudio`):**
   - Tulis `<slug>/visual-prompts.md` sebagai blok `/batch`: baris prefix berisi rasio (`16:9`) + gaya bersama, lalu baris bernomor `N. namafile.png — prompt`. Jalankan `node <aistudio>/scripts/flow_batch_image.mjs --input <slug>/visual-prompts.md --output-dir <slug>/media/raw` — skill itu membuka `flow.google.com`, membuat **New project**, mengaktifkan **Flow Agent**, mengantrekan seluruh batch sekali jalan (bukan satu per satu), mengklik **Download project**, lalu mengekstrak zip dan mencocokkan nama file pada ukuran **`Original size`**.
   - Preview parser tanpa membuka browser: tambah `--dry-run` untuk memastikan jumlah prompt, rasio terdeteksi, dan nama file target sudah benar sebelum menghabiskan kuota.
   - Fallback bila kuota *image generation* habis (`429 RESOURCE_EXHAUSTED` / `503`): kirim `visual-prompts.md` siap salin ke user (lengkap dengan nama file target, rasio, dan latar `#FFFFFF` polos) agar user men-generate sendiri dan menaruh hasilnya di `<slug>/media/raw/`.
   - Hapus rekaman browser sementara (`recording*.mp4`) bila tidak diminta user.
10. **Thumbnail YouTube (16:9) & Reels (9:16) Wajib:**
    - Daftarkan sebagai `<Still>` (`<slug>-thumb-yt` & `<slug>-thumb-reels`) di `<slug>/remotion.tsx` dan render ke `<slug>/out/<slug>-thumb-youtube.png` & `<slug>/out/<slug>-thumb-reels.png` dengan `pnpm exec remotion still`, lalu inspeksi visual keduanya dengan `read_file`.
    - **Maskot dan gambar materi dilarang saling menimpa (*overlap*):** pisahkan zona diorama dan maskot (mis. YouTube: diorama di kanan atas `~840×520`, maskot di kanan bawah `~560×436`; Reels: diorama di tengah `top: 650, height: 470`, maskot besar di bawahnya `top: 1130, ~540×420`, bar CTA di `top: 1590`) agar maskot terlihat utuh dan menonjol.
11. **Outro Bersih (Tanpa Subjudul Wajib & Tanpa Duplikasi CTA):**
    - `outroSubtitle` bersifat opsional (jangan tampilkan subjudul topik di Outro kecuali diminta).
    - `ctaText` tidak boleh mengulang kata *"Komen, like, dan ikuti"* karena `OutroScene` sudah menampilkan 3 tombol pill `KOMEN`, `LIKE`, dan `IKUTI` (cukup kalimat penutup seperti *"Jika kamu suka video seperti ini — sampai jumpa di video berikutnya!"*).
12. **Penamaan Output `<slug>` & File Publikasi (`<slug>-judul-deskripsi.md`):**
    - Semua file render di `<slug>/out/` wajib memakai prefix `<slug>` (`<slug>-youtube.mp4`, `<slug>-reels.mp4`, `<slug>-thumb-youtube.png`, `<slug>-thumb-reels.png`) dan wajib menyertakan `<slug>/out/<slug>-judul-deskripsi.md` berisi Judul & Deskripsi siap salin untuk YouTube (16:9, lengkap timestamp chapter akurat & sumber) serta YouTube Shorts / Reels (9:16) tanpa frasa AI slop.

---

## 3. Perintah Preview Live, Typecheck, Render & QC

```powershell
# 1. Validasi TypeScript seluruh proyek di workspace
pnpm exec tsc --noEmit

# 2. Jalankan Remotion Studio live (lokal http://localhost:3000 & LAN http://<IP-LAN>:3000)
pnpm exec remotion studio studio/index.ts --no-open --port=3000

# 3. Render MP4 final YouTube (16:9) & Reels (9:16) ke <slug>/out/ (wajib pakai prefix <slug>)
New-Item -ItemType Directory -Force -Path <slug>/out | Out-Null
pnpm exec remotion render studio/index.ts <slug>-youtube <slug>/out/<slug>-youtube.mp4 --codec=h264 --crf=16
pnpm exec remotion render studio/index.ts <slug>-reels <slug>/out/<slug>-reels.mp4 --codec=h264 --crf=16

# 4. Render Thumbnail PNG (1 frame) ke <slug>/out/
pnpm exec remotion still studio/index.ts <slug>-thumb-yt <slug>/out/<slug>-thumb-youtube.png
pnpm exec remotion still studio/index.ts <slug>-thumb-reels <slug>/out/<slug>-thumb-reels.png

# 5. Cek loudness (-14 LUFS, TP <= -1 dBTP) & frame hitam
python <skill>/scripts/master-audio.py --check <slug>/out/<slug>-youtube.mp4
python <skill>/scripts/master-audio.py --check <slug>/out/<slug>-reels.mp4
```

- **Jika merender dari Remotion Studio UI:** arahkan kolom *Output location* ke `<slug>/out/<slug>-youtube.mp4` (atau `<slug>-reels.mp4` / `<slug>-thumb-*.png`) karena default Studio menulis ke `out/` di root workspace.
- **Re-mux audio cepat (tanpa render ulang video):**
  `ffmpeg -y -i <slug>/out/<slug>-youtube.mp4 -i <slug>/media/mix.wav -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart <slug>/out/<slug>-youtube-new.mp4`
- **Verifikasi visual wajib:** buka komposisi baru di Remotion Studio (`http://localhost:3000`) pada frame kunci (mis. frame 150) untuk memastikan nol error console/404, atau render beberapa frame still lalu inspeksi dengan `read_file`.
- **Bersih-bersih proyek:** hapus file sementara (`media/raw/`, `sound/out/`, `frames-*`, `raw-*.mp4`) setelah final, **tanpa** menyentuh `sounds/` bersama maupun junction `public/<slug>`.
