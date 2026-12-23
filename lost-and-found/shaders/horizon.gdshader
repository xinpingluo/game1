shader_type spatial;
// Painted hills on a ring around the viewer. The pictures repeat sideways without a seam.
render_mode unshaded, cull_disabled, alpha_to_coverage;
uniform sampler2D picture : source_color, filter_linear_mipmap, repeat_enable;

void fragment() {
	vec2 uv = vec2(UV.x, clamp(UV.y, 0.01, 0.99)); // repeat sideways only
	vec4 c = texture(picture, uv);
	ALBEDO = c.rgb;
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ALPHA_ANTIALIASING_EDGE = 0.3;
	ALPHA_TEXTURE_COORDINATE = uv * vec2(textureSize(picture, 0));
}
