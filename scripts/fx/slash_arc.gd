class_name SlashArc
extends Node2D
## 3/4 Perspective Pixel-Art Crescent Slash VFX (uses real extracted crescent sprites!)
## Properly layered in front of witch (FRONT attacks) or behind her hat/hair (BACK attacks).

var color: Color = Color("#4CE0E8")
var life: float = 0.24
var _age: float = 0.0
var _sprite: Sprite2D
var _em: Sprite2D
var _em_mat: ShaderMaterial
var _base_scale: Vector2 = Vector2.ONE


func setup(
	p_pos: Vector2,
	p_aim: Vector2,
	p_color: Color,
	p_swing_sign: float = 1.0,
	p_radius_scale: float = 1.0,
	p_is_back: bool = false
) -> void:
	position = p_pos
	color = p_color
	var aim := p_aim.normalized() if p_aim.length() > 0.01 else Vector2.DOWN
	rotation = aim.angle()

	# 3/4 oblique perspective squash so horizontal slashes curve naturally across the ground plane!
	var sy := 0.72 * p_radius_scale * (1.0 if p_swing_sign >= 0.0 else -1.0)
	var sx := 0.92 * p_radius_scale
	_base_scale = Vector2(sx, sy)
	scale = _base_scale * 0.72

	# Layer behind witch head/hat when attacking UP (BACK), in front when attacking DOWN (FRONT)
	z_index = -1 if p_is_back else 2

	_sprite = Sprite2D.new()
	_sprite.texture = load("res://assets/sprites/witch_spellblade/slash_crescent_diffuse.png")
	_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_sprite.centered = true
	_sprite.offset = Vector2(-20, 0)
	var smat := CanvasItemMaterial.new()
	smat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	_sprite.material = smat
	_sprite.modulate = color.lerp(Color.WHITE, 0.35)
	add_child(_sprite)

	_em_mat = SpriteHelper.make_emission_material(2.2, color, 0.9, 0.0, 0.0)
	_em = Sprite2D.new()
	_em.texture = load("res://assets/sprites/witch_spellblade/slash_crescent_emission.png")
	_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_em.centered = true
	_em.offset = Vector2(-20, 0)
	_em.material = _em_mat
	add_child(_em)

	var l := PointLight2D.new()
	l.texture = load("res://assets/sprites/environment/light_radial.png")
	l.color = color
	l.energy = 1.25
	l.texture_scale = 0.72
	add_child(l)


func _process(delta: float) -> void:
	_age += delta
	var t := clampf(_age / life, 0.0, 1.0)
	var pop := 0.72 + (1.0 - pow(1.0 - minf(t * 2.4, 1.0), 2.0)) * 0.38
	scale = _base_scale * pop
	var fade := 1.0 - t * t
	_sprite.modulate.a = fade
	_em_mat.set_shader_parameter("emission_energy", 2.2 * fade)
	if _age >= life:
		queue_free()
