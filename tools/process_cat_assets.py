import os
from collections import deque
import numpy as np
from PIL import Image
from scipy import ndimage

UPLOAD_DIR = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\2c308f52-c274-4397-a36c-012e3183bedd\.user_uploaded"
OUT_DIR = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites\black_cat"
PREVIEW_DIR = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\2c308f52-c274-4397-a36c-012e3183bedd\scratch"

SRC_IDLE = os.path.join(UPLOAD_DIR, "media_1797702013785_a64a58d5.png")       # 3x3 RGBA
SRC_FIRE = os.path.join(UPLOAD_DIR, "media_1797702358335_0708d864.png")       # 3x3 RGBA
SRC_ICE_LT = os.path.join(UPLOAD_DIR, "media_1797702824525_bcbe98ba.png")     # 4x4 RGBA
SRC_SHOULDER = os.path.join(UPLOAD_DIR, "media_1797703022264_f689a3e9.jpg")   # 3x3 black-bg JPG

TARGET_CAT_H = 34.0  # Matches existing cat_walk (34px) & cat_front (33px) 1:1!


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
    out_a = np.where(ra >= 0.35, 1.0, 0.0)
    # Keep bright glowing magic/fire/ice/lightning wisps softly translucent
    bright_fx = (np.maximum(out_rgb[:, :, 0], out_rgb[:, :, 2]) > 0.62)
    out_a = np.where(bright_fx & (ra >= 0.16), np.maximum(out_a, np.clip(ra * 1.18, 0.0, 1.0)), out_a)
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


def generate_cat_emission(diffuse: Image.Image, mode="starry"):
    """Extract glowing eyes, moon collar, starry fur sparkles, Zzz/hearts, and elemental magic."""
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    out = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.float32)

    # Golden eyes, moon pendant, bright star specks on fur
    gold = (a > 0.2) & (r > 0.70) & (g > 0.62) & (b < 0.65)
    stars = (a > 0.2) & (lum > 0.68) & (b > 0.68)

    if mode == "fire":
        fx = (a > 0.15) & (r > 0.68) & ((r - b) > 0.22)
        mask = gold | stars | fx
    elif mode == "ice":
        fx = (a > 0.15) & (b > 0.65) & (g > 0.55) & ((b - r) > 0.10)
        mask = gold | stars | fx
    elif mode == "lightning":
        fx = (a > 0.15) & (b > 0.65) & ((b - g) > 0.12)
        mask = gold | stars | fx
    else:
        # Starry idle / shoulder (also catches purple hearts & Zzz!)
        purple_glow = (a > 0.2) & (b > 0.62) & (r > 0.45) & ((b - g) > 0.20)
        mask = gold | stars | purple_glow

    out[mask, 0] = np.clip(r[mask] * 1.15, 0, 1)
    out[mask, 1] = np.clip(g[mask] * 1.10, 0, 1)
    out[mask, 2] = np.clip(b[mask] * 1.20, 0, 1)
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def find_cat_body(img_rgba: Image.Image):
    """Locate the dark starry cat body (ignoring right-side fire/ice/lightning spell FX)."""
    arr = np.asarray(img_rgba)
    a = arr[:, :, 3] > 180
    r = arr[:, :, 0].astype(np.int32)
    g = arr[:, :, 1].astype(np.int32)
    b = arr[:, :, 2].astype(np.int32)
    # Cat fur is dark indigo/navy (r < 95, g < 85, b < 145)
    cat_fur = a & (r < 95) & (g < 85) & (b < 145)
    lbl, num = ndimage.label(cat_fur)
    if num > 0:
        sizes = ndimage.sum(cat_fur, lbl, range(1, num + 1))
        big = int(np.argmax(sizes)) + 1
        ys, xs = np.where(lbl == big)
        return int(ys.min()), int(ys.max()), float(xs.mean())
    ys, xs = np.where(a)
    return int(ys.min()), int(ys.max()), float(xs.mean())


def clean_shoulder_frame(cell_rgb: Image.Image, has_human: bool) -> Image.Image:
    """Strip black bg AND completely remove the male gray shirt / peach neck / hair so ONLY the starry cat + Zzz + hearts remain!"""
    arr = np.asarray(cell_rgb.convert("RGBA")).copy()
    h, w, _ = arr.shape
    r = arr[:, :, 0].astype(np.int32)
    g = arr[:, :, 1].astype(np.int32)
    b = arr[:, :, 2].astype(np.int32)
    mx = np.maximum(np.maximum(r, g), b)
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # Step 1: Flood-fill pure black background from all 4 borders
    is_black = mx <= 24
    bg = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_black[0, x] and not bg[0, x]:
            bg[0, x] = True; q.append((0, x))
        if is_black[h - 1, x] and not bg[h - 1, x]:
            bg[h - 1, x] = True; q.append((h - 1, x))
    for y in range(h):
        if is_black[y, 0] and not bg[y, 0]:
            bg[y, 0] = True; q.append((y, 0))
        if is_black[y, w - 1] and not bg[y, w - 1]:
            bg[y, w - 1] = True; q.append((y, w - 1))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not bg[ny, nx] and is_black[ny, nx]:
                bg[ny, nx] = True; q.append((ny, nx))

    if has_human:
        # In frames 2..8, the human head/hair/neck sits strictly in the right-hand strip x >= 0.78*w!
        # Zeroing out that right-hand human strip completely eliminates the hair tuft & edge line.
        cut_x = int(w * 0.78)
        bg[:, cut_x:] = True
        bg[h - 10:, :] = True
        # Step 2: Remove warm peach human neck/skin near right edge
        xx = np.arange(w)[None, :]
        skin = (xx > int(w * 0.68)) & (r > 115) & ((r - b) > 14)
        # Step 3: Remove any hair fringe touching cut_x
        hair_cand = (xx > int(w * 0.68)) & (~bg) & (lum < 115) & ((b - r) < 28)
        hair = np.zeros((h, w), dtype=bool)
        qh = deque()
        for y in range(h):
            if hair_cand[y, cut_x - 1] and not hair[y, cut_x - 1]:
                hair[y, cut_x - 1] = True; qh.append((y, cut_x - 1))
        skin_dil = ndimage.binary_dilation(skin, iterations=3)
        for y, x in zip(*np.where(skin_dil & hair_cand)):
            if not hair[y, x]:
                hair[y, x] = True; qh.append((y, x))
        while qh:
            cy, cx = qh.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and not hair[ny, nx] and hair_cand[ny, nx]:
                    hair[ny, nx] = True; qh.append((ny, nx))

        # Step 4: Remove light-gray human shirt shoulder mound touching the bottom edge!
        yy = np.arange(h)[:, None]
        shirt_cand = (yy > int(h * 0.54)) & (~bg) & (
            ((lum >= 106) & ((b - r) < 36) & (r >= 88)) |
            ((yy > int(h * 0.66)) & (lum >= 74) & ((b - r) < 30) & (r >= 58))
        )
        shirt = np.zeros((h, w), dtype=bool)
        qs = deque()
        for x in range(w):
            for y0 in (h - 11, h - 12, h - 14):
                if shirt_cand[y0, x] and not shirt[y0, x]:
                    shirt[y0, x] = True; qs.append((y0, x))
        while qs:
            cy, cx = qs.popleft()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and not shirt[ny, nx] and shirt_cand[ny, nx]:
                    shirt[ny, nx] = True; qs.append((ny, nx))

        human_mask = skin | hair | shirt
        human_closed = ndimage.binary_closing(human_mask, iterations=5)
        human_dil = ndimage.binary_dilation(human_closed, iterations=2)
        outline_junk = human_dil & (~bg) & (mx < 72) & ((yy > int(h * 0.70)) | (xx > int(w * 0.72)))
        bg = bg | human_closed | outline_junk

    arr[bg, 3] = 0

    # Softly remove stray 1-2px dark JPEG fringe bordering transparency, and tiny specks < 35px (except stars/Zzz/hearts)
    rem = arr[:, :, 3] > 0
    near_bg = ndimage.binary_dilation(~rem, iterations=1) & rem
    arr[near_bg & (mx < 26), 3] = 0

    if has_human:
        # Remove any tiny dark leftover shirt/hair specks on the far right (x > 0.76*w) or bottom (y > 0.76*h)
        rem2 = arr[:, :, 3] > 0
        lbl, num = ndimage.label(rem2)
        if num > 1:
            sizes = ndimage.sum(rem2, lbl, range(1, num + 1))
            max_sz = sizes.max()
            for idx, sz in enumerate(sizes, start=1):
                ys, xs = np.where(lbl == idx)
                cx_m, cy_m = float(xs.mean()), float(ys.mean())
                # Keep main cat body AND upper floating Zzz / purple hearts / sigh puff; wipe low/right human fragments
                if sz < max_sz * 0.15 and ((cy_m > h * 0.68) or (cx_m > w * 0.78 and cy_m > h * 0.35)):
                    arr[lbl == idx, 3] = 0

    return Image.fromarray(arr, mode="RGBA")


def save_trio(strip: Image.Image, prefix: str, em_mode="starry"):
    os.makedirs(OUT_DIR, exist_ok=True)
    strip.save(os.path.join(OUT_DIR, f"{prefix}_diffuse.png"))
    generate_normal_map(strip).save(os.path.join(OUT_DIR, f"{prefix}_normal.png"))
    generate_cat_emission(strip, mode=em_mode).save(os.path.join(OUT_DIR, f"{prefix}_emission.png"))
    print(f"  Saved {prefix} trio: {strip.size}")


def save_preview(strip: Image.Image, fw: int, fh: int, cols: int, name: str, bg=(42, 72, 58, 255)):
    n = strip.width // fw
    rows = (n + cols - 1) // cols
    prev = Image.new("RGBA", (fw * cols, fh * rows), bg)
    for i in range(n):
        c, r = i % cols, i // cols
        fr = strip.crop((i * fw, 0, (i + 1) * fw, fh))
        prev.paste(fr, (c * fw, r * fh), fr)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    out = os.path.join(PREVIEW_DIR, name)
    prev.save(out)
    print(f"  Preview -> {out}")


def build_strip_from_cells(cells, fw, fh, foot_y, ref_scale=None, center_cat=True):
    if ref_scale is None:
        t0, b0, _ = find_cat_body(cells[0])
        ref_scale = TARGET_CAT_H / max(50.0, float(b0 - t0))
    strip = Image.new("RGBA", (fw * len(cells), fh), (0, 0, 0, 0))
    for i, cell in enumerate(cells):
        bb = cell.getbbox()
        if bb is None:
            continue
        t_i, b_i, cx_i = find_cat_body(cell)
        cropped = cell.crop(bb)
        nw = max(1, int(round(cropped.width * ref_scale)))
        nh = max(1, int(round(cropped.height * ref_scale)))
        small = premult_resize(cropped, (nw, nh))
        if center_cat:
            px = int(round(fw * 0.5 - (cx_i - bb[0]) * ref_scale))
            py = int(round(foot_y - (b_i - bb[1]) * ref_scale))
        else:
            px = (fw - nw) // 2
            py = foot_y - nh
        fc = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        fc.paste(small, (px, py), small)
        strip.paste(fc, (i * fw, 0), fc)
    return strip, ref_scale


def main():
    # 1. Cat Idle (9 frames: paw-lick + stretch + yawn!)
    print("1. Processing cat_idle (9 frames)...")
    im_idle = Image.open(SRC_IDLE).convert("RGBA")
    ixs = [0, 398, 842, 1330]
    iys = [0, 359, 749, 1182]
    idle_cells = []
    for r in range(3):
        for c in range(3):
            cell = im_idle.crop((ixs[c], iys[r], ixs[c + 1], iys[r + 1]))
            arr = np.asarray(cell).copy()
            arr[arr[:, :, 3] < 16, 3] = 0
            idle_cells.append(Image.fromarray(arr, mode="RGBA"))
    s_idle, _ = build_strip_from_cells(idle_cells, fw=64, fh=48, foot_y=44)
    save_trio(s_idle, "cat_idle", em_mode="starry")
    save_preview(s_idle, 64, 48, 3, "preview_cat_idle.png")

    # 2. Cat Cast Fire (5 pure cat-only frames from 0708d864.png: f0, f1, f2, f3, f8 — NO dummy!)
    print("2. Processing cat_cast_fire (5 frames)...")
    im_fire = Image.open(SRC_FIRE).convert("RGBA")
    fxs = [0, 472, 980, 1536]
    fys = [0, 331, 701, 1024]
    fire_raw = []
    for r in range(3):
        for c in range(3):
            cell = im_fire.crop((fxs[c], fys[r], fxs[c + 1], fys[r + 1]))
            arr = np.asarray(cell).copy()
            arr[arr[:, :, 3] < 16, 3] = 0
            fire_raw.append(Image.fromarray(arr, mode="RGBA"))
    fire_cells = [fire_raw[0], fire_raw[1], fire_raw[2], fire_raw[3], fire_raw[8]]
    s_fire, _ = build_strip_from_cells(fire_cells, fw=96, fh=56, foot_y=48)
    save_trio(s_fire, "cat_cast_fire", em_mode="fire")
    save_preview(s_fire, 96, 56, 5, "preview_cat_fire.png")

    # 3 & 4. Cat Cast Ice (4 pure cat frames) & Lightning (4 pure cat frames) from bcbe98ba.png!
    print("3 & 4. Processing cat_cast_ice & cat_cast_lightning...")
    im_il = Image.open(SRC_ICE_LT).convert("RGBA")
    ilxs = [0, 378, 767, 1156, 1536]
    ilys = [0, 248, 510, 761, 1024]
    il_grid = []
    for r in range(4):
        row = []
        for c in range(4):
            cell = im_il.crop((ilxs[c], ilys[r], ilxs[c + 1], ilys[r + 1]))
            arr = np.asarray(cell).copy()
            arr[arr[:, :, 3] < 16, 3] = 0
            row.append(Image.fromarray(arr, mode="RGBA"))
        il_grid.append(row)

    # Measure ref scale from r0c0 (clean standing cat holding ice diamond)
    t_il, b_il, _ = find_cat_body(il_grid[0][0])
    il_scale = TARGET_CAT_H / max(50.0, float(b_il - t_il))

    # Ice: ready (r3c3 calm cat) -> ice diamond (r0c0) -> swirling frost vortex (r0c1) -> diamond settle (r0c0)
    ice_cells = [il_grid[3][3], il_grid[0][0], il_grid[0][1], il_grid[0][0]]
    s_ice, _ = build_strip_from_cells(ice_cells, fw=96, fh=56, foot_y=48, ref_scale=il_scale)
    save_trio(s_ice, "cat_cast_ice", em_mode="ice")
    save_preview(s_ice, 96, 56, 4, "preview_cat_ice.png")

    # Lightning: ready (r3c3) -> lightning diamond (r2c0) -> crackling lightning orb (r2c1) -> sparkle settle (r3c3)
    lt_cells = [il_grid[3][3], il_grid[2][0], il_grid[2][1], il_grid[3][3]]
    s_lt, _ = build_strip_from_cells(lt_cells, fw=96, fh=56, foot_y=48, ref_scale=il_scale)
    save_trio(s_lt, "cat_cast_lightning", em_mode="lightning")
    save_preview(s_lt, 96, 56, 4, "preview_cat_lightning.png")

    # 5. Cat Shoulder Jump & Sleep (9 frames from f689a3e9.jpg, male shoulder/neck/hair REMOVED!)
    print("5. Processing cat_shoulder (9 frames, removing human shoulder)...")
    im_sh = Image.open(SRC_SHOULDER).convert("RGB")
    sxs = [0, 443, 886, 1330]
    sys_ = [0, 394, 788, 1182]
    sh_cells = []
    for r in range(3):
        for c in range(3):
            idx = r * 3 + c
            # Shave 8px off inner grid lines cleanly
            x0 = sxs[c] + (6 if c > 0 else 2)
            x1 = sxs[c + 1] - (6 if c < 2 else 2)
            y0 = sys_[r] + (6 if r > 0 else 2)
            y1 = sys_[r + 1] - (6 if r < 2 else 2)
            cell = im_sh.crop((x0, y0, x1, y1))
            clean = clean_shoulder_frame(cell, has_human=(idx >= 2))
            sh_cells.append(clean)

    # Scale from f0 (standing cat alert jump prep) to TARGET_CAT_H = 34 (so sleeping cat fits snugly on witch's shoulder!)
    t_sh, b_sh, _ = find_cat_body(sh_cells[0])
    sh_scale = (TARGET_CAT_H * 0.92) / max(50.0, float(b_sh - t_sh))
    s_sh, _ = build_strip_from_cells(sh_cells, fw=64, fh=56, foot_y=48, ref_scale=sh_scale)
    save_trio(s_sh, "cat_shoulder", em_mode="starry")
    save_preview(s_sh, 64, 56, 3, "preview_cat_shoulder.png", bg=(42, 72, 58, 255))

    print("ALL 5 NEW CAT SPRITE SHEETS PROCESSED!")


if __name__ == "__main__":
    main()
