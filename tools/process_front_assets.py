import os
from collections import deque
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

PROJECT_ROOT = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade"
SPRITES_DIR = os.path.join(PROJECT_ROOT, "assets", "sprites")

FRONT_WITCH_PATH = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\.user_uploaded\media_1797656422248_3c89465f.png"
CAT_FRONT_PATH = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\.user_uploaded\media_1797656451635_2bf6c899.jpg"


def ensure_dir(p):
    os.makedirs(p, exist_ok=True)


def flood_fill_remove_bg_white(img: Image.Image, tolerance=30):
    arr = np.asarray(img.convert("RGBA")).copy()
    h, w, _ = arr.shape
    bg = np.array([255.0, 255.0, 255.0], dtype=np.float32)
    diff = np.linalg.norm(arr[:, :, :3].astype(np.float32) - bg[None, None, :], axis=2)
    cand = (diff <= tolerance) | (arr[:, :, 3] < 20)
    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if cand[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if cand[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if cand[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if cand[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and cand[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))
    arr[visited, 3] = 0
    return Image.fromarray(arr, mode="RGBA")


def flood_fill_remove_bg_dark(img: Image.Image, tolerance=28):
    arr = np.asarray(img.convert("RGBA")).copy()
    h, w, _ = arr.shape
    corners = np.array([
        arr[0, 0, :3], arr[0, w - 1, :3],
        arr[h - 1, 0, :3], arr[h - 1, w - 1, :3],
    ], dtype=np.float32)
    bg = np.median(corners, axis=0)
    diff = np.linalg.norm(arr[:, :, :3].astype(np.float32) - bg[None, None, :], axis=2)
    cand = diff <= tolerance
    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if cand[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if cand[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if cand[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if cand[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))
    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and cand[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))
    arr[visited, 3] = 0
    return Image.fromarray(arr, mode="RGBA")


def clean_resize_rgba(img: Image.Image, target_size):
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
    out_a = np.where(ra >= 0.42, 1.0, 0.0)
    out = np.concatenate([out_rgb, out_a[:, :, None]], axis=2)
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGBA")


def generate_normal_map(diffuse: Image.Image, strength=2.6, bevel_weight=0.72):
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    rgb = arr[:, :, :3]
    alpha = arr[:, :, 3]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    solid = (alpha > 0.35).astype(np.float32)
    dist = ndimage.distance_transform_edt(solid)
    bevel = np.clip(dist / 6.0, 0.0, 1.0)
    bevel = ndimage.gaussian_filter(bevel, sigma=0.8)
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


def make_front_emission(diffuse: Image.Image):
    """Extract glowing starry hat ornaments, blue brim stars, purple eyes, and dress moons/stars."""
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    out = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.float32)
    # Bright cyan/blue stars inside hat brim
    brim_star = (a > 0.3) & (b > 0.65) & (g > 0.50) & ((b - r) > 0.14)
    # Purple glowing eyes
    purple_eye = (a > 0.4) & (b > 0.55) & (r > 0.35) & ((b - g) > 0.16)
    # Small bright specular sparkles surrounded by dark navy/black (star pins on dress/hat)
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


def make_walk_bob_frames(base_frame: Image.Image, cw=96, ch=96, foot_y=92):
    """Create crisp 3-frame front/back walk cycle (neutral, step-left bob, step-right bob)."""
    strip = Image.new("RGBA", (cw * 3, ch), (0, 0, 0, 0))
    arr_base = np.asarray(base_frame)
    # Frame 0: neutral
    strip.paste(base_frame, (0, 0), base_frame)

    for idx, shift_x in ((1, -1), (2, 1)):
        fr = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        arr = arr_base.copy()
        # Subtle lower-body sway + 2px walk bob on upper body
        out = np.zeros_like(arr)
        for y in range(ch):
            # Bounce upper body down 2px during walk step
            bob = 2 if y < foot_y - 16 else (1 if y < foot_y - 6 else 0)
            # Subtle hair/skirt sway
            sway = shift_x if (y >= 46 and y < foot_y - 4) else 0
            # Alternating foot lift for crisp walk read!
            ny = y + bob
            if 0 <= ny < ch:
                for x in range(cw):
                    if arr[y, x, 3] == 0:
                        continue
                    lift = 0
                    if y >= foot_y - 10:
                        if idx == 1 and x < cw // 2:
                            lift = -2
                        elif idx == 2 and x >= cw // 2:
                            lift = -2
                    fy = min(ch - 1, max(0, ny + lift))
                    fx = min(cw - 1, max(0, x + sway))
                    out[fy, fx] = arr[y, x]
        fr = Image.fromarray(out, mode="RGBA")
        strip.paste(fr, (idx * cw, 0), fr)
    return strip


def build_witch_back_frame(front_frame: Image.Image):
    """Generate a cohesive back-facing view matching the front silhouette, starry hat & flowing silver hair!"""
    arr = np.asarray(front_frame).copy()
    h, w, _ = arr.shape
    mask = arr[:, :, 3] > 128
    # Find character vertical bounds inside 96x96
    ys, xs = np.where(mask)
    top_y, bot_y = int(ys.min()), int(ys.max())
    cx = int(round((xs.min() + xs.max()) * 0.5))

    # Build a crisp organic back view:
    # 1. Start from front silhouette color (keeping original rich wavy side hair & dress hem)
    back = arr.copy()

    # 2. Cover the inner hat brim + face region cleanly with:
    #    - Dark indigo starry hat crown & rear brim across top
    #    - Organic wavy silver hair cascading behind the head & down the upper back
    for y in range(h):
        # Soft wavy vertical edge for hair curtain
        left_hair = cx - 10 + int(np.sin(y * 0.38) * 1.8)
        right_hair = cx + 10 + int(np.sin(y * 0.35 + 1.2) * 1.8)
        for x in range(w):
            if not mask[y, x]:
                continue
            r, g, b, _ = int(arr[y, x, 0]), int(arr[y, x, 1]), int(arr[y, x, 2]), int(arr[y, x, 3])
            lum = 0.299 * r + 0.587 * g + 0.114 * b

            # Hat rear region (top through brim, slightly rounded curve down in center)
            brim_curve = int(top_y + 24 + (1.0 - min(1.0, abs(x - cx) / 22.0)) * 5)
            is_blue_brim = (b > r + 18) and (b > 70) and (y < top_y + 34)
            is_skin_face = (r > 195) and (g > 155) and (b > 140) and (r > b + 12) and (y >= top_y + 18) and (y <= top_y + 42)
            is_eye = (y >= top_y + 22) and (y <= top_y + 33) and (abs(x - cx) <= 9) and (b > g + 8) and (lum < 185)

            if y < brim_curve - 2 or is_blue_brim:
                # Subtle dark starry hat shading matching the front hat's navy-black tones
                shade = 1.0 - 0.18 * (abs(x - cx) / 24.0)
                back[y, x] = [int(28 * shade), int(28 * shade), int(48 * shade), 255]
            elif is_skin_face or is_eye:
                # Replace face cleanly with flowing wavy silver hair strands!
                strand = np.sin((x - cx) * 1.35 + np.sin(y * 0.28) * 1.4)
                val = int(218 + strand * 16 - (y - (top_y + 20)) * 1.2)
                val = max(165, min(246, val))
                back[y, x] = [val - 2, val - 2, min(255, val + 12), 255]
            elif y >= top_y + 31 and y <= top_y + 52 and left_hair <= x <= right_hair:
                # Blend flowing back hair curtain organically (tapered tip so no rectangle!)
                dist_edge = min(x - left_hair, right_hair - x)
                tip_y = top_y + 49 + int(np.sin(x * 0.8) * 3)
                if y <= tip_y:
                    strand = np.sin((x - cx) * 1.15 + np.sin(y * 0.3) * 1.6)
                    val = int(212 + strand * 18 - (y - (top_y + 30)) * 1.5)
                    val = max(145, min(244, val))
                    # Soft dark hair shadow edge right at the bottom tip
                    if y >= tip_y - 1 or dist_edge == 0:
                        back[y, x] = [max(95, val - 56), max(95, val - 52), max(120, val - 30), 255]
                    else:
                        back[y, x] = [val - 2, val - 2, min(255, val + 12), 255]
            elif y >= top_y + 50 and y <= bot_y - 12 and abs(x - cx) <= 10:
                # Slightly darker rear dress/cape back so she clearly faces away
                back[y, x] = [int(r * 0.72), int(g * 0.72), int(b * 0.80), 255]

    out = Image.fromarray(back, mode="RGBA")
    d = ImageDraw.Draw(out)
    # Crisp starry ribbon & moon buckle across the back of the witch hat
    d.arc([cx - 18, top_y + 15, cx + 18, top_y + 27], start=10, end=170, fill=(138, 152, 204, 255), width=1)
    for sx, sy in ((cx - 10, top_y + 12), (cx + 1, top_y + 9), (cx + 11, top_y + 14), (cx - 3, top_y + 18)):
        if 0 <= sx < w and 0 <= sy < h and mask[sy, sx]:
            d.point((sx, sy), fill=(190, 232, 255, 255))
            if sx + 1 < w and mask[sy, sx + 1]:
                d.point((sx + 1, sy), fill=(135, 195, 255, 255))
    return out


def process_witch_front_and_back():
    print("Processing Front & Back Witch Spellblade sprites...")
    out_dir = os.path.join(SPRITES_DIR, "witch_spellblade")
    ensure_dir(out_dir)

    raw = Image.open(FRONT_WITCH_PATH).convert("RGBA")
    clean = flood_fill_remove_bg_white(raw, tolerance=28)
    bbox = clean.getbbox()
    crop = clean.crop(bbox)

    TARGET_CHAR_H = 74
    FOOT_Y = 92
    CW, CH = 96, 96
    scale = TARGET_CHAR_H / float(crop.height)
    nw = max(1, int(round(crop.width * scale)))
    nh = max(1, int(round(crop.height * scale)))
    small = clean_resize_rgba(crop, (nw, nh))

    base = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    px = (CW - nw) // 2
    py = FOOT_Y - nh
    base.paste(small, (px, py), small)

    front_strip = make_walk_bob_frames(base, CW, CH, FOOT_Y)
    front_strip.save(os.path.join(out_dir, "witch_front_diffuse.png"))
    generate_normal_map(front_strip, strength=2.6).save(os.path.join(out_dir, "witch_front_normal.png"))
    make_front_emission(front_strip).save(os.path.join(out_dir, "witch_front_emission.png"))

    back_base = build_witch_back_frame(base)
    back_strip = make_walk_bob_frames(back_base, CW, CH, FOOT_Y)
    back_strip.save(os.path.join(out_dir, "witch_back_diffuse.png"))
    generate_normal_map(back_strip, strength=2.6).save(os.path.join(out_dir, "witch_back_normal.png"))
    # Emission for back hat stars
    b_em = np.zeros((back_strip.height, back_strip.width, 3), dtype=np.uint8)
    barr = np.asarray(back_strip)
    star_mask = (barr[:, :, 3] > 200) & (barr[:, :, 2] > 240) & (barr[:, :, 1] > 205) & (barr[:, :, 0] < 200)
    b_em[star_mask] = [140, 210, 255]
    Image.fromarray(b_em, mode="RGB").save(os.path.join(out_dir, "witch_back_emission.png"))
    print(f"  Front & Back strips saved: {front_strip.size}")


def process_cat_front():
    print("Processing Front-facing Starry Cat sprite...")
    out_dir = os.path.join(SPRITES_DIR, "black_cat")
    ensure_dir(out_dir)

    raw = Image.open(CAT_FRONT_PATH).convert("RGBA")
    clean = flood_fill_remove_bg_dark(raw, tolerance=28)
    bbox = clean.getbbox()
    crop = clean.crop(bbox)

    TARGET_H = 34
    OW, OH = 48, 40
    FOOT_Y = 38
    scale = TARGET_H / float(crop.height)
    nw = max(1, int(round(crop.width * scale)))
    nh = max(1, int(round(crop.height * scale)))
    small = clean_resize_rgba(crop, (nw, nh))
    base = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    base.paste(small, ((OW - nw) // 2, FOOT_Y - nh), small)

    strip = Image.new("RGBA", (OW * 2, OH), (0, 0, 0, 0))
    strip.paste(base, (0, 0), base)
    # Frame 1 subtle breathing bob
    bob = Image.new("RGBA", (OW, OH), (0, 0, 0, 0))
    bob.paste(base, (0, 1), base)
    strip.paste(bob, (OW, 0), bob)

    strip.save(os.path.join(out_dir, "cat_front_diffuse.png"))
    generate_normal_map(strip, strength=2.8).save(os.path.join(out_dir, "cat_front_normal.png"))
    arr = np.asarray(strip, dtype=np.float32) / 255.0
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    em = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.float32)
    mask = ((a > 0.3) & (r > 0.62) & (g > 0.50) & ((r - b) > 0.10)) | ((a > 0.3) & (r > 0.45) & (b > 0.65) & ((b - g) > 0.14))
    em[mask, 0] = np.clip(r[mask] * 1.2, 0, 1)
    em[mask, 1] = np.clip(g[mask] * 1.15, 0, 1)
    em[mask, 2] = np.clip(b[mask] * 1.15, 0, 1)
    Image.fromarray(np.clip(em * 255, 0, 255).astype(np.uint8), mode="RGB").save(
        os.path.join(out_dir, "cat_front_emission.png")
    )
    print(f"  Cat front strip saved: {strip.size}")


def generate_34_meadow():
    """Generate a rich 640x360 3/4 oblique Ghibli clearing ground (Diffuse/Normal/Emission)."""
    print("Generating 3/4 Top-Down Meadow Clearing...")
    env_dir = os.path.join(SPRITES_DIR, "environment")
    ensure_dir(env_dir)
    rng = np.random.default_rng(77)

    W, H = 640, 360
    img = Image.new("RGBA", (W, H), (44, 86, 62, 255))
    em = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img)
    ed = ImageDraw.Draw(em)

    # 1. Lush multi-tone grass clearing background (starts below horizon y=92)
    d.rectangle([0, 0, W, 108], fill=(32, 54, 62, 255))
    for y in range(104, H):
        t = (y - 104) / float(H - 104)
        col = (int(46 + t * 14), int(94 + t * 14), int(64 + t * 6), 255)
        d.line([(0, y), (W, y)], fill=col)

    # Soft lighter sunlit/moonlit oval glade in center
    d.ellipse([68, 128, 572, 336], fill=(58, 114, 74, 255))
    d.ellipse([128, 152, 512, 314], fill=(66, 126, 80, 255))

    # Grass texture speckles & tufts
    for _ in range(950):
        gx = int(rng.integers(4, W - 4))
        gy = int(rng.integers(108, H - 4))
        c_idx = int(rng.integers(0, 3))
        col = [(82, 146, 92, 255), (42, 82, 58, 255), (102, 166, 102, 255)][c_idx]
        d.line([(gx, gy), (gx + int(rng.integers(-1, 2)), gy - int(rng.integers(2, 5)))], fill=col)

    # 2. Curved Ancient Cobblestone Rune Crossroads Path (guides player movement across all 4 dirs!)
    # Horizontal ellipse path + vertical path connecting clearing
    d.ellipse([190, 178, 450, 286], fill=(74, 76, 92, 255), outline=(42, 46, 58, 255))
    d.ellipse([212, 192, 428, 272], fill=(64, 122, 78, 255))
    # Stone circle center shrine emblem
    d.ellipse([278, 206, 362, 258], fill=(82, 86, 104, 255), outline=(44, 46, 62, 255))
    d.ellipse([292, 214, 348, 250], fill=(98, 104, 126, 255), outline=(64, 200, 224, 255))
    # Glowing arcane star rune in the center of the clearing!
    ed.ellipse([292, 214, 348, 250], outline=(58, 205, 232))
    rune_pts = [(320, 216), (326, 228), (342, 232), (326, 236), (320, 248), (314, 236), (298, 232), (314, 228)]
    d.polygon(rune_pts, fill=(96, 228, 245, 255))
    ed.polygon(rune_pts, fill=(75, 215, 242))

    # Stepping stones extending Left/Right/Up/Down
    stones = [
        (80, 228), (118, 226), (156, 230),
        (468, 228), (506, 226), (546, 232),
        (312, 140), (316, 162),
        (312, 294), (316, 318),
    ]
    for sx, sy in stones:
        d.rounded_rectangle([sx, sy, sx + 22, sy + 14], radius=4, fill=(92, 96, 114, 255), outline=(40, 40, 54, 255))
        d.line([(sx + 4, sy + 3), (sx + 16, sy + 3)], fill=(134, 140, 162, 255))

    # 3. Tiny glowing wildflowers around the meadow
    for _ in range(28):
        fx = int(rng.integers(24, W - 24))
        fy = int(rng.integers(126, H - 24))
        if abs(fx - 320) < 60 and abs(fy - 232) < 40:
            continue
        is_cyan = rng.random() > 0.45
        fc = (140, 235, 255, 255) if is_cyan else (255, 226, 130, 255)
        ec = (70, 200, 250) if is_cyan else (250, 196, 84)
        d.rectangle([fx, fy, fx + 1, fy + 1], fill=fc)
        ed.rectangle([fx, fy, fx + 1, fy + 1], fill=ec)

    # 4. Top-edge Cozy Ghibli Forest Canopy Border (provides depth & northern wall!)
    for tx in range(8, W + 24, 38):
        th = int(rng.integers(58, 92))
        d.rectangle([tx - 4, 88, tx + 4, 122], fill=(48, 36, 36, 255))
        d.ellipse([tx - 26, 108 - th, tx + 26, 108 - th + 54], fill=(28, 52, 54, 255))
        d.ellipse([tx - 22, 108 - th + 12, tx + 22, 108 - th + 62], fill=(38, 68, 64, 255))
        d.ellipse([tx - 16, 108 - th + 4, tx + 14, 108 - th + 28], fill=(56, 98, 80, 255))

    # Keep only the meadow (y >= 0) transparent above forest? Actually solid bg looks rich,
    # let's make sky above canopy slightly open via alpha so sky shader peeks above trees!
    arr = np.asarray(img).copy()
    for y in range(68):
        for x in range(W):
            if tuple(arr[y, x, :3]) == (32, 54, 62):
                arr[y, x, 3] = 0
    img = Image.fromarray(arr, mode="RGBA")

    img.save(os.path.join(env_dir, "meadow_34_diffuse.png"))
    generate_normal_map(img, strength=2.6, bevel_weight=0.35).save(os.path.join(env_dir, "meadow_34_normal.png"))
    em.save(os.path.join(env_dir, "meadow_34_emission.png"))
    print("  3/4 Meadow clearing saved!")


def build_preview():
    out = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\scratch\front_back_preview.png"
    sheet = Image.new("RGBA", (640, 360), (24, 26, 42, 255))
    meadow = Image.open(os.path.join(SPRITES_DIR, "environment", "meadow_34_diffuse.png")).convert("RGBA")
    sheet.paste(meadow, (0, 0), meadow)

    wf = Image.open(os.path.join(SPRITES_DIR, "witch_spellblade", "witch_front_diffuse.png")).convert("RGBA").crop((0, 0, 96, 96))
    wb = Image.open(os.path.join(SPRITES_DIR, "witch_spellblade", "witch_back_diffuse.png")).convert("RGBA").crop((0, 0, 96, 96))
    ws = Image.open(os.path.join(SPRITES_DIR, "witch_spellblade", "witch_walk_diffuse.png")).convert("RGBA").crop((0, 0, 96, 96))
    cf = Image.open(os.path.join(SPRITES_DIR, "black_cat", "cat_front_diffuse.png")).convert("RGBA").crop((0, 0, 48, 40))

    sheet.paste(wf, (272, 165), wf)
    sheet.paste(wb, (150, 165), wb)
    sheet.paste(ws, (395, 165), ws)
    sheet.paste(cf, (336, 224), cf)
    sheet.save(out)
    print("Preview saved:", out)


if __name__ == "__main__":
    process_witch_front_and_back()
    process_cat_front()
    generate_34_meadow()
    build_preview()
    print("DONE!")
