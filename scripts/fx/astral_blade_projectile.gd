class_name AstralBladeProjectile
extends Area2D
## Q – Tinh Kiếm (Astral Blade): Summons a moonlight sword and launches it forward, piercing all enemies.

var aim_dir: Vector2 = Vector2.RIGHT
var speed: float = 340.0
var damage: float = 20.0
var element: int = GameState.Element.NONE
var color: Color = Color("#7EC8FF")
var life: float = 1.15

var _age: float = 0.0
var _hit_ids: Dictionary = {}
var _sword: Sprite2D
var _sword_em: Sprite2D
var _trail_pts: Array[Vector2] = []
var _trail_node: Node2D
var _light: PointLight2D


func setup(p_pos: Vector2, p_dir: Vector2, p_element: int, p_damage: float) -> void:
	global_position = p_pos
	aim_dir = p_dir.normalized() if p_dir.length() > 0.01 else Vector2.RIGHT
	rotation = aim_dir.angle()
	element = p_element
	damage = p_damage
	var is_default := element == GameState.Element.NONE
	color = Color("#7EB6FF") if is_default else GameState.ELEMENT_COLORS.get(element, Color("#7EB6FF"))
	z_index = 7

	collision_layer = 0
	collision_mask = 4  # Enemies

	var col := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(48, 22)
	col.shape = rect
	add_child(col)

	_trail_node = Node2D.new()
	_trail_node.z_index = -1
	var tmat := CanvasItemMaterial.new()
	tmat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	tmat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_trail_node.material = tmat
	_trail_node.draw.connect(_draw_trail)
	add_child(_trail_node)

	_sword = Sprite2D.new()
	_sword.texture = load("res://assets/sprites/witch_spellblade/magic_sword_diffuse.png")
	_sword.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_sword.scale = Vector2(1.18, 1.18)
	var smat := CanvasItemMaterial.new()
	smat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	_sword.material = smat
	if not is_default:
		_sword.modulate = color.lerp(Color.WHITE, 0.35)
	add_child(_sword)

	_sword_em = Sprite2D.new()
	_sword_em.texture = load("res://assets/sprites/witch_spellblade/magic_sword_emission.png")
	_sword_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_sword_em.scale = Vector2(1.18, 1.18)
	_sword_em.material = SpriteHelper.make_emission_material(
		2.15, color, 0.0 if is_default else 0.90, 8.0, 0.14
	)
	add_child(_sword_em)

	_light = PointLight2D.new()
	_light.texture = load("res://assets/sprites/environment/light_radial.png")
	_light.color = color
	_light.energy = 1.45
	_light.texture_scale = 0.85
	add_child(_light)

	body_entered.connect(_on_body_entered)


func _physics_process(delta: float) -> void:
	_age += delta
	# Short graceful charge-up pulse then rapid piercing flight
	var spd_mult := 0.35 if _age < 0.08 else 1.0
	global_position += aim_dir * speed * spd_mult * delta

	var fade := clampf((life - _age) / 0.22, 0.0, 1.0)
	modulate.a = fade
	_light.energy = 1.45 * fade
	_trail_node.queue_redraw()

	if _age >= life or global_position.x < -40.0 or global_position.x > 680.0 or global_position.y < -40.0 or global_position.y > 400.0:
		queue_free()


func _draw_trail() -> void:
	var fade := clampf((life - _age) / 0.25, 0.0, 1.0)
	var outer := Color(color.r * 1.65, color.g * 1.55, color.b * 2.0, 0.55 * fade)
	var core := Color(1.6, 1.7, 2.0, 0.85 * fade)
	# Sweeping moonlight speed streak behind sword
	var pts := PackedVector2Array([
		Vector2(-86, 0),
		Vector2(-16, -9),
		Vector2(28, 0),
		Vector2(-16, 9),
	])
	_trail_node.draw_colored_polygon(pts, outer)
	var inner := PackedVector2Array([
		Vector2(-52, 0),
		Vector2(-4, -4),
		Vector2(24, 0),
		Vector2(-4, 4),
	])
	_trail_node.draw_colored_polygon(inner, core)
	# Trailing star sparkles
	var t := _age * 16.0
	for i in range(4):
		var sx := -22.0 - float(i) * 16.0
		var sy := sin(t + float(i) * 1.9) * 8.0
		var r := 2.4 - float(i) * 0.4
		_trail_node.draw_circle(Vector2(sx, sy), r, core)


func _on_body_entered(body: Node) -> void:
	if body.has_method("take_hit") and not _hit_ids.has(body.get_instance_id()):
		_hit_ids[body.get_instance_id()] = true
		body.take_hit(damage, element, aim_dir * 110.0, true)
		EventBus.hitstop_requested.emit(0.025)
		EventBus.screen_shake_requested.emit(1.8, 0.06)
