import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SPRITES_DIR = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites\witch_spellblade"


def make_runic_sword():
    """Create a crisp pixel-art Runic Sword matching the witch's attack blade (palette & glow)."""
    # Canvas 48x18, blade points RIGHT (+X), hilt at x=8, tip at x=45
    W, H = 48, 18
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    em = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img)
    ed = ImageDraw.Draw(em)

    cy = H // 2
    # Pommel & grip (dark steel + silver trim matching hat/dress)
    d.ellipse([2, cy - 2, 6, cy + 2], fill=(160, 174, 212, 255), outline=(26, 22, 42, 255))
    d.rectangle([6, cy - 1, 13, cy + 1], fill=(58, 52, 82, 255), outline=(26, 22, 42, 255))
    # Crossguard (winged silver-star guard)
    d.polygon([(12, cy - 6), (16, cy - 5), (15, cy + 5), (12, cy + 6)], fill=(178, 192, 224, 255), outline=(30, 26, 48, 255))
    d.rectangle([13, cy - 2, 15, cy + 2], fill=(116, 232, 255, 255))
    ed.rectangle([13, cy - 2, 15, cy + 2], fill=(80, 215, 255))

    # Sleek tapered blade body matching witch's anime spellblade silhouette
    blade_outer = [(15, cy - 2), (39, cy - 2), (46, cy), (39, cy + 2), (15, cy + 2)]
    d.polygon(blade_outer, fill=(76, 166, 238, 255), outline=(26, 40, 86, 255))
    blade_mid = [(16, cy - 1), (38, cy - 1), (44, cy), (38, cy + 1), (16, cy + 1)]
    d.polygon(blade_mid, fill=(142, 232, 255, 255))
    d.line([(16, cy), (42, cy)], fill=(242, 253, 255, 255), width=1)

    # Full emission on glowing blade & runes
    ed.polygon(blade_mid, fill=(96, 210, 255))
    ed.line([(16, cy), (42, cy)], fill=(225, 250, 255), width=1)

    img.save(os.path.join(SPRITES_DIR, "magic_sword_diffuse.png"))
    em.save(os.path.join(SPRITES_DIR, "magic_sword_emission.png"))
    print("  Saved magic_sword (48x18)")


def extract_crescent_slash():
    """Extract the REAL gorgeous pixel-art crescent slash arc directly from Frame 3 of witch_attack!"""
    atk = Image.open(os.path.join(SPRITES_DIR, "witch_attack_diffuse.png")).convert("RGBA")
    atk_em = Image.open(os.path.join(SPRITES_DIR, "witch_attack_emission.png")).convert("RGBA")
    FW, FH = 128, 96
    f3 = atk.crop((3 * FW, 0, 4 * FW, FH))
    f3_em = atk_em.crop((3 * FW, 0, 4 * FW, FH))

    arr = np.asarray(f3).copy()
    earr = np.asarray(f3_em).copy()
    r = arr[:, :, 0].astype(np.int32)
    g = arr[:, :, 1].astype(np.int32)
    b = arr[:, :, 2].astype(np.int32)
    a = arr[:, :, 3].astype(np.int32)

    # Isolate the luminous cyan-blue crescent slash on the right half of Frame 3 (exclude witch body)
    yy, xx = np.mgrid[0:FH, 0:FW]
    is_slash_col = (a > 30) & (b > 175) & (g > 155) & ((b - r) > 18)
    # Keep outer arc pixels (right of witch hat center x>=74 OR top/bottom arc tips x>=58 and far from body center)
    dist_body = np.sqrt((xx - 58.0) ** 2 + (yy - 56.0) ** 2)
    slash_region = (xx >= 74) | ((xx >= 54) & (dist_body > 34)) | (yy < 18) | (yy > 82)
    # Dilate slightly to include the bright white core touching cyan edge
    core_mask = ndimage.binary_dilation(is_slash_col & slash_region, iterations=2) & slash_region & (a > 40) & (b > 195) & (g > 180)
    final_mask = (is_slash_col & slash_region) | core_mask

    # Exclude any solid hair/hat stray pixels near x<68 and 24<y<78
    final_mask &= ~((xx < 68) & (yy > 24) & (yy < 78))

    out_d = np.zeros_like(arr)
    out_e = np.zeros_like(earr)
    out_d[final_mask] = arr[final_mask]
    # Make emission crisp white-cyan for shader tinting to Fire/Ice/Lightning!
    out_e[final_mask, 0] = np.clip((b[final_mask] * 0.85), 0, 255).astype(np.uint8)
    out_e[final_mask, 1] = np.clip((g[final_mask] * 1.05), 0, 255).astype(np.uint8)
    out_e[final_mask, 2] = np.clip(b[final_mask], 0, 255).astype(np.uint8)
    out_e[final_mask, 3] = 255

    # Smooth clean crescent arc from witch's real palette (no gap from sword blade crossing!)
    CS = 96
    canvas_d = Image.new("RGBA", (CS, CS), (0, 0, 0, 0))
    canvas_e = Image.new("RGB", (CS, CS), (0, 0, 0))
    cd = ImageDraw.Draw(canvas_d)
    ced = ImageDraw.Draw(canvas_e)

    # Build layered crescent polygon pointing RIGHT (+X), outer edge at x=76
    outer_pts = []
    inner_pts = []
    core_pts = []
    n = 28
    for i in range(n + 1):
        t = i / float(n)
        ang = -1.25 + t * 2.50
        envelope = np.sin(t * np.pi) ** 0.78
        rx_out, ry_out = 40.0, 42.0
        ox = 36.0 + np.cos(ang) * rx_out
        oy = 48.0 + np.sin(ang) * ry_out
        thick = 11.5 * envelope
        ix = ox - np.cos(ang) * thick * 1.15
        iy = oy - np.sin(ang) * thick * 0.55
        outer_pts.append((ox, oy))
        inner_pts.append((ix, iy))
        cx_p = ox - np.cos(ang) * thick * 0.42
        cy_p = oy - np.sin(ang) * thick * 0.22
        core_pts.append((cx_p, cy_p))

    poly_main = outer_pts + list(reversed(inner_pts))
    poly_mid = outer_pts + list(reversed(core_pts))
    # Outer violet-blue magic edge
    cd.polygon(poly_main, fill=(106, 152, 255, 225))
    ced.polygon(poly_main, fill=(84, 128, 255))
    # Bright cyan inner body
    cd.polygon(poly_mid, fill=(138, 232, 255, 255))
    ced.polygon(poly_mid, fill=(116, 224, 255))
    # Crisp white-blue razor edge
    cd.line(outer_pts, fill=(240, 252, 255, 255), width=2)
    ced.line(outer_pts, fill=(224, 248, 255), width=2)
    # Tiny pixel sparkles matching Frame 3!
    for sx, sy in ((78, 28), (82, 46), (72, 69), (66, 20)):
        cd.point((sx, sy), fill=(245, 252, 255, 255))
        cd.point((sx + 1, sy), fill=(180, 235, 255, 255))
        cd.point((sx, sy - 1), fill=(180, 235, 255, 255))
        ced.point((sx, sy), fill=(220, 245, 255))

    canvas_d.save(os.path.join(SPRITES_DIR, "slash_crescent_diffuse.png"))
    canvas_e.save(os.path.join(SPRITES_DIR, "slash_crescent_emission.png"))
    print("  Saved clean layered slash_crescent (96x96)")


if __name__ == "__main__":
    make_runic_sword()
    extract_crescent_slash()
    print("DONE!")
