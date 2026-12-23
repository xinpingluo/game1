shader_type spatial;
// Every built surface: painted texture or plain colour, plus the wear of a real place.
render_mode cull_disabled, diffuse_lambert;
uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
#include "land.gdshaderinc"
// wind_map is reused here as plain noise
const vec3 SUN = vec3(0.93, 0.42, -0.20); // keep in step with kit.gd
uniform vec3 tint : source_color = vec3(1.0);
uniform vec2 metres = vec2(1.0);
uniform bool by_uv = false;     // use the mesh's own UVs instead of world metres
uniform vec2 uv_repeat = vec2(1.0);
uniform float wear = 0.0;       // chipped paint, showing `under`
uniform vec3 under : source_color = vec3(0.52, 0.42, 0.36);
uniform float shine = 0.15;
varying vec3 world;
varying vec3 face;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	face = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 n = abs(face);
	vec2 flat_uv = n.y > 0.7 ? world.xz : (n.x > n.z ? world.zy : world.xy);
	vec3 c = texture(picture, by_uv ? UV * uv_repeat : flat_uv * vec2(1.0, -1.0) / metres).rgb * tint;
	float broad = texture(wind_map, flat_uv * 0.11).r;
	float fine = texture(wind_map, flat_uv * 0.83 + 0.37).g;
	float upright = 1.0 - smoothstep(0.4, 0.8, n.y);
	// uneven tone, rain streaks down walls, damp and moss close to the ground
	c *= mix(0.86, 1.10, broad);
	float streak = texture(wind_map, vec2((flat_uv.x + flat_uv.y * 0.04) * 0.55, flat_uv.y * 0.035)).g;
	c *= 1.0 - 0.24 * smoothstep(0.52, 0.80, streak) * upright;
	float above = world.y > 0.88 && world.x < -2.9 ? world.y - 0.9 : world.y;
	float damp = smoothstep(0.55, 0.0, above + (fine - 0.5) * 0.5) * upright;
	c = mix(c, c * vec3(0.60, 0.66, 0.46), damp * 0.75);
	float chip = smoothstep(0.64, 0.72, fine * 0.55 + broad * 0.45) * wear;
	c = mix(c, under, chip);
	// low things stand in the shade of trees: follow the sunbeam down to the ground
	float shade = 1.0 - texture(shade_map, land_uv(world.xz - SUN.xz * max(world.y, 0.0) / SUN.y)).r;
	c *= mix(vec3(1.0), IN_SHADE, shade * smoothstep(3.5, 1.5, world.y));
	ALBEDO = c;
	ROUGHNESS = clamp(mix(0.42, 0.95, fine) + chip * 0.3, 0.0, 1.0);
	SPECULAR = shine * (1.0 - chip) * (0.6 + broad);
	// sunlight bounced up from the pale platform and the golden field
	float low = exp(-max(above, 0.0) * 0.55);
	EMISSION = c * vec3(1.0, 0.74, 0.40) * (0.05 + 0.13 * upright * low + 0.22 * max(-face.y, 0.0));
}
