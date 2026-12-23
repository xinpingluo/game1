shader_type spatial;
// One small patch of tufts is reused for every tile around the camera (field.gd).
// This shader plants it: ground height, bare paths, colour and thinning with distance.
render_mode world_vertex_coords, cull_disabled, diffuse_lambert, specular_disabled;
#include "land.gdshaderinc"
uniform sampler2D ground_map : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D density_map : filter_linear_mipmap, repeat_disable;
uniform sampler2D height_map : filter_linear, repeat_disable;
uniform float tufts = 1.0;  // in a full tile
uniform float full = 12.0;  // metres: full density up to here
uniform float reach = 80.0; // metres: no grass beyond
uniform float thin = 1.3;   // how quickly it thins out in between
varying vec3 tint;

void vertex() {
	vec3 origin = MODEL_MATRIX[3].xyz;
	vec2 root = origin.xz;
	vec2 uv = land_uv(root);
	float away = distance(root, CAMERA_POSITION_WORLD.xz);
	// Tufts are ranked. Fewer remain with distance, each wider; a tuft shrinks before it goes.
	float keep = min(pow(full / max(away, 0.01), thin), 1.0);
	float rank = (float(INSTANCE_ID) + 0.5) / tufts;
	float grow = clamp((keep * 1.15 - rank) / (keep * 0.3), 0.0, 1.0) * smoothstep(reach, reach * 0.65, away);
	float dice = fract(sin(dot(root, vec2(12.99, 78.23))) * 43758.5);
	grow *= step(mix(0.35, 0.95, dice), textureLod(density_map, uv, 0.0).r);
	if (grow <= 0.0) {
		VERTEX = origin; // no area, so nothing is drawn
	} else {
		float up = UV.y;
		vec3 blade = VERTEX - origin;
		blade.xz *= min(inversesqrt(keep), 3.0);
		blade.y *= grow;
		// Two layers: broad gusts that cross the field, and a small quick flutter.
		float gust = gust_at(root);
		float ripple = textureLod(wind_map, root * 0.09 - WIND * TIME * 0.21, 0.0).g;
		float flutter = sin(TIME * 5.5 + root.x * 3.1 + root.y * 2.3 + COLOR.g * 6.28) * 0.05;
		float bend = 0.10 + gust * 0.62 + ripple * 0.22 + flutter * (0.4 + gust);
		float push = bend * up * blade.y;
		blade.xz += WIND * push;
		blade.y -= push * bend * 0.45;
		VERTEX = vec3(root.x, textureLod(height_map, uv, 0.0).r - 0.02, root.y) + blade;
		vec3 base = textureLod(ground_map, uv, 1.0).rgb;
		tint = grass_color(base, COLOR.r, up, gust, ripple) * cloud_light(root);
		tint *= mix(IN_SHADE, vec3(1.0), textureLod(shade_map, uv, 0.0).r);
	}
	NORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = tint;
}
