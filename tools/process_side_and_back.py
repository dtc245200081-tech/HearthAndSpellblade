import os
from collections import deque
import numpy as np
from PIL import Image
from scipy import ndimage

WALK_LR_SRC = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\.user_uploaded\media_1797683926085_7d0e7634.png"
ATK_SIDE_SRC = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\.user_uploaded\media_1797684110399_fc99b4d8.png"
ATK_BACK_SRC = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\.user_uploaded\media_1797684166932_aa78e0ee.jpg"

OUT_DIR = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites\witch_spellblade"
PREVIEW_OUT = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\scratch\side_back_preview.png"

TARGET_CHAR_H = 74
FOOT_Y = 92


def clean_resize_rgba(img: Image.Image, target_size, keep_glow_alpha=False):
    arr = np.asarray(img.convert("RGBA"), dtype=np.float32) / 255.0
    a = arr[:, :, 3:4]
    pre = np.concatenate([arr[:, :, :3] * a, a], axis=2)
    pre_im = Image.fromarray(np.clip(pre * 255.0, 0, 255).astype(np.uint8), mode="RGBA")
    res = np.asarray(pre_im.resize(target_size, Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    ra = res[:, :, 3]
    out_rgb = np.zeros_like(res[:, :, :3])
    m = ra > 0.02
    out_rgb[m] = res[:, :, :3][m] / ra[m, None]
    out_rgb = np.clip(out_rgb, 0.0, 1.0)
    out_a = np.where(ra >= 0.40, 1.0, 0.0)
    if keep_glow_alpha:
        is_glow = (out_rgb[:, :, 2] > 0.58) & ((out_rgb[:, :, 2] - out_rgb[:, :, 0]) > -0.15)
        out_a = np.where(is_glow & (ra >= 0.16), np.maximum(out_a, np.clip(ra * 1.15, 0.0, 1.0)), out_a)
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


def generate_clean_emission(diffuse: Image.Image, for_attack=False):
    """STRICT saturation-based emission so silver hair NEVER turns purple/pink!"""
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    out = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.float32)
    # Glowing blue/violet stars inside hat brim, eyes, and attack slash arcs
    brim_star = (a > 0.25) & (b > 0.62) & (g > 0.45) & ((b - r) > 0.16)
    violet_fx = (a > 0.16) & (b > 0.56) & ((b - g) > 0.14) & ((b - r) > 0.10)
    mask = brim_star | (violet_fx if for_attack else ((a > 0.4) & (b > 0.58) & (r > 0.35) & ((b - g) > 0.20)))
    if for_attack:
        near_fx = ndimage.binary_dilation(mask, iterations=1)
        core = near_fx & (a > 0.18) & (b > 0.88) & (g > 0.78) & ((b - r) > 0.04)
        mask = mask | core
    out[mask, 0] = np.clip(r[mask] * 0.90, 0, 1)
    out[mask, 1] = np.clip(g[mask] * 0.98, 0, 1)
    out[mask, 2] = np.clip(b[mask] * 1.32, 0, 1)
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def remove_light_checker_bg(cell_rgb: Image.Image):
    """Remove light-grey/white checkerboard background from JPG without hurting silver hair or blue arcs."""
    arr = np.asarray(cell_rgb.convert("RGBA")).copy()
    h, w, _ = arr.shape
    r = arr[:, :, 0].astype(np.int32)
    g = arr[:, :, 1].astype(np.int32)
    b = arr[:, :, 2].astype(np.int32)
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    lum = (r + g + b) / 3.0
    is_bg = (sat <= 12) & (lum >= 202)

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

    # Clean small neutral checkerboard islands enclosed inside sweeping slash arcs (never touch wide silver hair!)
    rem_alpha = arr[:, :, 3] > 0
    pocket = rem_alpha & (sat <= 7) & (lum >= 220)
    lbl, num = ndimage.label(pocket)
    if num > 0:
        sizes = ndimage.sum(pocket, lbl, range(1, num + 1))
        for idx, sz in enumerate(sizes, start=1):
            if 24 <= sz <= 2800:
                ys, xs = np.where(lbl == idx)
                xm = xs.mean() / float(w)
                ym = ys.mean() / float(h)
                # Pockets inside left/upper slash arcs (outside head/hair center band)
                if xm < 0.34 or ym < 0.25 or (ym > 0.72 and xm < 0.45):
                    arr[lbl == idx, 3] = 0

    # Strip 1px ultra-bright neutral halo touching transparent background
    bg_mask = arr[:, :, 3] == 0
    near_bg = ndimage.binary_dilation(bg_mask, iterations=1) & ~bg_mask
    halo = near_bg & (sat <= 12) & (lum >= 205)
    arr[halo, 3] = 0
    return Image.fromarray(arr, mode="RGBA")


def save_trio(strip: Image.Image, out_name: str, for_attack=False):
    os.makedirs(OUT_DIR, exist_ok=True)
    strip.save(os.path.join(OUT_DIR, f"{out_name}_diffuse.png"))
    generate_normal_map(strip).save(os.path.join(OUT_DIR, f"{out_name}_normal.png"))
    generate_clean_emission(strip, for_attack=for_attack).save(os.path.join(OUT_DIR, f"{out_name}_emission.png"))
    print(f"  Saved {out_name} trio: {strip.size}")


def process_walk_lr():
    print("Processing 4x4 LEFT/RIGHT Walk sheet...")
    sheet = Image.open(WALK_LR_SRC).convert("RGBA")
    W, H = sheet.size
    # Exact 4x4 cell dividers with 4px shave to remove 100% of baked grey grid lines!
    cols = [0, 384, 768, 1152, W]
    rows = [0, 256, 512, 768, H]

    def extract_rows(row_indices):
        frames = []
        for r in row_indices:
            y0, y1 = rows[r] + 4, rows[r + 1] - 4
            for c in range(4):
                x0, x1 = cols[c] + 4, cols[c + 1] - 4
                cell = sheet.crop((x0, y0, x1, y1))
                arr = np.asarray(cell).copy()
                arr[arr[:, :, 3] < 24, 3] = 0
                frames.append(Image.fromarray(arr, mode="RGBA"))
        return frames

    CW, CH = 96, 96

    def pack(frames, name):
        bbs = [f.getbbox() for f in frames]
        # Uniform height anchor from frame 0
        ref_h = float(bbs[0][3] - bbs[0][1])
        scale = TARGET_CHAR_H / ref_h
        strip = Image.new("RGBA", (CW * 8, CH), (0, 0, 0, 0))
        for i, (fr, bb) in enumerate(zip(frames, bbs)):
            crop = fr.crop(bb)
            nw = max(1, int(round(crop.width * scale)))
            nh = max(1, int(round(crop.height * scale)))
            small = clean_resize_rgba(crop, (nw, nh))
            px = (CW - nw) // 2
            py = FOOT_Y - nh
            strip.paste(small, (i * CW + px, max(0, py)), small)
        save_trio(strip, name, for_attack=False)
        return strip

    right_strip = pack(extract_rows([0, 1]), "witch_walk_right")
    left_strip = pack(extract_rows([2, 3]), "witch_walk_left")
    return right_strip, left_strip


def process_side_attack():
    print("Processing 4x2 Side Attack sheet (facing LEFT natively)...")
    sheet = Image.open(ATK_SIDE_SRC).convert("RGBA")
    cols = [0, 390, 770, 1152, 1536]
    rows = [0, 494, 1024]
    frames = []
    for r in range(2):
        for c in range(4):
            cell = sheet.crop((cols[c], rows[r], cols[c + 1], rows[r + 1]))
            arr = np.asarray(cell).copy()
            arr[arr[:, :, 3] < 24, 3] = 0
            frames.append(Image.fromarray(arr, mode="RGBA"))

    # Use Frame 7 (standing upright recovery pose!) as clean exact body height reference!
    b_ref = frames[7].getbbox()
    ref_h = float(b_ref[3] - b_ref[1])
    # Slightly compact scale to allow dramatic sweeping slash arcs inside 128x96
    scale = (TARGET_CHAR_H - 2) / ref_h
    print(f"  Side attack ref (f7): h={ref_h:.1f}, scale={scale:.4f}")

    FW, FH = 128, 96
    strip = Image.new("RGBA", (FW * 8, FH), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        bb = fr.getbbox()
        crop = fr.crop(bb)
        nw = max(1, int(round(crop.width * scale)))
        nh = max(1, int(round(crop.height * scale)))
        small = clean_resize_rgba(crop, (nw, nh), keep_glow_alpha=True)
        px = (FW - nw) // 2
        py = min(FH - nh, max(0, FOOT_Y - nh))
        strip.paste(small, (i * FW + px, py), small)

    save_trio(strip, "witch_attack", for_attack=True)
    return strip


def process_back_attack():
    print("Processing 4x2 BACK Attack sheet...")
    sheet = Image.open(ATK_BACK_SRC).convert("RGB")
    row_split = 495
    # Carefully chosen split lines keeping row 0 sweeping arcs cleanly separated
    row_cols = [
        [0, 368, 748, 1132, 1536],
        [0, 378, 765, 1145, 1536],
    ]
    row_bounds = [(0, row_split), (row_split, 1024)]
    frames = []
    for r in range(2):
        y0, y1 = row_bounds[r]
        cols = row_cols[r]
        for c in range(4):
            cell = sheet.crop((cols[c], y0, cols[c + 1], y1))
            clean = remove_light_checker_bg(cell)
            # In row 0 col 2 (frame 2), strip any tiny stray arc tip bleeding in from col 3's far-left slash!
            if r == 0 and c == 2:
                carr = np.asarray(clean).copy()
                carr[:, -18:, 3] = 0
                clean = Image.fromarray(carr, mode="RGBA")
            frames.append(clean)

    b_ref = frames[0].getbbox()
    ref_h = float(b_ref[3] - b_ref[1])
    scale = (TARGET_CHAR_H - 2) / ref_h
    print(f"  Back attack ref (f0): h={ref_h:.1f}, scale={scale:.4f}")

    FW, FH = 128, 96
    strip = Image.new("RGBA", (FW * 8, FH), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        bb = fr.getbbox()
        crop = fr.crop(bb)
        nw = max(1, int(round(crop.width * scale)))
        nh = max(1, int(round(crop.height * scale)))
        small = clean_resize_rgba(crop, (nw, nh), keep_glow_alpha=True)
        px = (FW - nw) // 2
        py = min(FH - nh, max(0, FOOT_Y - nh))
        strip.paste(small, (i * FW + px, py), small)

    save_trio(strip, "witch_back_attack", for_attack=True)
    return strip


def main():
    r_strip, l_strip = process_walk_lr()
    s_atk = process_side_attack()
    b_atk = process_back_attack()

    # Build 4-row visual inspection preview on mossy meadow green!
    pw = 128 * 8
    ph = 96 * 4 + 24
    prev = Image.new("RGBA", (pw, ph), (44, 78, 62, 255))
    prev.paste(r_strip, (0, 0), r_strip)
    prev.paste(l_strip, (0, 102), l_strip)
    prev.paste(s_atk, (0, 204), s_atk)
    prev.paste(b_atk, (0, 306), b_atk)
    os.makedirs(os.path.dirname(PREVIEW_OUT), exist_ok=True)
    prev.save(PREVIEW_OUT)
    print("Preview saved:", PREVIEW_OUT)
    print("ALL DONE!")


if __name__ == "__main__":
    main()
