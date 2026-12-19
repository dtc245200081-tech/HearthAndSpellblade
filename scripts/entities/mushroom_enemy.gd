class_name MushroomEnemy
extends CharacterBody2D
## Quái Nấm Rừng (Forest Mushroom) — 3/4 Top-Down 8-way Combat Target
## AI FSM: IDLE, CHASE, TELEGRAPH, ATTACK, STUNNED, DEAD

enum State { IDLE, CHASE, TELEGRAPH, ATTACK, STUNNED, DEAD }

const MOVE_SPEED := 52.0
const BOUNDS_MIN := Vector2(36.0, 134.0)
const BOUNDS_MAX := Vector2(604.0, 330.0)

var max_hp: float = 85.0
var hp: float = 85.0
var state: int = State.IDLE
var facing: float = -1.0
var _lunge_dir: Vector2 = Vector2.LEFT
var _state_timer: float = 0.0
var _anim_timer: float = 0.0
var _flash_timer: float = 0.0
var _attack_dealt: bool = false
var _last_hit_element: int = GameState.Element.NONE

var mark_stacks: int = 0
var mark_element: int = GameState.Element.NONE

var _sprite: Sprite2D
var _em: Sprite2D
var _flash_mat: ShaderMaterial
var _overlay: Node2D


func _ready() -> void:
	add_to_group("enemies")
	collision_layer = 4  # Enemies
	collision_mask = 0   # Free 2.5D movement inside meadow bounds

	# Ground contact shadow
	var shadow := Polygon2D.new()
	var spts := PackedVector2Array()
	for i in range(14):
		var a := TAU * i / 14.0
		spts.append(Vector2(cos(a) * 14.0, sin(a) * 4.5))
	shadow.polygon = spts
	shadow.color = Color(0.04, 0.04, 0.08, 0.42)
	shadow.position = Vector2(0, -1)
	add_child(shadow)

	var col := CollisionShape2D.new()
	var circ := CircleShape2D.new()
	circ.radius = 16.0
	col.shape = circ
	col.position = Vector2(0, -14)
	add_child(col)

	_flash_mat = SpriteHelper.make_flash_material()
	_sprite = Sprite2D.new()
	_sprite.texture = SpriteHelper.make_canvas_texture(
		"res://assets/sprites/enemies/mushroom_diffuse.png",
		"res://assets/sprites/enemies/mushroom_normal.png"
	)
	_sprite.hframes = 4
	_sprite.centered = false
	_sprite.offset = Vector2(-24, -44)
	_sprite.material = _flash_mat
	add_child(_sprite)

	_em = Sprite2D.new()
	_em.texture = load("res://assets/sprites/enemies/mushroom_emission.png")
	_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_em.hframes = 4
	_em.centered = false
	_em.offset = Vector2(-24, -44)
	_em.material = SpriteHelper.make_emission_material(1.6, Color.WHITE, 0.0, 2.2, 0.25)
	add_child(_em)

	_overlay = Node2D.new()
	_overlay.draw.connect(_draw_overlay)
	add_child(_overlay)


func _physics_process(delta: float) -> void:
	if state == State.DEAD:
		return

	if _flash_timer > 0.0:
		_flash_timer -= delta
		_flash_mat.set_shader_parameter("flash_amount", clampf(_flash_timer / 0.12, 0.0, 1.0))
	elif state == State.TELEGRAPH:
		var pulse := 0.25 + 0.35 * absf(sin(Time.get_ticks_msec() * 0.03))
		_flash_mat.set_shader_parameter("flash_color", Color(1.0, 0.35, 0.25, 1.0))
		_flash_mat.set_shader_parameter("flash_amount", pulse)
	else:
		_flash_mat.set_shader_parameter("flash_amount", 0.0)

	_state_timer += delta
	var player: WitchPlayer = null
	var players := get_tree().get_nodes_in_group("player")
	if players.size() > 0:
		player = players[0]

	var slow_mult := 0.55 if mark_element == GameState.Element.ICE and mark_stacks > 0 else 1.0

	match state:
		State.IDLE:
			velocity = velocity.move_toward(Vector2.ZERO, 350.0 * delta)
			_anim_step(delta, 0.32, [0, 1])
			if player and global_position.distance_to(player.global_position) < 280.0:
				_set_state(State.CHASE)
		State.CHASE:
			if player == null:
				_set_state(State.IDLE)
			else:
				var to_p := player.global_position - global_position
				if absf(to_p.x) > 4.0:
					facing = 1.0 if to_p.x >= 0 else -1.0
				var dist := to_p.length()
				if dist > 56.0:
					velocity = to_p.normalized() * MOVE_SPEED * slow_mult
					_anim_step(delta, 0.22, [0, 1])
				else:
					_lunge_dir = to_p.normalized() if dist > 1.0 else Vector2.LEFT
					velocity = Vector2.ZERO
					AudioManager.play("enemy_telegraph", -6.0, 0.05)
					_set_state(State.TELEGRAPH)
		State.TELEGRAPH:
			velocity = velocity.move_toward(Vector2.ZERO, 400.0 * delta)
			_sprite.frame = 2
			_em.frame = 2
			if _state_timer >= 0.48:
				_attack_dealt = false
				velocity = _lunge_dir * 168.0 * slow_mult
				_set_state(State.ATTACK)
		State.ATTACK:
			_sprite.frame = 3
			_em.frame = 3
			velocity = velocity.move_toward(Vector2.ZERO, 270.0 * delta)
			if not _attack_dealt and player and global_position.distance_to(player.global_position) < 50.0:
				_attack_dealt = true
				player.receive_enemy_attack(14.0, self)
			if _state_timer >= 0.34:
				_set_state(State.CHASE)
		State.STUNNED:
			velocity = velocity.move_toward(Vector2.ZERO, 320.0 * delta)
			_sprite.frame = 1
			_em.frame = 1
			if _state_timer >= 1.15:
				_set_state(State.CHASE)

	_sprite.flip_h = facing < 0
	_em.flip_h = facing < 0

	move_and_slide()
	global_position.x = clampf(global_position.x, BOUNDS_MIN.x, BOUNDS_MAX.x)
	global_position.y = clampf(global_position.y, BOUNDS_MIN.y, BOUNDS_MAX.y)
	_overlay.queue_redraw()


func _anim_step(delta: float, interval: float, frames: Array) -> void:
	_anim_timer += delta
	var idx := int(_anim_timer / interval) % frames.size()
	_sprite.frame = frames[idx]
	_em.frame = frames[idx]


func _set_state(s: int) -> void:
	state = s
	_state_timer = 0.0


func get_mark_stacks() -> int:
	return mark_stacks


func take_hit(damage: float, element: int, knockback: Vector2, apply_mark: bool = false) -> void:
	if state == State.DEAD:
		return
	hp -= damage
	_last_hit_element = element
	_flash_timer = 0.12
	_flash_mat.set_shader_parameter("flash_color", Color(1.0, 1.0, 1.0, 1.0))
	velocity = knockback
	AudioManager.play("hit_thud", -3.0, 0.08)

	if apply_mark:
		mark_element = element
		mark_stacks = mini(mark_stacks + 1, 5)
		EventBus.enemy_mark_changed.emit(self, mark_stacks, GameState.element_key(mark_element))

	var ft := FloatingText.new()
	var col: Color = GameState.ELEMENT_COLORS.get(element, Color.WHITE)
	ft.setup("%d" % int(damage), col, global_position + Vector2(0, -48), 0.65)
	get_parent().add_child(ft)

	# Spawn 8-frame ornate astral sword hit-impact VFX right on the monster!
	var fx := HitImpactVFX.new()
	var fx_scale := 0.92 if damage >= 25.0 else 0.74
	var fx_flip := knockback.x < 0.0
	var fx_rot := randf_range(-0.22, 0.22)
	fx.setup(global_position + Vector2(0, -22), element, fx_scale, fx_flip, fx_rot)
	get_parent().add_child(fx)

	if hp <= 0.0:
		_die()


func apply_parry_stun(knockback: Vector2) -> void:
	velocity = knockback
	_flash_timer = 0.2
	_set_state(State.STUNNED)


func detonate_marks() -> void:
	if mark_stacks <= 0 or state == State.DEAD:
		return
	var total_dmg := 18.0 * float(mark_stacks)
	var el := mark_element
	mark_stacks = 0
	var ft := FloatingText.new()
	var col: Color = GameState.ELEMENT_COLORS.get(el, Color("#FFE066"))
	ft.setup("BOOM! %d" % int(total_dmg), col, global_position + Vector2(0, -60), 0.9)
	get_parent().add_child(ft)
	# Extra large cross-angle astral impact burst for Arcane Mark Detonation!
	var boom_fx := HitImpactVFX.new()
	boom_fx.setup(global_position + Vector2(0, -24), el, 1.18, false, 0.35)
	get_parent().add_child(boom_fx)
	take_hit(total_dmg, el, Vector2.ZERO, false)


func _die() -> void:
	state = State.DEAD
	GameState.kill_count += 1
	var drop_id := "mushroom_fresh"
	match _last_hit_element:
		GameState.Element.FIRE:
			drop_id = "mushroom_roasted"
		GameState.Element.ICE:
			drop_id = "mushroom_chilled"
		GameState.Element.LIGHTNING:
			drop_id = "mushroom_lightning"

	var drop := LootDrop.new()
	drop.setup(drop_id, global_position + Vector2(0, -14), global_position.y)
	get_parent().add_child(drop)
	queue_free()


func _draw_overlay() -> void:
	var bw := 32.0
	var ratio := clampf(hp / max_hp, 0.0, 1.0)
	_overlay.draw_rect(Rect2(-bw * 0.5, -50, bw, 4), Color(0.08, 0.06, 0.12, 0.85))
	_overlay.draw_rect(Rect2(-bw * 0.5 + 1, -49, (bw - 2) * ratio, 2), Color(0.95, 0.35, 0.38, 1.0))

	if mark_stacks > 0:
		var mcol: Color = GameState.ELEMENT_COLORS.get(mark_element, Color("#4CE0E8"))
		var hdr := Color(mcol.r * 1.6, mcol.g * 1.6, mcol.b * 1.6, 1.0)
		var start_x := -float(mark_stacks - 1) * 4.5
		for i in range(mark_stacks):
			var cx := start_x + i * 9.0
			var pts := PackedVector2Array([
				Vector2(cx, -61),
				Vector2(cx + 3.5, -57),
				Vector2(cx, -53),
				Vector2(cx - 3.5, -57),
			])
			_overlay.draw_colored_polygon(pts, hdr)

	if state == State.TELEGRAPH:
		var font := ThemeDB.fallback_font
		_overlay.draw_string(font, Vector2(-6, -64), "!", HORIZONTAL_ALIGNMENT_CENTER, 12, 14, Color(1.8, 0.55, 0.35, 1.0))

	if state == State.STUNNED:
		var t := Time.get_ticks_msec() * 0.008
		for i in range(3):
			var a := t + i * TAU / 3.0
			_overlay.draw_circle(Vector2(cos(a) * 14.0, -46.0 + sin(a) * 3.0), 2.0, Color(1.5, 1.35, 0.5, 1.0))
