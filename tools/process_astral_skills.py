import os
from collections import deque
import numpy as np
from PIL import Image
from scipy import ndimage

UPLOAD_DIR = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\2c308f52-c274-4397-a36c-012e3183bedd\.user_uploaded"
WITCH_OUT = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites\witch_spellblade"
FX_OUT = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites\fx"
PREVIEW_DIR = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\2c308f52-c274-4397-a36c-012e3183bedd\scratch"

FW_CHAR, FH_CHAR = 144, 128
FOOT_Y = 112
TARGET_CHAR_H = 74

# Uploaded files
SRC_BLINK = os.path.join(UPLOAD_DIR, "media_1797689511975_2002ff8d.jpg")     # 4x2 checkerboard JPG
SRC_R_CAST = os.path.join(UPLOAD_DIR, "media_1797689518358_1fbb3315.png")    # 4x2 transparent RGBA
SRC_W_CAST = os.path.join(UPLOAD_DIR, "media_1797689529639_4f512a48.png")    # 4x2 transparent RGBA
SRC_Q_CAST = os.path.join(UPLOAD_DIR, "media_1797689556958_020a5d44.png")    # 4x2 transparent RGBA
SRC_ULT_VFX = os.path.join(UPLOAD_DIR, "media_1797689563042_f3725a97.jpg")   # 3x3 dark cosmic JPG
SRC_SWORD_RAIN = os.path.join(UPLOAD_DIR, "media_1797689568598_7354dbab.png")  # 3x3 transparent RGBA
SRC_METEOR_VFX = os.path.join(UPLOAD_DIR, "media_1797689597071_a607177b.jpg")  # 3x3 checkerboard JPG with grid lines


def premult_resize(img: Image.Image, target_size, keep_soft_alpha: bool = True):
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
    if keep_soft_alpha:
        out_a = np.where(ra > 0.06, np.clip(ra * 1.12, 0.0, 1.0), 0.0)
    else:
        out_a = np.where(ra >= 0.38, 1.0, 0.0)
        is_glow = (out_rgb[:, :, 2] > 0.56) & ((out_rgb[:, :, 2] - out_rgb[:, :, 0]) > -0.18)
        out_a = np.where(is_glow & (ra >= 0.20), np.maximum(out_a, np.clip(ra * 1.18, 0.0, 1.0)), out_a)
    return Image.fromarray(np.clip(np.concatenate([out_rgb, out_a[:, :, None]], axis=2) * 255.0, 0, 255).astype(np.uint8), mode="RGBA")


def remove_checkerboard_bg(img_rgb: Image.Image, shave_border: int = 0, remove_enclosed: bool = False, keep_magic_cores: bool = False) -> Image.Image:
    """Remove baked white/light-gray checkerboard background via border flood-fill while protecting silver hair, faces, and white-hot magic cores."""
    if shave_border > 0:
        w0, h0 = img_rgb.size
        img_rgb = img_rgb.crop((shave_border, shave_border, w0 - shave_border, h0 - shave_border))

    arr = np.asarray(img_rgb.convert("RGBA")).copy()
    h, w, _ = arr.shape
    r = arr[:, :, 0].astype(np.int32)
    g = arr[:, :, 1].astype(np.int32)
    b = arr[:, :, 2].astype(np.int32)
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    sat = mx - mn
    lum = (0.299 * r + 0.587 * g + 0.114 * b)

    # Checkerboard squares are neutral (low saturation) and bright (white ~252 or light gray ~205..238)
    is_neutral_bright = (sat <= 14) & (lum >= 198)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_neutral_bright[0, x] and not visited[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if is_neutral_bright[h - 1, x] and not visited[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_neutral_bright[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_neutral_bright[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_neutral_bright[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    arr[visited, 3] = 0

    if remove_enclosed:
        rem = arr[:, :, 3] > 0
        # For VFX meteors, never erase bright pixels surrounded by rich blue/purple flame!
        if keep_magic_cores:
            colored_magic = (sat >= 28) & (b >= 120)
            core_shield = ndimage.binary_dilation(colored_magic, iterations=6)
            # Only wipe neutral pockets OUTSIDE the immediate magic core shield or very clear checkerboard
            # Specifically, use a 2-pass check: tiny islands completely encased in blue flame stay solid white!
            cand = rem & (sat <= 10) & (lum >= 205) & (~core_shield)
        else:
            cand = rem & (sat <= 10) & (lum >= 208)
        lbl, num = ndimage.label(cand)
        if num > 0:
            sizes = ndimage.sum(cand, lbl, range(1, num + 1))
            for idx, sz in enumerate(sizes, start=1):
                if sz >= 24:
                    arr[lbl == idx, 3] = 0

    # Gentle edge de-fringe: only strip ultra-pale neutral fringes immediately bordering transparency
    bg = arr[:, :, 3] == 0
    near_bg = ndimage.binary_dilation(bg, iterations=1) & ~bg
    pale_fringe = near_bg & (sat <= 18) & (lum >= 198)
    arr[pale_fringe, 3] = 0

    return Image.fromarray(arr, mode="RGBA")


def generate_normal_map(diffuse: Image.Image, strength=2.4, bevel_weight=0.70):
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


def generate_magic_emission(diffuse: Image.Image, alpha_mode: bool = False):
    """Extract glowing blue/violet/cyan magic, blades, stars, and runes while keeping grey-silver hair calm."""
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    lum = np.maximum(np.maximum(r, g), b)
    violet_blue = (a > 0.12) & (b > 0.52) & ((b - g) > 0.09) & ((b - r) > 0.06)
    cyan_glow = (a > 0.12) & (b > 0.60) & (g > 0.48) & ((b - r) > 0.12)
    magic_zone = ndimage.binary_dilation(violet_blue | cyan_glow, iterations=2)
    magic_core = magic_zone & (a > 0.12) & (b > 0.80) & (g > 0.68)
    mask = violet_blue | cyan_glow | magic_core

    if alpha_mode:
        out = np.zeros((arr.shape[0], arr.shape[1], 4), dtype=np.float32)
        out[mask, 0] = np.clip(r[mask] * 1.12, 0, 1)
        out[mask, 1] = np.clip(g[mask] * 1.08, 0, 1)
        out[mask, 2] = np.clip(b[mask] * 1.35, 0, 1)
        out[mask, 3] = np.clip(a[mask] * (0.45 + 0.55 * lum[mask]), 0, 1)
        return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGBA")
    else:
        out = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.float32)
        out[mask, 0] = np.clip(r[mask] * 1.08, 0, 1)
        out[mask, 1] = np.clip(g[mask] * 1.02, 0, 1)
        out[mask, 2] = np.clip(b[mask] * 1.35, 0, 1)
        return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def find_witch_body_bounds(img_rgba: Image.Image):
    """Locate witch body (dark indigo outfit + hat, ignoring outer bright violet slash arcs) for consistent height & foot anchor."""
    arr = np.asarray(img_rgba)
    h, w, _ = arr.shape
    a = arr[:, :, 3] > 180
    r = arr[:, :, 0].astype(np.int32)
    g = arr[:, :, 1].astype(np.int32)
    b = arr[:, :, 2].astype(np.int32)
    # Dark indigo hat/dress/boots are low-to-mid brightness and opaque
    dark_body = a & (r < 95) & (g < 85) & (b < 140)
    # Remove tiny specks
    lbl, num = ndimage.label(dark_body)
    if num > 0:
        sizes = ndimage.sum(dark_body, lbl, range(1, num + 1))
        # Keep significant parts (hat, dress, boots)
        clean = np.zeros_like(dark_body)
        max_sz = sizes.max()
        for idx, sz in enumerate(sizes, start=1):
            if sz >= max(120, max_sz * 0.08):
                clean |= (lbl == idx)
        if clean.any():
            ys, xs = np.where(clean)
            return int(ys.min()), int(ys.max()), float(xs.mean())
    ys, xs = np.where(a)
    return int(ys.min()), int(ys.max()), float(xs.mean())


def process_char_sheet(src_path, out_prefix, row_xs, row_ys, is_checkerboard=False, align_per_frame=True, ref_frame=0):
    print(f"Processing character sheet -> {out_prefix} ...")
    img = Image.open(src_path)
    img = img.convert("RGB") if is_checkerboard else img.convert("RGBA")

    cells = []
    for r in range(2):
        y0, y1 = row_ys[r], row_ys[r + 1]
        xs = row_xs[r]
        for c in range(4):
            x0, x1 = xs[c], xs[c + 1]
            cell = img.crop((x0, y0, x1, y1))
            if is_checkerboard:
                cell = remove_checkerboard_bg(cell, shave_border=10, remove_enclosed=False)
            # Clean tiny stray edge alpha dots
            arr = np.asarray(cell).copy()
            arr[arr[:, :, 3] < 16, 3] = 0
            # Remove tiny disconnected edge specks from neighbor cells on checkerboard sheets
            if is_checkerboard:
                am = arr[:, :, 3] > 20
                lbl, num = ndimage.label(am)
                if num > 1:
                    sizes = ndimage.sum(am, lbl, range(1, num + 1))
                    for idx, sz in enumerate(sizes, start=1):
                        if sz < 45:
                            arr[lbl == idx, 3] = 0
            cells.append(Image.fromarray(arr, mode="RGBA"))

    # Reference scale from clean character body height (default frame 0)
    top0, bot0, _ = find_witch_body_bounds(cells[ref_frame])
    ref_h = max(100.0, float(bot0 - top0))
    scale = TARGET_CHAR_H / ref_h
    print(f"  ref frame {ref_frame}: top={top0}, bot={bot0}, h={ref_h:.1f}, scale={scale:.4f}")

    # Also compute max cell bounding box scaled so nothing overflows too much
    strip = Image.new("RGBA", (FW_CHAR * 8, FH_CHAR), (0, 0, 0, 0))
    for i, cell in enumerate(cells):
        bb = cell.getbbox()
        if bb is None:
            continue
        top_i, bot_i, cx_i = find_witch_body_bounds(cell)
        cropped = cell.crop(bb)
        nw = max(1, int(round(cropped.width * scale)))
        nh = max(1, int(round(cropped.height * scale)))

        # Keep character body 1:1 identical 74px scale across EVERY frame (never shrink body for tall VFX!)
        fsc = scale
        nw = max(1, int(round(cropped.width * fsc)))
        nh = max(1, int(round(cropped.height * fsc)))
        small = premult_resize(cropped, (nw, nh), keep_soft_alpha=False)

        if align_per_frame:
            body_cx_in_crop = (cx_i - bb[0]) * fsc
            body_bot_in_crop = (bot_i - bb[1]) * fsc
            px = int(round(FW_CHAR * 0.5 - body_cx_in_crop))
            py = int(round(FOOT_Y - body_bot_in_crop))
        else:
            px = (FW_CHAR - nw) // 2
            py = (FH_CHAR - nh) // 2

        # Paste cleanly into frame canvas (clipping only outermost 1-2px glow tips if huge, never shifting boots!)
        frame_canvas = Image.new("RGBA", (FW_CHAR, FH_CHAR), (0, 0, 0, 0))
        frame_canvas.paste(small, (px, py), small)
        strip.paste(frame_canvas, (i * FW_CHAR, 0), frame_canvas)

    os.makedirs(WITCH_OUT, exist_ok=True)
    strip.save(os.path.join(WITCH_OUT, f"{out_prefix}_diffuse.png"))
    generate_normal_map(strip).save(os.path.join(WITCH_OUT, f"{out_prefix}_normal.png"))
    generate_magic_emission(strip, alpha_mode=False).save(os.path.join(WITCH_OUT, f"{out_prefix}_emission.png"))
    print(f"  Saved {out_prefix} trio: {strip.size}")
    return strip


def process_vfx_3x3(src_path, out_prefix, xs, ys, mode="rgba", frame_size=(160, 112), shave=4):
    """mode: 'rgba' (transparent PNG), 'checker' (baked checkerboard JPG), 'additive_dark' (dark cosmic JPG)."""
    print(f"Processing 3x3 VFX -> {out_prefix} (mode={mode}) ...")
    img = Image.open(src_path)
    img = img.convert("RGBA") if mode == "rgba" else img.convert("RGB")
    fw, fh = frame_size
    strip_d = Image.new("RGBA", (fw * 9, fh), (0, 0, 0, 0))
    strip_e = Image.new("RGBA", (fw * 9, fh), (0, 0, 0, 0))

    cells = []
    for r in range(3):
        y0, y1 = ys[r] + (shave if r > 0 else 0), ys[r + 1] - (shave if r < 2 else 0)
        for c in range(3):
            x0, x1 = xs[c] + (shave if c > 0 else 0), xs[c + 1] - (shave if c < 2 else 0)
            cell = img.crop((x0, y0, x1, y1))
            if mode == "checker":
                cell = remove_checkerboard_bg(cell, shave_border=6, remove_enclosed=True, keep_magic_cores=True)
            elif mode == "additive_dark":
                # Keep dark cosmic background clean & fade outermost border smoothly to black so BLEND_MODE_ADD has zero box seam!
                arr = np.asarray(cell.convert("RGBA"), dtype=np.float32)
                # Subtract tiny dark-navy base noise from corners so empty sky is true black
                bg_est = np.array([4.0, 2.0, 42.0])
                arr[:, :, :3] = np.clip(arr[:, :, :3] - bg_est * 0.65, 0, 255)
                ch, cw, _ = arr.shape
                yy, xx = np.mgrid[0:ch, 0:cw]
                # Smooth edge feather along left/right/top/bottom
                ex = np.minimum(xx, cw - 1 - xx) / (cw * 0.14)
                ey = np.minimum(yy, ch - 1 - yy) / (ch * 0.14)
                vign = np.clip(np.minimum(ex, ey), 0.0, 1.0)
                # Stronger fade on bottom border only lightly
                arr[:, :, :3] *= vign[:, :, None]
                arr[:, :, 3] = 255.0
                cell = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
            cells.append(cell)

    for i, cell in enumerate(cells):
        small = premult_resize(cell, (fw, fh), keep_soft_alpha=(mode != "additive_dark"))
        if mode == "additive_dark":
            # Make alpha 255 for clean additive blending
            sarr = np.asarray(small).copy()
            sarr[:, :, 3] = 255
            small = Image.fromarray(sarr, mode="RGBA")
            strip_d.paste(small, (i * fw, 0))
            strip_e.paste(small, (i * fw, 0))
        else:
            strip_d.paste(small, (i * fw, 0), small)
            em = generate_magic_emission(small, alpha_mode=True)
            strip_e.paste(em, (i * fw, 0), em)

    os.makedirs(FX_OUT, exist_ok=True)
    strip_d.save(os.path.join(FX_OUT, f"{out_prefix}_diffuse.png"))
    if mode != "additive_dark":
        strip_e.save(os.path.join(FX_OUT, f"{out_prefix}_emission.png"))
    print(f"  Saved {out_prefix}: {strip_d.size}")
    return strip_d


def save_preview(strip: Image.Image, fw, fh, cols, name, bg=(42, 72, 58, 255)):
    n = strip.width // fw
    rows = (n + cols - 1) // cols
    prev = Image.new("RGBA", (fw * cols, fh * rows), bg)
    for i in range(n):
        c = i % cols
        r = i // cols
        fr = strip.crop((i * fw, 0, (i + 1) * fw, fh))
        prev.paste(fr, (c * fw, r * fh), fr if fr.mode == "RGBA" else None)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    out = os.path.join(PREVIEW_DIR, name)
    prev.save(out)
    print(f"  Preview -> {out}")


if __name__ == "__main__":
    # 1. Q – Tinh Kiếm / Ult cast (4x2 transparent RGBA)
    s_q = process_char_sheet(
        SRC_Q_CAST, "witch_skill_q",
        row_xs=[[0, 324, 751, 1143, 1536], [0, 384, 767, 1164, 1536]],
        row_ys=[0, 512, 1024],
        is_checkerboard=False, ref_frame=0
    )
    save_preview(s_q, FW_CHAR, FH_CHAR, 4, "preview_skill_q.png")

    # 2. W – Nguyệt Luân (4x2 transparent RGBA)
    s_w = process_char_sheet(
        SRC_W_CAST, "witch_skill_w",
        row_xs=[[0, 379, 758, 1151, 1536], [0, 379, 758, 1151, 1536]],
        row_ys=[0, 472, 1024],
        is_checkerboard=False, ref_frame=0
    )
    save_preview(s_w, FW_CHAR, FH_CHAR, 4, "preview_skill_w.png")

    # 3. E – Tinh Bộ & Ult Levitate (4x2 baked checkerboard JPG)
    s_e = process_char_sheet(
        SRC_BLINK, "witch_skill_blink",
        row_xs=[[0, 360, 740, 1130, 1536], [0, 360, 740, 1130, 1536]],
        row_ys=[0, 512, 1024],
        is_checkerboard=True, ref_frame=0
    )
    # Trim tiny neighbor-cell edge slivers cleanly on frames 2, 3, 5
    for suf in ["_diffuse.png", "_normal.png", "_emission.png"]:
        fpath = os.path.join(WITCH_OUT, f"witch_skill_blink{suf}")
        im_b = Image.open(fpath).convert("RGBA")
        arr_b = np.asarray(im_b).copy()
        for fi, wcut in [(2, 18), (3, 20), (5, 32)]:
            x0 = fi * FW_CHAR
            if suf == "_diffuse.png":
                arr_b[:, x0:x0 + wcut, 3] = 0
            elif suf == "_emission.png":
                arr_b[:, x0:x0 + wcut, :3] = 0
            else:
                arr_b[:, x0:x0 + wcut, :3] = [128, 128, 255]
        out_b = Image.fromarray(arr_b)
        if suf != "_diffuse.png":
            out_b = out_b.convert("RGB")
        out_b.save(fpath)
    s_e = Image.open(os.path.join(WITCH_OUT, "witch_skill_blink_diffuse.png")).convert("RGBA")
    save_preview(s_e, FW_CHAR, FH_CHAR, 4, "preview_skill_blink.png")

    # 4. R – Mưa Sao cast (4x2 transparent RGBA)
    s_r = process_char_sheet(
        SRC_R_CAST, "witch_skill_r",
        row_xs=[[0, 325, 736, 1138, 1536], [0, 387, 770, 1150, 1536]],
        row_ys=[0, 478, 1024],
        is_checkerboard=False, ref_frame=0
    )
    save_preview(s_r, FW_CHAR, FH_CHAR, 4, "preview_skill_r.png")

    # 5. VFX: Falling Star Swords AoE (3x3 transparent RGBA)
    v_sw = process_vfx_3x3(
        SRC_SWORD_RAIN, "vfx_sword_rain",
        xs=[0, 504, 1027, 1536], ys=[0, 322, 678, 1024],
        mode="rgba", frame_size=(160, 112), shave=2
    )
    save_preview(v_sw, 160, 112, 3, "preview_vfx_sword_rain.png", bg=(24, 30, 52, 255))

    # 6. VFX: Falling Stars Meteor wave (3x3 baked checkerboard JPG + thin dark borders)
    v_mt = process_vfx_3x3(
        SRC_METEOR_VFX, "vfx_falling_meteors",
        xs=[0, 513, 1022, 1536], ys=[0, 341, 682, 1024],
        mode="checker", frame_size=(160, 112), shave=4
    )
    save_preview(v_mt, 160, 112, 3, "preview_vfx_meteors.png", bg=(24, 30, 52, 255))

    # 7. VFX: Ultimate Giant Astral Sword Impact (3x3 dark cosmic JPG, additive)
    v_ult = process_vfx_3x3(
        SRC_ULT_VFX, "vfx_astral_apocalypse",
        xs=[0, 512, 1024, 1536], ys=[0, 340, 681, 1024],
        mode="additive_dark", frame_size=(256, 170), shave=4
    )
    save_preview(v_ult, 256, 170, 3, "preview_vfx_ultimate.png", bg=(0, 0, 0, 255))

    print("ALL 7 SPRITE SHEETS PROCESSED SUCCESSFULLY!")
