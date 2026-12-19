class_name AstralApocalypseVFX
extends Node2D
## Ultimate – Thiên Hà Diệt Thế (Astral Apocalypse):
## Giant sky magic circle, massive plunging astral sword (additive cosmic 9-frame VFX),
## flanking sword rain bursts, explosive light flash, heavy screen shake, 500% AoE damage!

const TOTAL_FRAMES := 9
const ULT_FPS := 7.2
const ULT_RADIUS := 215.0

var total_damage: float = 100.0
var element: int = GameState.Element.NONE
var color: Color = Color("#8EA4FF")

var _age: float = 0.0
var _duration: float = 1.95
var _impact_done: bool = false
var _finisher_done: bool = false
var _sword_rain_spawned: bool = false

var _giant_sprite: Sprite2D
var _circle_node: Node2D
var _flash_rect: ColorRect
var _flash_layer: CanvasLayer
var _light: PointLight2D


func setup(p_pos: Vector2, p_element: int, p_total_damage: float) -> void:
	global_position = p_pos
	element = p_element
	total_damage = p_total_damage
	var is_default := element == GameState.Element.NONE
	color = Color("#8FA6FF") if is_default else GameState.ELEMENT_COLORS.get(element, Color("#8FA6FF"))
	z_index = 12

	# Ground & sky glowing magic circles
	_circle_node = Node2D.new()
	_circle_node.z_index = -10
	var cmat := CanvasItemMaterial.new()
	cmat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	cmat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_circle_node.material = cmat
	_circle_node.draw.connect(_draw_apocalypse_circle)
	add_child(_circle_node)

	# Massive 9-frame additive cosmic sword plunge
	_giant_sprite = Sprite2D.new()
	_giant_sprite.texture = load("res://assets/sprites/fx/vfx_astral_apocalypse_diffuse.png")
	_giant_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_giant_sprite.hframes = TOTAL_FRAMES
	_giant_sprite.position = Vector2(0, -108)
	_giant_sprite.scale = Vector2(1.92, 1.92)
	var amat := CanvasItemMaterial.new()
	amat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	amat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_giant_sprite.material = amat
	if not is_default:
		_giant_sprite.modulate = color.lerp(Color.WHITE, 0.35)
	add_child(_giant_sprite)

	# Fullscreen explosive light flash (CanvasLayer overlay)
	_flash_layer = CanvasLayer.new()
	_flash_layer.layer = 9
	_flash_rect = ColorRect.new()
	_flash_rect.size = Vector2(640, 360)
	_flash_rect.color = Color(color.r * 1.1 + 0.3, color.g * 1.1 + 0.3, color.b * 1.2 + 0.35, 0.0)
	_flash_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_flash_layer.add_child(_flash_rect)
	add_child(_flash_layer)

	_light = PointLight2D.new()
	_light.texture = load("res://assets/sprites/environment/light_radial.png")
	_light.color = color
	_light.energy = 2.8
	_light.texture_scale = 5.2
	_light.position = Vector2(0, -40)
	add_child(_light)


func _process(delta: float) -> void:
	_age += delta
	var f := int(_age * ULT_FPS)

	if f < TOTAL_FRAMES:
		_giant_sprite.frame = f
		_giant_sprite.modulate.a = clampf((_duration - _age) / 0.35, 0.0, 1.0)
	else:
		_giant_sprite.visible = false

	# Spawn flanking sword rain explosions as the giant blade slams down (frame ~3-4)
	if not _sword_rain_spawned and _age >= 0.42:
		_sword_rain_spawned = true
		var parent := get_parent()
		for ox in [-115.0, 115.0]:
			var sub := FallingStarsZone.new()
			var p := Vector2(clampf(global_position.x + ox, 80.0, 560.0), clampf(global_position.y + 10.0, 150.0, 315.0))
			sub.setup(p, element, total_damage * 0.22)
			parent.add_child(sub)

	# Massive impact hit (frame 4 -> blade slams ground!)
	if not _impact_done and _age >= 0.56:
		_impact_done = true
		_flash_rect.color.a = 0.72
		AudioManager.play("detonate", 1.5, 0.02)
		EventBus.hitstop_requested.emit(0.085)
		EventBus.screen_shake_requested.emit(9.5, 0.45)
		_deal_ult_damage(total_damage * 0.65, 210.0)

	# Secondary shockwave burst (frame 6 -> ground shatter explosion!)
	if not _finisher_done and _age >= 0.90:
		_finisher_done = true
		_flash_rect.color.a = 0.42
		AudioManager.play("parry_clang", 0.5, 0.06)
		EventBus.screen_shake_requested.emit(7.0, 0.35)
		_deal_ult_damage(total_damage * 0.35, 250.0)

	# Fade flash smoothly
	if _flash_rect.color.a > 0.0:
		_flash_rect.color.a = maxf(_flash_rect.color.a - delta * 2.1, 0.0)

	var fade := clampf((_duration - _age) / 0.5, 0.0, 1.0)
	_light.energy = (2.6 + 1.2 * sin(_age * 18.0)) * fade
	_circle_node.queue_redraw()

	if _age >= _duration:
		queue_free()


func _deal_ult_damage(dmg: float, knock: float) -> void:
	for node in get_tree().get_nodes_in_group("enemies"):
		if not is_instance_valid(node) or not node.has_method("take_hit"):
			continue
		var enemy_node := node as Node2D
		if enemy_node == null:
			continue
		var d := global_position.distance_to(enemy_node.global_position)
		if d <= ULT_RADIUS:
			var kb: Vector2 = (enemy_node.global_position - global_position).normalized() * knock
			enemy_node.take_hit(dmg, element, kb, true)


func _draw_apocalypse_circle() -> void:
	var fade := clampf((_duration - _age) / 0.5, 0.0, 1.0)
	var expand := clampf(_age / 0.32, 0.0, 1.0)
	var rad := ULT_RADIUS * (0.45 + 0.55 * expand)
	var col := Color(color.r * 1.75, color.g * 1.6, color.b * 2.2, 0.78 * fade)
	var core := Color(1.8, 1.85, 2.2, 0.9 * fade)

	var pts := PackedVector2Array()
	for i in range(48):
		var a := TAU * float(i) / 48.0
		pts.append(Vector2(cos(a) * rad, sin(a) * rad * 0.42))
	pts.append(pts[0])
	_circle_node.draw_polyline(pts, col, 3.0)

	var inner := PackedVector2Array()
	for i in range(36):
		var a := TAU * float(i) / 36.0
		inner.append(Vector2(cos(a) * rad * 0.68, sin(a) * rad * 0.28))
	inner.append(inner[0])
	_circle_node.draw_polyline(inner, core, 1.6)

	var rot := _age * 1.15
	for i in range(8):
		var a := rot + float(i) * TAU / 8.0
		var p1 := Vector2(cos(a) * rad * 0.68, sin(a) * rad * 0.28)
		var p2 := Vector2(cos(a) * rad, sin(a) * rad * 0.42)
		_circle_node.draw_line(p1, p2, col, 1.5)
