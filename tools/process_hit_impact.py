import os
import numpy as np
from PIL import Image

SRC = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\.user_uploaded\media_1797679772611_be364c4f.png"
OUT_DIR = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites\fx"
PREVIEW = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\80244cd9-7225-47c3-ae7d-4c43b71d9061\scratch\hit_impact_preview.png"

COL_SPLITS = [0, 390, 754, 1142, 1536]
ROW_SPLITS = [0, 498, 1024]
FW, FH = 96, 96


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
    # Keep delicate glow wisps smooth while trimming faint 1% noise
    out_a = np.where(ra > 0.05, np.clip(ra * 1.15, 0.0, 1.0), 0.0)
    return Image.fromarray(np.clip(np.concatenate([out_rgb, out_a[:, :, None]], axis=2) * 255.0, 0, 255).astype(np.uint8), mode="RGBA")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    sheet = Image.open(SRC).convert("RGBA")

    # Determine uniform scale across all 8 cells so the astral sword stays constant size!
    raw_cells = []
    bboxes = []
    for row in range(2):
        y0, y1 = ROW_SPLITS[row], ROW_SPLITS[row + 1]
        for col in range(4):
            x0, x1 = COL_SPLITS[col], COL_SPLITS[col + 1]
            c = sheet.crop((x0, y0, x1, y1))
            bb = c.getbbox()
            raw_cells.append(c)
            bboxes.append(bb)

    max_w = max(bb[2] - bb[0] for bb in bboxes)
    max_h = max(bb[3] - bb[1] for bb in bboxes)
    scale = min(88.0 / max_w, 88.0 / max_h)
    print(f"Max cell content: {max_w}x{max_h}, uniform scale: {scale:.4f}")

    diff_strip = Image.new("RGBA", (FW * 8, FH), (0, 0, 0, 0))
    em_strip = Image.new("RGBA", (FW * 8, FH), (0, 0, 0, 0))

    for i, (cell, bb) in enumerate(zip(raw_cells, bboxes)):
        crop = cell.crop(bb)
        nw = max(1, int(round(crop.width * scale)))
        nh = max(1, int(round(crop.height * scale)))
        small = premult_resize(crop, (nw, nh))
        px = (FW - nw) // 2
        py = (FH - nh) // 2
        diff_strip.paste(small, (i * FW + px, py), small)

        # Build crisp HDR emission mask (bright blue/violet/white core glows, proportional alpha!)
        sarr = np.asarray(small, dtype=np.float32) / 255.0
        r, g, b, a = sarr[:, :, 0], sarr[:, :, 1], sarr[:, :, 2], sarr[:, :, 3]
        lum = np.maximum(np.maximum(r, g), b)
        em = np.zeros_like(sarr)
        em[:, :, 0] = np.clip(r * 1.15, 0.0, 1.0)
        em[:, :, 1] = np.clip(g * 1.12, 0.0, 1.0)
        em[:, :, 2] = np.clip(b * 1.35, 0.0, 1.0)
        # Stronger glow on bright ribbons/stars, keep dark outline out of emission
        em[:, :, 3] = np.where((a > 0.08) & (lum > 0.35), np.clip(a * (lum - 0.15) * 1.4, 0.0, 1.0), 0.0)
        em_im = Image.fromarray(np.clip(em * 255.0, 0, 255).astype(np.uint8), mode="RGBA")
        em_strip.paste(em_im, (i * FW + px, py), em_im)

    diff_strip.save(os.path.join(OUT_DIR, "hit_slash_diffuse.png"))
    em_strip.save(os.path.join(OUT_DIR, "hit_slash_emission.png"))
    print(f"Saved hit_slash strip: {diff_strip.size} (8 frames of {FW}x{FH})")

    # Visual preview on mossy green meadow (top row) & dark night (bottom row)
    prev = Image.new("RGBA", (FW * 4, FH * 2), (24, 28, 48, 255))
    for i in range(4):
        f = diff_strip.crop((i * FW, 0, (i + 1) * FW, FH))
        bg = Image.new("RGBA", (FW, FH), (44, 78, 62, 255))
        bg.paste(f, (0, 0), f)
        prev.paste(bg, (i * FW, 0))
    for i in range(4, 8):
        f = diff_strip.crop((i * FW, 0, (i + 1) * FW, FH))
        prev.paste(f, ((i - 4) * FW, FH), f)
    prev.save(PREVIEW)
    print("Preview saved:", PREVIEW)


if __name__ == "__main__":
    main()
