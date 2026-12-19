import os
from collections import deque
import numpy as np
from PIL import Image
from scipy import ndimage

FRONT_SRC = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\.user_uploaded\media_1797681831161_68766dd7.jpg"
BACK_SRC = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\.user_uploaded\media_1797681840774_6a42aad9.png"
OUT_DIR = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites\witch_spellblade"
PREVIEW_OUT = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\scratch\walk_fb_preview.png"

FRONT_COLS = [0, 384, 768, 1151, 1536]
FRONT_ROWS = [0, 512, 1024]

# Compute exact clean vertical/horizontal splits on alpha > 24 for back PNG
def get_back_splits(sheet_rgba: Image.Image):
    a = (np.asarray(sheet_rgba)[:, :, 3] > 24).astype(np.float32)
    h, w = a.shape
    cs = [0]
    for f in (0.25, 0.5, 0.75):
        s0, s1 = int(w * f) - 55, int(w * f) + 55
        cs.append(int(np.argmin(a[:, s0:s1].mean(axis=0)) + s0))
    cs.append(w)
    r0, r1 = h // 2 - 45, h // 2 + 45
    rs = [0, int(np.argmin(a[r0:r1, :].mean(axis=1)) + r0), h]
    return cs, rs


CW, CH = 96, 96
FOOT_Y = 92
TARGET_CHAR_H = 74


def remove_light_checker_bg(cell_rgb: Image.Image):
    """Strip light-grey/white checkerboard background connected to borders without touching silver hair."""
    arr = np.asarray(cell_rgb.convert("RGBA")).copy()
    h, w, _ = arr.shape
    # Shave 3px dark grid border lines cleanly first
    pad = 3
    arr[:pad, :, 3] = 0
    arr[h - pad:, :, 3] = 0
    arr[:, :pad, 3] = 0
    arr[:, w - pad:, 3] = 0

    r = arr[:, :, 0].astype(np.int32)
    g = arr[:, :, 1].astype(np.int32)
    b = arr[:, :, 2].astype(np.int32)
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    lum = (r + g + b) / 3.0

    # Checker squares are neutral grey/white (sat <= 11, lum >= 204)
    # Dark purple-black pixel outlines around the silver hair stop flood-fill completely!
    is_bg = (arr[:, :, 3] == 0) | ((sat <= 11) & (lum >= 204))

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_bg[0, x] and not visited[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if is_bg[h - 1, x] and not visited[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_bg[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_bg[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    arr[visited, 3] = 0

    # Remove tiny isolated bright white checkerboard pockets trapped between boots/hair loops
    # ONLY if VERY neutral (sat <= 6) AND medium size AND near dark outline (never touch wide hair interior!)
    rem_alpha = arr[:, :, 3] > 0
    pocket_cand = rem_alpha & (sat <= 6) & (lum >= 218)
    lbl, num = ndimage.label(pocket_cand)
    if num > 0:
        # Check if pocket is between the legs or outer hair curls (y > 40% height, not face/head hair!)
        sizes = ndimage.sum(pocket_cand, lbl, range(1, num + 1))
        for idx, sz in enumerate(sizes, start=1):
            if 18 <= sz <= 2200:
                ys, xs = np.where(lbl == idx)
                ym = ys.mean() / float(h)
                xm = xs.mean() / float(w)
                # Hair pockets occur mainly in lower-outer regions or between boots
                if (ym > 0.62 and (xm < 0.34 or xm > 0.66)) or (ym > 0.78 and 0.42 < xm < 0.58):
                    arr[lbl == idx, 3] = 0

    # Clean 1px ultra-bright JPEG halo pixels touching transparent bg
    bg_mask = arr[:, :, 3] == 0
    near_bg = ndimage.binary_dilation(bg_mask, iterations=1) & ~bg_mask
    halo = near_bg & (sat <= 12) & (lum >= 205)
    arr[halo, 3] = 0

    return Image.fromarray(arr, mode="RGBA")


def clean_alpha_png(cell_rgba: Image.Image):
    """Trim faint alpha<24 background noise from the RGBA back PNG."""
    arr = np.asarray(cell_rgba.convert("RGBA")).copy()
    arr[arr[:, :, 3] < 24, 3] = 0
    return Image.fromarray(arr, mode="RGBA")


def clean_resize_rgba(img: Image.Image, target_size):
    arr = np.asarray(img, dtype=np.float32) / 255.0
    a = arr[:, :, 3:4]
    rgb_pre = arr[:, :, :3] * a
    pre_img = Image.fromarray(np.clip(np.concatenate([rgb_pre, a], axis=2) * 255.0, 0, 255).astype(np.uint8), mode="RGBA")
    resized = pre_img.resize(target_size, resample=Image.Resampling.LANCZOS)
    r = np.asarray(resized, dtype=np.float32) / 255.0
    ra = r[:, :, 3]
    out_rgb = np.zeros_like(r[:, :, :3])
    mask = ra > 0.02
    out_rgb[mask] = r[:, :, :3][mask] / ra[mask, None]
    out_rgb = np.clip(out_rgb, 0.0, 1.0)
    out_a = np.where(ra >= 0.40, 1.0, 0.0)
    return Image.fromarray(np.clip(np.concatenate([out_rgb, out_a[:, :, None]], axis=2) * 255.0, 0, 255).astype(np.uint8), mode="RGBA")


def generate_normal_map(diffuse: Image.Image, strength=2.6, bevel_weight=0.72):
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    rgb, alpha = arr[:, :, :3], arr[:, :, 3]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    solid = (alpha > 0.35).astype(np.float32)
    bevel = ndimage.gaussian_filter(np.clip(ndimage.distance_transform_edt(solid) / 6.0, 0.0, 1.0), sigma=0.8)
    height = ndimage.gaussian_filter(lum * (1.0 - bevel_weight) + bevel * bevel_weight, sigma=0.6)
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


def generate_emission(diffuse: Image.Image):
    """Extract glowing blue hat brim stars, purple eyes, and silver star pins (exclude hair!)."""
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    out = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.float32)
    brim_star = (a > 0.3) & (b > 0.65) & (g > 0.50) & ((b - r) > 0.14)
    purple_eye = (a > 0.4) & (b > 0.55) & (r > 0.35) & ((b - g) > 0.16)
    dark = (a > 0.3) & (0.299 * r + 0.587 * g + 0.114 * b < 0.25)
    near_dark = ndimage.binary_dilation(dark, iterations=2)
    pin_star = near_dark & (a > 0.3) & (b > 0.80) & (r > 0.72) & (g > 0.72)

    out[brim_star, 0] = r[brim_star] * 0.8
    out[brim_star, 1] = np.clip(g[brim_star] * 1.1, 0, 1)
    out[brim_star, 2] = np.clip(b[brim_star] * 1.3, 0, 1)
    out[purple_eye, 0] = r[purple_eye] * 0.9
    out[purple_eye, 1] = g[purple_eye] * 0.5
    out[purple_eye, 2] = np.clip(b[purple_eye] * 1.2, 0, 1)
    out[pin_star, 0] = np.clip(r[pin_star] * 0.7, 0, 1)
    out[pin_star, 1] = np.clip(g[pin_star] * 0.8, 0, 1)
    out[pin_star, 2] = np.clip(b[pin_star] * 1.05, 0, 1)
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def pack_8_frames(frames, out_name):
    bboxes = [f.getbbox() for f in frames]
    # Use frame 0 height as anchor (standing straight) so walk bounce feels natural and zero scale jitter!
    b0 = bboxes[0]
    ref_h = float(b0[3] - b0[1])
    scale = TARGET_CHAR_H / ref_h
    print(f"  {out_name}: f0 bbox={b0}, ref_h={ref_h:.1f}, scale={scale:.4f}")

    strip = Image.new("RGBA", (CW * 8, CH), (0, 0, 0, 0))
    for i, (fr, bb) in enumerate(zip(frames, bboxes)):
        crop = fr.crop(bb)
        nw = max(1, int(round(crop.width * scale)))
        nh = max(1, int(round(crop.height * scale)))
        small = clean_resize_rgba(crop, (nw, nh))
        px = (CW - nw) // 2
        py = FOOT_Y - nh
        strip.paste(small, (i * CW + px, max(0, py)), small)

    os.makedirs(OUT_DIR, exist_ok=True)
    strip.save(os.path.join(OUT_DIR, f"{out_name}_diffuse.png"))
    generate_normal_map(strip).save(os.path.join(OUT_DIR, f"{out_name}_normal.png"))
    generate_emission(strip).save(os.path.join(OUT_DIR, f"{out_name}_emission.png"))
    print(f"  Saved {out_name} trio: {strip.size}")
    return strip


def main():
    print("Processing 8-frame FRONT walk sheet...")
    front_img = Image.open(FRONT_SRC).convert("RGB")
    front_frames = []
    for row in range(2):
        y0, y1 = FRONT_ROWS[row], FRONT_ROWS[row + 1]
        for col in range(4):
            x0, x1 = FRONT_COLS[col], FRONT_COLS[col + 1]
            cell = front_img.crop((x0, y0, x1, y1))
            front_frames.append(remove_light_checker_bg(cell))
    f_strip = pack_8_frames(front_frames, "witch_front")

    print("Processing 8-frame BACK walk sheet...")
    back_img = Image.open(BACK_SRC).convert("RGBA")
    bcols, brows = get_back_splits(back_img)
    print("  Back auto splits cols:", bcols, "rows:", brows)
    back_frames = []
    for row in range(2):
        y0, y1 = brows[row], brows[row + 1]
        for col in range(4):
            x0, x1 = bcols[col], bcols[col + 1]
            cell = back_img.crop((x0, y0, x1, y1))
            back_frames.append(clean_alpha_png(cell))
    b_strip = pack_8_frames(back_frames, "witch_back")

    # Preview on mossy meadow green so transparency edges & hair pockets are crystal clear!
    prev = Image.new("RGBA", (CW * 8, CH * 2 + 8), (44, 78, 62, 255))
    prev.paste(f_strip, (0, 0), f_strip)
    prev.paste(b_strip, (0, CH + 8), b_strip)
    os.makedirs(os.path.dirname(PREVIEW_OUT), exist_ok=True)
    prev.save(PREVIEW_OUT)
    print("Preview saved:", PREVIEW_OUT)


if __name__ == "__main__":
    main()
