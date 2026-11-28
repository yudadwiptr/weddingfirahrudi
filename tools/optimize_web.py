"""
Konversi aset undangan ke WebP supaya ringan dibuka di HP.

Cara pakai (dari folder proyek):
    python tools/optimize_web.py

Input : public/assets/transparan/*.png, public/assets/01_Backgrounds/*.png
Output: public/assets/web/<nama>.webp

Gambar yang dipakai sebagai CSS border-image (bingkai gerbang & kertas renda)
TIDAK diubah ukurannya, karena nilai border-image-slice di CSS dihitung dalam
piksel gambar asli. Gambar lain dibatasi sisi terpanjang 1000px.
"""
import glob
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "public/assets/web")
KEEP_SIZE = {"bingkai_01_ukiran_rumoh_aceh.png"}   # border-image: slice dalam piksel
MAX_SIDE = 1000


def max_side(name):
    if name.startswith("bg_"):
        return 10_000          # latar layar penuh: pertahankan resolusi asli
    if name.startswith("ikon_"):
        return 360             # ikon tampil <= 120px
    return MAX_SIDE


def main():
    os.makedirs(OUT, exist_ok=True)
    files = sorted(glob.glob(os.path.join(ROOT, "public/assets/transparan/*.png")) +
                   glob.glob(os.path.join(ROOT, "public/assets/01_Backgrounds/*.png")))
    before = after = 0
    for f in files:
        name = os.path.basename(f)
        im = Image.open(f)
        im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
        lim = max_side(name)
        if name not in KEEP_SIZE and max(im.size) > lim:
            k = lim / max(im.size)
            im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        dst = os.path.join(OUT, os.path.splitext(name)[0] + ".webp")
        im.save(dst, "WEBP", quality=82, method=6)
        b, a = os.path.getsize(f), os.path.getsize(dst)
        before += b; after += a
        print(f"{name:48s} {b//1024:6d} KB -> {a//1024:5d} KB  {im.size}")
    print(f"TOTAL {before/1e6:.1f} MB -> {after/1e6:.1f} MB")
    slices()


def slices():
    """Potongan untuk bingkai gerbang & renda kertas (pengganti border-image,
    yang tidak tampil di Safari iPhone)."""
    import numpy as np
    g = Image.open(os.path.join(ROOT, "public/assets/transparan/bingkai_01_ukiran_rumoh_aceh.png")).convert("RGBA")
    a = np.asarray(g).astype(float)
    y0, y1, n = 794, 990, 28                    # rentang tiang paling mulus (bebas sulur bunga)
    tile = a[y0:y1].copy()
    for k in range(n):                           # pudarkan ujung bawah ke baris di atas y0 -> sambungan tak terlihat
        al = (k + 1) / (n + 1)
        tile[-n + k] = tile[-n + k] * (1 - al) + a[y0 - n + k] * al
    g.crop((0, 0, g.width, y0)).save(os.path.join(OUT, "gate_top.webp"), "WEBP", quality=84, method=6)
    Image.fromarray(tile.round().clip(0, 255).astype("uint8"), "RGBA").save(os.path.join(OUT, "gate_pillar.webp"), "WEBP", quality=86, method=6)

    p = Image.open(os.path.join(ROOT, "public/assets/01_Backgrounds/bg_04_kertas_renda_kasab_aceh.png")).convert("RGB")
    p.crop((0, 0, 768, 196)).save(os.path.join(OUT, "paper_top.webp"), "WEBP", quality=84, method=6)
    p.crop((0, 1148, 768, 1376)).save(os.path.join(OUT, "paper_bottom.webp"), "WEBP", quality=84, method=6)
    p.crop((0, 196, 768, 1148)).save(os.path.join(OUT, "paper_mid.webp"), "WEBP", quality=80, method=6)
    print("slices: gate_top, gate_pillar, paper_top, paper_bottom, paper_mid")


if __name__ == "__main__":
    main()
