# Hearth & Spellblade v2.0

Nguyên mẫu game hành động 2.5D góc nhìn **3/4 Top-Down HD Pixel Art** xây dựng trên **Godot 4.8**, kết hợp ánh sáng HDR 2D Bloom, Normal Map cho sprite, chu kỳ Ngày / Hoàng hôn / Đêm, đồng hành Mèo Đen Linh Lực, cơ chế Tráng Kiếm nguyên tố và bộ 5 **kỹ năng Tinh Tú (Astral Skills)**.

## Tính năng nổi bật

- **Di chuyển 8 hướng** mượt mà với 4 bộ sprite riêng (Trực diện / Sau lưng / Trái / Phải) và tự động **cất kiếm** khi đứng yên / di chuyển (kèm idle vuốt tóc & ngáp ngủ).
- **Hệ thống Chiến đấu, Phản kiếm & Trạng thái HP**:
  - Combo 3 đòn rút kiếm đa hướng có tạo sóng kiếm Arcane ở đòn kết thúc.
  - Phản kiếm hoàn hảo (Perfect Parry) gây choáng quái, tạo hitstop, rung màn hình và hồi **+25% Linh lực Mèo**.
  - Hoạt ảnh **Bị đánh (`witch_hurt_*`)** 8 frame kèm nháy flash đỏ, giật lùi và khung bất tử i-frames; khi hết HP chuyển sang **Ngã gục (`witch_defeated_*`)** 8 frame với linh hồn tím phát sáng bay lên rồi tự hồi sinh tại Đèn Tinh Linh (hoặc bấm `Space` để đứng dậy nhanh).
- **Trợ thủ Mèo Đen Linh Lực (Active Companion AI)**:
  - **Di chuyển 4 hướng đồng bộ màu sắc** (`cat_walk_front_*`, `cat_walk_back_*` 8 frame + `cat_walk_*` 4 frame) & **đứng yên biểu cảm 9 frame** (`cat_idle_*`: liếm tay, ngáp, vươn vai).
  - **Tự động nhặt Nấm rơi (`LootDrop`)**, bắn tia sao phụ mở Ấn, và **bay vòng hợp lực** khi phù thủy tung Ultimate (`T`).
  - **Nổ Ấn nguyên tố (`F`, CD `2.5s`)** có hoạt ảnh cast riêng cho **Lửa / Băng / Sét** và hiệu ứng riêng: **Arcane** hồi `+12` Stamina, **Lửa** `+25%` dmg + cháy lan AoE `62px`, **Băng** đóng băng choáng `1.35s`, **Sét** giật chuỗi sang tối đa 2 quái + hoàn `5` Linh lực; icon `[F]` tự phát sáng vàng khi có quái mang Ấn.
  - **Mệt ngủ trên vai (`TIRED_SHOULDER`)**: khi Linh lực Mèo `< 15`, mèo nhảy phóc lên vai phù thủy cuộn tròn ngủ `Zzz ♥` (`cat_shoulder_*`, đã tách nền khớp dáng phù thủy) và **nhân đôi tốc độ hồi Linh lực (`+5.0/s`)** tới khi đạt `>= 32`.
- **Bộ 5 Kỹ năng Tinh Tú mới (PA1: Action-RPG Chuột + Tay trái)**:
  - Tích hợp 7 sprite sheet nhân vật & VFX (đã xử lý `_diffuse`, `_normal`, `_emission` chuẩn pixel).
  - Ngắm hướng đòn đánh, Parry, **Tinh Kiếm (`Q`)** và điểm rơi **Mưa Sao (`R`)** trực tiếp bằng chuột.
  - Tự động nhuộm màu VFX & gắn Ấn theo hệ đang tráng kiếm (`Arcane` / `Lửa` / `Băng` / `Sét`).
  - Thanh hành động gồm **8 icon pixel tự tạo** (`LMB / RMB | Q / E / Space / R / T / F`) kèm đếm ngược cooldown trực tiếp trên HUD.

## Bảng kỹ năng Tinh Tú

Base ATK mặc định: `20` (cộng thêm bonus từ hệ đang tráng kiếm).

| Phím | Icon | Kỹ năng | Sát thương | Cooldown | Tiêu hao | Mô tả |
|---|---|---|---:|---:|---:|---|
| **`Q`** | `icon_q_astral_blade.png` | **Tinh Kiếm (Astral Blade)** | `100%` | `1.2s` | `8` Stamina | Triệu hồi kiếm ánh trăng phóng thẳng theo hướng chuột, xuyên qua nhiều kẻ địch. |
| **`E`** | `icon_e_moon_slash.png` | **Nguyệt Luân (Moon Slash)** | `150%` | `3.0s` | `14` Stamina | Xoay người tạo vòng chém ma thuật quanh cơ thể (bán kính `78px`) kèm đẩy lùi mạnh. |
| **`Space`** *(hoặc `Shift`)* | `icon_space_star_blink.png` | **Tinh Bộ (Star Blink)** | — | `2.5s` | `12` Stamina | Gộp thay cho nút Dash cũ: biến mất trong khói sao, dịch chuyển `96px`, bất tử né đòn (`0.36s`), để lại 2 bóng ma phía sau. Có thể dùng để hủy combo thường. |
| **`R`** | `icon_r_falling_stars.png` | **Mưa Sao (Falling Stars)** | `250%` | `6.0s` | `18` Stamina | Triệu hồi mưa kiếm & sao băng 3 đợt liên tiếp tại vị trí chuột kèm vùng sát thương phép thuật. |
| **`T`** | `icon_t_ultimate.png` | **Thiên Hà Diệt Thế (Astral Apocalypse)** | `500%` | `14.0s` | `35` Linh lực | Bay lên giữa vòng ma pháp khổng lồ, đại kiếm tinh tú giáng xuống kèm mưa kiếm hai bên, chớp sáng, hitstop và rung màn hình mạnh. |

## Điều khiển (Chuẩn Action-RPG — PA1)

| Phím | Hành động |
|---|---|
| `W / A / S / D` *(hoặc `↑ ↓ ← →`)* | Di chuyển 8 hướng |
| `Chuột trái (LMB)` | Đánh thường Combo 3 đòn (hướng theo chuột) |
| `Chuột phải (RMB)` | Phản kiếm / Parry (hướng theo chuột) |
| `Space` / `Shift` | **Tinh Bộ** — dịch chuyển né đòn bất tử |
| `Q` | **Tinh Kiếm** (phóng theo chuột) |
| `E` | **Nguyệt Luân** (xoay chém AoE đẩy lùi) |
| `R` | **Mưa Sao** (thả tại vị trí chuột) |
| `T` | **Ultimate: Thiên Hà Diệt Thế** |
| `F` | **Nổ Ấn Mèo** |
| `1` / `2` / `3` | Tráng Kiếm: Lửa / Băng / Sét |
| `F1` | Debug: Gọi thêm Quái Nấm |
| `F2` | Debug: Đổi thời điểm (Đêm / Hoàng hôn / Ngày) |

## Cấu trúc dự án

```text
HearthAndSpellblade/
├── project.godot
├── autoload/
│   ├── audio_manager.gd
│   ├── event_bus.gd
│   └── game_state.gd
├── scenes/
│   └── main/Main.tscn
├── scripts/
│   ├── components/
│   │   └── sword_infusion_component.gd
│   ├── entities/
│   │   ├── witch_player.gd
│   │   ├── black_cat.gd
│   │   ├── mushroom_enemy.gd
│   │   └── loot_drop.gd
│   ├── fx/
│   │   ├── astral_blade_projectile.gd
│   │   ├── star_blink_ghost.gd
│   │   ├── falling_stars_zone.gd
│   │   ├── astral_apocalypse_vfx.gd
│   │   ├── arcane_wave.gd
│   │   ├── hit_impact_vfx.gd
│   │   ├── slash_arc.gd
│   │   └── floating_text.gd
│   ├── main/main.gd
│   └── utils/sprite_helper.gd
├── assets/
│   ├── audio/sfx/
│   ├── shaders/
│   └── sprites/
│       ├── witch_spellblade/
│       ├── fx/
│       ├── black_cat/
│       ├── enemies/
│       ├── environment/
│       └── items/
└── tools/
    ├── process_astral_skills.py
    └── ... (các script xử lý sprite & sinh SFX khác)
```

## Cách chạy dự án

1. Cài đặt **Godot 4.8** (khuyến nghị bản Standard).
2. Mở **Godot Project Manager** → chọn **Import** → trỏ tới file `project.godot`.
3. Nhấn **F5** (Play) để chạy scene chính `res://scenes/main/Main.tscn`.

## Công cụ xử lý asset (tùy chọn)

Các script Python nằm trong `tools/` dùng `Pillow`, `numpy`, và `scipy` để cắt frame, tách nền, chuẩn hóa neo chân và sinh normal/emission map:

```bash
pip install pillow numpy scipy
python tools/process_astral_skills.py
```

## Ghi chú kỹ thuật

- Engine: Godot `4.8` (`Forward Plus`, HDR 2D viewport bật sẵn, resolution gốc `640x360` scale lên `1280x720`).
- Bộ lọc texture mặc định: `Nearest` để giữ độ sắc nét của pixel art.
