class_name ArcaneWave
extends Area2D
## Multi-directional HDR crescent sword wave spawned on Combo 3

var aim_dir: Vector2 = Vector2.RIGHT
var speed: float = 195.0
var damage: float = 18.0
var element: int = GameState.Element.NONE
var color: Color = Color("#4CE0E8")
var life: float = 0.42
var _age: float = 0.0
var _hit_ids: Dictionary = {}


func setup(p_pos: Vector2, p_dir: Vector2, p_element: int, p_damage: float) -> void:
	global_position = p_pos
	aim_dir = p_dir.normalized() if p_dir.length() > 0.01 else Vector2.RIGHT
	rotation = aim_dir.angle()
	element = p_element
	damage = p_damage
	color = GameState.ELEMENT_COLORS.get(p_element, Color("#4CE0E8"))
	collision_layer = 0
	collision_mask = 4  # Enemies layer 3 (bit 4)

	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(22, 46)
	shape.shape = rect
	add_child(shape)

	var light := PointLight2D.new()
	light.texture = load("res://assets/sprites/environment/light_radial.png")
	light.color = color
	light.energy = 1.15
	light.texture_scale = 0.58
	add_child(light)

	var mat := CanvasItemMaterial.new()
	mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	material = mat

	body_entered.connect(_on_body_entered)


func _physics_process(delta: float) -> void:
	_age += delta
	global_position += aim_dir * speed * delta
	queue_redraw()
	if _age >= life:
		queue_free()


func _draw() -> void:
	var fade := clampf(1.0 - _age / life, 0.0, 1.0)
	var hdr_outer := Color(color.r * 1.9, color.g * 1.9, color.b * 1.9, fade * 0.95)
	var hdr_core := Color(1.7, 1.8, 1.9, fade)
	var pts := PackedVector2Array([
		Vector2(-4, -22),
		Vector2(6, -14),
		Vector2(11, 0),
		Vector2(6, 14),
		Vector2(-4, 22),
		Vector2(1, 11),
		Vector2(4, 0),
		Vector2(1, -11),
	])
	draw_colored_polygon(pts, hdr_outer)
	var core := PackedVector2Array([
		Vector2(1, -15),
		Vector2(7, -6),
		Vector2(9, 0),
		Vector2(7, 6),
		Vector2(1, 15),
		Vector2(4, 5),
		Vector2(5, 0),
		Vector2(4, -5),
	])
	draw_colored_polygon(core, hdr_core)


func _on_body_entered(body: Node) -> void:
	if body.has_method("take_hit") and not _hit_ids.has(body.get_instance_id()):
		_hit_ids[body.get_instance_id()] = true
		body.take_hit(damage, element, aim_dir * 115.0, true)
