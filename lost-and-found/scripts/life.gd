extends Node3D
## Small things that make the place feel lived in: smoke, birds, dust in the light.

var _birds: MultiMeshInstance3D
var _time := 0.0


func _ready() -> void:
	for z: float in [-12.2, -2.4]:
		_smoke(Vector3(-10, 9.7, z), 26 if z < -5.0 else 12)
	# where sunlight breaks past the trees and the canopy
	_shaft(Vector3(15.0, 3.4, -9.5), 11.0, 10.0, 0.10)
	_shaft(Vector3(14.0, 3.6, -31.0), 12.0, 11.0, 0.10)
	_shaft(Vector3(-0.5, 4.4, -42.0), 14.0, 13.0, 0.13)
	_shaft(Vector3(-5.2, 2.6, -6.0), 14.0, 6.0, 0.10)
	_dust(Vector3(12, 1.6, 0), Vector3(8, 1.6, 9), 70)
	_dust(Vector3(-4.8, 2.2, -6), Vector3(1.4, 1.2, 8), 30)
	_rooks()


func _soft_dot() -> GradientTexture2D:
	var g := Gradient.new()
	g.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.45), Color(1, 1, 1, 0)])
	g.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	t.width = 64
	t.height = 64
	return t


func _puff(size: float, add: bool) -> QuadMesh:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD if add else BaseMaterial3D.BLEND_MODE_MIX
	m.vertex_color_use_as_albedo = true
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.billboard_keep_scale = true
	m.albedo_texture = _soft_dot()
	var q := QuadMesh.new()
	q.size = Vector2.ONE * size
	q.material = m
	return q


func _smoke(at: Vector3, amount: int) -> void:
	var p := CPUParticles3D.new()
	p.mesh = _puff(1.0, false)
	p.position = at
	p.amount = amount
	p.lifetime = 7.0
	p.preprocess = 7.0
	p.direction = Vector3(-0.35, 1, -0.2)
	p.spread = 9.0
	p.initial_velocity_min = 0.7
	p.initial_velocity_max = 1.0
	p.gravity = Vector3(-0.22, 0.0, -0.12)
	p.scale_amount_min = 0.8
	p.scale_amount_max = 1.2
	var grow := Curve.new()
	grow.max_value = 3.0
	grow.add_point(Vector2(0, 0.35))
	grow.add_point(Vector2(1, 2.7))
	p.scale_amount_curve = grow
	var fade := Gradient.new()
	fade.colors = PackedColorArray([Color(0.96, 0.92, 0.90, 0.0), Color(0.96, 0.92, 0.90, 0.62), Color(0.86, 0.87, 0.93, 0.0)])
	fade.offsets = PackedFloat32Array([0.0, 0.12, 1.0])
	p.color_ramp = fade
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(p)


func _dust(at: Vector3, reach: Vector3, amount: int) -> void:
	var p := CPUParticles3D.new()
	p.mesh = _puff(0.05, true)
	p.position = at
	p.amount = amount
	p.lifetime = 9.0
	p.preprocess = 9.0
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = reach
	p.direction = Vector3(-1, 0.15, -0.5)
	p.spread = 60.0
	p.gravity = Vector3.ZERO
	p.initial_velocity_min = 0.05
	p.initial_velocity_max = 0.3
	var fade := Gradient.new()
	fade.colors = PackedColorArray([Color(1, 0.86, 0.55, 0), Color(1, 0.86, 0.55, 0.75), Color(1, 0.86, 0.55, 0)])
	fade.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
	p.color_ramp = fade
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(p)


func _shaft(at: Vector3, width: float, length: float, strength: float) -> void:
	var q := QuadMesh.new()
	q.size = Vector2(width, length)
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/shaft.gdshader")
	m.set_shader_parameter("wind_map", Kit.tex("wind"))
	m.set_shader_parameter("strength", strength)
	q.material = m
	var n := MeshInstance3D.new()
	n.mesh = q
	var up := Kit.SUN.normalized()
	var to_eye := Vector3(sin(Kit.YAW), 0.12, cos(Kit.YAW))
	var side := up.cross(to_eye).normalized()
	n.transform = Transform3D(Basis(side, up, side.cross(up)), at)
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)


func _rooks() -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for s: float in [-1.0, 1.0]: # wings, then body
		for v: Vector3 in [Vector3(0, 0, -0.16), Vector3(0, 0, 0.14), Vector3(s * 0.30, 0, -0.10), Vector3(0, 0, 0.14), Vector3(s * 0.62, 0, 0.12), Vector3(s * 0.30, 0, -0.10)]:
			st.add_vertex(v)
	for v: Vector3 in [Vector3(-0.07, 0, 0), Vector3(0.07, 0, 0), Vector3(0, 0, -0.34), Vector3(-0.06, 0, 0), Vector3(0.06, 0, 0), Vector3(0, 0, 0.36)]:
		st.add_vertex(v)
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/bird.gdshader")
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = st.commit()
	mm.instance_count = 9
	_birds = MultiMeshInstance3D.new()
	_birds.multimesh = mm
	_birds.material_override = m
	_birds.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_birds.custom_aabb = AABB(Vector3(-90, 0, -90), Vector3(180, 40, 180))
	add_child(_birds)


func _process(delta: float) -> void:
	_time += delta
	for i in 9: # a loose flock circling over the church fields
		var a := _time * 0.11 + i * 0.13 + sin(i * 2.7) * 0.2
		var r := 19.0 + sin(i * 4.1) * 5.0
		var p := Vector3(-20 + cos(a) * r, 13.0 + sin(i * 1.7) * 1.6 + sin(_time * 0.5 + i) * 0.5, -52 + sin(a) * r * 0.8)
		var ahead := Vector3(-sin(a), 0, cos(a) * 0.8).normalized()
		_birds.multimesh.set_instance_transform(i, Transform3D(Basis.looking_at(ahead).scaled(Vector3.ONE * 0.75), p))
