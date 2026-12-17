"""
Generator aset Google & pemroses cutout lokal untuk Bang Motion di Antigravity.

Mendukung 4 perintah:
  1. image  — Generate gambar via Google Gemini Image (Nano Banana) atau Imagen 3
              (mendukung gambar referensi untuk konsistensi karakter/gaya).
  2. cutout — Hapus latar (AI via rembg ATAU flood-fill latar putih polos) +
              otomatis pangkas margin transparan (alpha bounding box) agar ukuran CSS = isi.
  3. video  — Generate klip video MP4 via Google Veo (text-to-video atau image-to-video).
  4. tts    — Generate suara Voice-Over (WAV) via Gemini Native TTS.

Prasyarat:
  pip install google-genai pillow numpy opencv-python
  (opsional untuk hapus latar foto rumit: pip install rembg)
  Set environment variable: GEMINI_API_KEY=...

Contoh pakai:
  # 1. Generate ilustrasi / foto studio (Nano Banana / Imagen)
  python scripts/google-gen.py image "flat vector illustration of a cargo ship, isolated on pure white" -o assets/kapal.png
  python scripts/google-gen.py image "studio photo of a smiling woman pointing right, plain white background" --ref assets/persona.png -o assets/pose2.png
  python scripts/google-gen.py image "studio product photo of a wooden gavel, isolated on pure white" --model imagen-3.0-generate-002 --aspect 1:1 -o assets/palu.png

  # 2. Hapus latar + pangkas bbox alpha otomatis
  python scripts/google-gen.py cutout assets/kapal.png assets/palu.png --mode white
  python scripts/google-gen.py cutout assets/foto-arsip.jpg --mode rembg -o assets/foto-cut.png

  # 3. Generate klip video (Google Veo)
  python scripts/google-gen.py video "cinematic slow camera push into a glowing server rack" --image assets/frame-awal.png --aspect 16:9 -o assets/klip.mp4

  # 4. Generate Voice-Over WAV dari teks atau berkas naskah (Gemini TTS)
  python scripts/google-gen.py tts vo-script.md --voice Kore -o assets/vo.wav
"""
import argparse
import os
import sys
import time
import wave
from pathlib import Path


def crop_alpha_bbox(im, pad=4, alpha_thresh=12):
    """Pangkas margin transparan supaya ukuran elemen CSS = isi objek."""
    import numpy as np
    px = np.array(im.convert("RGBA"))
    alpha = px[:, :, 3]
    ys, xs = np.where(alpha > alpha_thresh)
    if len(xs) == 0 or len(ys) == 0:
        return im
    H, W = alpha.shape
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(W, int(xs.max()) + 1 + pad)
    y1 = min(H, int(ys.max()) + 1 + pad)
    return im.crop((x0, y0, x1, y1))


def remove_white_bg(im, thresh=240, feather=14):
    """Hapus latar putih/terang yang terhubung ke tepi gambar (flood-fill dari 4 sisi memakai Pillow murni)."""
    import numpy as np
    from PIL import Image, ImageDraw

    rgba = np.array(im.convert("RGBA"))
    rgb = rgba[:, :, :3]
    H, W = rgb.shape[:2]

    # Piksel dianggap putih bila R, G, B semuanya tinggi dan saturasi rendah
    min_c = rgb.min(axis=2).astype(np.int16)
    max_c = rgb.max(axis=2).astype(np.int16)
    is_white = ((min_c >= thresh - feather) & ((max_c - min_c) < 32)).astype(np.uint8) * 255

    # Flood-fill dari tepi memakai PIL.ImageDraw.floodfill supaya warna putih di DALAM objek tetap aman
    flood_im = Image.fromarray(is_white).copy()
    step_x = max(1, W // 24)
    step_y = max(1, H // 24)
    for x in range(0, W, step_x):
        if flood_im.getpixel((x, 0)) == 255:
            ImageDraw.floodfill(flood_im, (x, 0), 128)
        if flood_im.getpixel((x, H - 1)) == 255:
            ImageDraw.floodfill(flood_im, (x, H - 1), 128)
    for y in range(0, H, step_y):
        if flood_im.getpixel((0, y)) == 255:
            ImageDraw.floodfill(flood_im, (0, y), 128)
        if flood_im.getpixel((W - 1, y)) == 255:
            ImageDraw.floodfill(flood_im, (W - 1, y), 128)

    bg = (np.array(flood_im) == 128)
    # Haluskan tepi potongan (anti-halo)
    lum = rgb.mean(axis=2)
    alpha = rgba[:, :, 3].astype(np.float32)
    ramp = np.clip((thresh - lum) / max(1.0, float(feather)), 0.0, 1.0)
    alpha[bg] = np.minimum(alpha[bg], ramp[bg] * 255.0)
    rgba[:, :, 3] = alpha.astype(np.uint8)
    return Image.fromarray(rgba)


def cmd_cutout(args):
    from PIL import Image

    for src in args.inputs:
        p = Path(src)
        im = Image.open(p).convert("RGBA")
        mode = args.mode
        if mode == "auto":
            try:
                import rembg  # noqa: F401
                mode = "rembg"
            except ImportError:
                mode = "white"

        if mode == "rembg":
            from rembg import remove
            out_im = remove(im)
        elif mode == "white":
            out_im = remove_white_bg(im, thresh=args.threshold)
        else:
            out_im = im

        if not args.no_crop:
            out_im = crop_alpha_bbox(out_im, pad=args.pad)

        out_path = Path(args.output) if (args.output and len(args.inputs) == 1) else p.with_name(f"{p.stem}-cut.png")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_im.save(out_path)
        print(f"cutout [{mode}] -> {out_path} ({out_im.width}x{out_im.height})")


def get_client():
    try:
        from google import genai
    except ImportError:
        sys.exit("Error: paket 'google-genai' belum terpasang. Jalankan: pip install google-genai")
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        sys.exit("Error: set environment variable GEMINI_API_KEY terlebih dahulu.")
    return genai.Client(api_key=api_key)


def cmd_image(args):
    from io import BytesIO
    from google.genai import types
    from PIL import Image

    client = get_client()
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if args.model.startswith("imagen"):
        res = client.models.generate_images(
            model=args.model,
            prompt=args.prompt,
            config=types.GenerateImagesConfig(
                number_of_images=1,
                aspect_ratio=args.aspect,
                output_mime_type="image/png",
            ),
        )
        img_bytes = res.generated_images[0].image.image_bytes
        im = Image.open(BytesIO(img_bytes))
    else:
        contents = []
        for ref in args.ref or []:
            contents.append(Image.open(ref))
        contents.append(args.prompt)
        res = client.models.generate_content(
            model=args.model,
            contents=contents,
            config=types.GenerateContentConfig(
                response_modalities=["IMAGE", "TEXT"],
            ),
        )
        im = None
        for part in res.candidates[0].content.parts:
            if part.inline_data and part.inline_data.data:
                im = Image.open(BytesIO(part.inline_data.data))
                break
        if im is None:
            sys.exit("Error: model tidak mengembalikan gambar.")

    if args.cutout:
        im = crop_alpha_bbox(remove_white_bg(im))
    im.save(out_path)
    print(f"image [{args.model}] -> {out_path} ({im.width}x{im.height})")


def cmd_video(args):
    from google.genai import types
    from PIL import Image

    client = get_client()
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    img = Image.open(args.image) if args.image else None
    op = client.models.generate_videos(
        model=args.model,
        prompt=args.prompt,
        image=img,
        config=types.GenerateVideosConfig(
            aspect_ratio=args.aspect,
            number_of_videos=1,
        ),
    )
    print(f"Menunggu render Google Veo ({args.model})...", flush=True)
    while not op.done:
        time.sleep(8)
        op = client.operations.get(op)

    vid = op.response.generated_videos[0].video
    client.files.download(file=vid)
    vid.save(str(out_path))
    print(f"video [{args.model}] -> {out_path}")


def cmd_tts(args):
    from google.genai import types

    client = get_client()
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    src = Path(args.input)
    text = src.read_text(encoding="utf-8") if src.exists() else args.input

    res = client.models.generate_content(
        model=args.model,
        contents=(
            "Bacakan naskah voice-over berikut sesuai arahan gaya, intonasi, dan ekspresi pada setiap tag <kurung sudut>. "
            "JANGAN pernah mengucapkan teks di dalam tanda <kurung sudut> atau judul bagian (#); "
            "perlakukan <pause ...> sebagai jeda hening sungguhan (default 1 detik antar paragraf):\n\n"
            f"{text}"
        ),
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=args.voice)
                )
            ),
        ),
    )
    pcm = res.candidates[0].content.parts[0].inline_data.data
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm)
    print(f"tts [{args.model} · {args.voice}] -> {out_path}")


def main():
    ap = argparse.ArgumentParser(description="Generator aset Google & pemroses cutout lokal untuk Bang Motion.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_img = sub.add_parser("image", help="Generate gambar via Nano Banana (Gemini Flash Image) atau Imagen 3")
    p_img.add_argument("prompt", help="Prompt gambar")
    p_img.add_argument("-o", "--output", required=True, help="Path berkas PNG keluaran")
    p_img.add_argument("--model", default="gemini-2.5-flash-image", help="Model: gemini-2.5-flash-image (default) atau imagen-3.0-generate-002")
    p_img.add_argument("--aspect", default="1:1", help="Rasio aspek untuk Imagen (1:1, 16:9, 9:16, 4:3, 3:4)")
    p_img.add_argument("--ref", nargs="*", help="Gambar referensi untuk menjaga konsistensi karakter/gaya (khusus model Gemini)")
    p_img.add_argument("--cutout", action="store_true", help="Langsung hapus latar putih & pangkas bbox alpha")
    p_img.set_defaults(func=cmd_image)

    p_cut = sub.add_parser("cutout", help="Hapus latar & pangkas margin transparan (alpha bbox)")
    p_cut.add_argument("inputs", nargs="+", help="Berkas gambar masukan")
    p_cut.add_argument("-o", "--output", help="Path keluaran (bila 1 berkas)")
    p_cut.add_argument("--mode", choices=["auto", "white", "rembg", "crop-only"], default="auto", help="Metode hapus latar")
    p_cut.add_argument("--threshold", type=int, default=240, help="Ambang putih (0-255) untuk mode white")
    p_cut.add_argument("--pad", type=int, default=4, help="Padding piksel di sekitar alpha bbox")
    p_cut.add_argument("--no-crop", action="store_true", help="Jangan pangkas alpha bbox")
    p_cut.set_defaults(func=cmd_cutout)

    p_vid = sub.add_parser("video", help="Generate klip video via Google Veo")
    p_vid.add_argument("prompt", help="Prompt gerakan video")
    p_vid.add_argument("-o", "--output", required=True, help="Path berkas MP4 keluaran")
    p_vid.add_argument("--image", help="Gambar frame awal (image-to-video)")
    p_vid.add_argument("--model", default="veo-2.0-generate-001", help="Model Veo (default: veo-2.0-generate-001)")
    p_vid.add_argument("--aspect", default="16:9", help="Rasio aspek (16:9 atau 9:16)")
    p_vid.set_defaults(func=cmd_video)

    p_tts = sub.add_parser("tts", help="Generate Voice-Over WAV via Gemini Native TTS")
    p_tts.add_argument("input", help="Berkas naskah (mis. vo-script.md) atau teks langsung")
    p_tts.add_argument("-o", "--output", default="vo.wav", help="Path berkas WAV keluaran")
    p_tts.add_argument("--voice", default="Kore", help="Nama suara Gemini TTS (mis. Kore, Puck, Charon, Fenrir, Aoede)")
    p_tts.add_argument("--model", default="gemini-2.5-flash-preview-tts", help="Model TTS Gemini")
    p_tts.set_defaults(func=cmd_tts)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
