class_name SpriteHelper
extends RefCounted
## Helper to build Godot 4 CanvasTextures combining Diffuse + Normal Maps with Nearest filter.


static func make_canvas_texture(diffuse_path: String, normal_path: String) -> CanvasTexture:
	var ct := CanvasTexture.new()
	ct.diffuse_texture = load(diffuse_path)
	if ResourceLoader.exists(normal_path):
		ct.normal_texture = load(normal_path)
	ct.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	return ct


static func make_emission_material(
	energy: float = 1.65,
	tint: Color = Color("#4CE0E8"),
	tint_strength: float = 0.0,
	pulse_speed: float = 0.0,
	pulse_amount: float = 0.0
) -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://assets/shaders/emission_glow.gdshader")
	mat.set_shader_parameter("emission_energy", energy)
	mat.set_shader_parameter("tint_color", tint)
	mat.set_shader_parameter("tint_strength", tint_strength)
	mat.set_shader_parameter("pulse_speed", pulse_speed)
	mat.set_shader_parameter("pulse_amount", pulse_amount)
	return mat


static func make_flash_material() -> ShaderMaterial:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://assets/shaders/hit_flash.gdshader")
	mat.set_shader_parameter("flash_amount", 0.0)
	mat.set_shader_parameter("flash_color", Color(1.0, 0.96, 0.92, 1.0))
	return mat
