extends Node3D
## Step 1: one picture. Sets the camera and the autumn light.
## Optional: `-- --shot=C:/folder` saves four frames plus timing, then quits.
## `--after=8` first lets that many seconds pass, at speed.


func _ready() -> void:
	var cam := Camera3D.new()
	cam.position = Vector3(15, 6.4, 17)
	cam.rotation = Vector3(deg_to_rad(-9.5), Kit.YAW, 0)
	cam.fov = 36
	cam.far = 900
	add_child(cam)

	var sun := DirectionalLight3D.new()
	sun.look_at_from_position(Kit.SUN, Vector3.ZERO)
	sun.light_color = Color("ffd79a")
	sun.light_energy = 1.42
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL # one pass; trees use the shade map
	sun.directional_shadow_max_distance = 55
	sun.directional_shadow_fade_start = 0.85
	sun.shadow_blur = 1.4
	add_child(sun)

	var paint := ShaderMaterial.new()
	paint.shader = load("res://shaders/sky.gdshader")
	paint.set_shader_parameter("wind_map", Kit.tex("wind"))
	var env := Environment.new()
	env.sky = Sky.new()
	env.sky.sky_material = paint
	env.sky.process_mode = Sky.PROCESS_MODE_QUALITY # light from the sky is not needed live
	env.background_mode = Environment.BG_SKY
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("a9b4dc")
	env.ambient_light_energy = 0.52
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.fog_enabled = true
	env.fog_light_color = Color("b9c3cf")
	env.fog_density = 0.0017
	env.fog_sky_affect = 0.0
	var world := WorldEnvironment.new()
	world.environment = env
	add_child(world)

	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--shot="):
			_shoot(arg.trim_prefix("--shot="))


func _shoot(folder: String) -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--after="):
			Engine.time_scale = 6.0
			await get_tree().create_timer(float(arg.trim_prefix("--after="))).timeout
			Engine.time_scale = 1.0
	for i in 4:
		await get_tree().create_timer(0.8).timeout
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/shot%d.png" % [folder, i])
	var view := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	var gpu := 0.0
	var cpu := 0.0
	var start := Time.get_ticks_usec()
	for i in 300:
		await get_tree().process_frame
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(view) / 300.0
		cpu += RenderingServer.viewport_get_measured_render_time_cpu(view) / 300.0
	var ms := (Time.get_ticks_usec() - start) / 300000.0
	print("%.2f ms per frame (gpu %.2f, render cpu %.2f), %d triangles, %d draw calls, %s" % [
		ms, gpu, cpu, Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
		Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_video_adapter_name()])
	get_tree().quit()
