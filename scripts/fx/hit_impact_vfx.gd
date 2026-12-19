class_name HitImpactVFX
extends Node2D
## 8-frame Ornate Astral Sword Hit-Impact VFX spawned directly on enemies when struck!
## Automatically tints HDR bloom to match Arcane / Fire / Ice / Lightning infusions.

const TOTAL_FRAMES := 8
const FRAME_FPS := 24.0

var _elapsed: float = 0.0
var _sprite: Sprite2D
var _em: Sprite2D
var _em_mat: ShaderMaterial
var _light: PointLight2D
var _base_energy: float = 1.45


func setup(p_pos: Vector2, p_element: int = GameState.Element.NONE, p_scale: float = 0.78, p_flip: bool = false, p_angle: float = 0.0) -> void:
	global_position = p_pos
	rotation = p_angle
	scale = Vector2(p_scale, p_scale)
	z_index = 9

	var is_default := p_element == GameState.Element.NONE
	var col: Color = GameState.ELEMENT_COLORS.get(p_element, Color("#7AA8FF"))
	var tint_str := 0.0 if is_default else 0.88

	_sprite = Sprite2D.new()
	_sprite.texture = load("res://assets/sprites/fx/hit_slash_diffuse.png")
	_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_sprite.hframes = TOTAL_FRAMES
	_sprite.flip_h = p_flip
	var smat := CanvasItemMaterial.new()
	smat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	_sprite.material = smat
	if not is_default:
		_sprite.modulate = col.lerp(Color.WHITE, 0.32)
	add_child(_sprite)

	_em_mat = SpriteHelper.make_emission_material(1.95, col, tint_str, 0.0, 0.0)
	_em = Sprite2D.new()
	_em.texture = load("res://assets/sprites/fx/hit_slash_emission.png")
	_em.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_em.hframes = TOTAL_FRAMES
	_em.flip_h = p_flip
	_em.material = _em_mat
	add_child(_em)

	_light = PointLight2D.new()
	_light.texture = load("res://assets/sprites/environment/light_radial.png")
	_light.color = Color("#8EB4FF") if is_default else col
	_light.energy = _base_energy
	_light.texture_scale = 0.75 * p_scale
	add_child(_light)


func _process(delta: float) -> void:
	_elapsed += delta
	var f := int(_elapsed * FRAME_FPS)
	if f >= TOTAL_FRAMES:
		queue_free()
		return
	_sprite.frame = f
	_em.frame = f
	var fade := 1.0 - float(f) / float(TOTAL_FRAMES)
	_light.energy = _base_energy * fade
