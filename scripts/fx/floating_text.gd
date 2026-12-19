class_name FloatingText
extends Node2D
## Crisp pixel floating damage / parry / drop indicator

var text: String = ""
var color: Color = Color.WHITE
var life: float = 0.65
var _age: float = 0.0
var _vel: Vector2 = Vector2(0, -34)


func setup(p_text: String, p_color: Color, p_pos: Vector2, p_life: float = 0.7) -> void:
	text = p_text
	color = p_color
	global_position = p_pos
	life = p_life
	_vel = Vector2(randf_range(-10.0, 10.0), -38.0)


func _process(delta: float) -> void:
	_age += delta
	global_position += _vel * delta
	_vel.y += 45.0 * delta
	queue_redraw()
	if _age >= life:
		queue_free()


func _draw() -> void:
	var font := ThemeDB.fallback_font
	var alpha := clampf(1.0 - (_age / life) * (_age / life), 0.0, 1.0)
	var shadow := Color(0.06, 0.04, 0.12, alpha * 0.9)
	var col := Color(color.r, color.g, color.b, alpha)
	draw_string(font, Vector2(-24, 1), text, HORIZONTAL_ALIGNMENT_CENTER, 48, 9, shadow)
	draw_string(font, Vector2(-25, 0), text, HORIZONTAL_ALIGNMENT_CENTER, 48, 9, col)
