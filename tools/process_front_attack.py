import os
from collections import deque
import numpy as np
from PIL import Image
from scipy import ndimage

SHEET_PATH = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\.user_uploaded\media_1797668175347_35a43b00.jpg"
CLOSEUP_PATH = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\.user_uploaded\media_1797667966165_82557b8d.jpg"
OUT_DIR = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites\witch_spellblade"
PREVIEW_OUT = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\scratch\front_attack_preview.png"

COL_SPLITS = [0, 375, 771, 1156, 1536]
ROW_SPLITS = [0, 502, 1024]

FW_OUT, FH_OUT = 128, 96
FOOT_Y = 92
TARGET_CHAR_H = 74


def remove_black_bg_smart(img_rgb: Image.Image):
    """Remove black background connected to borders without eroding dark navy hat/boots or violet glow."""
    arr = np.asarray(img_rgb.convert("RGBA")).copy()
    h, w, _ = arr.shape
    r = arr[:, :, 0].astype(np.int32)
    g = arr[:, :, 1].astype(np.int32)
    b = arr[:, :, 2].astype(np.int32)
    mx = np.maximum(np.maximum(r, g), b)
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # Border-connected near-black pixels (strict threshold so dark indigo clothing stays 100% solid)
    is_bg = (mx <= 20) | ((lum <= 14) & ((b - r) < 12))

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

    # Also softly clean tiny isolated dark background islands (e.g., inside floating sword arcs)
    alpha = arr[:, :, 3] > 0
    pure_dark = alpha & (mx <= 12) & ((b - r) < 8)
    lbl, num = ndimage.label(pure_dark)
    if num > 0:
        sizes = ndimage.sum(pure_dark, lbl, range(1, num + 1))
        for idx, sz in enumerate(sizes, start=1):
            # Only wipe medium-to-large pure black voids enclosed by glowing slashes
            if sz >= 90:
                arr[lbl == idx, 3] = 0

    # Soft feather/alpha for very dim glow pixels touching transparent background (prevents ugly black fringe!)
    bg_mask = arr[:, :, 3] == 0
    near_bg = ndimage.binary_dilation(bg_mask, iterations=2) & ~bg_mask
    fringe = near_bg & (mx < 38) & ((b - r) >= 4)
    arr[fringe, 3] = np.clip((mx[fringe] / 38.0) * 255.0, 40, 255).astype(np.uint8)
    # Wipe ultra-dark neutral fringe pixels (JPEG noise around edges)
    junk_fringe = near_bg & (mx < 22) & ((b - r) < 8)
    arr[junk_fringe, 3] = 0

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
    # Keep bright violet/white slash sparks slightly translucent if delicate
    is_glow = (out_rgb[:, :, 2] > 0.58) & ((out_rgb[:, :, 2] - out_rgb[:, :, 0] > -0.18))
    out_a = np.where(ra >= 0.42, 1.0, 0.0)
    out_a = np.where(is_glow & (ra >= 0.22), np.maximum(out_a, np.clip(ra * 1.15, 0.0, 1.0)), out_a)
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


def generate_attack_emission(diffuse: Image.Image):
    """Extract luminous violet/blue/white runic blades, slash arcs, runes, stars, and eyes (skip neutral silver hair)."""
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    out = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.float32)

    # Strong blue/violet saturation captures floating blades, rune ribbons & slash trails while ignoring grey-white hair!
    violet_blue = (a > 0.18) & (b > 0.58) & ((b - g) > 0.10) & ((b - r) > 0.08)
    cyan_glow = (a > 0.18) & (b > 0.65) & (g > 0.52) & ((b - r) > 0.14)
    magic_zone = ndimage.binary_dilation(violet_blue | cyan_glow, iterations=2)
    magic_core = magic_zone & (a > 0.18) & (b > 0.85) & (g > 0.72)

    mask = violet_blue | cyan_glow | magic_core
    out[mask, 0] = np.clip(r[mask] * 1.05, 0, 1)
    out[mask, 1] = np.clip(g[mask] * 1.00, 0, 1)
    out[mask, 2] = np.clip(b[mask] * 1.32, 0, 1)
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def find_body_anchor(img_rgba: Image.Image):
    """Find character hat-top & boot-bottom in the central band to lock all 8 frames to identical scale & center."""
    arr = np.asarray(img_rgba)
    h, w, _ = arr.shape
    cx0, cx1 = int(w * 0.28), int(w * 0.72)
    solid = arr[:, cx0:cx1, 3] > 200
    # Exclude pure white/bright-violet slash arcs from anchor by using darker clothing/hair interior
    rgb = arr[:, cx0:cx1, :3].astype(np.int32)
    not_pure_violet_fx = ~((rgb[:, :, 2] > 210) & (rgb[:, :, 2] - rgb[:, :, 1] > 45))
    body_mask = solid & not_pure_violet_fx
    ys, xs = np.where(body_mask)
    return int(ys.min()), int(ys.max()), int((xs.min() + xs.max()) * 0.5) + cx0


def process_front_attack_sheet():
    print("Slicing & processing 8-frame Twin Floating Runic Swords attack sheet...")
    sheet = Image.open(SHEET_PATH).convert("RGB")
    frames = []
    for row in range(2):
        y0, y1 = ROW_SPLITS[row], ROW_SPLITS[row + 1]
        for col in range(4):
            x0, x1 = COL_SPLITS[col], COL_SPLITS[col + 1]
            # Shave tiny neighbor-arc bleed on inner grid boundaries
            if col == 3:
                x0 += 8
            elif col == 2:
                x0 += 4
                x1 -= 4
            cell = sheet.crop((x0, y0, x1, y1))
            clean = remove_black_bg_smart(cell)
            frames.append(clean)

    # Use Frame 0 (clean standing summon pose) as height & foot reference
    # Note: Frame 0 has ground ring beneath boots, so find actual boot bottom slightly above lowest ring
    arr0 = np.asarray(frames[0])
    h0, w0, _ = arr0.shape
    # Find hat top & boots bottom in narrow center slice x in [0.40, 0.60]
    cx0, cx1 = int(w0 * 0.40), int(w0 * 0.60)
    core0 = arr0[:, cx0:cx1, 3] > 200
    rgb0 = arr0[:, cx0:cx1, :3].astype(np.int32)
    # Boots are dark indigo (not bright violet floor ring)
    hat_boot = core0 & (rgb0[:, :, 2] < 210)
    row_density = hat_boot.sum(axis=1)
    # Hat top is first row with >= 6 pixels; boot bottom is last contiguous row with >= 14 pixels
    ys_top = np.where(row_density >= 6)[0]
    top_y = int(ys_top[0])
    ys_bot = np.where(row_density >= 14)[0]
    bot_y = int(ys_bot[-1])
    ref_h = float(bot_y - top_y)
    ref_cx = w0 * 0.5
    scale = TARGET_CHAR_H / ref_h
    print(f"  Frame 0 ref: top={top_y}, bot={bot_y}, h={ref_h}, scale={scale:.4f}")

    out_strip = Image.new("RGBA", (FW_OUT * 8, FH_OUT), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        # Measure each frame's center hair/hat anchor lightly so sprite stays centered
        nw = max(1, int(round(fr.width * scale)))
        nh = max(1, int(round(fr.height * scale)))
        small = clean_resize_rgba(fr, (nw, nh))
        # Use uniform cell crop offset calibrated to frame 0 hat/boot alignment
        px = int(round((FW_OUT * 0.5) - (fr.width * 0.5) * scale))
        # Frame 0 & 7 are slightly taller canvas rows, clamp gently so bottom rune arc stays inside 96px
        py = int(round(FOOT_Y - (bot_y if i < 4 else bot_y - 6) * scale))
        # Keep frame inside vertical bounds [1, FH_OUT - nh]
        py = max(0, min(py, FH_OUT - nh))
        # If frame has glowing aura above hat, keep balanced
        out_strip.paste(small, (i * FW_OUT + px, py), small)

    os.makedirs(OUT_DIR, exist_ok=True)
    out_strip.save(os.path.join(OUT_DIR, "witch_front_attack_diffuse.png"))
    generate_normal_map(out_strip).save(os.path.join(OUT_DIR, "witch_front_attack_normal.png"))
    generate_attack_emission(out_strip).save(os.path.join(OUT_DIR, "witch_front_attack_emission.png"))
    print(f"  Saved witch_front_attack trio: {out_strip.size} (8 frames of {FW_OUT}x{FH_OUT})")
    return out_strip


def extract_astral_sword():
    """Extract the real ornate floating starlight sword from the closeup reference image!"""
    print("Extracting ornate Astral Sword from closeup art...")
    im = Image.open(CLOSEUP_PATH).convert("RGB")
    w, h = im.size
    # Right floating sword sits cleanly on the far right side around x=[0.855*w, 0.995*w], y=[0.27*h, 0.585*h]
    crop_box = (int(w * 0.858), int(h * 0.272), int(w * 0.995), int(h * 0.585))
    sword_raw = im.crop(crop_box)
    sword_clean = remove_black_bg_smart(sword_raw)
    # Keep only the largest connected component (the sword itself, stripping any stray bottom sparkle/hair)
    alpha_mask = np.asarray(sword_clean)[:, :, 3] > 30
    lbl, num = ndimage.label(alpha_mask)
    if num > 1:
        sizes = ndimage.sum(alpha_mask, lbl, range(1, num + 1))
        keep = int(np.argmax(sizes)) + 1
        sarr = np.asarray(sword_clean).copy()
        sarr[lbl != keep, 3] = 0
        sword_clean = Image.fromarray(sarr, mode="RGBA")
    bbox = sword_clean.getbbox()
    if bbox:
        sword_clean = sword_clean.crop(bbox)
    # In closeup image, sword hilt is at TOP and tip points DOWN-LEFT (~7 deg).
    # Rotate +97 deg CCW so hilt is on LEFT and sharp tip points cleanly RIGHT (+X)!
    sword_horiz = sword_clean.rotate(97, resample=Image.Resampling.BICUBIC, expand=True)
    sb = sword_horiz.getbbox()
    if sb:
        sword_horiz = sword_horiz.crop(sb)

    # Fit cleanly onto 48x20 canvas pointing RIGHT (+X), hilt on left, tip on right
    SW, SH = 48, 20
    scale = min(44.0 / sword_horiz.width, 18.0 / sword_horiz.height)
    nw = max(1, int(round(sword_horiz.width * scale)))
    nh = max(1, int(round(sword_horiz.height * scale)))
    small = clean_resize_rgba(sword_horiz, (nw, nh))
    canvas = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    canvas.paste(small, ((SW - nw) // 2, (SH - nh) // 2), small)

    canvas.save(os.path.join(OUT_DIR, "magic_sword_diffuse.png"))
    generate_attack_emission(canvas).save(os.path.join(OUT_DIR, "magic_sword_emission.png"))
    print(f"  Saved ornate astral magic_sword: {canvas.size}")
    return canvas


def build_preview(strip, sword):
    os.makedirs(os.path.dirname(PREVIEW_OUT), exist_ok=True)
    # 2-row readable preview on mossy green meadow color so transparency/fringes are obvious!
    pw, ph = FW_OUT * 4, FH_OUT * 2 + 44
    prev = Image.new("RGBA", (pw, ph), (44, 78, 62, 255))
    for i in range(8):
        col = i % 4
        row = i // 4
        fr = strip.crop((i * FW_OUT, 0, (i + 1) * FW_OUT, FH_OUT))
        prev.paste(fr, (col * FW_OUT, row * FH_OUT), fr)
    # Paste enlarged sword on bottom row
    sw_big = sword.resize((sword.width * 2, sword.height * 2), Image.NEAREST)
    prev.paste(sw_big, (16, FH_OUT * 2 + 2), sw_big)
    # Also paste original witch_idle_hair frame 0 for 1:1 height comparison
    idle = Image.open(os.path.join(OUT_DIR, "witch_idle_hair_diffuse.png")).convert("RGBA").crop((0, 0, 96, 96))
    prev.paste(idle, (180, FH_OUT * 2 - 52), idle)
    prev.save(PREVIEW_OUT)
    print("Preview saved:", PREVIEW_OUT)


if __name__ == "__main__":
    strip = process_front_attack_sheet()
    sword = extract_astral_sword()
    build_preview(strip, sword)
    print("ALL DONE!")
