class_name StarBlinkGhost
extends Node2D
## E – Tinh Bộ (Star Blink): Afterimage ghost & star-smoke puff left behind during teleport.

var _age: float = 0.0
var _life: float = 0.45
var _sprite: Sprite2D
var _ring_node: Node2D
var _color: Color = Color("#8C9EFF")
var _is_origin: bool = true


func setup(p_pos: Vector2, p_flip: bool, p_element: int, p_frame: int = 5, p_life: float = 0.45, p_is_origin: bool = true) -> void:
	global_position = p_pos
	_life = p_life
	_is_origin = p_is_origin
	var is_default := p_element == GameState.Element.NONE
	_color = Color("#9288FF") if is_default else GameState.ELEMENT_COLORS.get(p_element, Color("#9288FF"))
	z_index = -1

	_sprite = Sprite2D.new()
	_sprite.texture = load("res://assets/sprites/witch_spellblade/witch_skill_blink_diffuse.png")
	_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_sprite.hframes = 8
	_sprite.frame = clampi(p_frame, 0, 7)
	_sprite.flip_h = p_flip
	_sprite.centered = false
	_sprite.offset = Vector2(-72, -112)
	var smat := CanvasItemMaterial.new()
	smat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	smat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_sprite.material = smat
	_sprite.modulate = Color(_color.r * 1.15, _color.g * 1.15, _color.b * 1.35, 0.72)
	add_child(_sprite)

	_ring_node = Node2D.new()
	_ring_node.position = Vector2(0, -26)
	var rmat := CanvasItemMaterial.new()
	rmat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	rmat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_ring_node.material = rmat
	_ring_node.draw.connect(_draw_smoke)
	add_child(_ring_node)


func _process(delta: float) -> void:
	_age += delta
	if _age >= _life:
		queue_free()
		return
	var fade := clampf(1.0 - _age / _life, 0.0, 1.0)
	_sprite.modulate.a = 0.72 * fade * fade
	_ring_node.queue_redraw()


func _draw_smoke() -> void:
	var prog := clampf(_age / _life, 0.0, 1.0)
	var fade := 1.0 - prog
	var hdr := Color(_color.r * 1.5, _color.g * 1.4, _color.b * 1.9, fade * 0.65)
	if _is_origin:
		var rad := 10.0 + prog * 34.0
		_ring_node.draw_arc(Vector2.ZERO, rad, 0.0, TAU, 24, hdr, 2.0 * fade + 0.5)
	# Scattered star puffs drifting upward
	for i in range(6):
		var a := float(i) * TAU / 6.0 + prog * 1.8
		var dist := 8.0 + prog * 28.0
		var pt := Vector2(cos(a) * dist, sin(a) * dist * 0.55 - prog * 14.0)
		var sz := (2.6 - float(i % 2) * 0.7) * fade
		_ring_node.draw_circle(pt, sz, Color(1.5, 1.6, 2.0, fade * 0.9))
