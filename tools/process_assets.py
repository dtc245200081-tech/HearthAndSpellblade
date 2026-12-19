import os
import json
import base64
import io
from collections import deque
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

PROJECT_ROOT = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade"
SPRITES_DIR = os.path.join(PROJECT_ROOT, "assets", "sprites")

SCRATCH_INSPECT = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\scratch\piskel_inspect"
WALK_STRIP = os.path.join(SCRATCH_INSPECT, "walk_sheet_strip.png")
ATTACK_STRIP = os.path.join(SCRATCH_INSPECT, "attack_strip.png")
CAT_STRIP = os.path.join(SCRATCH_INSPECT, "walk_f01_strip.png")


def slice_strip(strip_path, frame_w, frame_h):
    strip = Image.open(strip_path).convert("RGBA")
    fc = strip.width // frame_w
    return [strip.crop((i * frame_w, 0, (i + 1) * frame_w, frame_h)) for i in range(fc)]


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def extract_piskel_frames(piskel_path):
    with open(piskel_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    p = data["piskel"]
    w, h, fps = p["width"], p["height"], p["fps"]
    layer = json.loads(p["layers"][0])
    fc = layer["frameCount"]
    b64 = layer["chunks"][0]["base64PNG"].split(",", 1)[1]
    strip = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGBA")
    frames = [strip.crop((i * w, 0, (i + 1) * w, h)) for i in range(fc)]
    return frames, (w, h), fps


def clean_resize_rgba(img: Image.Image, target_size, sharpen_alpha=True):
    """Downscale RGBA cleanly without dark/white fringes using premultiplied alpha + crisp pixel snap."""
    arr = np.asarray(img, dtype=np.float32) / 255.0
    a = arr[:, :, 3:4]
    rgb_pre = arr[:, :, :3] * a
    pre = np.concatenate([rgb_pre, a], axis=2)
    pre_img = Image.fromarray(np.clip(pre * 255.0, 0, 255).astype(np.uint8), mode="RGBA")
    resized = pre_img.resize(target_size, resample=Image.Resampling.LANCZOS)
    r = np.asarray(resized, dtype=np.float32) / 255.0
    ra = r[:, :, 3]
    out_rgb = np.zeros_like(r[:, :, :3])
    mask = ra > 0.02
    out_rgb[mask] = r[:, :, :3][mask] / ra[mask, None]
    out_rgb = np.clip(out_rgb, 0.0, 1.0)
    if sharpen_alpha:
        out_a = np.where(ra >= 0.42, 1.0, 0.0)
        bright = (out_rgb[:, :, 2] > 0.65) & (out_rgb[:, :, 0] > 0.35) & (ra > 0.18)
        out_a = np.where(bright, np.maximum(out_a, np.clip(ra * 1.15, 0.0, 1.0)), out_a)
    else:
        out_a = np.where(ra >= 0.35, ra, 0.0)
    out = np.concatenate([out_rgb, out_a[:, :, None]], axis=2)
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGBA")


def flood_fill_remove_bg(img: Image.Image, tolerance=28):
    """Remove solid dark background connected to borders without deleting interior dark fur."""
    arr = np.asarray(img.convert("RGBA")).copy()
    h, w, _ = arr.shape
    corners = np.array([
        arr[0, 0, :3], arr[0, w - 1, :3],
        arr[h - 1, 0, :3], arr[h - 1, w - 1, :3],
        arr[2, 2, :3], arr[2, w - 3, :3],
    ], dtype=np.float32)
    bg = np.median(corners, axis=0)
    diff = np.linalg.norm(arr[:, :, :3].astype(np.float32) - bg[None, None, :], axis=2)
    is_bg_candidate = diff <= tolerance

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_bg_candidate[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if is_bg_candidate[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_bg_candidate[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_bg_candidate[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg_candidate[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    arr[visited, 3] = 0
    return Image.fromarray(arr, mode="RGBA")


def generate_normal_map(diffuse: Image.Image, strength=2.6, bevel_weight=0.75):
    """Generate tangent-space OpenGL normal map (Y-up) for Godot 4 CanvasTexture."""
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]

    solid = (alpha > 0.35).astype(np.float32)
    dist = ndimage.distance_transform_edt(solid)
    bevel = np.clip(dist / 6.0, 0.0, 1.0)
    bevel = ndimage.gaussian_filter(bevel, sigma=0.8)

    height = lum * (1.0 - bevel_weight) + bevel * bevel_weight
    height = ndimage.gaussian_filter(height, sigma=0.6)

    gx = ndimage.sobel(height, axis=1) * strength
    gy = ndimage.sobel(height, axis=0) * strength

    nx = -gx
    ny = gy
    nz = np.ones_like(nx)

    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx /= norm
    ny /= norm
    nz /= norm

    out = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.float32)
    out[:, :, 0] = np.where(alpha > 0.1, nx * 0.5 + 0.5, 0.5)
    out[:, :, 1] = np.where(alpha > 0.1, ny * 0.5 + 0.5, 0.5)
    out[:, :, 2] = np.where(alpha > 0.1, nz * 0.5 + 0.5, 1.0)

    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def generate_witch_emission(diffuse: Image.Image, sword_tint_mask=False):
    """Extract glowing emission mask: arcane sword, crescent slash, hat star/moon runes, glowing eyes (excluding silver hair)."""
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    out = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.float32)

    # Strong cyan/blue saturation separates magic blade & slash from silver/grey hair!
    cyan_magic = (a > 0.15) & (b > 0.60) & (g > 0.50) & ((b - r) > 0.14)
    # Intense blue-tinted white core strictly touching cyan magic
    core_white = (a > 0.15) & (b > 0.90) & (g > 0.85) & ((b - r) > 0.06)
    purple_eye = (a > 0.5) & (b > 0.58) & (r > 0.30) & ((b - g) > 0.22)

    # Dilate cyan slightly to capture the bright inner core of the sword & crescent slash
    near_magic = ndimage.binary_dilation(cyan_magic, iterations=2)
    slash_core = near_magic & (a > 0.15) & (b > 0.84) & (g > 0.80)

    if sword_tint_mask:
        mask = cyan_magic | core_white | slash_core
        out[mask, 0] = np.clip(b[mask] * 1.15, 0, 1)
        out[mask, 1] = np.clip(g[mask] * 1.15, 0, 1)
        out[mask, 2] = np.clip(b[mask] * 1.15, 0, 1)
    else:
        em_cyan = cyan_magic | core_white | slash_core
        out[em_cyan, 0] = np.clip(r[em_cyan] * 0.75, 0, 1)
        out[em_cyan, 1] = np.clip(g[em_cyan] * 1.05, 0, 1)
        out[em_cyan, 2] = np.clip(b[em_cyan] * 1.30, 0, 1)
        out[purple_eye, 0] = r[purple_eye] * 0.80
        out[purple_eye, 1] = g[purple_eye] * 0.45
        out[purple_eye, 2] = b[purple_eye] * 1.15

    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def generate_cat_emission(diffuse: Image.Image):
    """Extract glowing golden eyes, crescent moon charm, and purple/gold fur stars."""
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    out = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.float32)

    gold_glow = (a > 0.3) & (r > 0.62) & (g > 0.50) & ((r - b) > 0.10)
    star_violet = (a > 0.3) & (r > 0.45) & (b > 0.65) & ((b - g) > 0.14)
    white_spark = (a > 0.3) & (r > 0.82) & (g > 0.78) & (b > 0.72)

    mask = gold_glow | star_violet | white_spark
    out[mask, 0] = np.clip(r[mask] * 1.2, 0, 1)
    out[mask, 1] = np.clip(g[mask] * 1.15, 0, 1)
    out[mask, 2] = np.clip(b[mask] * 1.15, 0, 1)
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def save_trio(folder, base_name, sheet_rgba: Image.Image, emission_fn=None, normal_strength=2.6):
    ensure_dir(folder)
    sheet_rgba.save(os.path.join(folder, f"{base_name}_diffuse.png"))
    normal = generate_normal_map(sheet_rgba, strength=normal_strength)
    normal.save(os.path.join(folder, f"{base_name}_normal.png"))
    if emission_fn is not None:
        em = emission_fn(sheet_rgba)
        em.save(os.path.join(folder, f"{base_name}_emission.png"))


def process_witch():
    print("Processing Witch Spellblade sprites...")
    out_dir = os.path.join(SPRITES_DIR, "witch_spellblade")
    ensure_dir(out_dir)

    TARGET_CHAR_H = 74
    FOOT_Y = 92

    raw_walk = slice_strip(WALK_STRIP, 764, 764)
    walk_heights = [im.getbbox()[3] - im.getbbox()[1] for im in raw_walk]
    walk_scale = TARGET_CHAR_H / float(max(walk_heights))

    CW, CH = 96, 96
    walk_strip = Image.new("RGBA", (CW * len(raw_walk), CH), (0, 0, 0, 0))
    for i, im in enumerate(raw_walk):
        bbox = im.getbbox()
        crop = im.crop(bbox)
        nw = max(1, int(round(crop.width * walk_scale)))
        nh = max(1, int(round(crop.height * walk_scale)))
        small = clean_resize_rgba(crop, (nw, nh), sharpen_alpha=True)
        px = (CW - nw) // 2 - 2
        py = FOOT_Y - nh
        walk_strip.paste(small, (i * CW + px, py), small)

    save_trio(out_dir, "witch_walk", walk_strip, generate_witch_emission, normal_strength=2.5)

    raw_atk = slice_strip(ATTACK_STRIP, 624, 832)
    b0 = raw_atk[0].getbbox()
    atk_ref_h = b0[3] - b0[1]
    atk_scale = TARGET_CHAR_H / float(atk_ref_h)

    AW_OUT, AH_OUT = 128, 96
    atk_strip = Image.new("RGBA", (AW_OUT * len(raw_atk), AH_OUT), (0, 0, 0, 0))
    ref_cx = (b0[0] + b0[2]) * 0.5
    ref_by = b0[3]
    for i, im in enumerate(raw_atk):
        nw = int(round(im.width * atk_scale))
        nh = int(round(im.height * atk_scale))
        small = clean_resize_rgba(im, (nw, nh), sharpen_alpha=True)
        anchor_x = 58
        paste_x = int(round(anchor_x - ref_cx * atk_scale))
        paste_y = int(round(FOOT_Y - ref_by * atk_scale))
        atk_strip.paste(small, (i * AW_OUT + paste_x, paste_y), small)

    save_trio(out_dir, "witch_attack", atk_strip, generate_witch_emission, normal_strength=2.6)
    atk_mask = generate_witch_emission(atk_strip, sword_tint_mask=True)
    atk_mask.save(os.path.join(out_dir, "witch_attack_sword_mask.png"))

    print(f"  Witch walk: {walk_strip.size} ({len(raw_walk)} frames of {CW}x{CH})")
    print(f"  Witch attack: {atk_strip.size} ({len(raw_atk)} frames of {AW_OUT}x{AH_OUT})")


def process_cat():
    print("Processing Starry Black Cat sprites...")
    out_dir = os.path.join(SPRITES_DIR, "black_cat")
    ensure_dir(out_dir)

    raw_cat = slice_strip(CAT_STRIP, 598, 540)
    cleaned = [flood_fill_remove_bg(fr, tolerance=28) for fr in raw_cat]
    heights = [fr.getbbox()[3] - fr.getbbox()[1] for fr in cleaned if fr.getbbox()]
    TARGET_CAT_H = 34
    scale = TARGET_CAT_H / float(max(heights))

    OW, OH = 48, 40
    FOOT_Y = 38
    cat_strip = Image.new("RGBA", (OW * len(cleaned), OH), (0, 0, 0, 0))
    for i, fr in enumerate(cleaned):
        bbox = fr.getbbox()
        crop = fr.crop(bbox)
        nw = max(1, int(round(crop.width * scale)))
        nh = max(1, int(round(crop.height * scale)))
        small = clean_resize_rgba(crop, (nw, nh), sharpen_alpha=True)
        px = (OW - nw) // 2
        py = FOOT_Y - nh
        cat_strip.paste(small, (i * OW + px, py), small)

    save_trio(out_dir, "cat_walk", cat_strip, generate_cat_emission, normal_strength=2.8)
    print(f"  Cat walk: {cat_strip.size} ({len(cleaned)} frames of {OW}x{OH})")


def make_mushroom_enemy():
    """Create crisp 48x48 x 4-frame Ghibli Forest Mushroom enemy (Diffuse/Normal/Emission)."""
    print("Generating Forest Mushroom Enemy sprites...")
    out_dir = os.path.join(SPRITES_DIR, "enemies")
    ensure_dir(out_dir)
    FW, FH = 48, 48
    strip = Image.new("RGBA", (FW * 4, FH), (0, 0, 0, 0))
    em = Image.new("RGB", (FW * 4, FH), (0, 0, 0))

    frames_cfg = [
        (0, 0, 0, 0.7, 0),
        (2, 2, 1, 0.8, 0),
        (-2, -1, -1, 1.0, 2),
        (1, 1, 0, 1.0, 5),
    ]
    for i, (sq, sy, fo, glow, lx) in enumerate(frames_cfg):
        img = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        eimg = Image.new("RGB", (FW, FH), (0, 0, 0))
        ed = ImageDraw.Draw(eimg)

        cx = 24 + lx
        by = 43 + sy
        d.ellipse([cx - 8 - fo, by - 5, cx - 2 - fo, by], fill=(78, 56, 48, 255), outline=(28, 18, 26, 255))
        d.ellipse([cx + 2 + fo, by - 5, cx + 8 + fo, by], fill=(78, 56, 48, 255), outline=(28, 18, 26, 255))
        stem_top = 24 + sq
        d.rounded_rectangle([cx - 9, stem_top, cx + 9, by - 2], radius=5, fill=(224, 206, 178, 255), outline=(36, 24, 34, 255))
        d.rectangle([cx - 8, stem_top + 4, cx - 4, by - 4], fill=(184, 158, 132, 255))
        eye_y = stem_top + 7
        d.rectangle([cx - 5, eye_y, cx - 3, eye_y + 3], fill=(32, 20, 38, 255))
        d.rectangle([cx + 3, eye_y, cx + 5, eye_y + 3], fill=(32, 20, 38, 255))
        d.point((cx - 4, eye_y), fill=(255, 224, 120, 255))
        d.point((cx + 4, eye_y), fill=(255, 224, 120, 255))
        ed.point((cx - 4, eye_y), fill=(int(255 * glow), int(200 * glow), 80))
        ed.point((cx + 4, eye_y), fill=(int(255 * glow), int(200 * glow), 80))

        cap_top = 10 + sq
        cap_bot = 27 + sq
        d.ellipse([cx - 17, cap_top, cx + 17, cap_bot], fill=(168, 58, 66, 255), outline=(36, 20, 32, 255))
        d.pieslice([cx - 15, cap_top + 2, cx + 15, cap_bot - 4], start=195, end=345, fill=(214, 86, 82, 255))
        d.ellipse([cx - 12, cap_bot - 7, cx + 12, cap_bot + 1], fill=(208, 180, 146, 255), outline=(56, 36, 40, 255))
        spots = [(cx - 9, cap_top + 8, 2), (cx + 1, cap_top + 5, 3), (cx + 9, cap_top + 9, 2), (cx - 2, cap_top + 12, 1)]
        for sx, spy, sr in spots:
            d.ellipse([sx - sr, spy - sr, sx + sr, spy + sr], fill=(140, 245, 225, 255))
            c = (int(90 * glow), int(245 * glow), int(215 * glow))
            ed.ellipse([sx - sr, spy - sr, sx + sr, spy + sr], fill=c)

        strip.paste(img, (i * FW, 0))
        em.paste(eimg, (i * FW, 0))

    strip.save(os.path.join(out_dir, "mushroom_diffuse.png"))
    generate_normal_map(strip, strength=3.0).save(os.path.join(out_dir, "mushroom_normal.png"))
    em.save(os.path.join(out_dir, "mushroom_emission.png"))


def make_environment_assets():
    print("Generating Environment & Item pixel art...")
    env_dir = os.path.join(SPRITES_DIR, "environment")
    ensure_dir(env_dir)

    rng = np.random.default_rng(42)

    gw, gh = 640, 72
    g_img = Image.new("RGBA", (gw, gh), (0, 0, 0, 0))
    g_em = Image.new("RGB", (gw, gh), (0, 0, 0))
    gd = ImageDraw.Draw(g_img)
    ged = ImageDraw.Draw(g_em)

    gd.rectangle([0, 14, gw, gh], fill=(56, 44, 48, 255))
    gd.rectangle([0, 28, gw, gh], fill=(40, 32, 38, 255))
    gd.rectangle([0, 48, gw, gh], fill=(28, 23, 30, 255))
    for _ in range(280):
        sx = int(rng.integers(0, gw - 6))
        sy = int(rng.integers(18, gh - 4))
        sw = int(rng.integers(2, 9))
        sh = int(rng.integers(2, 5))
        tone = int(rng.integers(0, 3))
        col = [(72, 58, 62, 255), (48, 40, 46, 255), (66, 62, 74, 255)][tone]
        gd.rectangle([sx, sy, sx + sw, sy + sh], fill=col)

    gd.rectangle([0, 8, gw, 16], fill=(58, 106, 78, 255))
    gd.rectangle([0, 10, gw, 18], fill=(44, 82, 62, 255))
    for x in range(0, gw, 2):
        h = int(rng.integers(0, 5))
        col = (88, 152, 96, 255) if (x % 4 == 0) else (68, 128, 86, 255)
        gd.line([(x, 8 - h), (x, 12)], fill=col)
        if x % 14 == 0:
            gd.line([(x, 6 - h), (x, 11)], fill=(122, 184, 116, 255))
        if x % 46 == 8:
            gd.rectangle([x, 6, x + 1, 7], fill=(150, 235, 255, 255))
            ged.rectangle([x, 6, x + 1, 7], fill=(80, 210, 255))
        elif x % 68 == 22:
            gd.rectangle([x, 7, x + 1, 8], fill=(255, 224, 130, 255))
            ged.rectangle([x, 7, x + 1, 8], fill=(255, 200, 90))

    for rx in range(28, gw, 80):
        gd.rounded_rectangle([rx, 10, rx + 26, 20], radius=2, fill=(92, 98, 118, 255), outline=(42, 40, 54, 255))
        gd.line([(rx + 3, 12), (rx + 22, 12)], fill=(130, 138, 160, 255))
        gd.line([(rx + 8, 15), (rx + 18, 15)], fill=(96, 225, 240, 255))
        ged.line([(rx + 8, 15), (rx + 18, 15)], fill=(65, 210, 235))

    g_img.save(os.path.join(env_dir, "ground_diffuse.png"))
    generate_normal_map(g_img, strength=3.0).save(os.path.join(env_dir, "ground_normal.png"))
    g_em.save(os.path.join(env_dir, "ground_emission.png"))

    lw, lh = 32, 64
    l_img = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
    l_em = Image.new("RGB", (lw, lh), (0, 0, 0))
    ld = ImageDraw.Draw(l_img)
    led = ImageDraw.Draw(l_em)
    ld.rectangle([10, 56, 22, 62], fill=(96, 98, 114, 255), outline=(32, 28, 42, 255))
    ld.rectangle([13, 18, 19, 57], fill=(116, 114, 130, 255), outline=(32, 28, 42, 255))
    ld.rectangle([14, 20, 15, 55], fill=(154, 154, 174, 255))
    ld.rectangle([8, 14, 24, 18], fill=(56, 50, 72, 255), outline=(26, 22, 34, 255))
    ld.polygon([(16, 5), (6, 15), (26, 15)], fill=(70, 66, 92, 255), outline=(26, 22, 34, 255))
    ld.rectangle([11, 18, 21, 30], fill=(255, 220, 128, 255), outline=(44, 34, 46, 255))
    ld.rectangle([13, 20, 19, 28], fill=(255, 245, 196, 255))
    ld.line([(16, 18), (16, 30)], fill=(60, 46, 58, 255))
    led.rectangle([12, 19, 20, 29], fill=(255, 200, 96))
    led.rectangle([13, 21, 19, 27], fill=(255, 238, 165))
    l_img.save(os.path.join(env_dir, "lantern_diffuse.png"))
    generate_normal_map(l_img, strength=3.2).save(os.path.join(env_dir, "lantern_normal.png"))
    l_em.save(os.path.join(env_dir, "lantern_emission.png"))

    tuft = Image.new("RGBA", (24, 20), (0, 0, 0, 0))
    td = ImageDraw.Draw(tuft)
    blades = [(4, 19, 2, 7), (7, 19, 6, 4), (11, 19, 12, 2), (14, 19, 16, 5), (18, 19, 21, 9)]
    for x0, y0, x1, y1 in blades:
        td.line([(x0, y0), (x1, y1)], fill=(66, 134, 86, 255), width=2)
        td.line([(x0, y0 - 2), (x1, y1)], fill=(116, 188, 114, 255), width=1)
    tuft.save(os.path.join(env_dir, "grass_tuft.png"))

    mt = Image.new("RGBA", (640, 360), (0, 0, 0, 0))
    md = ImageDraw.Draw(mt)
    pts = [(0, 360), (0, 235), (85, 190), (165, 225), (275, 165), (370, 215), (470, 175), (560, 210), (640, 190), (640, 360)]
    md.polygon(pts, fill=(46, 56, 86, 255))
    pts2 = [(0, 360), (0, 258), (110, 222), (210, 248), (330, 205), (440, 240), (540, 216), (640, 244), (640, 360)]
    md.polygon(pts2, fill=(36, 48, 72, 255))
    mt.save(os.path.join(env_dir, "bg_mountains.png"))

    tr = Image.new("RGBA", (640, 360), (0, 0, 0, 0))
    trd = ImageDraw.Draw(tr)
    for tx in range(18, 640, 56):
        th = int(rng.integers(95, 145))
        base_y = 296
        trd.rectangle([tx - 4, base_y - th // 2, tx + 4, base_y + 10], fill=(32, 34, 48, 255))
        trd.ellipse([tx - 26, base_y - th, tx + 26, base_y - th + 54], fill=(36, 58, 66, 255))
        trd.ellipse([tx - 22, base_y - th + 18, tx + 22, base_y - th + 68], fill=(42, 70, 74, 255))
        trd.ellipse([tx - 16, base_y - th + 4, tx + 14, base_y - th + 28], fill=(56, 88, 86, 255))
    tr.save(os.path.join(env_dir, "bg_trees.png"))

    items_dir = os.path.join(SPRITES_DIR, "items")
    ensure_dir(items_dir)
    palettes = {
        "mushroom_fresh":     ((186, 68, 72, 255), (235, 224, 198, 255), (255, 240, 210, 255)),
        "mushroom_roasted":   ((212, 96, 38, 255), (242, 186, 118, 255), (255, 232, 140, 255)),
        "mushroom_chilled":   ((64, 174, 235, 255), (218, 242, 255, 255), (230, 252, 255, 255)),
        "mushroom_lightning": ((156, 92, 232, 255), (236, 218, 255, 255), (255, 248, 178, 255)),
    }
    for name, (cap, stem, spot) in palettes.items():
        im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([5, 8, 10, 14], radius=2, fill=stem, outline=(28, 20, 32, 255))
        d.ellipse([2, 2, 13, 10], fill=cap, outline=(28, 20, 32, 255))
        d.rectangle([5, 4, 6, 5], fill=spot)
        d.rectangle([9, 5, 10, 6], fill=spot)
        im.save(os.path.join(items_dir, f"{name}.png"))

    yy, xx = np.mgrid[0:256, 0:256]
    dist = np.sqrt((xx - 127.5) ** 2 + (yy - 127.5) ** 2) / 127.5
    falloff = np.clip(1.0 - dist, 0.0, 1.0) ** 2.0
    light_rgb = np.stack([falloff, falloff, falloff, np.ones_like(falloff)], axis=-1)
    Image.fromarray(np.clip(light_rgb * 255, 0, 255).astype(np.uint8), mode="RGBA").save(
        os.path.join(env_dir, "light_radial.png")
    )


def build_contact_sheet():
    out = os.path.join(
        r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\scratch",
        "processed_preview.png",
    )
    sheet = Image.new("RGBA", (1024, 460), (24, 24, 38, 255))
    paths = [
        (os.path.join(SPRITES_DIR, "witch_spellblade", "witch_walk_diffuse.png"), 10, 10),
        (os.path.join(SPRITES_DIR, "witch_spellblade", "witch_attack_diffuse.png"), 10, 118),
        (os.path.join(SPRITES_DIR, "witch_spellblade", "witch_attack_normal.png"), 10, 226),
        (os.path.join(SPRITES_DIR, "witch_spellblade", "witch_attack_emission.png"), 10, 334),
        (os.path.join(SPRITES_DIR, "black_cat", "cat_walk_diffuse.png"), 640, 10),
        (os.path.join(SPRITES_DIR, "black_cat", "cat_walk_emission.png"), 640, 62),
        (os.path.join(SPRITES_DIR, "enemies", "mushroom_diffuse.png"), 800, 120),
        (os.path.join(SPRITES_DIR, "environment", "lantern_diffuse.png"), 800, 180),
        (os.path.join(SPRITES_DIR, "environment", "lantern_normal.png"), 844, 180),
    ]
    for p, x, y in paths:
        if os.path.exists(p):
            im = Image.open(p).convert("RGBA")
            sheet.paste(im, (x, y), im)
    sheet.save(out)
    print("Preview saved:", out)


if __name__ == "__main__":
    process_witch()
    process_cat()
    make_mushroom_enemy()
    make_environment_assets()
    build_contact_sheet()
    print("ALL ASSETS PROCESSED SUCCESSFULLY!")
