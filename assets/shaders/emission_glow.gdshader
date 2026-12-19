shader_type canvas_item;
render_mode unshaded, blend_add;

// Unshaded Additive HDR Emission Overlay
// Paired with a CanvasTexture (Diffuse + Normal) base Sprite2D so sprites get
// realistic 2D Normal Map lighting while runes/blade/eyes glow with HDR Bloom!
uniform float emission_energy : hint_range(0.0, 5.0) = 1.65;
uniform vec4 tint_color : source_color = vec4(0.30, 0.88, 0.91, 1.0);
uniform float tint_strength : hint_range(0.0, 1.0) = 0.0;
uniform float pulse_speed : hint_range(0.0, 10.0) = 0.0;
uniform float pulse_amount : hint_range(0.0, 0.5) = 0.0;

void fragment() {
	vec4 tex = texture(TEXTURE, UV);
	vec3 em = tex.rgb;
	float lum = max(em.r, max(em.g, em.b));
	if (lum * tex.a < 0.04) {
		discard;
	}
	vec3 col = mix(em, tint_color.rgb * (lum * 1.25 + 0.1), tint_strength);
	float pulse = 1.0 + sin(TIME * pulse_speed) * pulse_amount;
	COLOR = vec4(col * emission_energy * pulse * tex.a, tex.a);
}
