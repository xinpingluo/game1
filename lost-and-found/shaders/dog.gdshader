shader_type spatial;
// A pre-rendered dog. Sun and sky are already in the fur; clouds still dim it.
render_mode unshaded, cull_disabled, depth_draw_never;
#include "common.gdshaderinc"
uniform sampler2D sheet : source_color, filter_linear_mipmap, repeat_disable;
uniform float shade = 0.0; // 1 = under a tree
uniform float columns = 24.0;
uniform vec2 cell; // column = frame, row = direction
varying float cloud;

void vertex() {
	UV = (UV + cell) / vec2(columns, 16.0);
	cloud = mix(0.88, 1.12, smoothstep(0.66, 1.08, cloud_light(MODEL_MATRIX[3].xz)));
	// Test depth a little nearer, so front paws are not cut off by the ground.
	vec4 view = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	POSITION = PROJECTION_MATRIX * view;
	vec4 near = PROJECTION_MATRIX * vec4(view.xyz + normalize(-view.xyz) * 0.8, 1.0);
	POSITION.z = near.z / near.w * POSITION.w;
}

void fragment() {
	vec4 c = texture(sheet, UV);
	ALBEDO = c.rgb * cloud * mix(vec3(1.0), vec3(0.50, 0.55, 0.68), shade);
	ALPHA = c.a;
}
