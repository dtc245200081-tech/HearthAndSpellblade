import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ASSETS = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites"
OUT_DIR = os.path.join(ASSETS, "ui")
PREVIEW = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\2c308f52-c274-4397-a36c-012e3183bedd\scratch\preview_skill_icons.png"

SIZE = 48


def make_icon_bg(inner_col, rim_col, corner_r=6):
    """Deep starry indigo radial gradient tile with subtle sparkles and beveled pixel border."""
    yy, xx = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    cx, cy = (SIZE - 1) * 0.5, (SIZE - 1) * 0.5
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (SIZE * 0.65)
    t = np.clip(dist, 0.0, 1.0)

    outer_col = np.array([12.0, 13.0, 32.0], dtype=np.float32)
    inner = np.array(inner_col, dtype=np.float32)
    rgb = inner[None, None, :] * (1.0 - t[:, :, None] * 0.85) + outer_col[None, None, :] * (t[:, :, None] * 0.85)
    arr = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    arr[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    arr[:, :, 3] = 255

    # Round mask
    mask = Image.new("L", (SIZE, SIZE), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, SIZE - 1, SIZE - 1], radius=corner_r, fill=255)
    bg = Image.fromarray(arr, mode="RGBA")
    bg.putalpha(mask)

    # Subtle diagonal starlight streaks/sparkles inside
    d = ImageDraw.Draw(bg)
    for sx, sy in [(8, 9), (38, 12), (10, 36), (36, 35), (24, 6)]:
        d.point((sx, sy), fill=(210, 225, 255, 130))
    return bg


def apply_frame(icon: Image.Image, border_col, inner_highlight=(225, 235, 255, 110), corner_r=6):
    out = icon.copy()
    d = ImageDraw.Draw(out)
    # Dark outer rim
    d.rounded_rectangle([0, 0, SIZE - 1, SIZE - 1], radius=corner_r, outline=(8, 9, 20, 255), width=1)
    # Colored jewel frame
    d.rounded_rectangle([1, 1, SIZE - 2, SIZE - 2], radius=corner_r - 1, outline=border_col + (255,), width=2)
    # Crisp inner top/left sheen
    d.rounded_rectangle([3, 3, SIZE - 4, SIZE - 4], radius=max(1, corner_r - 2), outline=inner_highlight, width=1)
    return out


def add_glow_paste(bg: Image.Image, fg: Image.Image, glow_col=(110, 165, 255), glow_radius=3, pos=None):
    if pos is None:
        pos = ((SIZE - fg.width) // 2, (SIZE - fg.height) // 2)
    layer = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    layer.paste(fg, pos, fg)
    alpha = layer.split()[3]
    glow = Image.new("RGBA", (SIZE, SIZE), glow_col + (0,))
    glow.putalpha(alpha)
    glow = glow.filter(ImageFilter.GaussianBlur(glow_radius))
    # Brighten glow softly
    garr = np.asarray(glow).copy()
    garr[:, :, 3] = np.clip(garr[:, :, 3].astype(np.float32) * 1.15, 0, 185).astype(np.uint8)
    comp = Image.alpha_composite(bg, Image.fromarray(garr, mode="RGBA"))
    comp = Image.alpha_composite(comp, layer)
    # Clip cleanly back to rounded tile shape
    comp.putalpha(bg.split()[3])
    return comp


def crop_fit(img: Image.Image, max_dim=38):
    bb = img.getbbox()
    if bb:
        img = img.crop(bb)
    sc = min(max_dim / max(1, img.width), max_dim / max(1, img.height))
    nw = max(1, int(round(img.width * sc)))
    nh = max(1, int(round(img.height * sc)))
    return img.resize((nw, nh), Image.Resampling.LANCZOS)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    icons = []

    # 1. Q – Tinh Kiếm (Astral Blade): Ornate horizontal sword rotated 40° diagonally!
    sw = Image.open(os.path.join(ASSETS, "witch_spellblade/magic_sword_diffuse.png")).convert("RGBA")
    sw_rot = sw.rotate(38, resample=Image.Resampling.BICUBIC, expand=True)
    sw_fit = crop_fit(sw_rot, 40)
    bg_q = make_icon_bg((42, 68, 138), (126, 182, 255))
    ic_q = add_glow_paste(bg_q, sw_fit, glow_col=(110, 185, 255), glow_radius=3.5)
    d = ImageDraw.Draw(ic_q)
    # Tiny crisp comet star near blade tip
    for dx, dy in [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1), (-2, 0), (2, 0), (0, -2), (0, 2)]:
        d.point((36 + dx, 11 + dy), fill=(245, 250, 255, 240))
    ic_q = apply_frame(ic_q, (118, 178, 255))
    ic_q.save(os.path.join(OUT_DIR, "icon_q_astral_blade.png"))
    icons.append(("Q", ic_q))

    # 2. E – Nguyệt Luân (Moon Slash): Sweeping crescent vortex from witch_skill_w frame 5!
    ws = Image.open(os.path.join(ASSETS, "witch_spellblade/witch_skill_w_diffuse.png")).convert("RGBA")
    wf5 = ws.crop((5 * 128, 0, 6 * 128, 96))
    # Also draw crisp bright outer crescent ring accent so it reads unmistakably as Moon Slash!
    wf_crop = crop_fit(wf5.crop((14, 4, 118, 94)), 42)
    bg_e = make_icon_bg((58, 44, 132), (154, 140, 255))
    ic_e = add_glow_paste(bg_e, wf_crop, glow_col=(150, 110, 255), glow_radius=3.0)
    d = ImageDraw.Draw(ic_e)
    d.arc([6, 6, 41, 41], start=210, end=45, fill=(215, 225, 255, 220), width=2)
    d.arc([8, 8, 39, 39], start=25, end=195, fill=(175, 130, 255, 190), width=2)
    ic_e = apply_frame(ic_e, (158, 134, 255))
    ic_e.save(os.path.join(OUT_DIR, "icon_e_moon_slash.png"))
    icons.append(("E", ic_e))

    # 3. Space – Tinh Bộ (Star Blink): Blurred star-smoke dash from witch_skill_blink frame 5!
    bl = Image.open(os.path.join(ASSETS, "witch_spellblade/witch_skill_blink_diffuse.png")).convert("RGBA")
    bf5 = bl.crop((5 * 128 + 10, 10, 6 * 128 - 4, 96))
    bf_fit = crop_fit(bf5, 40)
    bg_sp = make_icon_bg((34, 82, 128), (125, 227, 255))
    ic_sp = add_glow_paste(bg_sp, bf_fit, glow_col=(110, 220, 255), glow_radius=3.0)
    d = ImageDraw.Draw(ic_sp)
    # Speed wind dashes on left
    d.line([(6, 17), (15, 17)], fill=(195, 245, 255, 220), width=2)
    d.line([(4, 25), (13, 25)], fill=(175, 210, 255, 190), width=1)
    d.line([(7, 33), (16, 33)], fill=(195, 245, 255, 200), width=2)
    ic_sp = apply_frame(ic_sp, (112, 222, 255))
    ic_sp.save(os.path.join(OUT_DIR, "icon_space_star_blink.png"))
    icons.append(("SPACE", ic_sp))

    # 4. R – Mưa Sao (Falling Stars): Star sword rain from vfx_sword_rain frame 4!
    sr = Image.open(os.path.join(ASSETS, "fx/vfx_sword_rain_diffuse.png")).convert("RGBA")
    srf4 = sr.crop((4 * 160 + 18, 2, 5 * 160 - 18, 108))
    sr_fit = crop_fit(srf4, 42)
    bg_r = make_icon_bg((38, 60, 142), (106, 168, 255))
    ic_r = add_glow_paste(bg_r, sr_fit, glow_col=(95, 160, 255), glow_radius=2.8)
    ic_r = apply_frame(ic_r, (96, 164, 255))
    ic_r.save(os.path.join(OUT_DIR, "icon_r_falling_stars.png"))
    icons.append(("R", ic_r))

    # 5. T – Ultimate (Thiên Hà Diệt Thế): Giant cosmic sword plunging from vfx_astral_apocalypse frame 3!
    ult = Image.open(os.path.join(ASSETS, "fx/vfx_astral_apocalypse_diffuse.png")).convert("RGBA")
    uf3 = ult.crop((3 * 256 + 26, 0, 4 * 256 - 26, 170))
    # Resize full vivid cosmic frame directly into tile center
    u_fit = uf3.resize((SIZE - 4, SIZE - 4), Image.Resampling.LANCZOS)
    bg_t = make_icon_bg((58, 36, 130), (210, 155, 255))
    mask = bg_t.split()[3]
    ic_t = bg_t.copy()
    ic_t.paste(u_fit, (2, 2))
    ic_t.putalpha(mask)
    ic_t = apply_frame(ic_t, (226, 168, 255), inner_highlight=(255, 232, 180, 175))
    ic_t.save(os.path.join(OUT_DIR, "icon_t_ultimate.png"))
    icons.append(("T", ic_t))

    # 6. F – Nổ Ấn Mèo (Cat Detonate): Golden starry black cat face with radiant arcane star burst!
    cat = Image.open(os.path.join(ASSETS, "black_cat/cat_front_diffuse.png")).convert("RGBA")
    cf0 = cat.crop((0, 0, cat.width // 2, cat.height))
    c_fit = crop_fit(cf0, 38)
    bg_f = make_icon_bg((92, 68, 30), (255, 212, 92))
    ic_f = make_icon_bg((98, 72, 28), (255, 212, 92))
    d = ImageDraw.Draw(ic_f)
    # Radiant 4-point arcane star flare behind the cat
    d.polygon([(24, 3), (27, 21), (45, 24), (27, 27), (24, 45), (21, 27), (3, 24), (21, 21)], fill=(255, 210, 88, 165))
    ic_f = add_glow_paste(ic_f, c_fit, glow_col=(255, 212, 92), glow_radius=3.2, pos=((SIZE - c_fit.width) // 2, (SIZE - c_fit.height) // 2 + 2))
    ic_f = apply_frame(ic_f, (255, 208, 92), inner_highlight=(255, 245, 195, 155))
    ic_f.save(os.path.join(OUT_DIR, "icon_f_cat_detonate.png"))
    icons.append(("F", ic_f))

    # 7. LMB – Đánh thường (Slash): Ornate astral slash from hit_slash_diffuse frame 2!
    hs = Image.open(os.path.join(ASSETS, "fx/hit_slash_diffuse.png")).convert("RGBA")
    hf2 = hs.crop((2 * 96, 0, 3 * 96, 96))
    h_fit = crop_fit(hf2, 40)
    bg_lmb = make_icon_bg((38, 56, 96), (170, 210, 255))
    ic_lmb = add_glow_paste(bg_lmb, h_fit, glow_col=(140, 210, 255), glow_radius=2.8)
    ic_lmb = apply_frame(ic_lmb, (175, 205, 240))
    ic_lmb.save(os.path.join(OUT_DIR, "icon_lmb_attack.png"))
    icons.append(("LMB", ic_lmb))

    # 8. RMB – Parry (Phản kiếm): Magic shield ring from witch_skill_blink frame 4!
    bf4 = bl.crop((4 * 128 + 4, 4, 5 * 128 - 4, 96))
    b4_fit = crop_fit(bf4, 40)
    bg_rmb = make_icon_bg((76, 70, 34), (255, 232, 130))
    ic_rmb = add_glow_paste(bg_rmb, b4_fit, glow_col=(255, 224, 118), glow_radius=2.8)
    d = ImageDraw.Draw(ic_rmb)
    d.arc([7, 7, 40, 40], start=0, end=360, fill=(255, 240, 165, 210), width=2)
    ic_rmb = apply_frame(ic_rmb, (245, 218, 116))
    ic_rmb.save(os.path.join(OUT_DIR, "icon_rmb_parry.png"))
    icons.append(("RMB", ic_rmb))

    # Save crisp 4x2 contact-sheet preview (upscaled 2x so every detail is crystal clear!)
    pw = len(icons) * (SIZE * 2 + 8) + 8
    ph = SIZE * 2 + 32
    prev = Image.new("RGBA", (pw, ph), (22, 24, 38, 255))
    pd = ImageDraw.Draw(prev)
    for i, (label, ic) in enumerate(icons):
        big = ic.resize((SIZE * 2, SIZE * 2), Image.NEAREST)
        x = 8 + i * (SIZE * 2 + 8)
        prev.paste(big, (x, 8), big)
        pd.text((x + 30, SIZE * 2 + 12), label, fill=(220, 232, 255, 255))
    prev.save(PREVIEW)
    print(f"Generated {len(icons)} crisp skill icons in {OUT_DIR}")
    print(f"Preview -> {PREVIEW}")


if __name__ == "__main__":
    main()
