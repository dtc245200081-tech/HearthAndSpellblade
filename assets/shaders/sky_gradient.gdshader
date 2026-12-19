shader_type canvas_item;

uniform vec4 top_color : source_color = vec4(0.07, 0.09, 0.22, 1.0);
uniform vec4 mid_color : source_color = vec4(0.16, 0.18, 0.36, 1.0);
uniform vec4 horizon_color : source_color = vec4(0.32, 0.26, 0.42, 1.0);
uniform float star_intensity : hint_range(0.0, 1.0) = 0.9;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

void fragment() {
	vec3 col = mix(top_color.rgb, mid_color.rgb, smoothstep(0.0, 0.55, UV.y));
	col = mix(col, horizon_color.rgb, smoothstep(0.45, 0.92, UV.y));

	// Crisp pixel-art twinkling stars
	vec2 star_uv = floor(UV * vec2(160.0, 90.0));
	float r = hash(star_uv);
	if (r > 0.992 && UV.y < 0.72) {
		float twinkle = 0.55 + 0.45 * sin(TIME * (1.8 + fract(r * 47.0) * 3.0) + r * 100.0);
		vec3 star_col = mix(vec3(0.85, 0.92, 1.3), vec3(1.4, 1.25, 0.85), step(0.996, r));
		col += star_col * twinkle * star_intensity * (1.0 - UV.y * 0.9);
	}
	COLOR = vec4(col, 1.0);
}
