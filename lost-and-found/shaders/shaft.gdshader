shader_type spatial;
// Light shafts as soft see-through sheets: far cheaper than true volumetric fog.
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
#include "common.gdshaderinc"
uniform float strength = 0.16;
varying float sun;

void vertex() {
	sun = smoothstep(0.70, 1.05, cloud_light(MODEL_MATRIX[3].xz));
}

void fragment() {
	float rays = texture(wind_map, vec2(UV.x * 0.55 + TIME * 0.004, 0.3 + UV.y * 0.03)).g;
	rays = 0.25 + 0.75 * smoothstep(0.35, 0.70, rays);
	float edge = smoothstep(0.0, 0.25, UV.x) * smoothstep(1.0, 0.75, UV.x);
	float along = smoothstep(0.0, 0.2, UV.y) * smoothstep(1.0, 0.45, UV.y);
	ALBEDO = vec3(1.0, 0.80, 0.48);
	ALPHA = rays * edge * along * strength * sun;
}
