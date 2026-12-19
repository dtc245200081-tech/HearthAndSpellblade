class_name BlackCat
extends Node2D
## Starry Black Cat Spirit Companion — Front & Side Views (2.5D Y-sorted!)

enum State { FOLLOW_FLOAT, INFUSE_BLADE, CAST_DETONATE, TIRED_SHOULDER }

var state: int = State.FOLLOW_FLOAT
var target_player: WitchPlayer
var _time: float = 0.0
var _state_timer: float = 0.0
var _side_sprite: Sprite2D
var _side_em: Sprite2D
var _front_sprite: Sprite2D
var _front_em: Sprite2D
var _eye_light: PointLight2D
var _anim_timer: float = 0.0
var _beam_targets: Array[Vector2] = []
var _beam_color: Color = Color("#FFE066")
var _beam_alpha: float = 0.0


func _ready() -> void:
	# Contact shadow
	var shadow := Polygon2D.new()
	var spts := PackedVector2Array()
	for i in range(12):
		var a := TAU * i / 12.0
		spts.append(Vector2(cos(a) * 11.0, sin(a) * 3.2))
	shadow.polygon = spts
	shadow.color = Color(0.04, 0.04, 0.08, 0.35)
	shadow.position = Vector2(0, 1)
	add_child(shadow)

	# Side walking cat
	_side_sprite = Sprite2D.new()
	_side_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/black_cat/cat_walk_diffuse.png",
		"res://assets/sprites/black_cat/cat_walk_normal.png"
	)
	_side_sprite.hframes = 4
	_side_sprite.centered = false
	_side_sprite.offset = Vector2(-24, -38)
	add_child(_side_sprite)

	_side_em = Sprite2D.new()
	_side_em.texture = load("res://assets/sprites/black_cat/cat_walk_emission.png")
	_side_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_side_em.hframes = 4
	_side_em.centered = false
	_side_em.offset = Vector2(-24, -38)
	_side_em.material = SpriteHelper.make_emission_material(1.75, Color("#FFE066"), 0.0, 3.0, 0.14)
	add_child(_side_em)

	# Front-facing starry cat (used when player stands / faces front!)
	_front_sprite = Sprite2D.new()
	_front_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/black_cat/cat_front_diffuse.png",
		"res://assets/sprites/black_cat/cat_front_normal.png"
	)
	_front_sprite.hframes = 2
	_front_sprite.centered = false
	_front_sprite.offset = Vector2(-24, -38)
	add_child(_front_sprite)

	_front_em = Sprite2D.new()
	_front_em.texture = load("res://assets/sprites/black_cat/cat_front_emission.png")
	_front_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_front_em.hframes = 2
	_front_em.centered = false
	_front_em.offset = Vector2(-24, -38)
	_front_em.material = SpriteHelper.make_emission_material(1.75, Color("#FFE066"), 0.0, 3.0, 0.14)
	add_child(_front_em)

	_eye_light = PointLight2D.new()
	_eye_light.texture = load("res://assets/sprites/environment/light_radial.png")
	_eye_light.color = Color("#FFE066")
	_eye_light.energy = 0.72
	_eye_light.texture_scale = 0.45
	_eye_light.position = Vector2(2, -22)
	add_child(_eye_light)

	_set_front_view(true)

	EventBus.blade_infused.connect(_on_blade_infused)
	EventBus.cat_detonate_requested.connect(_on_detonate_requested)


func _set_front_view(use_front: bool, dir_x: float = 1.0) -> void:
	_front_sprite.visible = use_front
	_front_em.visible = use_front
	_side_sprite.visible = not use_front
	_side_em.visible = not use_front
	if not use_front:
		_side_sprite.flip_h = dir_x < 0
		_side_em.flip_h = dir_x < 0
		_eye_light.position.x = 4.0 * signf(dir_x)
	else:
		_eye_light.position.x = 0.0


func _process(delta: float) -> void:
	_time += delta
	_state_timer += delta
	_anim_timer += delta
	if _anim_timer >= 0.16:
		_anim_timer = 0.0
		_side_sprite.frame = (_side_sprite.frame + 1) % 4
		_side_em.frame = _side_sprite.frame
		_front_sprite.frame = (_front_sprite.frame + 1) % 2
		_front_em.frame = _front_sprite.frame

	if _beam_alpha > 0.0:
		_beam_alpha = maxf(_beam_alpha - delta * 3.2, 0.0)
		queue_redraw()

	if target_player == null:
		return

	if state == State.FOLLOW_FLOAT and GameState.cat_mana <= 1.0:
		state = State.TIRED_SHOULDER
	elif state == State.TIRED_SHOULDER and GameState.cat_mana >= 12.0:
		state = State.FOLLOW_FLOAT

	match state:
		State.FOLLOW_FLOAT:
			scale = scale.lerp(Vector2.ONE, 6.0 * delta)
			var offset := Vector2(36.0, 6.0 + sin(_time * 2.4) * 3.0)
			if target_player.facing_view == WitchPlayer.FacingView.RIGHT:
				offset = Vector2(-38.0, -4.0 + sin(_time * 2.6) * 4.0)
			elif target_player.facing_view == WitchPlayer.FacingView.LEFT:
				offset = Vector2(38.0, -4.0 + sin(_time * 2.6) * 4.0)
			elif target_player.facing_view == WitchPlayer.FacingView.BACK:
				offset = Vector2(34.0, 10.0 + sin(_time * 2.4) * 3.0)
			var desired := target_player.global_position + offset
			var dist := global_position.distance_to(desired)
			# Smooth fast catch-up after Star Blink teleport so companion stays tightly synced!
			var follow_rate := 12.0 if dist > 95.0 else 6.2
			global_position = global_position.lerp(desired, follow_rate * delta)
			var move_dx := desired.x - global_position.x
			var use_front := target_player.facing_view in [WitchPlayer.FacingView.FRONT, WitchPlayer.FacingView.BACK] and absf(move_dx) < 18.0
			var dir_x := move_dx if absf(move_dx) >= 8.0 else target_player.facing
			_set_front_view(use_front, dir_x)
		State.INFUSE_BLADE:
			scale = Vector2.ONE
			var angle := _state_timer * 18.0
			var orbit := target_player.aim_dir * 20.0 + Vector2(cos(angle) * 20.0, -32.0 + sin(angle) * 14.0)
			global_position = global_position.lerp(target_player.global_position + orbit, 16.0 * delta)
			_set_front_view(false, cos(angle))
			if _state_timer >= 0.35:
				state = State.FOLLOW_FLOAT
		State.CAST_DETONATE:
			var hover := Vector2(-20.0 * target_player.facing, -60.0)
			global_position = global_position.lerp(target_player.global_position + hover, 10.0 * delta)
			_set_front_view(true)
			if _state_timer >= 0.30:
				state = State.FOLLOW_FLOAT
		State.TIRED_SHOULDER:
			scale = scale.lerp(Vector2(0.75, 0.75), 6.0 * delta)
			var perch := Vector2(-14.0 * target_player.facing, -58.0)
			global_position = global_position.lerp(target_player.global_position + perch, 8.0 * delta)
			_set_front_view(true)


func _on_blade_infused(element_name: String, _duration: float) -> void:
	state = State.INFUSE_BLADE
	_state_timer = 0.0
	var col := Color("#FFE066")
	match element_name:
		"FIRE":
			col = Color("#FF7B29")
		"ICE":
			col = Color("#63D2FF")
		"LIGHTNING":
			col = Color("#B975FF")
	_eye_light.color = col
	_eye_light.energy = 1.2


func _on_detonate_requested(_element_name: String) -> void:
	var enemies := get_tree().get_nodes_in_group("enemies")
	var marked_enemies: Array = []
	for e in enemies:
		if is_instance_valid(e) and e.has_method("get_mark_stacks") and e.get_mark_stacks() > 0:
			marked_enemies.append(e)

	if marked_enemies.is_empty():
		EventBus.status_banner.emit("Chưa có quái bị gắn Ấn Cổ Ngữ (chém Combo 3 / Skill / Tráng kiếm trước)!", Color("#C7B8FF"))
		return

	if not GameState.spend_cat_mana(10.0):
		EventBus.status_banner.emit("Cần 10 Linh lực Mèo để Nổ Ấn! (Parry hồi +25)", Color("#FFE066"))
		return

	_beam_targets.clear()
	for e in marked_enemies:
		_beam_targets.append(e.global_position + Vector2(0, -24))
		e.detonate_marks()

	state = State.CAST_DETONATE
	_state_timer = 0.0
	_beam_color = target_player.infusion.get_color() if target_player else Color("#FFE066")
	_beam_alpha = 1.0
	AudioManager.play("detonate", -1.5)
	EventBus.hitstop_requested.emit(0.05)
	EventBus.screen_shake_requested.emit(4.5, 0.14)
	queue_redraw()


func _draw() -> void:
	if _beam_alpha <= 0.02:
		return
	var col := Color(_beam_color.r * 1.8, _beam_color.g * 1.8, _beam_color.b * 1.8, _beam_alpha)
	for tgt in _beam_targets:
		var local_tgt := to_local(tgt)
		draw_line(Vector2(0, -20), local_tgt, col, 4.0)
		draw_line(Vector2(0, -20), local_tgt, Color(1.6, 1.6, 1.7, _beam_alpha), 1.5)
		draw_circle(local_tgt, 16.0 * (1.2 - _beam_alpha * 0.4), Color(col.r, col.g, col.b, _beam_alpha * 0.6))
