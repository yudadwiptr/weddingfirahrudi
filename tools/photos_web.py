"""
Siapkan foto klien untuk undangan (WebP).

Cara pakai (dari folder proyek):
    python tools/photos_web.py

Input : public/photos/*.jpeg  (foto asli dari klien, tidak diubah)
Input : public/photos/mempelai-pria.jpg, mempelai-wanita.jpg (foto mempelai)
Output: public/assets/foto/pria.webp, wanita.webp  (potongan untuk bingkai oval)
        public/assets/foto/galeri-1.webp ... galeri-9.webp
"""
import glob
import os

from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sorted(glob.glob(os.path.join(ROOT, "public/photos/*.jpeg")))
OUT = os.path.join(ROOT, "public/assets/foto")


def open_photo(n):
    """n = nomor urut foto (1-based) sesuai urutan nama file."""
    return ImageOps.exif_transpose(Image.open(SRC[n - 1])).convert("RGB")


def portrait(src, face_x, face_y, width_frac, name):
    """Potong 3:4 dengan wajah di 50% horizontal dan 40% vertikal potongan.
    src = nomor foto (int) atau nama file di public/photos."""
    if isinstance(src, int):
        im = open_photo(src)
    else:
        im = ImageOps.exif_transpose(Image.open(os.path.join(ROOT, "public/photos", src))).convert("RGB")
    W, H = im.size
    w = int(W * width_frac)
    h = int(w * 4 / 3)
    left = max(0, min(W - w, int(face_x * W - w / 2)))
    top = max(0, min(H - h, int(face_y * H - h * 0.40)))
    crop = im.crop((left, top, left + w, top + h))
    crop.thumbnail((720, 960), Image.LANCZOS)
    crop.save(os.path.join(OUT, name), "WEBP", quality=84, method=6)
    print(name, crop.size)


def oval_thumb(i, n, face_x, face_y, width_frac, face_pos=0.35, hpos=0.5):
    """Potongan 3:4 khusus slide berbingkai oval (wajah di tengah oval).
    Foto utuh tetap galeri-i.webp untuk lightbox. hpos > 0.5 menggeser subjek
    ke kanan (bingkai oval punya rangkaian bunga di sisi kiri)."""
    im = open_photo(n)
    W, H = im.size
    w = int(W * width_frac)
    h = int(w * 4 / 3)
    left = max(0, min(W - w, int(face_x * W - w * hpos)))
    top = max(0, min(H - h, int(face_y * H - h * face_pos)))
    crop = im.crop((left, top, left + w, top + h))
    crop.thumbnail((720, 960), Image.LANCZOS)
    name = f"galeri-{i}-oval.webp"
    crop.save(os.path.join(OUT, name), "WEBP", quality=84, method=6)
    print(name, "<- foto #%d" % n, crop.size)


def gallery(order):
    for i, n in enumerate(order, 1):
        im = open_photo(n)
        im.thumbnail((1200, 1200), Image.LANCZOS)
        dst = os.path.join(OUT, f"galeri-{i}.webp")
        im.save(dst, "WEBP", quality=80, method=6)
        print(f"galeri-{i}.webp <- foto #{n}", im.size, os.path.getsize(dst) // 1024, "KB")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    # foto khusus mempelai (dikirim klien terpisah)
    portrait("mempelai-pria.jpg", 0.595, 0.36, 0.92, "pria.webp")      # Rudy, peci & baju putih
    portrait("mempelai-wanita.jpg", 0.52, 0.30, 0.92, "wanita.webp")  # Firah di masjid
    # urutan galeri: foto nomor ... (lihat urutan nama file di public/photos)
    gallery([7, 1, 3, 4, 9, 8, 2, 6, 5])
    # slide berbingkai oval: potongan berpusat di wajah
    oval_thumb(3, 3, 0.61, 0.22, 0.66, 0.42, 0.54)    # Rudy & Firah berdiri (foto #3)
    oval_thumb(8, 6, 0.50, 0.38, 0.72, 0.44, 0.60)    # Firah di taman (foto #6)
