"""
Hapus latar putih/abu terang dari aset undangan -> PNG transparan resolusi penuh.

Cara pakai (dari folder proyek):
    python tools/hapus_bg.py

Input : public/assets/02_Amplop_dan_Bingkai/*.png, public/assets/03_Botani_dan_Ornamen_Aceh/*.png
Output: public/assets/transparan/<nama-file>.png  (file asli tidak diubah)

Cara kerja: flood-fill dari tepi gambar (dan dari tengah untuk bingkai yang
bagian dalamnya putih tertutup), lalu tepi objek dibersihkan dari sisa putih
(color decontamination) supaya tidak ada garis putih di atas latar gelap.
Bayangan abu-abu di bawah objek dipertahankan sebagai bayangan gelap transparan.
"""
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIRS = ["public/assets/02_Amplop_dan_Bingkai", "public/assets/03_Botani_dan_Ornamen_Aceh"]
OUT_DIR = os.path.join(ROOT, "public/assets/transparan")

# Bingkai yang bagian dalamnya putih tertutup: tambahkan titik awal flood-fill (x, y dalam proporsi)
EXTRA_SEEDS = {
    "bingkai_03_foto_oval_emas_jeumpa.png": [(0.5, 0.5), (0.5, 0.35), (0.5, 0.65)],
    "bingkai_01_ukiran_rumoh_aceh.png": [(0.5, 0.5), (0.5, 0.7)],
}

# Kantong latar yang bayangannya lebih gelap (mis. di balik daun emblem)
POCKET_MIN_LIGHT = {
    "ornamen_01_emblem_pinto_aceh_rencong.png": 165,
}

BG_MIN = 160      # kecerahan minimum kanal terendah agar dianggap latar
BG_SAT = 22       # selisih maks antar kanal (latar = hampir tanpa warna)


def shift(m, dy, dx):
    out = np.zeros_like(m)
    h, w = m.shape
    ys, yd = (slice(dy, h), slice(0, h - dy)) if dy >= 0 else (slice(0, h + dy), slice(-dy, h))
    xs, xd = (slice(dx, w), slice(0, w - dx)) if dx >= 0 else (slice(0, w + dx), slice(-dx, w))
    out[ys, xs] = m[yd, xd]
    return out


def dilate(m, r=1):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dy or dx:
                out |= shift(m, dy, dx)
    return out


def enclosed_white(mn, mx, region, min_light=195):
    """Kantong latar tertutup (lubang ukiran, celah daun, jendela emblem,
    bagian dalam pegangan nampan). Latar studio berwarna netral (saturasi
    rata-rata <= 7), sedangkan kelopak bunga putih/krem bersaturasi 15-20,
    jadi kelopak tidak ikut terhapus."""
    h, w = mn.shape
    sat = mx - mn
    cand = (mn >= min(170, min_light)) & (sat <= 24) & ~region
    lab = Image.fromarray(np.where(cand, 255, 0).astype(np.uint8), "L").copy()
    px = lab.load()
    remove = np.zeros((h, w), bool)
    ys, xs = np.nonzero(cand[::2, ::2])
    for y, x in zip(ys * 2, xs * 2):
        if px[int(x), int(y)] != 255:
            continue
        ImageDraw.floodfill(lab, (int(x), int(y)), 100, thresh=0)
        arr = np.asarray(lab)
        comp = arr == 100
        n = int(comp.sum())
        if n >= 4 and float(sat[comp].mean()) <= 9 and float(mn[comp].mean()) >= min_light:
            remove |= comp
        lab = Image.fromarray(np.where(comp, 50, arr).astype(np.uint8), "L").copy()
        px = lab.load()
    return remove


def process(path):
    name = os.path.basename(path)
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    h, w, _ = a.shape
    mn, mx = a.min(axis=2), a.max(axis=2)
    bg = (mn >= BG_MIN) & ((mx - mn) <= BG_SAT)

    # flood-fill dari tepi pada mask biner
    mask = Image.fromarray(np.where(bg, 255, 0).astype(np.uint8), "L").copy()
    px = mask.load()
    seeds = [(x, 0) for x in range(w)] + [(x, h - 1) for x in range(w)] + \
            [(0, y) for y in range(h)] + [(w - 1, y) for y in range(h)]
    seeds += [(int(fx * w), int(fy * h)) for fx, fy in EXTRA_SEEDS.get(name, [])]
    for xy in seeds:
        if px[xy] == 255:
            ImageDraw.floodfill(mask, xy, 128, thresh=0)
    region = np.asarray(mask) == 128
    pocket = enclosed_white(mn, mx, region, POCKET_MIN_LIGHT.get(name, 195))
    region |= pocket

    rgb = a.copy()
    alpha = np.full((h, w), 255.0, np.float32)

    # latar: putih -> transparan, abu bayangan -> bayangan gelap tipis
    L = a.mean(axis=2)
    shadow = np.clip((244 - L) * 3.2, 0, 255) * 0.8
    alpha[region] = shadow[region]
    rgb[region] = (20, 9, 11)
    alpha[pocket] = 0          # kantong tertutup: transparan penuh, tanpa bayangan

    # tepi objek: lepaskan campuran putih (unmix terhadap putih)
    band = dilate(region, 2) & ~region
    light = band & (mn > 120)
    ea = np.clip((255 - mn) / (255 - 120), 0.0, 1.0)
    ea = np.where(light, ea, 1.0)
    safe = np.maximum(ea, 1e-3)[..., None]
    un = (a - (1 - ea)[..., None] * 255) / safe
    rgb = np.where(light[..., None], np.clip(un, 0, 255), rgb)
    alpha = np.where(light, alpha * ea, alpha)

    # haluskan alpha di sekitar tepi (blur 3x3 hanya di band)
    acc = np.zeros_like(alpha)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            acc += np.roll(np.roll(alpha, dy, 0), dx, 1)
    soft = dilate(band, 1)
    alpha = np.where(soft, acc / 9, alpha)

    out = np.dstack([rgb, alpha]).round().clip(0, 255).astype(np.uint8)
    os.makedirs(OUT_DIR, exist_ok=True)
    dst = os.path.join(OUT_DIR, name)
    Image.fromarray(out, "RGBA").save(dst, optimize=True)
    left = (region & (mn > 235)).sum()
    print(f"{name}: {w}x{h}, latar dihapus {region.mean()*100:.1f}% -> {os.path.relpath(dst, ROOT)}")


def main():
    files = sys.argv[1:] or [f for d in SRC_DIRS for f in sorted(glob.glob(os.path.join(ROOT, d, "*.png")))]
    for f in files:
        process(f)


if __name__ == "__main__":
    main()


def icons():
    """Ikon line-art putih di latar hitam -> garis putih di atas transparan."""
    for f in sorted(glob.glob(os.path.join(ROOT, "public/assets/04_Ikon_Line_Art/*.png"))):
        a = np.asarray(Image.open(f).convert("L")).astype(np.float32)
        alpha = np.clip((a - 40) / (235 - 40), 0, 1) * 255
        out = np.dstack([np.full_like(a, 255)] * 3 + [alpha]).astype(np.uint8)
        dst = os.path.join(OUT_DIR, os.path.basename(f))
        Image.fromarray(out, "RGBA").save(dst, optimize=True)
        print(f"{os.path.basename(f)} -> {os.path.relpath(dst, ROOT)}")


if __name__ == "__main__" and not sys.argv[1:]:
    icons()
