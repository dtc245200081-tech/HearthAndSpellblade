extends Node2D
## Hearth & Spellblade v2.0 — 3/4 Top-Down HD Pixel Prototype
## Features: 8-way Movement (W/A/S/D), Front/Back/Side Sprites, Sheathed Idle/Walk (Draw Sword on Attack!),
## Y-Sorted World Layer, HDR 2D Bloom, CanvasTexture Normal Maps, Day/Dusk/Night, & Elemental Harvest!

enum TimeMode { NIGHT, DUSK, DAY }

var _time_mode: int = TimeMode.NIGHT
var _canvas_mod: CanvasModulate
var _sky_mat: ShaderMaterial
var _moon_sprite: Polygon2D
var _camera: Camera2D
var _world_layer: Node2D
var _shake_intensity: float = 0.0
var _shake_timer: float = 0.0
var _hitstop_active: bool = false
var _lantern_lights: Array[PointLight2D] = []
var _witch: WitchPlayer
var _cat: BlackCat
var _fireflies: Array[Dictionary] = []
var _firefly_layer: Node2D
var _aim_reticle: Node2D
var _parry_sparks: GPUParticles2D

# HUD Refs
var _hp_bar: ColorRect
var _sta_bar: ColorRect
var _mana_bar: ColorRect
var _infuse_label: Label
var _infuse_bar: ColorRect
var _state_label: Label
var _time_label: Label
var _loot_label: Label
var _banner_label: Label
var _banner_timer: float = 0.0
var _skill_slots: Dictionary = {}
var _cat_marks_count: int = 0
var _cat_ready_glow: ColorRect


func _ready() -> void:
	_setup_world_environment()
	_setup_camera()
	_build_background_and_meadow()
	_setup_world_layer()
	_build_lanterns_and_grass()
	_build_fireflies()
	_build_entities()
	_build_parry_sparks()
	_build_aim_reticle()
	_build_hud()

	EventBus.hitstop_requested.connect(_on_hitstop)
	EventBus.screen_shake_requested.connect(_on_screen_shake)
	EventBus.parry_success.connect(_on_parry_fx)
	EventBus.status_banner.connect(_show_banner)
	EventBus.player_stats_changed.connect(_update_stats_hud)
	EventBus.cat_mana_changed.connect(_update_mana_hud)
	EventBus.blade_infused.connect(_on_blade_infused_hud)
	EventBus.blade_infusion_tick.connect(_on_infusion_tick_hud)
	EventBus.blade_infusion_ended.connect(_on_infusion_ended_hud)
	EventBus.item_collected.connect(_update_loot_hud)
	EventBus.combat_state_changed.connect(func(s): _state_label.text = s)
	EventBus.skill_cooldown_updated.connect(_update_skill_slot)
	EventBus.cat_marks_available.connect(func(cnt: int): _cat_marks_count = cnt)

	_apply_time_mode(TimeMode.NIGHT)
	_spawn_mushroom(Vector2(175.0, 200.0))
	_spawn_mushroom(Vector2(475.0, 255.0))
	_show_banner("PA1: [WASD] Đi • [Chuột] Đánh/Parry • [Q/E/Space/R/T] Skill • [F] Nổ Ấn!", Color("#B8D4FF"))


func _setup_world_environment() -> void:
	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_CANVAS
	env.glow_enabled = true
	env.glow_normalized = false
	env.glow_intensity = 0.62
	env.glow_strength = 0.85
	env.glow_bloom = 0.20
	env.glow_hdr_threshold = 1.05
	env.glow_hdr_scale = 2.0
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	we.environment = env
	add_child(we)

	_canvas_mod = CanvasModulate.new()
	_canvas_mod.color = Color("#464e78")
	add_child(_canvas_mod)


func _setup_camera() -> void:
	_camera = Camera2D.new()
	_camera.position = Vector2(320, 180)
	_camera.enabled = true
	add_child(_camera)


func _build_background_and_meadow() -> void:
	# Sky gradient peeking above forest canopy
	var sky := ColorRect.new()
	sky.size = Vector2(640, 160)
	sky.z_index = -30
	_sky_mat = ShaderMaterial.new()
	_sky_mat.shader = load("res://assets/shaders/sky_gradient.gdshader")
	sky.material = _sky_mat
	add_child(sky)

	# HDR Moon
	_moon_sprite = Polygon2D.new()
	var mpts := PackedVector2Array()
	for i in range(24):
		var a := TAU * i / 24.0
		mpts.append(Vector2(cos(a) * 16.0, sin(a) * 16.0))
	_moon_sprite.polygon = mpts
	_moon_sprite.position = Vector2(320, 34)
	_moon_sprite.color = Color(1.45, 1.38, 1.15, 0.95)
	_moon_sprite.z_index = -25
	var mmat := CanvasItemMaterial.new()
	mmat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	_moon_sprite.material = mmat
	add_child(_moon_sprite)

	# 3/4 Oblique Meadow Clearing Ground (Diffuse + Normal Map!)
	var ground := Sprite2D.new()
	ground.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/environment/meadow_34_diffuse.png",
		"res://assets/sprites/environment/meadow_34_normal.png"
	)
	ground.centered = false
	ground.z_index = -10
	add_child(ground)

	# Glowing central star rune & wildflowers emission overlay
	var g_em := Sprite2D.new()
	g_em.texture = load("res://assets/sprites/environment/meadow_34_emission.png")
	g_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	g_em.centered = false
	g_em.z_index = -9
	g_em.material = SpriteHelper.make_emission_material(1.45, Color.WHITE, 0.0, 2.0, 0.22)
	add_child(g_em)


func _setup_world_layer() -> void:
	# Y-Sorted Container for natural 2.5D depth ordering!
	_world_layer = Node2D.new()
	_world_layer.y_sort_enabled = true
	_world_layer.z_index = 0
	add_child(_world_layer)


func _build_lanterns_and_grass() -> void:
	var lantern_coords := [Vector2(142.0, 178.0), Vector2(498.0, 178.0)]
	for lp in lantern_coords:
		var holder := Node2D.new()
		holder.position = lp

		var l := Sprite2D.new()
		l.texture = SpriteHelper.make_canvas_texture(
			"res://assets/sprites/environment/lantern_diffuse.png",
			"res://assets/sprites/environment/lantern_normal.png"
		)
		l.centered = false
		l.position = Vector2(-16, -62)
		holder.add_child(l)

		var l_em := Sprite2D.new()
		l_em.texture = load("res://assets/sprites/environment/lantern_emission.png")
		l_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		l_em.centered = false
		l_em.position = Vector2(-16, -62)
		l_em.material = SpriteHelper.make_emission_material(1.85, Color("#FFC966"), 0.0, 4.0, 0.12)
		holder.add_child(l_em)

		var light := PointLight2D.new()
		light.texture = load("res://assets/sprites/environment/light_radial.png")
		light.color = Color("#FFCA70")
		light.energy = 1.65
		light.texture_scale = 2.0
		light.position = Vector2(0, -38)
		holder.add_child(light)
		_lantern_lights.append(light)

		_world_layer.add_child(holder)

	# Wind-swaying Ghibli grass tufts scattered across the clearing
	var grass_pts := [
		Vector2(56, 198), Vector2(88, 286), Vector2(182, 312),
		Vector2(246, 156), Vector2(408, 158), Vector2(548, 224),
		Vector2(582, 304), Vector2(452, 318), Vector2(218, 240), Vector2(430, 232),
	]
	for i in range(grass_pts.size()):
		var t := Sprite2D.new()
		t.texture = load("res://assets/sprites/environment/grass_tuft.png")
		t.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		t.centered = false
		t.offset = Vector2(-12, -19)
		t.position = grass_pts[i]
		var mat := ShaderMaterial.new()
		mat.shader = load("res://assets/shaders/wind_sway.gdshader")
		mat.set_shader_parameter("wind_speed", 2.0 + (i % 3) * 0.4)
		mat.set_shader_parameter("wind_strength", 2.5)
		mat.set_shader_parameter("phase_offset", float(i) * 0.9)
		t.material = mat
		_world_layer.add_child(t)


func _build_fireflies() -> void:
	_firefly_layer = Node2D.new()
	_firefly_layer.z_index = 5
	var mat := CanvasItemMaterial.new()
	mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_firefly_layer.material = mat
	_firefly_layer.draw.connect(_draw_fireflies)
	add_child(_firefly_layer)

	for i in range(20):
		_fireflies.append({
			"base": Vector2(randf_range(36.0, 604.0), randf_range(120.0, 315.0)),
			"phase": randf() * TAU,
			"speed": randf_range(0.8, 1.8),
			"radius": randf_range(8.0, 22.0),
		})


func _build_entities() -> void:
	_witch = WitchPlayer.new()
	_witch.position = Vector2(320, 236)  # Starts center shrine facing directly toward camera!
	_world_layer.add_child(_witch)

	_cat = BlackCat.new()
	_cat.target_player = _witch
	_cat.position = Vector2(356, 242)
	_world_layer.add_child(_cat)


func _build_parry_sparks() -> void:
	_parry_sparks = GPUParticles2D.new()
	_parry_sparks.one_shot = true
	_parry_sparks.explosiveness = 1.0
	_parry_sparks.amount = 24
	_parry_sparks.lifetime = 0.35
	_parry_sparks.emitting = false
	_parry_sparks.z_index = 8
	var pm := ParticleProcessMaterial.new()
	pm.direction = Vector3(0, -1, 0)
	pm.spread = 180.0
	pm.initial_velocity_min = 90.0
	pm.initial_velocity_max = 210.0
	pm.gravity = Vector3(0, 260, 0)
	pm.scale_min = 2.0
	pm.scale_max = 3.5
	pm.color = Color(2.0, 1.8, 0.9, 1.0)
	_parry_sparks.process_material = pm
	var pmat := CanvasItemMaterial.new()
	pmat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	pmat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_parry_sparks.material = pmat
	add_child(_parry_sparks)


func _build_aim_reticle() -> void:
	_aim_reticle = Node2D.new()
	_aim_reticle.z_index = 20
	var rmat := CanvasItemMaterial.new()
	rmat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	rmat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_aim_reticle.material = rmat
	_aim_reticle.draw.connect(_draw_aim_reticle)
	add_child(_aim_reticle)


func _draw_aim_reticle() -> void:
	if _witch == null or not _witch._mouse_active:
		return
	var mpos := get_global_mouse_position()
	var col := Color("#88B8FF") if _witch.infusion.current_element == GameState.Element.NONE else _witch.infusion.get_color()
	var pulse := 0.72 + 0.28 * sin(Time.get_ticks_msec() * 0.008)
	var hdr := Color(col.r * 1.45, col.g * 1.45, col.b * 1.75, 0.75 * pulse)
	var core := Color(1.7, 1.75, 2.0, 0.90)
	# Crisp 4-point tiny star crosshair
	var r_in := 3.0
	var r_out := 7.0
	_aim_reticle.draw_line(mpos + Vector2(-r_out, 0), mpos + Vector2(-r_in, 0), hdr, 1.3)
	_aim_reticle.draw_line(mpos + Vector2(r_in, 0), mpos + Vector2(r_out, 0), hdr, 1.3)
	_aim_reticle.draw_line(mpos + Vector2(0, -r_out), mpos + Vector2(0, -r_in), hdr, 1.3)
	_aim_reticle.draw_line(mpos + Vector2(0, r_in), mpos + Vector2(0, r_out), hdr, 1.3)
	_aim_reticle.draw_circle(mpos, 1.2, core)


func _build_hud() -> void:
	var hud := CanvasLayer.new()
	hud.layer = 10
	add_child(hud)

	var panel := ColorRect.new()
	panel.color = Color(0.06, 0.06, 0.14, 0.68)
	panel.position = Vector2(8, 8)
	panel.size = Vector2(184, 62)
	hud.add_child(panel)

	_make_label(hud, "HP", Vector2(14, 10), Color("#FF8A8A"), 9)
	_hp_bar = _make_bar(hud, Vector2(54, 14), Vector2(130, 6), Color("#E35B63"))

	_make_label(hud, "Stamina", Vector2(14, 24), Color("#A8F0A5"), 9)
	_sta_bar = _make_bar(hud, Vector2(54, 28), Vector2(130, 6), Color("#58C97A"))

	_make_label(hud, "Linh lực", Vector2(14, 38), Color("#FFE066"), 9)
	_mana_bar = _make_bar(hud, Vector2(54, 42), Vector2(130, 6), Color("#F0C84B"))

	_infuse_label = _make_label(hud, "Kiếm: Arcane", Vector2(14, 52), Color("#64DFDF"), 9)
	_infuse_bar = _make_bar(hud, Vector2(106, 56), Vector2(78, 5), Color("#4CE0E8"))
	_infuse_bar.size.x = 0.0

	var rpanel := ColorRect.new()
	rpanel.color = Color(0.06, 0.06, 0.14, 0.68)
	rpanel.position = Vector2(416, 8)
	rpanel.size = Vector2(216, 50)
	hud.add_child(rpanel)

	_time_label = _make_label(hud, "Thời điểm: BAN ĐÊM", Vector2(423, 10), Color("#C7B8FF"), 9)
	_state_label = _make_label(hud, "IDLE | TRỰC DIỆN (CẤT KIẾM)", Vector2(423, 24), Color("#DCE8F2"), 8)
	_loot_label = _make_label(hud, "Tươi:0  Lửa:0  Lạnh:0  Sét:0 | P:0", Vector2(423, 39), Color("#F4EEDB"), 8)

	_banner_label = Label.new()
	_banner_label.position = Vector2(100, 72)
	_banner_label.size = Vector2(440, 22)
	_banner_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_banner_label.add_theme_font_size_override("font_size", 11)
	_banner_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	_banner_label.add_theme_constant_override("shadow_offset_y", 1)
	hud.add_child(_banner_label)

	# Sleek Icon-Based Action & Skill Bar (PA1: LMB/RMB | Q/E/Space/R/T/F)
	var skills := [
		{"id": "lmb", "key": "LMB", "icon": "res://assets/sprites/ui/icon_lmb_attack.png", "col": Color("#AFCFFF")},
		{"id": "rmb", "key": "RMB", "icon": "res://assets/sprites/ui/icon_rmb_parry.png", "col": Color("#F5DA74")},
		{"id": "q", "key": "Q", "icon": "res://assets/sprites/ui/icon_q_astral_blade.png", "col": Color("#76B2FF")},
		{"id": "w", "key": "E", "icon": "res://assets/sprites/ui/icon_e_moon_slash.png", "col": Color("#9E86FF")},
		{"id": "e", "key": "SPC", "icon": "res://assets/sprites/ui/icon_space_star_blink.png", "col": Color("#70DEFF")},
		{"id": "r", "key": "R", "icon": "res://assets/sprites/ui/icon_r_falling_stars.png", "col": Color("#60A4FF")},
		{"id": "ult", "key": "T", "icon": "res://assets/sprites/ui/icon_t_ultimate.png", "col": Color("#E2A8FF")},
		{"id": "f", "key": "F", "icon": "res://assets/sprites/ui/icon_f_cat_detonate.png", "col": Color("#FFD05C")},
	]
	var slot_sz := 28.0
	var gap := 5.0
	var divider_extra := 9.0
	var total_w := slot_sz * skills.size() + gap * (skills.size() - 1) + divider_extra
	var start_x := (640.0 - total_w) * 0.5
	var slot_y := 304.0

	var bar_bg := ColorRect.new()
	bar_bg.color = Color(0.04, 0.05, 0.12, 0.62)
	bar_bg.position = Vector2(start_x - 5.0, slot_y - 3.0)
	bar_bg.size = Vector2(total_w + 10.0, slot_sz + 12.0)
	hud.add_child(bar_bg)

	for i in range(skills.size()):
		var sk: Dictionary = skills[i]
		var extra := divider_extra if i >= 2 else 0.0
		var sx := start_x + float(i) * (slot_sz + gap) + extra

		if i == 2:
			var sep := ColorRect.new()
			sep.color = Color(0.65, 0.72, 0.95, 0.35)
			sep.position = Vector2(sx - 7.0, slot_y + 2.0)
			sep.size = Vector2(1.0, slot_sz - 4.0)
			hud.add_child(sep)

		var tex_rect := TextureRect.new()
		tex_rect.texture = load(sk["icon"])
		tex_rect.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		tex_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		tex_rect.position = Vector2(sx, slot_y)
		tex_rect.size = Vector2(slot_sz, slot_sz)
		hud.add_child(tex_rect)

		if sk["id"] == "f":
			_cat_ready_glow = ColorRect.new()
			_cat_ready_glow.color = Color(1.0, 0.85, 0.35, 0.0)
			_cat_ready_glow.position = Vector2(sx - 2.0, slot_y - 2.0)
			_cat_ready_glow.size = Vector2(slot_sz + 4.0, slot_sz + 4.0)
			_cat_ready_glow.z_index = -1
			hud.add_child(_cat_ready_glow)

		var cd_overlay := ColorRect.new()
		cd_overlay.color = Color(0.02, 0.02, 0.08, 0.74)
		cd_overlay.position = Vector2(sx, slot_y)
		cd_overlay.size = Vector2(slot_sz, 0.0)
		hud.add_child(cd_overlay)

		var cd_lbl := _make_label(hud, "", Vector2(sx, slot_y + 8), Color("#FFF1A8"), 8)
		cd_lbl.size = Vector2(slot_sz, 12)
		cd_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		cd_lbl.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.95))
		cd_lbl.add_theme_constant_override("shadow_offset_y", 1)

		var badge_bg := ColorRect.new()
		badge_bg.color = Color(0.05, 0.06, 0.14, 0.92)
		badge_bg.position = Vector2(sx + 2.0, slot_y + slot_sz - 1.0)
		badge_bg.size = Vector2(slot_sz - 4.0, 9.0)
		hud.add_child(badge_bg)

		var key_lbl := _make_label(hud, sk["key"], Vector2(sx, slot_y + slot_sz - 2.0), sk["col"], 6)
		key_lbl.size = Vector2(slot_sz, 10)
		key_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER

		_skill_slots[sk["id"]] = {
			"overlay": cd_overlay,
			"cd_lbl": cd_lbl,
			"icon": tex_rect,
			"base_col": sk["col"],
			"h": slot_sz,
		}

	var bot := ColorRect.new()
	bot.color = Color(0.05, 0.05, 0.12, 0.72)
	bot.position = Vector2(0, 342)
	bot.size = Vector2(640, 18)
	hud.add_child(bot)

	var hint := _make_label(
		hud,
		"[WASD] Đi  •  [Chuột Trái/Phải] Đánh/Parry  •  [Q] Kiếm  •  [E] Nguyệt  •  [Space] Tinh Bộ  •  [R] Mưa Sao  •  [T] Ult  •  [F] Nổ Ấn  •  [1/2/3] Hệ  •  [F1] Nấm  •  [F2] Đêm/Ngày",
		Vector2(2, 345),
		Color("#DCE8F2"),
		6
	)
	hint.size = Vector2(632, 16)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER


func _make_label(parent: Node, text: String, pos: Vector2, col: Color, size: int) -> Label:
	var l := Label.new()
	l.text = text
	l.position = pos
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	parent.add_child(l)
	return l


func _make_bar(parent: Node, pos: Vector2, sz: Vector2, col: Color) -> ColorRect:
	var bg := ColorRect.new()
	bg.color = Color(0.14, 0.14, 0.22, 0.9)
	bg.position = pos
	bg.size = sz
	parent.add_child(bg)
	var fill := ColorRect.new()
	fill.color = col
	fill.position = pos
	fill.size = sz
	parent.add_child(fill)
	return fill


func _process(delta: float) -> void:
	if Input.is_action_just_pressed("toggle_day_night"):
		_apply_time_mode((_time_mode + 1) % 3)
	if Input.is_action_just_pressed("spawn_enemy"):
		var pos := Vector2(randf_range(72.0, 568.0), randf_range(155.0, 315.0))
		_spawn_mushroom(pos)

	var t := Time.get_ticks_msec() * 0.006
	for i in range(_lantern_lights.size()):
		_lantern_lights[i].energy = (1.65 if _time_mode == TimeMode.NIGHT else 0.78) + sin(t + i * 2.1) * 0.14

	_firefly_layer.visible = _time_mode != TimeMode.DAY
	if _firefly_layer.visible:
		_firefly_layer.queue_redraw()
	if _aim_reticle != null:
		_aim_reticle.queue_redraw()
	if _cat_ready_glow != null:
		if _cat_marks_count > 0:
			_cat_ready_glow.color.a = 0.45 + 0.45 * absf(sin(Time.get_ticks_msec() * 0.008))
		else:
			_cat_ready_glow.color.a = 0.0

	if _banner_timer > 0.0:
		_banner_timer -= delta
		_banner_label.modulate.a = clampf(_banner_timer / 0.5, 0.0, 1.0)

	if _shake_timer > 0.0:
		_shake_timer -= delta
		_camera.offset = Vector2(
			randf_range(-_shake_intensity, _shake_intensity),
			randf_range(-_shake_intensity, _shake_intensity)
		)
	else:
		_camera.offset = Vector2.ZERO


func _draw_fireflies() -> void:
	var t := Time.get_ticks_msec() * 0.001
	for f in _fireflies:
		var p: Vector2 = f["base"]
		var ph: float = f["phase"]
		var sp: float = f["speed"]
		var r: float = f["radius"]
		var pos := Vector2(p.x + sin(t * sp + ph) * r, p.y + cos(t * sp * 0.8 + ph) * r * 0.5)
		var glow := 0.35 + 0.65 * absf(sin(t * 1.9 + ph))
		_firefly_layer.draw_circle(pos, 3.0, Color(0.65, 1.15, 0.45, glow * 0.35))
		_firefly_layer.draw_circle(pos, 1.2, Color(1.5, 1.65, 0.85, glow))


func _apply_time_mode(mode: int) -> void:
	_time_mode = mode
	match mode:
		TimeMode.NIGHT:
			# Moonlit Ghibli blue (compensated for Forward+ HDR linear lighting so meadow/sprites stay rich & readable!)
			_canvas_mod.color = Color("#B8C8EE")
			_sky_mat.set_shader_parameter("top_color", Color("#223274"))
			_sky_mat.set_shader_parameter("mid_color", Color("#3E54A0"))
			_sky_mat.set_shader_parameter("horizon_color", Color("#6A6EB4"))
			_sky_mat.set_shader_parameter("star_intensity", 1.0)
			_moon_sprite.visible = true
			_moon_sprite.color = Color(1.45, 1.4, 1.16, 0.98)
			_time_label.text = "Thời điểm: BAN ĐÊM (Night)"
		TimeMode.DUSK:
			_canvas_mod.color = Color("#DFB4B0")
			_sky_mat.set_shader_parameter("top_color", Color("#3E3B78"))
			_sky_mat.set_shader_parameter("mid_color", Color("#B86A88"))
			_sky_mat.set_shader_parameter("horizon_color", Color("#F5B07E"))
			_sky_mat.set_shader_parameter("star_intensity", 0.35)
			_moon_sprite.visible = true
			_moon_sprite.color = Color(1.55, 1.18, 0.76, 0.92)
			_time_label.text = "Thời điểm: HOÀNG HÔN (Dusk)"
		TimeMode.DAY:
			_canvas_mod.color = Color("#FFFFFF")
			_sky_mat.set_shader_parameter("top_color", Color("#4A9AD6"))
			_sky_mat.set_shader_parameter("mid_color", Color("#87C7E8"))
			_sky_mat.set_shader_parameter("horizon_color", Color("#DCEFE0"))
			_sky_mat.set_shader_parameter("star_intensity", 0.0)
			_moon_sprite.visible = false
			_time_label.text = "Thời điểm: BAN NGÀY (Day)"
	EventBus.time_mode_changed.emit(_time_label.text)


func _spawn_mushroom(pos: Vector2) -> void:
	var m := MushroomEnemy.new()
	m.position = pos
	_world_layer.add_child(m)


func _on_hitstop(duration: float) -> void:
	if _hitstop_active:
		return
	_hitstop_active = true
	Engine.time_scale = 0.05
	await get_tree().create_timer(duration, true, false, true).timeout
	Engine.time_scale = 1.0
	_hitstop_active = false


func _on_screen_shake(intensity: float, duration: float) -> void:
	_shake_intensity = maxf(_shake_intensity, intensity)
	_shake_timer = maxf(_shake_timer, duration)


func _on_parry_fx(world_pos: Vector2) -> void:
	_parry_sparks.global_position = world_pos
	_parry_sparks.restart()
	_parry_sparks.emitting = true
	_update_loot_hud("", 0)


func _show_banner(text: String, color: Color) -> void:
	_banner_label.text = text
	_banner_label.add_theme_color_override("font_color", color)
	_banner_label.modulate.a = 1.0
	_banner_timer = 2.6


func _update_stats_hud(hp: float, max_hp: float, stamina: float, max_stamina: float) -> void:
	_hp_bar.size.x = 130.0 * clampf(hp / max_hp, 0.0, 1.0)
	_sta_bar.size.x = 130.0 * clampf(stamina / max_stamina, 0.0, 1.0)


func _update_mana_hud(mana: float, max_mana: float) -> void:
	_mana_bar.size.x = 130.0 * clampf(mana / max_mana, 0.0, 1.0)


func _on_blade_infused_hud(element_name: String, _duration: float) -> void:
	_infuse_label.text = "Kiếm: " + element_name
	var col := _witch.infusion.get_color()
	_infuse_label.add_theme_color_override("font_color", col)
	_infuse_bar.color = col
	_infuse_bar.size.x = 78.0


func _on_infusion_tick_hud(time_left: float, max_time: float) -> void:
	_infuse_bar.size.x = 78.0 * clampf(time_left / maxf(max_time, 0.01), 0.0, 1.0)


func _on_infusion_ended_hud() -> void:
	_infuse_label.text = "Kiếm: Arcane"
	_infuse_label.add_theme_color_override("font_color", Color("#64DFDF"))
	_infuse_bar.size.x = 0.0


func _update_loot_hud(_item_id: String, _count: int) -> void:
	_loot_label.text = "Tươi:%d  Lửa:%d  Lạnh:%d  Sét:%d | P:%d" % [
		int(GameState.inventory["mushroom_fresh"]),
		int(GameState.inventory["mushroom_roasted"]),
		int(GameState.inventory["mushroom_chilled"]),
		int(GameState.inventory["mushroom_lightning"]),
		GameState.parry_count,
	]


func _update_skill_slot(skill_id: String, time_left: float, max_cd: float) -> void:
	if not _skill_slots.has(skill_id):
		return
	var slot: Dictionary = _skill_slots[skill_id]
	var ov: ColorRect = slot["overlay"]
	var lbl: Label = slot["cd_lbl"]
	var icon_rect: TextureRect = slot["icon"]
	if time_left > 0.01:
		var ratio := clampf(time_left / maxf(max_cd, 0.01), 0.0, 1.0)
		ov.size.y = float(slot["h"]) * ratio
		lbl.text = "%.1f" % time_left
		icon_rect.modulate = Color(0.62, 0.62, 0.72, 1.0)
	else:
		ov.size.y = 0.0
		lbl.text = ""
		icon_rect.modulate = Color.WHITE
