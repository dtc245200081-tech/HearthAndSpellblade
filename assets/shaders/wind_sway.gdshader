shader_type canvas_item;

uniform float wind_speed : hint_range(0.0, 8.0) = 2.2;
uniform float wind_strength : hint_range(0.0, 12.0) = 3.0;
uniform float phase_offset = 0.0;

void vertex() {
	// Only sway upper vertices (UV.y < 1.0), anchor roots firmly to ground
	float sway_mask = 1.0 - UV.y;
	VERTEX.x += sin(TIME * wind_speed + phase_offset) * wind_strength * sway_mask * sway_mask;
}
