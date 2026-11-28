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


if __name__ == "__main__":
    main()
