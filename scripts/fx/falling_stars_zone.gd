class_name FallingStarsZone
extends Node2D
## R – Mưa Sao (Falling Stars): Multi-wave falling astral sword rain + persistent magic damage zone.
## Total damage: 250% Base ATK across 3 consecutive waves!

const TOTAL_FRAMES := 9
const SWORD_RAIN_FPS := 10.5
const METEOR_FPS := 11.5
const ZONE_RADIUS := 78.0

var damage_per_wave: float = 17.0
var element: int = GameState.Element.NONE
var color: Color = Color("#6E9EFF")

var _age: float = 0.0
var _duration: float = 2.15
var _wave_times := [0.28, 0.78, 1.28]
var _waves_triggered: int = 0
var _zone_node: Node2D
var _sword_sprite: Sprite2D
var _sword_em: Sprite2D
var _meteor_sprite: Sprite2D
var _meteor_em: Sprite2D
var _light: PointLight2D


func setup(p_pos: Vector2, p_element: int, p_total_damage: float) -> void:
	global_position = p_pos
	element = p_element
	damage_per_wave = p_total_damage / float(_wave_times.size())
	var is_default := element == GameState.Element.NONE
	color = Color("#749BFF") if is_default else GameState.ELEMENT_COLORS.get(element, Color("#749BFF"))
	z_index = 6

	# Persistent magic damage ring on the ground
	_zone_node = Node2D.new()
	_zone_node.z_index = -5
	var zmat := CanvasItemMaterial.new()
	zmat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	zmat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_zone_node.material = zmat
	_zone_node.draw.connect(_draw_zone)
	add_child(_zone_node)

	var tint_str := 0.0 if is_default else 0.85

	# Primary VFX: 9-frame Falling Star Swords (magic circle + swords + shatter explosion)
	_sword_sprite = Sprite2D.new()
	_sword_sprite.texture = load("res://assets/sprites/fx/vfx_sword_rain_diffuse.png")
	_sword_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_sword_sprite.hframes = TOTAL_FRAMES
	_sword_sprite.position = Vector2(0, -46)
	_sword_sprite.scale = Vector2(1.18, 1.18)
	var smat := CanvasItemMaterial.new()
	smat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	_sword_sprite.material = smat
	if not is_default:
		_sword_sprite.modulate = color.lerp(Color.WHITE, 0.30)
	add_child(_sword_sprite)

	_sword_em = Sprite2D.new()
	_sword_em.texture = load("res://assets/sprites/fx/vfx_sword_rain_emission.png")
	_sword_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_sword_em.hframes = TOTAL_FRAMES
	_sword_em.position = Vector2(0, -46)
	_sword_em.scale = Vector2(1.18, 1.18)
	_sword_em.material = SpriteHelper.make_emission_material(1.95, color, tint_str, 0.0, 0.0)
	add_child(_sword_em)

	# Secondary VFX: 9-frame Falling Meteor Waves (staggered behind/offset for multi-wave richness!)
	_meteor_sprite = Sprite2D.new()
	_meteor_sprite.texture = load("res://assets/sprites/fx/vfx_falling_meteors_diffuse.png")
	_meteor_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_meteor_sprite.hframes = TOTAL_FRAMES
	_meteor_sprite.position = Vector2(0, -52)
	_meteor_sprite.scale = Vector2(1.15, 1.15)
	_meteor_sprite.material = smat
	_meteor_sprite.visible = false
	if not is_default:
		_meteor_sprite.modulate = color.lerp(Color.WHITE, 0.25)
	add_child(_meteor_sprite)

	_meteor_em = Sprite2D.new()
	_meteor_em.texture = load("res://assets/sprites/fx/vfx_falling_meteors_emission.png")
	_meteor_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_meteor_em.hframes = TOTAL_FRAMES
	_meteor_em.position = Vector2(0, -52)
	_meteor_em.scale = Vector2(1.15, 1.15)
	_meteor_em.material = SpriteHelper.make_emission_material(1.85, color, tint_str, 0.0, 0.0)
	_meteor_em.visible = false
	add_child(_meteor_em)

	_light = PointLight2D.new()
	_light.texture = load("res://assets/sprites/environment/light_radial.png")
	_light.color = color
	_light.energy = 1.65
	_light.texture_scale = 2.0
	_light.position = Vector2(0, -16)
	add_child(_light)


func _process(delta: float) -> void:
	_age += delta

	# Animate primary sword rain (frames 0..8)
	var sf := int(_age * SWORD_RAIN_FPS)
	if sf < TOTAL_FRAMES:
		_sword_sprite.visible = true
		_sword_em.visible = true
		_sword_sprite.frame = sf
		_sword_em.frame = sf
	else:
		# Loop the meteor wave cleanly after sword rain finishes!
		_sword_sprite.visible = false
		_sword_em.visible = false

	# Animate secondary meteor barrage starting at 0.55s
	var mt := _age - 0.55
	if mt >= 0.0:
		var mf := int(mt * METEOR_FPS) % TOTAL_FRAMES
		if _age < 1.85:
			_meteor_sprite.visible = true
			_meteor_em.visible = true
			_meteor_sprite.frame = mf
			_meteor_em.frame = mf
			_meteor_sprite.modulate.a = clampf((1.85 - _age) / 0.3, 0.0, 1.0)
			_meteor_em.modulate.a = _meteor_sprite.modulate.a
		else:
			_meteor_sprite.visible = false
			_meteor_em.visible = false

	# Trigger 3 consecutive AoE damage waves
	while _waves_triggered < _wave_times.size() and _age >= _wave_times[_waves_triggered]:
		_waves_triggered += 1
		_deal_wave_damage(_waves_triggered)

	var fade := clampf((_duration - _age) / 0.45, 0.0, 1.0)
	_light.energy = (1.65 + 0.35 * sin(_age * 16.0)) * fade
	_zone_node.queue_redraw()

	if _age >= _duration:
		queue_free()


func _deal_wave_damage(wave_num: int) -> void:
	AudioManager.play("detonate" if wave_num == 3 else "sword_whoosh_3", -3.5, 0.08)
	EventBus.screen_shake_requested.emit(2.6 if wave_num < 3 else 4.2, 0.11)
	for node in get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(node) or not node.has_method("take_hit"):
			continue
		var enemy_node := node as Node2D
		if enemy_node == null:
			continue
		var d := global_position.distance_to(enemy_node.global_position)
		if d <= ZONE_RADIUS:
			var kb: Vector2 = (enemy_node.global_position - global_position).normalized() * 65.0
			enemy_node.take_hit(damage_per_wave, element, kb, true)


func _draw_zone() -> void:
	var fade := clampf((_duration - _age) / 0.45, 0.0, 1.0)
	var pulse := 0.85 + 0.15 * sin(_age * 12.0)
	var outer := Color(color.r * 1.55, color.g * 1.45, color.b * 1.95, 0.65 * fade * pulse)
	var fill := Color(color.r * 0.8, color.g * 0.8, color.b * 1.25, 0.18 * fade)
	# Perspective ellipse for 3/4 top-down meadow
	var pts := PackedVector2Array()
	for i in range(32):
		var a := TAU * float(i) / 32.0
		pts.append(Vector2(cos(a) * ZONE_RADIUS, sin(a) * ZONE_RADIUS * 0.42))
	_zone_node.draw_colored_polygon(pts, fill)
	pts.append(pts[0])
	_zone_node.draw_polyline(pts, outer, 2.2)

	# Rotating inner rune star
	var rot := _age * 1.6
	for i in range(4):
		var a := rot + float(i) * PI * 0.5
		var p1 := Vector2(cos(a) * ZONE_RADIUS * 0.78, sin(a) * ZONE_RADIUS * 0.33)
		var p2 := Vector2(cos(a + PI) * ZONE_RADIUS * 0.78, sin(a + PI) * ZONE_RADIUS * 0.33)
		_zone_node.draw_line(p1, p2, Color(color.r * 1.7, color.g * 1.7, color.b * 2.1, 0.45 * fade), 1.4)
