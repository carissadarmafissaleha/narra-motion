# Penyutradaraan & detail

> **Dokumen asli narra-motion.** Ditulis untuk workflow skill ini; tidak memuat teks pihak ketiga. Lisensi: MIT (lihat `LICENSE`).

`bang-motion` menjaga agar gambarnya bukan PPT. Dokumen ini menjaga lapis
satunya lagi: apakah ada alasan di balik setiap pilihan. Benchmark, treatment,
alasan tiap shot, performa gerak, waktu baca, loop review, dan satu ronde
perbaikan. Posisimu sutradara — bukan orang yang sedang memamerkan teknik.

## 1. Benchmark dulu

Sebelum menulis apa pun, pilih 1–2 karya rujukan (film, title sequence, iklan,
game) yang menetapkan standar untuk **gaya sekaligus topik ini**. Rujukan
dipilih untuk film user yang sedang dikerjakan, bukan diambil dari proyek
sebelumnya. Tulis dua kolom:

- **Dipelajari** — komposisi, pacing, tata bahasa kamera, logika warna, struktur skor.
- **Tidak diambil** — karakter, desain, melodi, shot spesifik, logo, font.

Pembagian ini yang dimaksud Hukum #3 `bang-motion`: dari referensi kamu ambil
ritmenya, bukan kulitnya.

## 2. Bentuk cerita

- **Satu subjek, satu tujuan, satu belokan.** Produk, tokoh, atau gagasan itu menginginkan sesuatu; sesuatu berubah; akhirnya berbeda dari awalnya. Ini berlaku juga untuk opener 30 detik.
- **Hook di 3 detik pertama.** Jangan ada reveal logo yang lambat sebelum ada kejadian.
- **Akhir yang bergema** — mengulang pembuka (bookend), mengungkap skala, atau aksi yang sama dilakukan dengan benar untuk kedua kalinya.
- **Satu gerak yang hanya bisa terjadi di medium ini**, diletakkan di puncak emosi: kertas melipat menjadi transisi, garis yang menggambar dirinya menjadi logo, UI yang meledak menjadi grid. Inilah "momen istimewa" di style brief.
- **Buang tambahan.** Satu gag yang terbaca di ukuran thumbnail mengalahkan tiga yang tidak terbaca. Beat yang perlu dijelaskan supaya lucu → hapus beat-nya.

## 3. TREATMENT.md (sebelum kode, bersama style brief)

Salin `assets/TREATMENT-template.md` ke folder proyek, lalu isi:

1. **Tiga kandidat struktur** — beberapa baris masing-masing (perjalanan tunggal, sebelum/sesudah, hitung mundur, daftar yang berbelok, estafet benda…), lalu yang dipilih beserta alasan yang berangkat dari topik. Untuk opener, tiga kandidat konsep dari `opener-konsep.md` mengisi bagian ini. Ingat: ide pertama untuk sebuah gaya biasanya klisenya.
2. **Logline & arc** — satu kalimat, lalu setup → belokan → akhir.
3. **Benchmark** — dipelajari / tidak diambil.
4. **Shot list** — tiap shot: framing (wide / full / medium / close / insert), sudut, gerak kamera (push, pull, pan, track, crane, zoom, whip), durasi, dan **kenapa** diambil begitu.
5. **Beat sheet** detik per detik — inilah rundown `detik | adegan | kalimat | visual`.
6. **Cue map** — BPM, grid birama, instrumen per segmen, serta ketukan tempat setiap cut, aksi kunci, dan kalimat mendarat (`references/sound.md` §4).
7. **Tabel desain suara** — per segmen: ambience, foley utama, keadaan musik, letak 2 hening, J/L-cut.
8. **Desain teks** — tipografi adalah bagian dari gaya (Hukum #4).

Tunjukkan style brief + treatment ringkas ke user dan **tunggu persetujuan**
(aturan `bang-motion`). Alasannya ekonomi, bukan sopan santun: merombak
treatment itu murah, merombak kode itu mahal.

## 4. Buktikan tampilannya

- **Ada karakter** — model sheet (turnaround, 3–4 ekspresi, 2–3 pose kunci, palet) ditambah dua style frame.
- **Tanpa karakter** — tiga style frame dari filmnya, salah satunya shot tanda tangan.

Semuanya dirender dengan **kode gambar yang sungguhan** (`snap.mjs` pada scene
yang sudah dibangun), bukan mock-up. Lalu dicocokkan ke style brief. Mock-up
menjanjikan hal yang tidak akan ditepati oleh kode.

## 5. Kamera: setiap shot butuh alasan

- Gunakan **≥ empat jenis gerak kamera** yang berbeda, dengan perubahan framing yang nyata. Medium 2D juga punya kamera: push, pull, parallax, focus pull, frame di dalam frame.
- Siapkan **satu shot tanda tangan** yang akan diingat orang: oner, reveal skala, atau transisi yang lahir dari mediumnya sendiri.
- Rancang transisi **di dalam medium**, dengan satu tata bahasa yang konsisten. Hindari fade dan hard cut sebagai default — menunya ada di `techniques.md` §4c.
- Di momen kunci, subjek mengisi **≥ ⅓ tinggi frame**, staging-nya jelas, siluetnya terbaca.

## 6. Performa gerak

- **Antisipasi → aksi → follow-through** untuk setiap gerak yang bermakna. Benda mundur sedikit sebelum melesat, melewati target lalu menetap (`back.out`, overshoot), dan bagian yang lepas (rambut, kabel, label) tertinggal lalu menyusul.
- Tokoh **berubah emosi**, bukan sekadar meluncur melintasi layar.
- **Kontinuitas gerak lewat rig kode**: campur setiap pose dengan keyframe + easing. Jangan pernah mengganti pose di dalam `if`, kecuali pop komedi satu frame yang memang disengaja. Benda yang dipegang duduk **di antara** dua telapak; serah-terima menginterpolasi dari telapak ke telapak; benda yang menggelinding berputar sejauh jarak ÷ jari-jari.
- **Bahu dan lengan** diuji di lembar aksi besar (meraih, mengangkat, berlari, berlutut). Urutan rotasi bahu adalah abduksi lalu fleksi — urutan terbalik membuat lengan terangkat menyilang jadi bentuk X. Bahu ikut naik dan maju saat lengan terangkat. Jangan beri outline pada bagian lengan yang menumpuk badan.
- **Cek setiap ekspresi di ukuran tayang akhir**, terutama arah alis: "cemas" dan "marah" hanya berbeda satu balikan.

## 7. Tempo untuk penonton, bukan jam

- **Variasikan kecepatan**: cepat–lambat, satu akselerasi atau deselerasi, satu napas.
- Setelah animasi teks masuk selesai, tahan **± (huruf ÷ 15 + 1,5) detik** untuk Indonesia/Inggris; minimal 1,5 detik. Kartu judul ≥ 4 detik.
- Subtitle (bila diminta) ≥ 1,8 detik dan ≥ durasi ucapan + 0,6 detik.
- Kegagalan dan gag diberi waktu untuk dipahami.
- Cepat itu boleh. Cara membuatnya cepat adalah **memper sedikit kata per layar**, bukan memotong sebelum orang selesai membaca.

Cek mekanisnya: kumpulkan semua `tl` teks masuk/keluar dari timeline, hitung
durasi tampil penuh terhadap rumus di atas **sebelum** snap, dan tulis
hasilnya di catatan verifikasi.

## 8. Kegagalan yang paling sering

- Subjek terlalu kecil, terlalu jauh, atau terdorong ke tepi frame.
- Terlalu gelap untuk dibaca, atau warna di atas warna yang sama (merah di atas merah).
- Teks atau subtitle menutupi subjek.
- Gag atau kegagalan lewat terlalu cepat untuk dipahami.
- Frame kosong di transisi.
- Efek berwaktu (iris, zoom, spotlight, follow cam) yang tidak mengikuti subjek setelah kamera bergerak. Sebabnya hampir selalu sama: koordinat layar diketik manual. Lewatkan semuanya lewat **satu** fungsi dunia → layar.
- Aksi besar yang bisu; musik yang menutupi VO; hening yang tidak pernah ada.

## 9. Loop review sebelum menyerahkan

1. **Lembar kontak** — satu frame tiap 1–2 detik (`snap.mjs`), ditonton minimal dua putaran penuh.
2. **Uji layout mekanis** — `node scripts/check-layout.mjs index.html ...` harus menghasilkan 0 tumpang tindih antar-teks, 0 tumpang tindih teks vs shape box (`.cut`, `.grid`), 0 teks keluar frame, dan 0 `<pre>` meluber dari kartu `.doc`.
3. **Strip 0,2 detik** untuk setiap aksi kunci (serah-terima, jatuh, benturan, whip, transisi), dilihat dalam keadaan diperbesar.
4. **Audio** — `events.json` dicocokkan dengan daftar aksi (tidak boleh ada aksi besar tanpa cue); stem didengar terpisah bila ada keraguan; `master-audio.py --check` harus lolos (−14 LUFS, TP ≤ −1, tanpa frame hitam di MP4).
5. **Bukan proyek sebelumnya, bukan contoh** — bandingkan struktur, pembuka, shot tanda tangan, jalur kamera, bentuk skor, dan penutup terhadap opener atau contoh konsep yang paling mirip. Minimal **empat dari enam** harus berbeda.
6. **Satu ronde perbaikan** — perbaiki semua temuan sekaligus, lalu cek sekali lagi. Perbaikan kecil yang baru muncul di cek kedua (level, satu frame) masuk ke ronde yang sama; yang lebih besar disebut satu baris saat menyerahkan. Catatan user **sesudah** penyerahan dihitung sebagai ronde baru: ubah hanya yang diminta.

## 10. Hak & fakta

- Aset hanya dari **CC0 / CC BY / OFL / milik user / hasil generate yang dicatat**. Semuanya masuk `CREDITS.md`: sumber + lisensi, instrumen lewat `S.credits()`, serta alat dan model generate beserta tempat prompt-nya disimpan.
- Film yang menyatakan fakta (explainer) menyimpan **`FACTS.md`**: tiap klaim + URL sumber + kutipan kalimatnya.
- Font Google berlisensi OFL; untuk MP4 yang deterministik boleh di-host di folder proyek.
