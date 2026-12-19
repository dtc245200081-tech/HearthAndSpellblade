import os
from collections import deque
import numpy as np
from PIL import Image
from scipy import ndimage

SCRATCH_IN = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\scratch\idle_inspect"
OUT_DIR = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites\witch_spellblade"

TARGET_CHAR_H = 74
CW, CH = 96, 96
FOOT_Y = 92


def remove_checker_bg(img: Image.Image):
    """Remove dark grey neutral checkerboard background connected to frame borders without touching navy/black hat."""
    arr = np.asarray(img.convert("RGBA")).copy()
    h, w, _ = arr.shape
    rgb = arr[:, :, :3].astype(np.int32)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]

    # Sample top-left 24x24 border to learn neutral grey range
    # Checker squares in this asset are low-saturation dark grey (r~g~b in 28..88)
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    lum = (r + g + b) / 3.0
    is_bg = (arr[:, :, 3] < 20) | ((sat <= 9) & (lum >= 26) & (lum <= 92))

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
    # Crisp pixel edge while keeping delicate sparkle/Zzz/bubble hints
    out_a = np.where(ra >= 0.40, 1.0, 0.0)
    bright_fx = (out_rgb[:, :, 2] > 0.65) & (ra > 0.20)
    out_a = np.where(bright_fx, np.maximum(out_a, np.clip(ra * 1.15, 0.0, 1.0)), out_a)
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


def generate_idle_emission(diffuse: Image.Image):
    """Extract glowing blue hat stars, purple eyes, sparkles, heart puff, bubbles & Zzz."""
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


def process_strip(src_file, fw, fh, fc, out_name, strip_checker=False):
    raw = Image.open(os.path.join(SCRATCH_IN, src_file)).convert("RGBA")
    frames = []
    for i in range(fc):
        fr = raw.crop((i * fw, 0, (i + 1) * fw, fh))
        if strip_checker:
            fr = remove_checker_bg(fr)
            # Wipe any 2px stray border compression line on top edge
            fa = np.asarray(fr).copy()
            fa[:3, :, 3] = 0
            fr = Image.fromarray(fa, mode="RGBA")
        frames.append(fr)

    # Use Frame 0's bbox as reference anchor so character NEVER jitters across frames!
    b0 = frames[0].getbbox()
    ref_h = float(b0[3] - b0[1])
    ref_cx = (b0[0] + b0[2]) * 0.5
    ref_by = b0[3]
    scale = TARGET_CHAR_H / ref_h

    out_strip = Image.new("RGBA", (CW * fc, CH), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        nw = max(1, int(round(fr.width * scale)))
        nh = max(1, int(round(fr.height * scale)))
        small = clean_resize_rgba(fr, (nw, nh))
        px = int(round((CW * 0.5) - ref_cx * scale))
        py = int(round(FOOT_Y - ref_by * scale))
        out_strip.paste(small, (i * CW + px, py), small)

    os.makedirs(OUT_DIR, exist_ok=True)
    out_strip.save(os.path.join(OUT_DIR, f"{out_name}_diffuse.png"))
    generate_normal_map(out_strip).save(os.path.join(OUT_DIR, f"{out_name}_normal.png"))
    generate_idle_emission(out_strip).save(os.path.join(OUT_DIR, f"{out_name}_emission.png"))
    print(f"  Saved {out_name}: {out_strip.size} ({fc} frames of {CW}x{CH})")
    return out_strip


if __name__ == "__main__":
    print("Processing custom idle animations...")
    hair = process_strip("hair_strip.png", 275, 386, 7, "witch_idle_hair", strip_checker=False)
    yawn = process_strip("yawn_strip.png", 306, 407, 8, "witch_idle_yawn", strip_checker=True)

    # Save visual check sheet comparing front idle vs hair vs yawn
    prev = Image.new("RGBA", (CW * 8, CH * 2 + 12), (34, 62, 54, 255))
    prev.paste(hair, (0, 0), hair)
    prev.paste(yawn, (0, CH + 12), yawn)
    # Also paste original witch_front frame 0 on row 1 rightmost slot to verify 1:1 height!
    wf = Image.open(os.path.join(OUT_DIR, "witch_front_diffuse.png")).convert("RGBA").crop((0, 0, CW, CH))
    prev.paste(wf, (7 * CW, 0), wf)
    prev_path = os.path.join(SCRATCH_IN, "processed_idles_preview.png")
    prev.save(prev_path)
    print("Preview saved:", prev_path)
