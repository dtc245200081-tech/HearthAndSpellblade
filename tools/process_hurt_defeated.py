import os
import numpy as np
from PIL import Image
from scipy import ndimage

UPLOAD_DIR = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\2c308f52-c274-4397-a36c-012e3183bedd\.user_uploaded"
OUT_DIR = r"c:\Users\ADMIN_LaptopEDG\Documents\HearthAndSpellblade\assets\sprites\witch_spellblade"
PREVIEW_DIR = r"C:\Users\ADMIN_LaptopEDG\.gemini\antigravity\brain\2c308f52-c274-4397-a36c-012e3183bedd\scratch"

SRC_HURT = os.path.join(UPLOAD_DIR, "media_1797704181766_e09cedbc.png")
SRC_DEFEATED = os.path.join(UPLOAD_DIR, "media_1797704272288_551bf582.png")

FW, FH = 128, 96
FOOT_Y = 92
TARGET_CHAR_H = 74.0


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
    out_a = np.where(ra >= 0.36, 1.0, 0.0)
    is_glow = (out_rgb[:, :, 2] > 0.56) & ((out_rgb[:, :, 2] - out_rgb[:, :, 0]) > -0.15)
    out_a = np.where(is_glow & (ra >= 0.18), np.maximum(out_a, np.clip(ra * 1.18, 0.0, 1.0)), out_a)
    return Image.fromarray(np.clip(np.concatenate([out_rgb, out_a[:, :, None]], axis=2) * 255.0, 0, 255).astype(np.uint8), mode="RGBA")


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


def generate_emission(diffuse: Image.Image):
    """Extract glowing hit star spark, violet ghost soul, eyes, and hat star gems while keeping silver hair calm."""
    arr = np.asarray(diffuse.convert("RGBA"), dtype=np.float32) / 255.0
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    violet_blue = (a > 0.15) & (b > 0.54) & ((b - g) > 0.11) & ((b - r) > 0.06)
    cyan_glow = (a > 0.15) & (b > 0.64) & (g > 0.50) & ((b - r) > 0.14)
    magic_zone = ndimage.binary_dilation(violet_blue | cyan_glow, iterations=2)
    magic_core = magic_zone & (a > 0.15) & (b > 0.82) & (g > 0.70)
    mask = violet_blue | cyan_glow | magic_core
    out = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.float32)
    out[mask, 0] = np.clip(r[mask] * 1.10, 0, 1)
    out[mask, 1] = np.clip(g[mask] * 1.04, 0, 1)
    out[mask, 2] = np.clip(b[mask] * 1.38, 0, 1)
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def find_body_x_and_bottom(img_rgba: Image.Image):
    arr = np.asarray(img_rgba)
    a = arr[:, :, 3] > 180
    r = arr[:, :, 0].astype(np.int32)
    g = arr[:, :, 1].astype(np.int32)
    b = arr[:, :, 2].astype(np.int32)
    dark_body = a & (r < 95) & (g < 85) & (b < 140)
    ys, xs = np.where(dark_body if dark_body.any() else a)
    return int(ys.min()), int(ys.max()), float(xs.mean())


def process_sheet(src_path, out_prefix, row_xs, row_ys, air_lift_frames=None):
    if air_lift_frames is None:
        air_lift_frames = {}
    print(f"Processing {out_prefix} ...")
    sheet = Image.open(src_path).convert("RGBA")
    cells = []
    for r in range(2):
        y0, y1 = row_ys[r], row_ys[r + 1]
        for c in range(4):
            x0, x1 = row_xs[r][c], row_xs[r][c + 1]
            cell = sheet.crop((x0, y0, x1, y1))
            arr = np.asarray(cell).copy()
            arr[arr[:, :, 3] < 16, 3] = 0
            cells.append(Image.fromarray(arr, mode="RGBA"))

    # Lock 1:1 scale from frame 0 standing height (= 74px)
    t0, b0, _ = find_body_x_and_bottom(cells[0])
    scale = TARGET_CHAR_H / max(100.0, float(b0 - t0))
    print(f"  ref f0: top={t0}, bot={b0}, h={b0 - t0}, scale={scale:.4f}")

    strip = Image.new("RGBA", (FW * 8, FH), (0, 0, 0, 0))
    for i, cell in enumerate(cells):
        bb = cell.getbbox()
        if bb is None:
            continue
        _, bot_i, cx_i = find_body_x_and_bottom(cell)
        cropped = cell.crop(bb)
        nw = max(1, int(round(cropped.width * scale)))
        nh = max(1, int(round(cropped.height * scale)))
        small = premult_resize(cropped, (nw, nh))

        body_cx = (cx_i - bb[0]) * scale
        body_bot = (bot_i - bb[1]) * scale
        lift = air_lift_frames.get(i, 0)
        px = int(round(FW * 0.5 - body_cx))
        py = int(round((FOOT_Y - lift) - body_bot))

        fc = Image.new("RGBA", (FW, FH), (0, 0, 0, 0))
        fc.paste(small, (px, py), small)
        strip.paste(fc, (i * FW, 0), fc)

    os.makedirs(OUT_DIR, exist_ok=True)
    strip.save(os.path.join(OUT_DIR, f"{out_prefix}_diffuse.png"))
    generate_normal_map(strip).save(os.path.join(OUT_DIR, f"{out_prefix}_normal.png"))
    generate_emission(strip).save(os.path.join(OUT_DIR, f"{out_prefix}_emission.png"))
    print(f"  Saved {out_prefix} trio: {strip.size}")

    prev = Image.new("RGBA", (FW * 4, FH * 2), (42, 72, 58, 255))
    for i in range(8):
        c, r = i % 4, i // 4
        fr = strip.crop((i * FW, 0, (i + 1) * FW, FH))
        prev.paste(fr, (c * FW, r * FH), fr)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    pout = os.path.join(PREVIEW_DIR, f"preview_{out_prefix}.png")
    prev.save(pout)
    print(f"  Preview -> {pout}")


if __name__ == "__main__":
    # 1. Hurt (f3 has slight 3px mid-air recoil lift!)
    process_sheet(
        SRC_HURT, "witch_hurt",
        row_xs=[[0, 375, 762, 1157, 1536], [0, 373, 762, 1144, 1536]],
        row_ys=[0, 496, 1024],
        air_lift_frames={3: 3},
    )
    # 2. Defeated / KO (collapses smoothly onto ground y=92, purple soul floats up on f6-f7!)
    process_sheet(
        SRC_DEFEATED, "witch_defeated",
        row_xs=[[0, 378, 759, 1136, 1536], [0, 377, 763, 1144, 1536]],
        row_ys=[0, 494, 1024],
    )
    print("DONE!")
