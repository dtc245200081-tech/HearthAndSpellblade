class_name BlackCat
extends Node2D
## Starry Black Cat Spirit Companion (2.5D Y-sorted!)
## Features:
## - Velocity-synced Walk (4f) vs Adorable Idle (9f paw-lick / yawn / big stretch!)
## - Elemental Cast animations (Fire / Ice / Lightning) & Elemental Mark Detonation VFX
## - Auto-fetch nearby LootDrops, Ultimate Synergy Orbit, and Light Star-Bolt Assist
## - Tired Shoulder Jump & Sleep (Zzz + purple hearts) when Cat Mana < 15, doubling mana regen!

enum State {
	FOLLOW,
	FETCH_LOOT,
	INFUSE_BLADE,
	CAST_DETONATE,
	ULT_ORBIT,
	TIRED_SHOULDER,
}

const BOUNDS_MIN := Vector2(36.0, 134.0)
const BOUNDS_MAX := Vector2(604.0, 330.0)
const DETONATE_CD := 2.5
const TIRED_ENTER_MANA := 15.0
const TIRED_EXIT_MANA := 32.0
const ASSIST_INTERVAL := 3.8

var state: int = State.FOLLOW
var target_player: WitchPlayer

var _time: float = 0.0
var _state_timer: float = 0.0
var _walk_timer: float = 0.0
var _idle_timer: float = 0.0
var _idle_anim_elapsed: float = 0.0
var _idle_playing: bool = false
var _detonate_cd: float = 0.0
var _assist_timer: float = 1.6
var _facing: float = 1.0
var _lift_y: float = 0.0
var _cast_element: int = GameState.Element.NONE
var _loot_target: Node2D = null
var _last_marked_count: int = -1

# Shoulder jump sub-state: 0=prep, 1=leap_arc, 2=land_sigh, 3=sleep_loop
var _shoulder_phase: int = 0
var _shoulder_phase_t: float = 0.0
var _jump_start_pos: Vector2 = Vector2.ZERO

# Visual nodes
var _shadow: Polygon2D
var _visual_root: Node2D
var _walk_sprite: Sprite2D
var _walk_em: Sprite2D
var _walk_front_sprite: Sprite2D
var _walk_front_em: Sprite2D
var _walk_back_sprite: Sprite2D
var _walk_back_em: Sprite2D
var _front_sprite: Sprite2D
var _front_em: Sprite2D
var _idle_sprite: Sprite2D
var _idle_em: Sprite2D
var _cast_fire_sprite: Sprite2D
var _cast_fire_em: Sprite2D
var _cast_ice_sprite: Sprite2D
var _cast_ice_em: Sprite2D
var _cast_lt_sprite: Sprite2D
var _cast_lt_em: Sprite2D
var _shoulder_sprite: Sprite2D
var _shoulder_em: Sprite2D
var _eye_light: PointLight2D

# VFX draw buffers (beams, chain lightning, fire rings, star-bolt assist!)
var _beam_targets: Array[Vector2] = []
var _chain_segments: Array[Dictionary] = []
var _fire_rings: Array[Vector2] = []
var _beam_color: Color = Color("#FFE066")
var _beam_alpha: float = 0.0
var _star_bolts: Array[Dictionary] = []
var _fx_layer: Node2D


func _ready() -> void:
	_build_visuals()

	EventBus.blade_infused.connect(_on_blade_infused)
	EventBus.blade_infusion_ended.connect(_on_blade_infusion_ended)
	EventBus.cat_detonate_requested.connect(_on_detonate_requested)


func _build_visuals() -> void:
	# Grounded contact shadow (stays on meadow even when cat hops/orbits; hides when perched on shoulder!)
	_shadow = Polygon2D.new()
	var spts := PackedVector2Array()
	for i in range(12):
		var a := TAU * float(i) / 12.0
		spts.append(Vector2(cos(a) * 11.0, sin(a) * 3.2))
	_shadow.polygon = spts
	_shadow.color = Color(0.04, 0.04, 0.08, 0.36)
	_shadow.position = Vector2(0, 1)
	add_child(_shadow)

	# Visual root separates vertical float/hop (_lift_y) from grounded shadow!
	_visual_root = Node2D.new()
	add_child(_visual_root)

	var starry_em := SpriteHelper.make_emission_material(1.65, Color("#FFE066"), 0.0, 3.0, 0.14)
	var fire_em := SpriteHelper.make_emission_material(2.0, Color("#FF8A38"), 0.0, 6.0, 0.14)
	var ice_em := SpriteHelper.make_emission_material(1.95, Color("#7CE4FF"), 0.0, 5.0, 0.14)
	var lt_em := SpriteHelper.make_emission_material(2.05, Color("#C48AFF"), 0.0, 8.0, 0.16)

	# 1. Side Walk (4 frames, 48x40, foot=38) + True Front & Back Walk (8 frames each, 48x40, foot=38!)
	_walk_sprite = _make_cat_sprite("cat_walk", 4, Vector2(-24, -38))
	_walk_em = _make_cat_em("cat_walk", 4, Vector2(-24, -38), starry_em)

	_walk_front_sprite = _make_cat_sprite("cat_walk_front", 8, Vector2(-24, -38))
	_walk_front_em = _make_cat_em("cat_walk_front", 8, Vector2(-24, -38), starry_em)

	_walk_back_sprite = _make_cat_sprite("cat_walk_back", 8, Vector2(-24, -38))
	_walk_back_em = _make_cat_em("cat_walk_back", 8, Vector2(-24, -38), starry_em)

	# 2. Classic Front Sitting (2 frames, 48x40, foot=38)
	_front_sprite = _make_cat_sprite("cat_front", 2, Vector2(-24, -38))
	_front_em = _make_cat_em("cat_front", 2, Vector2(-24, -38), starry_em)

	# 3. Expressive Idle (9 frames: stand -> paw-lick -> yawn -> big stretch!, 64x48, foot=44)
	_idle_sprite = _make_cat_sprite("cat_idle", 9, Vector2(-32, -44))
	_idle_em = _make_cat_em("cat_idle", 9, Vector2(-32, -44), starry_em)

	# 4. Elemental Cast Sheets (96x56, foot=48)
	_cast_fire_sprite = _make_cat_sprite("cat_cast_fire", 5, Vector2(-48, -48))
	_cast_fire_em = _make_cat_em("cat_cast_fire", 5, Vector2(-48, -48), fire_em)

	_cast_ice_sprite = _make_cat_sprite("cat_cast_ice", 4, Vector2(-48, -48))
	_cast_ice_em = _make_cat_em("cat_cast_ice", 4, Vector2(-48, -48), ice_em)

	_cast_lt_sprite = _make_cat_sprite("cat_cast_lightning", 4, Vector2(-48, -48))
	_cast_lt_em = _make_cat_em("cat_cast_lightning", 4, Vector2(-48, -48), lt_em)

	# 5. Shoulder Jump & Sleep Zzz + Hearts (9 frames, 64x56, foot=48, human shoulder removed!)
	_shoulder_sprite = _make_cat_sprite("cat_shoulder", 9, Vector2(-32, -48))
	_shoulder_em = _make_cat_em("cat_shoulder", 9, Vector2(-32, -48), starry_em)

	_eye_light = PointLight2D.new()
	_eye_light.texture = load("res://assets/sprites/environment/light_radial.png")
	_eye_light.color = Color("#FFE066")
	_eye_light.energy = 0.72
	_eye_light.texture_scale = 0.48
	_eye_light.position = Vector2(2, -20)
	_visual_root.add_child(_eye_light)

	_fx_layer = Node2D.new()
	_fx_layer.z_index = 6
	var fx_mat := CanvasItemMaterial.new()
	fx_mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	fx_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_fx_layer.material = fx_mat
	_fx_layer.draw.connect(_draw_cat_fx)
	add_child(_fx_layer)

	_show_sprite(_idle_sprite, _idle_em, 0, false)


func _make_cat_sprite(prefix: String, frames: int, off: Vector2) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/black_cat/%s_diffuse.png" % prefix,
		"res://assets/sprites/black_cat/%s_normal.png" % prefix
	)
	s.hframes = frames
	s.centered = false
	s.offset = off
	s.visible = false
	_visual_root.add_child(s)
	return s


func _make_cat_em(prefix: String, frames: int, off: Vector2, mat: ShaderMaterial) -> Sprite2D:
	var e := Sprite2D.new()
	e.texture = load("res://assets/sprites/black_cat/%s_emission.png" % prefix)
	e.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	e.hframes = frames
	e.centered = false
	e.offset = off
	e.material = mat
	e.visible = false
	_visual_root.add_child(e)
	return e


func _hide_all_sprites() -> void:
	for s in [
		_walk_sprite, _walk_em,
		_walk_front_sprite, _walk_front_em,
		_walk_back_sprite, _walk_back_em,
		_front_sprite, _front_em,
		_idle_sprite, _idle_em,
		_cast_fire_sprite, _cast_fire_em,
		_cast_ice_sprite, _cast_ice_em,
		_cast_lt_sprite, _cast_lt_em,
		_shoulder_sprite, _shoulder_em,
	]:
		s.visible = false


func _show_directional_walk(move_vec: Vector2, speed: float, delta: float) -> void:
	_walk_timer += delta * clampf(speed / 75.0, 0.65, 1.55)
	if absf(move_vec.x) > 2.0:
		_facing = 1.0 if move_vec.x > 0.0 else -1.0
	if absf(move_vec.y) > absf(move_vec.x) * 1.05:
		var f8 := int(_walk_timer * 10.5) % 8
		if move_vec.y > 0.0:
			_show_sprite(_walk_front_sprite, _walk_front_em, f8, false)
			_eye_light.position.x = 0.0
		else:
			_show_sprite(_walk_back_sprite, _walk_back_em, f8, false)
			_eye_light.position.x = 0.0
	else:
		var f4 := int(_walk_timer * 8.5) % 4
		_show_sprite(_walk_sprite, _walk_em, f4, _facing < 0.0)


func _show_sprite(spr: Sprite2D, em: Sprite2D, frame_idx: int, flip_left: bool) -> void:
	_hide_all_sprites()
	spr.visible = true
	em.visible = true
	spr.frame = clampi(frame_idx, 0, spr.hframes - 1)
	em.frame = spr.frame
	spr.flip_h = flip_left
	em.flip_h = flip_left
	_eye_light.position.x = -4.0 if flip_left else 4.0


func _process(delta: float) -> void:
	_time += delta
	_state_timer += delta

	# Tick detonation cooldown & emit HUD update
	_detonate_cd = maxf(_detonate_cd - delta, 0.0)
	EventBus.skill_cooldown_updated.emit("f", _detonate_cd, DETONATE_CD)
	_broadcast_marked_enemy_count()

	# Update beams & star-bolt assist projectiles
	if _beam_alpha > 0.0:
		_beam_alpha = maxf(_beam_alpha - delta * 2.6, 0.0)
	_update_star_bolts(delta)
	if _beam_alpha > 0.0 or not _star_bolts.is_empty():
		_fx_layer.queue_redraw()
	elif _beam_targets.size() > 0:
		_beam_targets.clear()
		_chain_segments.clear()
		_fire_rings.clear()
		_fx_layer.queue_redraw()

	if target_player == null:
		return

	# Synchronize Ultimate Orbit whenever witch casts Thiên Hà Diệt Thế!
	if target_player.state == WitchPlayer.State.SKILL_ULT and state != State.ULT_ORBIT:
		state = State.ULT_ORBIT
		_state_timer = 0.0
		_shoulder_phase = 0

	# If witch is defeated, hop down beside her instead of floating in mid-air above her lying body!
	if target_player.is_defeated() and state == State.TIRED_SHOULDER:
		state = State.FOLLOW
		_lift_y = 0.0
		_visual_root.scale = Vector2.ONE
		z_index = 0

	# Enter Tired Shoulder Sleep naturally when Cat Mana drops below 15!
	if not target_player.is_defeated() and state in [State.FOLLOW, State.FETCH_LOOT] and GameState.cat_mana < TIRED_ENTER_MANA:
		_enter_tired_shoulder()
	elif state == State.TIRED_SHOULDER and GameState.cat_mana >= TIRED_EXIT_MANA:
		_exit_tired_shoulder()

	match state:
		State.FOLLOW:
			_handle_follow(delta)
		State.FETCH_LOOT:
			_handle_fetch_loot(delta)
		State.INFUSE_BLADE:
			_handle_infuse_blade(delta)
		State.CAST_DETONATE:
			_handle_cast_detonate(delta)
		State.ULT_ORBIT:
			_handle_ult_orbit(delta)
		State.TIRED_SHOULDER:
			_handle_tired_shoulder(delta)

	# Keep cat cleanly inside meadow bounds except while perched snugly on witch's shoulder
	if state != State.TIRED_SHOULDER:
		global_position.x = clampf(global_position.x, BOUNDS_MIN.x, BOUNDS_MAX.x)
		global_position.y = clampf(global_position.y, BOUNDS_MIN.y, BOUNDS_MAX.y)
		z_index = 0
		_shadow.visible = true
		var lift_ratio := clampf(-_lift_y / 32.0, 0.0, 1.0)
		var sc := lerpf(1.0, 0.55, lift_ratio)
		_shadow.scale = Vector2(sc, sc)
		_shadow.color.a = lerpf(0.36, 0.16, lift_ratio)
	else:
		_shadow.visible = (_shoulder_phase <= 1)

	_visual_root.position.y = _lift_y


func _handle_follow(delta: float) -> void:
	_visual_root.scale = _visual_root.scale.lerp(Vector2.ONE, 8.0 * delta)
	_lift_y = lerpf(_lift_y, 0.0, 10.0 * delta)

	# Check for nearby LootDrops to fetch automatically!
	var loot := _find_nearest_loot(165.0)
	if loot != null:
		_loot_target = loot
		state = State.FETCH_LOOT
		_state_timer = 0.0
		return

	# Compute natural side-companion position behind/beside witch
	var offset := Vector2(36.0, 6.0)
	if target_player.facing_view == WitchPlayer.FacingView.RIGHT:
		offset = Vector2(-38.0, -2.0)
	elif target_player.facing_view == WitchPlayer.FacingView.LEFT:
		offset = Vector2(38.0, -2.0)
	elif target_player.facing_view == WitchPlayer.FacingView.BACK:
		offset = Vector2(34.0, 10.0)

	var desired := target_player.global_position + offset
	desired.x = clampf(desired.x, BOUNDS_MIN.x, BOUNDS_MAX.x)
	desired.y = clampf(desired.y, BOUNDS_MIN.y, BOUNDS_MAX.y)

	var prev_pos := global_position
	var dist := global_position.distance_to(desired)
	# Fast responsive catch-up right after Star Blink teleport!
	var follow_rate := 12.5 if dist > 95.0 else 6.4
	if dist > 4.0:
		global_position = global_position.lerp(desired, follow_rate * delta)

	var move_delta := desired - prev_pos
	var speed := prev_pos.distance_to(global_position) / maxf(delta, 0.001)

	if speed > 14.0:
		# Actually moving -> true 4-directional walk (Front 8f / Back 8f / Side 4f)!
		_idle_playing = false
		_idle_timer = 0.0
		_show_directional_walk(move_delta, speed, delta)
	else:
		# Standing still -> play expressive 9-frame idle (stand -> paw-lick -> yawn -> big stretch)!
		if absf(target_player.facing) > 0.1:
			_facing = target_player.facing
		_idle_timer += delta
		if not _idle_playing:
			var bob := sin(_time * 3.6) * 0.6
			_lift_y = bob
			_show_sprite(_idle_sprite, _idle_em, 0, _facing < 0.0)
			if _idle_timer >= 2.1:
				_idle_playing = true
				_idle_anim_elapsed = 0.0
		else:
			_lift_y = 0.0
			_idle_anim_elapsed += delta
			var f_idx := int(_idle_anim_elapsed * 5.2)
			if f_idx >= 9:
				_idle_playing = false
				_idle_timer = 0.0
				_show_sprite(_idle_sprite, _idle_em, 0, _facing < 0.0)
			else:
				_show_sprite(_idle_sprite, _idle_em, f_idx, _facing < 0.0)

	# Light Star-Bolt Combat Assist (fires opening mark onto nearby enemy every ~3.8s!)
	_assist_timer -= delta
	if _assist_timer <= 0.0 and GameState.cat_mana >= 25.0:
		var enemy := _find_assist_target(180.0)
		if enemy != null:
			_assist_timer = ASSIST_INTERVAL
			_fire_star_bolt(enemy)
		else:
			_assist_timer = 0.6


func _handle_fetch_loot(delta: float) -> void:
	_visual_root.scale = _visual_root.scale.lerp(Vector2.ONE, 8.0 * delta)
	if _loot_target == null or not is_instance_valid(_loot_target) or not _loot_target.has_method("is_ready_for_pickup") or not _loot_target.is_ready_for_pickup():
		_loot_target = null
		state = State.FOLLOW
		return

	var tgt_pos := _loot_target.global_position
	var to_loot := tgt_pos - global_position
	var dist := to_loot.length()
	if absf(to_loot.x) > 2.0:
		_facing = 1.0 if to_loot.x > 0.0 else -1.0

	global_position = global_position.move_toward(tgt_pos, 148.0 * delta)
	_lift_y = -absf(sin(_time * 12.0)) * 3.5
	_show_directional_walk(to_loot, 130.0, delta)

	if dist <= 16.0:
		_loot_target.collect_by_cat()
		_loot_target = null
		_lift_y = 0.0
		state = State.FOLLOW


func _handle_infuse_blade(delta: float) -> void:
	_visual_root.scale = Vector2.ONE
	var angle := _state_timer * 15.0
	var orbit := target_player.aim_dir * 18.0 + Vector2(cos(angle) * 24.0, sin(angle) * 10.0)
	global_position = global_position.lerp(target_player.global_position + orbit, 15.0 * delta)
	_lift_y = -14.0 - sin(_state_timer * 9.0) * 4.0
	_facing = 1.0 if cos(angle) >= 0.0 else -1.0
	_show_cast_frame(_cast_element, clampf(_state_timer / 0.45, 0.0, 1.0), _facing < 0.0)
	if _state_timer >= 0.45:
		state = State.FOLLOW


func _handle_cast_detonate(delta: float) -> void:
	_visual_root.scale = Vector2.ONE
	var hover := Vector2(-24.0 * target_player.facing, -4.0)
	global_position = global_position.lerp(target_player.global_position + hover, 9.0 * delta)
	_lift_y = lerpf(_lift_y, -18.0, 10.0 * delta)
	var prog := clampf(_state_timer / 0.50, 0.0, 1.0)
	_show_cast_frame(_cast_element, prog, _facing < 0.0)
	if _state_timer >= 0.50:
		state = State.FOLLOW


func _handle_ult_orbit(delta: float) -> void:
	_visual_root.scale = Vector2.ONE
	var angle := _state_timer * 7.5
	var orbit := Vector2(cos(angle) * 34.0, sin(angle) * 14.0)
	global_position = global_position.lerp(target_player.global_position + orbit, 14.0 * delta)
	_lift_y = target_player._lift_y - 16.0 + sin(_state_timer * 10.0) * 4.0
	_facing = 1.0 if -sin(angle) >= 0.0 else -1.0
	var elem := target_player.infusion.current_element
	_show_cast_frame(elem, fmod(_state_timer * 2.2, 1.0), _facing < 0.0)
	_eye_light.energy = 1.55 + 0.35 * sin(_state_timer * 18.0)

	if target_player.state != WitchPlayer.State.SKILL_ULT and _state_timer >= 0.35:
		_eye_light.energy = 1.15 if elem != GameState.Element.NONE else 0.72
		state = State.FOLLOW


func _enter_tired_shoulder() -> void:
	state = State.TIRED_SHOULDER
	_state_timer = 0.0
	_shoulder_phase = 0
	_shoulder_phase_t = 0.0
	_jump_start_pos = global_position
	_loot_target = null
	EventBus.status_banner.emit("Mèo cạn Linh lực — nhảy lên vai ngủ hồi x2 tốc độ!", Color("#D4B8FF"))


func _exit_tired_shoulder() -> void:
	state = State.FOLLOW
	_state_timer = 0.0
	_lift_y = -12.0
	_visual_root.scale = Vector2.ONE
	z_index = 0
	global_position = target_player.global_position + Vector2(-28.0 * target_player.facing, 4.0)
	EventBus.status_banner.emit("Mèo đã nạp đầy Linh lực và sẵn sàng!", Color("#FFE066"))


func _handle_tired_shoulder(delta: float) -> void:
	# Sleeping on the witch's shoulder doubles Cat Mana regeneration (+5.0/s extra)!
	GameState.add_cat_mana(5.0 * delta)
	_shoulder_phase_t += delta

	# Exact shoulder perch matching our WitchPlayer's 74px stature (keeps face & eyes 100% clear!)
	var face := target_player.facing
	var shoulder_anchor := target_player.global_position + Vector2(-16.0 * face, -26.0 + target_player._lift_y)
	var flip_left := face < 0.0

	if _shoulder_phase == 0:
		# Phase 0: Alert jump prep (frame 0) on ground
		_lift_y = 0.0
		_visual_root.scale = Vector2.ONE
		z_index = 0
		_show_sprite(_shoulder_sprite, _shoulder_em, 0, flip_left)
		if _shoulder_phase_t >= 0.22:
			_shoulder_phase = 1
			_shoulder_phase_t = 0.0
			_jump_start_pos = global_position
			AudioManager.play("dash", -9.0, 0.22)
	elif _shoulder_phase == 1:
		# Phase 1: Parabolic mid-air leap (frame 1) smoothly up onto witch's shoulder!
		var t := clampf(_shoulder_phase_t / 0.34, 0.0, 1.0)
		var ease_t := 1.0 - pow(1.0 - t, 2.0)
		global_position = _jump_start_pos.lerp(shoulder_anchor, ease_t)
		_lift_y = -sin(t * PI) * 20.0
		_visual_root.scale = Vector2.ONE.lerp(Vector2(0.68, 0.68), ease_t)
		z_index = 2
		_show_sprite(_shoulder_sprite, _shoulder_em, 1, flip_left)
		if t >= 1.0:
			_shoulder_phase = 2
			_shoulder_phase_t = 0.0
	elif _shoulder_phase == 2:
		# Phase 2: Land paws (f2) -> tired sigh (f3) -> curl up (f4)
		global_position = shoulder_anchor
		_lift_y = 0.0
		_visual_root.scale = Vector2(0.68, 0.68)
		z_index = 2
		var f := 2 if _shoulder_phase_t < 0.22 else (3 if _shoulder_phase_t < 0.56 else 4)
		_show_sprite(_shoulder_sprite, _shoulder_em, f, flip_left)
		if _shoulder_phase_t >= 0.82:
			_shoulder_phase = 3
			_shoulder_phase_t = 0.0
	else:
		# Phase 3: Cozy sleeping loop (frames 5..8 with Zzz & floating purple hearts!)
		global_position = shoulder_anchor
		_lift_y = sin(_time * 2.8) * 0.7
		_visual_root.scale = Vector2(0.68, 0.68)
		z_index = 2
		var sleep_frames := [5, 6, 7, 8, 7, 6]
		var sf: int = sleep_frames[int(_shoulder_phase_t * 3.0) % sleep_frames.size()]
		_show_sprite(_shoulder_sprite, _shoulder_em, sf, flip_left)


func _show_cast_frame(element: int, prog: float, flip_left: bool) -> void:
	match element:
		GameState.Element.FIRE:
			var f := clampi(int(prog * 5.0), 0, 4)
			_show_sprite(_cast_fire_sprite, _cast_fire_em, f, flip_left)
		GameState.Element.ICE:
			var f := clampi(int(prog * 4.0), 0, 3)
			_show_sprite(_cast_ice_sprite, _cast_ice_em, f, flip_left)
		GameState.Element.LIGHTNING:
			var f := clampi(int(prog * 4.0), 0, 3)
			_show_sprite(_cast_lt_sprite, _cast_lt_em, f, flip_left)
		_:
			# Arcane cast uses glowing starlight lightning/fire pose tinted gold-violet
			var f := clampi(int(prog * 4.0), 0, 3)
			_show_sprite(_cast_ice_sprite, _cast_ice_em, f, flip_left)


func _find_nearest_loot(max_dist: float) -> Node2D:
	var best: Node2D = null
	var best_d := max_dist
	for node in get_tree().get_nodes_in_group("loot"):
		if not is_instance_valid(node) or not node.has_method("is_ready_for_pickup"):
			continue
		if not node.is_ready_for_pickup():
			continue
		var n2 := node as Node2D
		if n2 == null:
			continue
		var d := target_player.global_position.distance_to(n2.global_position)
		if d < best_d:
			best_d = d
			best = n2
	return best


func _find_assist_target(max_dist: float) -> Node2D:
	var best: Node2D = null
	var best_d := max_dist
	for node in get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(node) or not node.has_method("take_hit"):
			continue
		var e := node as Node2D
		if e == null:
			continue
		var d := global_position.distance_to(e.global_position)
		if d < best_d:
			best_d = d
			best = e
	return best


func _fire_star_bolt(enemy: Node2D) -> void:
	var start := global_position + Vector2(0.0, -18.0 + _lift_y)
	var col := target_player.infusion.get_color() if target_player else Color("#FFE066")
	var el := target_player.infusion.current_element if target_player else GameState.Element.NONE
	if absf(enemy.global_position.x - global_position.x) > 4.0:
		_facing = 1.0 if enemy.global_position.x >= global_position.x else -1.0
	_star_bolts.append({
		"pos": start,
		"target": enemy,
		"color": col if el != GameState.Element.NONE else Color("#FFE066"),
		"element": el,
		"age": 0.0,
	})


func _update_star_bolts(delta: float) -> void:
	var i := _star_bolts.size() - 1
	while i >= 0:
		var b: Dictionary = _star_bolts[i]
		b["age"] = float(b["age"]) + delta
		var tgt: Node = b["target"]
		if not is_instance_valid(tgt) or float(b["age"]) > 1.2:
			_star_bolts.remove_at(i)
			i -= 1
			continue
		var tgt_n := tgt as Node2D
		var goal := tgt_n.global_position + Vector2(0.0, -18.0)
		var pos: Vector2 = b["pos"]
		pos = pos.move_toward(goal, 265.0 * delta)
		b["pos"] = pos
		if pos.distance_to(goal) <= 12.0:
			var el: int = int(b["element"])
			tgt_n.take_hit(7.0, el, Vector2.ZERO, true)
			_star_bolts.remove_at(i)
		i -= 1


func _broadcast_marked_enemy_count() -> void:
	var count := 0
	for e in get_tree().get_nodes_in_group("enemies"):
		if is_instance_valid(e) and e.has_method("get_mark_stacks") and e.get_mark_stacks() > 0:
			count += 1
	if count != _last_marked_count:
		_last_marked_count = count
		EventBus.cat_marks_available.emit(count)


func _on_blade_infused(element_name: String, _duration: float) -> void:
	if state == State.TIRED_SHOULDER:
		return
	state = State.INFUSE_BLADE
	_state_timer = 0.0
	var col := Color("#FFE066")
	_cast_element = GameState.Element.NONE
	match element_name:
		"FIRE":
			col = Color("#FF7B29")
			_cast_element = GameState.Element.FIRE
		"ICE":
			col = Color("#63D2FF")
			_cast_element = GameState.Element.ICE
		"LIGHTNING":
			col = Color("#B975FF")
			_cast_element = GameState.Element.LIGHTNING
	_eye_light.color = col
	_eye_light.energy = 1.25


func _on_blade_infusion_ended() -> void:
	_eye_light.color = Color("#FFE066")
	_eye_light.energy = 0.72
	_cast_element = GameState.Element.NONE


func _on_detonate_requested(_element_name: String) -> void:
	if _detonate_cd > 0.0:
		return
	if state == State.TIRED_SHOULDER:
		EventBus.status_banner.emit("Mèo đang ngủ hồi Linh lực trên vai! (Chờ hồi >= 32 hoặc Parry)", Color("#D4B8FF"))
		return

	var enemies := get_tree().get_nodes_in_group("enemies")
	var marked_enemies: Array = []
	for e in enemies:
		if is_instance_valid(e) and e.has_method("get_mark_stacks") and e.get_mark_stacks() > 0:
			marked_enemies.append(e)

	if marked_enemies.is_empty():
		EventBus.status_banner.emit("Chưa có quái bị gắn Ấn Cổ Ngữ (đánh Combo 3 / Skill / Tráng kiếm trước)!", Color("#C7B8FF"))
		return

	if not GameState.spend_cat_mana(10.0):
		EventBus.status_banner.emit("Cần 10 Linh lực Mèo để Nổ Ấn! (Parry hồi +25)", Color("#FFE066"))
		return

	_detonate_cd = DETONATE_CD
	_beam_targets.clear()
	_chain_segments.clear()
	_fire_rings.clear()

	var dominant_el := target_player.infusion.current_element if target_player else GameState.Element.NONE
	var first_pos := Vector2.ZERO
	for e in marked_enemies:
		var info: Dictionary = e.detonate_marks()
		var pos: Vector2 = info["pos"]
		var el: int = int(info["element"])
		if first_pos == Vector2.ZERO:
			first_pos = pos
			dominant_el = el
		_beam_targets.append(pos)
		if el == GameState.Element.FIRE:
			_fire_rings.append(pos)
		var chains: Array = info["chains"]
		for cpos in chains:
			_chain_segments.append({"from": pos, "to": cpos})

	if first_pos != Vector2.ZERO and absf(first_pos.x - global_position.x) > 4.0:
		_facing = 1.0 if first_pos.x >= global_position.x else -1.0

	_cast_element = dominant_el
	state = State.CAST_DETONATE
	_state_timer = 0.0
	_beam_color = GameState.ELEMENT_COLORS.get(dominant_el, Color("#FFE066"))
	if dominant_el == GameState.Element.NONE:
		_beam_color = Color("#FFE066")
	_beam_alpha = 1.0
	AudioManager.play("detonate", -1.5)
	EventBus.hitstop_requested.emit(0.05)
	EventBus.screen_shake_requested.emit(4.5, 0.14)
	_fx_layer.queue_redraw()


func _draw_cat_fx() -> void:
	# 1. Draw homing star-bolt assist projectiles
	for b in _star_bolts:
		var lpos := to_local(b["pos"])
		var col: Color = b["color"]
		var hdr := Color(col.r * 1.7, col.g * 1.7, col.b * 1.9, 0.92)
		_fx_layer.draw_circle(lpos, 4.2, Color(hdr.r, hdr.g, hdr.b, 0.35))
		_fx_layer.draw_circle(lpos, 2.0, Color(1.8, 1.85, 2.0, 0.98))

	if _beam_alpha <= 0.02:
		return

	var col := Color(_beam_color.r * 1.8, _beam_color.g * 1.8, _beam_color.b * 1.8, _beam_alpha)
	var origin := Vector2(0.0, -20.0 + _lift_y)
	for tgt in _beam_targets:
		var local_tgt := to_local(tgt)
		_fx_layer.draw_line(origin, local_tgt, col, 4.0)
		_fx_layer.draw_line(origin, local_tgt, Color(1.65, 1.65, 1.8, _beam_alpha), 1.5)
		_fx_layer.draw_circle(local_tgt, 18.0 * (1.2 - _beam_alpha * 0.4), Color(col.r, col.g, col.b, _beam_alpha * 0.55))

	# 2. Fire AoE explosion rings
	for fp in _fire_rings:
		var lfp := to_local(fp)
		var rad := lerpf(18.0, 62.0, 1.0 - _beam_alpha)
		_fx_layer.draw_arc(lfp, rad, 0.0, TAU, 28, Color(2.0, 0.95, 0.35, _beam_alpha * 0.9), 3.0)

	# 3. Lightning chain arcs between enemies
	for seg in _chain_segments:
		var a := to_local(seg["from"])
		var b := to_local(seg["to"])
		var mid := a.lerp(b, 0.5) + Vector2(randf_range(-10.0, 10.0), randf_range(-10.0, 10.0))
		_fx_layer.draw_line(a, mid, Color(1.5, 1.1, 2.2, _beam_alpha), 2.8)
		_fx_layer.draw_line(mid, b, Color(1.5, 1.1, 2.2, _beam_alpha), 2.8)
		_fx_layer.draw_line(a, mid, Color(1.9, 1.9, 2.2, _beam_alpha), 1.1)
		_fx_layer.draw_line(mid, b, Color(1.9, 1.9, 2.2, _beam_alpha), 1.1)
