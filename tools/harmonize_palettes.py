import os
import numpy as np
from PIL import Image

WITCH_DIR = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites\witch_spellblade"
CAT_DIR = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites\black_cat"
PREVIEW = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\2c308f52-c274-4397-a36c-012e3183bedd\scratch\preview_palette_sync.png"

# Canonical reference palettes (derived from witch_idle_hair & cat_idle!)
WITCH_TARGET_DARK = np.array([50.5, 47.5, 86.0], dtype=np.float32)
WITCH_TARGET_HAIR = np.array([212.0, 205.0, 234.0], dtype=np.float32)
CAT_TARGET_FUR = np.array([49.0, 45.0, 95.5], dtype=np.float32)


def smoothstep(x, edge0, edge1):
    t = np.clip((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def harmonize_witch_sheet(path: str):
    im = Image.open(path).convert("RGBA")
    arr = np.asarray(im, dtype=np.float32)
    rgb = arr[:, :, :3]
    a = arr[:, :, 3]
    solid = a > 120

    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)

    # Protect warm peach skin and vibrant glowing spell VFX (strong cobalt/violet emission)
    is_skin = (r > b + 8) & (lum > 140)
    is_bright_fx = (sat > 78) & (b > 135)

    # 1. Dark indigo dress/hat/boots zone (lum 18..105, excluding bright spell arcs)
    dark_mask = solid & (lum >= 18) & (lum <= 105) & (~is_skin) & (~is_bright_fx)
    # 2. Silver-moonlight curly hair zone (lum 150..248, low-to-mid saturation, excluding skin)
    hair_mask = solid & (lum >= 150) & (lum <= 248) & (sat <= 52) & (~is_skin) & (~is_bright_fx)

    out_rgb = rgb.copy()

    if dark_mask.sum() > 80:
        cur_dark = rgb[dark_mask].mean(axis=0)
        gain_d = np.clip(WITCH_TARGET_DARK / np.maximum(cur_dark, 10.0), 0.78, 1.28)
        # Soft weight peaking in dark outfit range and fading smoothly to 0 around lum 135 and high-sat FX
        w_d = (1.0 - smoothstep(lum, 90.0, 138.0)) * smoothstep(lum, 8.0, 22.0) * (1.0 - smoothstep(sat, 58.0, 88.0))
        w_d = np.where(solid & (~is_skin), w_d, 0.0)
        adj_d = np.clip(out_rgb * gain_d[None, None, :], 0.0, 255.0)
        out_rgb = out_rgb * (1.0 - w_d[:, :, None]) + adj_d * w_d[:, :, None]

    if hair_mask.sum() > 80:
        cur_hair = rgb[hair_mask].mean(axis=0)
        gain_h = np.clip(WITCH_TARGET_HAIR / np.maximum(cur_hair, 20.0), 0.88, 1.12)
        w_h = smoothstep(lum, 135.0, 165.0) * (1.0 - smoothstep(sat, 36.0, 58.0))
        w_h = np.where(solid & (~is_skin) & (~is_bright_fx), w_h, 0.0)
        adj_h = np.clip(out_rgb * gain_h[None, None, :], 0.0, 255.0)
        out_rgb = out_rgb * (1.0 - w_h[:, :, None]) + adj_h * w_h[:, :, None]

    out = np.concatenate([np.clip(out_rgb, 0, 255), a[:, :, None]], axis=2).astype(np.uint8)
    Image.fromarray(out, mode="RGBA").save(path)

    # Report new means
    nd = out_rgb[dark_mask].mean(axis=0).round(1).tolist() if dark_mask.sum() > 80 else None
    nh = out_rgb[hair_mask].mean(axis=0).round(1).tolist() if hair_mask.sum() > 80 else None
    print(f"  [WITCH] {os.path.basename(path):32s} -> dark={nd}, hair={nh}")


def harmonize_cat_sheet(path: str):
    im = Image.open(path).convert("RGBA")
    arr = np.asarray(im, dtype=np.float32)
    rgb = arr[:, :, :3]
    a = arr[:, :, 3]
    solid = a > 120

    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    mx = np.maximum(np.maximum(r, g), b)

    # Protect golden eyes, moon pendant, pink inner ears, white stars, and bright Fire/Ice/Lightning spell VFX!
    is_gold_or_fire = (r > b + 10) & (r > 70)
    is_bright_fx = (mx > 160) & ((b > 155) | (r > 155))
    is_inner_ear = (r > g + 14) & (b > g + 14) & (lum > 75) & (lum < 175)

    fur_mask = solid & (lum >= 16) & (lum <= 118) & (~is_gold_or_fire) & (~is_bright_fx) & (~is_inner_ear)
    out_rgb = rgb.copy()

    if fur_mask.sum() > 50:
        cur_fur = rgb[fur_mask].mean(axis=0)
        gain = np.clip(CAT_TARGET_FUR / np.maximum(cur_fur, 12.0), 0.76, 1.38)
        # Smooth mask strictly covering cat's indigo fur
        w = smoothstep(lum, 10.0, 22.0) * (1.0 - smoothstep(lum, 105.0, 145.0))
        w = np.where(solid & (~is_gold_or_fire) & (~is_bright_fx) & (~is_inner_ear), w, 0.0)
        adj = np.clip(out_rgb * gain[None, None, :], 0.0, 255.0)
        out_rgb = out_rgb * (1.0 - w[:, :, None]) + adj * w[:, :, None]

    out = np.concatenate([np.clip(out_rgb, 0, 255), a[:, :, None]], axis=2).astype(np.uint8)
    Image.fromarray(out, mode="RGBA").save(path)

    nf = out_rgb[fur_mask].mean(axis=0).round(1).tolist() if fur_mask.sum() > 50 else None
    print(f"  [CAT]   {os.path.basename(path):32s} -> fur={nf}")


def build_master_preview():
    # Show frame 0 of key Witch sheets (top 2 rows) and ALL Cat sheets (bottom row) side by side!
    witch_files = [
        ("witch_idle_hair_diffuse.png", 7),
        ("witch_front_diffuse.png", 8),
        ("witch_back_diffuse.png", 8),
        ("witch_walk_right_diffuse.png", 8),
        ("witch_walk_left_diffuse.png", 8),
        ("witch_attack_diffuse.png", 8),
        ("witch_front_attack_diffuse.png", 8),
        ("witch_back_attack_diffuse.png", 8),
        ("witch_skill_q_diffuse.png", 8),
        ("witch_skill_w_diffuse.png", 8),
        ("witch_skill_r_diffuse.png", 8),
        ("witch_hurt_diffuse.png", 8),
        ("witch_defeated_diffuse.png", 8),
    ]
    cat_files = [
        ("cat_idle_diffuse.png", 9),
        ("cat_front_diffuse.png", 2),
        ("cat_walk_diffuse.png", 4),
        ("cat_walk_front_diffuse.png", 8),
        ("cat_walk_back_diffuse.png", 8),
        ("cat_cast_fire_diffuse.png", 5),
        ("cat_cast_ice_diffuse.png", 4),
        ("cat_cast_lightning_diffuse.png", 4),
        ("cat_shoulder_diffuse.png", 9),
    ]
    cw, ch = 96, 100
    cols = 7
    prev = Image.new("RGBA", (cw * cols, ch * 3), (42, 72, 58, 255))
    for i, (fn, nf) in enumerate(witch_files):
        im = Image.open(os.path.join(WITCH_DIR, fn)).convert("RGBA")
        fw = im.width // nf
        f0 = im.crop((0, 0, fw, im.height))
        bb = f0.getbbox()
        if bb:
            f0 = f0.crop(bb)
        r, c = i // cols, i % cols
        prev.paste(f0, (c * cw + (cw - f0.width) // 2, r * ch + (ch - f0.height - 6)), f0)

    # Row 2: All 9 cat sheets scaled 1.5x so fur color match is crystal clear!
    for i, (fn, nf) in enumerate(cat_files):
        im = Image.open(os.path.join(CAT_DIR, fn)).convert("RGBA")
        fw = im.width // nf
        f_idx = 1 if "cast" in fn else 0
        fr = im.crop((f_idx * fw, 0, (f_idx + 1) * fw, im.height))
        bb = fr.getbbox()
        if bb:
            fr = fr.crop(bb)
        x = 8 + i * 72
        prev.paste(fr, (x, ch * 2 + (ch - fr.height - 12)), fr)

    os.makedirs(os.path.dirname(PREVIEW), exist_ok=True)
    prev.save(PREVIEW)
    print("Master palette preview ->", PREVIEW)


if __name__ == "__main__":
    print("Harmonizing ALL Witch sheets...")
    for fn in sorted(os.listdir(WITCH_DIR)):
        if fn.endswith("_diffuse.png") and fn.startswith("witch_"):
            harmonize_witch_sheet(os.path.join(WITCH_DIR, fn))

    print("Harmonizing ALL Cat sheets...")
    for fn in sorted(os.listdir(CAT_DIR)):
        if fn.endswith("_diffuse.png") and fn.startswith("cat_"):
            harmonize_cat_sheet(os.path.join(CAT_DIR, fn))

    build_master_preview()
    print("ALL PALETTES HARMONIZED!")
