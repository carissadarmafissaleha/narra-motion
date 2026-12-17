# Penyutradaraan & detail

> Diadaptasi sebagian dengan lisensi **CC BY-NC 4.0** (nonkomersial, © Lemomo / LemoLab).

bang-motion menjaga gambar agar bukan PPT; dokumen ini menjaga **detail**:
benchmark, treatment, alasan setiap shot, performa gerak, waktu baca, loop
review, dan satu ronde perbaikan. Kamu sutradara, bukan demo teknik.

## 1. Benchmark dulu

Sebelum menulis apa pun, pilih 1–2 karya rujukan (film, title sequence, iklan,
game) yang menetapkan standar untuk gaya **dan topik ini** — pilihanmu untuk
film user, bukan rujukan proyek lama. Tulis:

- **Dipelajari**: komposisi, pacing, tata bahasa kamera, logika warna, struktur skor.
- **Tidak diambil**: karakter, desain, melodi, shot spesifik, logo, font
  (sejalan dengan Hukum #3 bang-motion: referensi = ritme, bukan kulit).

## 2. Bentuk cerita

- **Satu subjek, satu tujuan, satu belokan.** Produk/tokoh/gagasan menginginkan
  sesuatu, sesuatu berubah, akhir berbeda dari awal — bahkan untuk opener 30 dtk.
- **Hook di 3 detik pertama.** Tidak ada reveal logo lambat sebelum ada kejadian.
- **Akhir yang bergema**: mengulang pembuka (bookend), mengungkap skala, atau
  aksi yang sama dilakukan benar untuk kedua kalinya.
- **Satu gerak asli medium** di puncak emosi — hanya bisa terjadi di medium ini
  (kertas melipat jadi transisi, garis yang menggambar menjadi logo, UI yang
  meledak jadi grid). Ini = "momen istimewa" style brief.
- **Buang tambahan.** Satu gag yang terbaca di ukuran thumbnail mengalahkan tiga
  yang tidak. Beat yang perlu dijelaskan → hapus.

## 3. TREATMENT.md (sebelum kode, bersama style brief)

Salin `assets/TREATMENT-template.md` ke folder proyek. Isinya:

1. **Tiga kandidat struktur** (beberapa baris masing-masing: perjalanan tunggal,
   sebelum/sesudah, hitung mundur, daftar yang berbelok, estafet benda…) lalu
   yang dipilih + alasan dari topik. Untuk opener: tiga kandidat konsep dari
   `opener-konsep.md` adalah bagian ini. Ide pertama untuk sebuah gaya biasanya
   klisenya.
2. **Logline & arc**: satu kalimat, lalu setup → belokan → akhir.
3. **Benchmark**: dipelajari / tidak diambil.
4. **Shot list**: tiap shot → framing (wide / full / medium / close / insert),
   sudut, gerak kamera (push, pull, pan, track, crane, zoom, whip), durasi, dan
   **kenapa** diambil begitu.
5. **Beat sheet** detik per detik (ini rundown `detik | adegan | kalimat | visual`).
6. **Cue map**: BPM, grid birama, instrumen per segmen, ketukan tempat setiap cut,
   aksi kunci, dan kalimat mendarat (`references/sound.md` §4).
7. **Tabel desain suara**: per segmen → ambience, foley utama, keadaan musik,
   letak 2 hening, J/L-cut.
8. **Desain teks**: tipografi adalah bagian gaya (Hukum #4).

Tunjukkan style brief + treatment ringkas ke user dan tunggu persetujuan
(aturan bang-motion). Merombak treatment murah, merombak kode mahal.

## 4. Buktikan tampilannya

- **Dengan karakter**: model sheet (turnaround, 3–4 ekspresi, 2–3 pose kunci,
  palet) + dua style frame.
- **Tanpa karakter**: tiga style frame dari film, salah satunya shot tanda tangan.

Dirender dengan kode gambar SUNGGUHAN (`snap.mjs` pada scene yang sudah
dibangun), bukan mock-up, lalu dicek terhadap style brief.

## 5. Kamera: setiap shot butuh alasan

- ≥ **empat jenis gerak kamera** berbeda dan perubahan framing nyata. 2D juga
  punya kamera: push, pull, parallax, focus pull, frame di dalam frame.
- **Satu shot tanda tangan** yang diingat: oner, reveal skala, transisi dari
  medium itu sendiri.
- Transisi dirancang DI DALAM medium, satu tata bahasa konsisten — hindari fade
  dan hard cut default (menu `techniques.md` §4c).
- Di momen kunci subjek mengisi ≥ ⅓ tinggi frame, staging jelas, siluet terbaca.

## 6. Performa gerak

- **Antisipasi → aksi → follow-through** pada setiap gerak bermakna. Benda
  mundur sedikit sebelum melesat, melewati target lalu menetap (`back.out`,
  overshoot), bagian lepas (rambut, kabel, label) tertinggal lalu menyusul.
- Tokoh berubah emosi, tidak hanya meluncur melintas layar.
- **Kontinuitas gerak** (rig kode): campur setiap pose dengan keyframe + easing;
  jangan pernah ganti pose di dalam `if` (kecuali pop komedi satu frame yang
  disengaja). Benda yang dipegang duduk DI ANTARA telapak; serah-terima
  menginterpolasi dari telapak ke telapak; benda menggelinding berputar
  sejauh jarak ÷ jari-jari.
- Bahu & lengan dicek di lembar uji aksi besar (meraih, mengangkat, berlari,
  berlutut): urutan rotasi bahu abduksi lalu fleksi (urutan terbalik membuat
  lengan terangkat menyilang jadi X); bahu ikut naik dan maju saat lengan
  terangkat; jangan beri outline pada bagian lengan yang menumpuk badan.
- Cek setiap ekspresi di ukuran akhir, terutama arah alis: "cemas" dan "marah"
  hanya beda satu balikan.

## 7. Tempo untuk penonton, bukan jam

- Variasikan kecepatan: cepat–lambat, satu akselerasi/deselerasi, satu napas.
- Setelah teks selesai animasi masuk, tahan ± **(huruf ÷ 15 + 1,5) dtk**
  (Indonesia/Inggris); minimal 1,5 dtk. Kartu judul ≥ 4 dtk.
- Subtitle (bila diminta) ≥ 1,8 dtk dan ≥ durasi ucapan + 0,6 dtk.
- Kegagalan & gag diberi waktu untuk dipahami.
- Cepat itu boleh — buat cepat dengan lebih sedikit kata per layar, bukan dengan
  memotong sebelum orang selesai membaca.

Cek mekanis: ambil semua `tl` teks masuk/keluar dari timeline dan hitung durasi
tampil penuh vs rumus di atas sebelum snap (tulis di catatan verifikasi).

## 8. Kegagalan yang paling sering

- Subjek terlalu kecil, terlalu jauh, atau terdorong ke tepi frame.
- Terlalu gelap untuk dibaca, atau warna di atas warna yang sama (merah di atas merah).
- Teks/subtitle menutupi subjek.
- Gag atau kegagalan terlalu cepat untuk dipahami.
- Frame kosong di transisi.
- Efek berwaktu (iris, zoom, spotlight, follow cam) yang tidak mengikuti subjek
  setelah kamera bergerak → selalu lewat SATU fungsi dunia → layar, jangan ketik
  koordinat layar manual.
- Aksi besar yang bisu; musik yang menutupi VO; hening yang tidak pernah ada.

## 9. Loop review sebelum menyerahkan

1. **Lembar kontak**: satu frame tiap 1–2 dtk (`snap.mjs`), minimal dua putaran penuh.
2. **Uji layout mekanis**: `node scripts/check-layout.mjs index.html ...` untuk
   memastikan 0 tumpang tindih antar-teks, 0 tumpang tindih teks vs shape box
   (`.cut`, `.grid`), 0 teks keluar frame, dan 0 `<pre>` meluber dari kartu `.doc`.
3. **Strip 0,2 dtk** untuk setiap aksi kunci (serah-terima, jatuh, benturan,
   whip, transisi) — diperbesar.
4. **Audio**: `events.json` dicek terhadap daftar aksi (tak ada aksi besar tanpa
   cue), stem didengar terpisah bila ada keraguan, `master-audio.py --check`
   (−14 LUFS, TP ≤ −1, tanpa frame hitam di MP4).
5. **Bukan proyek sebelumnya / bukan contoh**: bandingkan struktur, pembuka,
   shot tanda tangan, jalur kamera, bentuk skor, penutup dengan opener/contoh
   konsep terdekat — minimal empat dari enam harus berbeda.
6. **Satu ronde perbaikan**: perbaiki semua temuan sekaligus, cek sekali lagi.
   Perbaikan kecil yang muncul di cek kedua (level, satu frame) masuk ronde yang
   sama; yang lebih besar disebut satu baris saat menyerahkan. Catatan user
   sesudah penyerahan = ronde baru: ubah hanya yang diminta.

## 10. Hak & fakta

- Aset hanya CC0 / CC BY / OFL / milik user / hasil generate yang dicatat.
  Semua masuk `CREDITS.md` (sumber + lisensi; instrumen lewat `S.credits()`;
  alat & model generate + tempat prompt disimpan).
- Film yang menyatakan fakta (explainer) menyimpan `FACTS.md`: tiap klaim +
  URL sumber + kutipan kalimatnya.
- Font Google (OFL); untuk MP4 deterministik boleh di-host di folder proyek.
