shader_type spatial;
render_mode specular_disabled, ambient_light_disabled;
// Characters in two tones with a clean edge. Shade changes the hue instead of only the
// brightness, and stands for the light of the sky, so ambient light is left out. The red of the vertex colour is the shade that was painted into creases.

const int CLOTH = 0;
const int SKIN = 1;
const int HAIR = 2;
const int METAL = 3;
const int GLOW = 4;

uniform int kind = 0;
uniform vec4 color : source_color = vec4(1.0);
// The drawn face, white for all else.
uniform sampler2D picture : source_color, hint_default_white, repeat_disable;
uniform vec4 shade : source_color = vec4(0.72, 0.69, 0.84, 1.0);
uniform vec4 skin_shade : source_color = vec4(0.90, 0.73, 0.73, 1.0);
// Whether the sun reaches the figure at all. Skin takes no shadows by itself, see light().
uniform float sunlit = 1.0;

varying float painted;

void vertex() {
	painted = COLOR.r;
}

void fragment() {
	vec3 paint = color.rgb * texture(picture, UV).rgb * painted;
	if (kind == HAIR) {
		// The halo of light on glossy hair moves with the view.
		float band = abs(NORMAL.y - 0.50 + NORMAL.x * NORMAL.x * 0.35) + 0.05 * abs(sin(NORMAL.x * 14.0));
		paint += (paint * 1.1 + 0.03) * smoothstep(0.11, 0.07, band) * smoothstep(0.25, 0.45, NORMAL.z);
	} else if (kind == METAL) {
		// Polished metal reflects a bright sky, a dark horizon and the warm floor.
		float bounce = NORMAL.y * 0.8 + NORMAL.x * 0.35;
		paint *= 0.50 + 0.62 * smoothstep(0.02, 0.16, bounce) + 0.25 * smoothstep(-0.25, -0.7, bounce);
		paint += 0.5 * smoothstep(0.62, 0.70, bounce) * smoothstep(0.94, 0.86, bounce);
	}
	ALBEDO = paint;
	SPECULAR = 0.0;
	EMISSION = kind == GLOW ? paint * 1.5 : vec3(0.0);
}

vec3 level(vec3 way, vec3 above) {
	return normalize(way - above * dot(way, above) * 0.85);
}

void light() {
	float facing = dot(NORMAL, LIGHT) * 0.5 + 0.5;
	if (LIGHT_IS_DIRECTIONAL) {
		float reached = smoothstep(0.15, 0.65, ATTENUATION);
		if (kind == SKIN) {
			// One clean shape on the face: light comes from the side rather than from above, and
			// the shadows of hair and shoulders stay off it.
			vec3 above = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
			facing = dot(level(NORMAL, above), level(LIGHT, above)) * 0.5 + 0.5;
			reached = sunlit;
		}
		float lit = smoothstep(0.46, 0.54, facing) * reached;
		DIFFUSE_LIGHT += LIGHT_COLOR / PI * mix(kind == SKIN ? skin_shade.rgb : shade.rgb, vec3(1.0), lit);
		float rim = smoothstep(0.60, 0.72, 1.0 - max(dot(NORMAL, VIEW), 0.0)) * smoothstep(0.40, 0.75, facing);
		DIFFUSE_LIGHT += LIGHT_COLOR / PI * rim * (kind == SKIN ? 0.3 : 0.5);
	} else {
		DIFFUSE_LIGHT += LIGHT_COLOR / PI * ATTENUATION * smoothstep(0.3, 0.75, facing);
	}
}
