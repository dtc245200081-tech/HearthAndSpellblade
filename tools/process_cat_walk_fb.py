import os
from collections import deque
import numpy as np
from PIL import Image
from scipy import ndimage

UPLOAD_DIR = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\2c308f52-c274-4397-a36c-012e3183bedd\.user_uploaded"
OUT_DIR = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites\black_cat"
PREVIEW_DIR = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\2c308f52-c274-4397-a36c-012e3183bedd\scratch"

SRC_FRONT = os.path.join(UPLOAD_DIR, "media_1797704764288_baefec32.jpg")
SRC_BACK = os.path.join(UPLOAD_DIR, "media_1797704783987_399d316f.jpg")

FW, FH = 48, 40
FOOT_Y = 38
TARGET_CAT_H = 34.0


def remove_dark_bg(cell_rgb: Image.Image) -> Image.Image:
    """Remove dark navy-black background + baked dark floor shadow while preserving crisp cat outline & whiskers."""
    arr = np.asarray(cell_rgb.convert("RGBA")).copy()
    h, w, _ = arr.shape
    r = arr[:, :, 0].astype(np.int32)
    g = arr[:, :, 1].astype(np.int32)
    b = arr[:, :, 2].astype(np.int32)
    mx = np.maximum(np.maximum(r, g), b)
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # Background is dark navy [10..15, 10..15, 16..28]; baked shadow underneath paws is [4..16, 4..16, 8..24]
    is_bg = (mx <= 30) & ((b - r) <= 18) & (lum <= 24)

    bg = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_bg[0, x] and not bg[0, x]:
            bg[0, x] = True; q.append((0, x))
        if is_bg[h - 1, x] and not bg[h - 1, x]:
            bg[h - 1, x] = True; q.append((h - 1, x))
    for y in range(h):
        if is_bg[y, 0] and not bg[y, 0]:
            bg[y, 0] = True; q.append((y, 0))
        if is_bg[y, w - 1] and not bg[y, w - 1]:
            bg[y, w - 1] = True; q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not bg[ny, nx] and is_bg[ny, nx]:
                bg[ny, nx] = True; q.append((ny, nx))

    arr[bg, 3] = 0

    # Also clean small enclosed dark background pockets between legs/tail
    rem = arr[:, :, 3] > 0
    dark_void = rem & (mx <= 25) & ((b - r) <= 16)
    lbl, num = ndimage.label(dark_void)
    if num > 0:
        sizes = ndimage.sum(dark_void, lbl, range(1, num + 1))
        for idx, sz in enumerate(sizes, start=1):
            if sz >= 30:
                arr[lbl == idx, 3] = 0

    # Strip tiny 1px dark JPEG halo bordering transparency & tiny disconnected floor debris
    rem2 = arr[:, :, 3] > 0
    near_bg = ndimage.binary_dilation(~rem2, iterations=1) & rem2
    arr[near_bg & (mx <= 26) & ((b - r) <= 16), 3] = 0

    # Keep only the main connected cat component (drops detached dark ground-shadow scribbles!)
    rem3 = arr[:, :, 3] > 20
    lbl3, num3 = ndimage.label(rem3)
    if num3 > 1:
        sizes3 = ndimage.sum(rem3, lbl3, range(1, num3 + 1))
        keep = int(np.argmax(sizes3)) + 1
        # Also keep tiny bright whisker pixels very close to the main body
        main_dil = ndimage.binary_dilation(lbl3 == keep, iterations=4)
        for idx, sz in enumerate(sizes3, start=1):
            if idx == keep:
                continue
            comp = lbl3 == idx
            if not (comp & main_dil).any() or sz < 15:
                # Only keep bright whiskers near face, drop dark shadow scraps
                if not ((comp & main_dil).any() and (mx[comp].mean() > 75)):
                    arr[comp, 3] = 0

    return Image.fromarray(arr, mode="RGBA")


def premult_resize(img: Image.Image, target_size):
    arr = np.asarray(img.convert("RGBA"), dtype=np.float32) / 255.0
    a = arr[:, :, 3:4]
    pre = np.concatenate([arr[:, :, :3] * a, a], axis=2)
    pre_im = Image.fromarray(np.clip(pre * 255.0, 0, 255).astype(np.uint8), mode="RGBA")
    res = np.asarray(pre_im.resize(target_size, Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    ra = res[:, :, 3]
    out_rgb = np.zeros_like(res[:, :, :3])
    m = ra > 0.015
    out_rgb[m] = res[:, :, :3][m] / ra[m, None]
    out_rgb = np.clip(out_rgb, 0.0, 1.0)
    out_a = np.where(ra >= 0.38, 1.0, 0.0)
    return Image.fromarray(np.clip(np.concatenate([out_rgb, out_a[:, :, None]], axis=2) * 255.0, 0, 255).astype(np.uint8), mode="RGBA")


def generate_normal_map(diffuse: Image.Image, strength=2.2, bevel_weight=0.72):
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    rgb, alpha = arr[:, :, :3], arr[:, :, 3]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    solid = (alpha > 0.35).astype(np.float32)
    bevel = ndimage.gaussian_filter(np.clip(ndimage.distance_transform_edt(solid) / 5.0, 0.0, 1.0), sigma=0.7)
    height = ndimage.gaussian_filter(lum * (1.0 - bevel_weight) + bevel * bevel_weight, sigma=0.5)
    gx = ndimage.sobel(height, axis=1) * strength
    gy = ndimage.sobel(height, axis=0) * strength
    nx, ny, nz = -gx, gy, np.ones_like(gx)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx, ny, nz = nx / norm, ny / norm, nz / norm
    out = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.float32)
    out[:, :, 0] = np.where(alpha > 0.1, nx * 0.5 + 0.5, 0.5)
    out[:, :, 1] = np.where(alpha > 0.1, ny * 0.5 + 0.5, 0.5)
    out[:, :, 2] = np.where(alpha > 0.1, nz * 0.5 + 0.5, 1.0)
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def generate_cat_emission(diffuse: Image.Image):
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    gold = (a > 0.2) & (r > 0.68) & (g > 0.60) & (b < 0.65)
    stars = (a > 0.2) & (lum > 0.65) & (b > 0.65)
    mask = gold | stars
    out = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.float32)
    out[mask, 0] = np.clip(r[mask] * 1.15, 0, 1)
    out[mask, 1] = np.clip(g[mask] * 1.10, 0, 1)
    out[mask, 2] = np.clip(b[mask] * 1.25, 0, 1)
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def process_4x4_walk(src_path, out_prefix, selected_rows):
    print(f"Processing {out_prefix} (rows {selected_rows}) ...")
    im = Image.open(src_path).convert("RGB")
    xs = [0, 384, 768, 1152, 1536]
    ys = [0, 256, 512, 768, 1024]

    frames = []
    for r in selected_rows:
        for c in range(4):
            x0, x1 = xs[c] + 6, xs[c + 1] - 6
            y0, y1 = ys[r] + 6, ys[r + 1] - 6
            cell = im.crop((x0, y0, x1, y1))
            clean = remove_dark_bg(cell)
            frames.append(clean)

    strip = Image.new("RGBA", (FW * len(frames), FH), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        bb = fr.getbbox()
        if bb is None:
            continue
        cropped = fr.crop(bb)
        # Per-frame height normalization eliminates the perspective zoom across rows -> rock-solid 34px walk!
        scale = TARGET_CAT_H / max(40.0, float(cropped.height))
        nw = min(FW - 2, max(1, int(round(cropped.width * scale))))
        nh = min(FH - 2, max(1, int(round(cropped.height * scale))))
        small = premult_resize(cropped, (nw, nh))
        px = (FW - nw) // 2
        py = FOOT_Y - nh
        fc = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        fc.paste(small, (px, py), small)
        strip.paste(fc, (i * FW, 0), fc)

    os.makedirs(OUT_DIR, exist_ok=True)
    strip.save(os.path.join(OUT_DIR, f"{out_prefix}_diffuse.png"))
    generate_normal_map(strip).save(os.path.join(OUT_DIR, f"{out_prefix}_normal.png"))
    generate_cat_emission(strip).save(os.path.join(OUT_DIR, f"{out_prefix}_emission.png"))
    print(f"  Saved {out_prefix} trio: {strip.size} ({len(frames)} frames of {FW}x{FH})")

    # 2x upscaled preview on green meadow
    prev = Image.new("RGBA", (FW * 4, FH * 2), (42, 72, 58, 255))
    for i in range(len(frames)):
        c, r = i % 4, i // 4
        f = strip.crop((i * FW, 0, (i + 1) * FW, FH))
        prev.paste(f, (c * FW, r * FH), f)
    pout = os.path.join(PREVIEW_DIR, f"preview_{out_prefix}.png")
    prev.resize((prev.width * 2, prev.height * 2), Image.NEAREST).save(pout)
    print(f"  Preview -> {pout}")


if __name__ == "__main__":
    # Front walk: rows 1 & 2 (frames 4..11) are crisp medium-large perspective with clean alternating paws!
    process_4x4_walk(SRC_FRONT, "cat_walk_front", selected_rows=[1, 2])
    # Back walk: rows 0 & 1 (frames 0..7) are the largest & sharpest frames!
    process_4x4_walk(SRC_BACK, "cat_walk_back", selected_rows=[0, 1])
    print("DONE!")
