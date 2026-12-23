shader_type spatial;
render_mode diffuse_lambert, specular_disabled;
#include "land.gdshaderinc"
uniform sampler2D ground_map : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D density_map : filter_linear_mipmap, repeat_disable;
uniform float reach = 80.0; // where the real grass ends, see grass.gdshader
varying vec2 xz;

void vertex() {
	xz = VERTEX.xz;
}

void fragment() {
	vec2 uv = land_uv(xz);
	vec3 base = texture(ground_map, uv).rgb;
	float grit = texture(wind_map, xz * 0.9).g - 0.5;
	float grassy = texture(density_map, uv).r;
	vec3 c = base * (1.0 + grit * 0.35);
	c *= mix(1.32, 0.8, grassy); // soil between the blades is darker
	// Further out the ground itself is painted as grass, so nobody sees the blades end.
	float far = smoothstep(0.25, 0.8, distance(xz, CAMERA_POSITION_WORLD.xz) / reach);
	float ripple = texture(wind_map, xz * 0.09 - WIND * TIME * 0.21).g;
	float tuft = texture(wind_map, xz * vec2(0.31, 0.17)).g;
	vec3 meadow = grass_color(base, 0.5, 0.3 + tuft * 0.6, gust_at(xz) * 0.45, ripple);
	c = mix(c, meadow, far * grassy);
	ALBEDO = c * cloud_light(xz) * mix(IN_SHADE, vec3(1.0), texture(shade_map, uv).r);
}
