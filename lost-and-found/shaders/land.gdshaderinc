// Shared by everything that covers the land, so grass, ground and walls agree.
#include "common.gdshaderinc"
global uniform vec3 world_rect; // x0, z0, size
global uniform sampler2D shade_map : filter_linear_mipmap, repeat_disable, hint_default_white; // 1 = sun, 0 = tree shade

const vec2 WIND = vec2(-0.86, -0.5);
// What is left of the light when the sun is blocked: sky / (sky + sun), from the colours in main.gd.
const vec3 IN_SHADE = vec3(0.26, 0.38, 0.67);

vec2 land_uv(vec2 xz) {
	return (xz - world_rect.xy) / world_rect.z;
}

float gust_at(vec2 xz) {
	return smoothstep(0.38, 0.72, textureLod(wind_map, xz * 0.021 - WIND * TIME * 0.075, 0.0).r);
}

// Colour of a blade at `up` (0 root, 1 tip) growing from ground of colour `base`.
vec3 grass_color(vec3 base, float bright, float up, float gust, float ripple) {
	vec3 tip = base * (1.18 + bright * 0.5) + vec3(0.09, 0.062, 0.008);
	tip += vec3(0.36, 0.29, 0.11) * gust * (0.35 + ripple); // bent blades flash in the sun
	return mix(base * 0.62, tip, up);
}
