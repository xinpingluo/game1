shader_type sky;
uniform sampler2D wind_map : repeat_enable, filter_linear_mipmap;

void sky() {
	float y = max(EYEDIR.y, 0.0);
	vec3 c = mix(vec3(0.86, 0.80, 0.70), vec3(0.42, 0.62, 0.78), smoothstep(0.0, 0.16, y));
	c = mix(c, vec3(0.17, 0.38, 0.64), smoothstep(0.12, 0.7, y));
	vec2 p = vec2(atan(EYEDIR.x, -EYEDIR.z) * 0.55, y * 2.3) + vec2(TIME * 0.0012, 0.0);
	float n = textureLod(wind_map, p, 0.0).r * 0.65 + textureLod(wind_map, p * 2.7, 0.0).g * 0.35;
	float lit = textureLod(wind_map, p + vec2(-0.02, 0.05), 0.0).r;
	float m = smoothstep(0.55, 0.66, n) * smoothstep(0.03, 0.12, y);
	vec3 cloud = mix(vec3(0.80, 0.80, 0.86), vec3(1.0, 0.95, 0.86), smoothstep(-0.10, 0.06, n - lit));
	COLOR = mix(c, cloud, m * 0.9);
}
