// Sunlight dimmed by clouds drifting over the land. Shared so grass and ground agree.
uniform sampler2D wind_map : repeat_enable, filter_linear_mipmap;

float cloud_light(vec2 xz) {
	float n = textureLod(wind_map, xz * 0.0055 + TIME * vec2(0.0045, 0.0018), 0.0).b;
	return mix(0.66, 1.08, smoothstep(0.30, 0.52, n));
}
