shader_type spatial;
render_mode unshaded, cull_disabled;

void vertex() {
	float id = float(INSTANCE_ID);
	float glide = smoothstep(-0.3, 0.4, sin(TIME * 0.9 + id * 1.9));
	VERTEX.y += abs(VERTEX.x) * (0.25 + sin(TIME * 9.0 + id * 2.1) * 0.75 * glide);
}

void fragment() {
	ALBEDO = vec3(0.045, 0.045, 0.075);
}
