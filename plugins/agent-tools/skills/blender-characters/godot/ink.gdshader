shader_type spatial;
render_mode unshaded, cull_front, shadows_disabled;
// A line in a dark shade of whatever it surrounds, about as wide at any distance.

uniform vec4 color : source_color = vec4(0.1, 0.05, 0.12, 1.0);
// In metres for each metre away from the camera, then the least and the most.
uniform float width = 0.0011;
uniform float finest = 0.0016;
uniform float widest = 0.007;

void vertex() {
	float away = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
	VERTEX += NORMAL * clamp(width * away, finest, widest);
}

void fragment() {
	ALBEDO = color.rgb;
}
