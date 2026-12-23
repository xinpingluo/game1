shader_type spatial;
// A flat painted picture standing in the 3D world.
// The light is already painted in, so the scene's sun does not add to it.
render_mode unshaded, cull_disabled, alpha_to_coverage;
uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float sway = 0.0;
uniform vec3 tint = vec3(1.0);

void vertex() {
	float up = 1.0 - UV.y;
	float p = MODEL_MATRIX[3].x * 0.7 + MODEL_MATRIX[3].z * 0.4;
	float s = sin(TIME * 1.1 + p) + 0.5 * sin(TIME * 2.3 + p * 1.7 + VERTEX.y * 0.8);
	VERTEX.x += s * sway * up * up;
}

void fragment() {
	vec4 c = texture(picture, UV);
	// sun shining through thin leaves on the side it comes from
	float through = sway > 0.0 ? smoothstep(0.35, 1.0, UV.x * 0.8 + (1.0 - UV.y) * 0.4) * smoothstep(0.25, 0.6, c.r) : 0.0;
	ALBEDO = c.rgb * tint * (1.0 + through * vec3(0.24, 0.17, 0.02));
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.3;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(picture, 0));
}
