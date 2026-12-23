class_name Scenery
extends Node3D
## Trees, hedges, fence, distant hills and drifting leaves.

const LEAVES: Array[Color] = [Color("d9702a"), Color("e2a43e"), Color("b04a2c"), Color("c98d36")]

var _rng := RandomNumberGenerator.new()
var _shade := Shade.new()
var _woods := {} ## kind of tree: where, as x, y, z, height
var _hills: Array[Node3D] = []


## 0 in the sun, 1 in the shade of a tree. For things whose light is painted in.
static func shade(p: Vector3) -> float:
	return Shade.at(p)


func _ready() -> void:
	_rng.seed = 5
	add_child(_shade)
	_fence()
	_trees()
	_distance()
	_leaves()
	_shade.add(Kit.tex("signal"), Field.track(-34, 5.0), 6.2)
	_shade.bake()
	Kit.merge(self)


func _process(_delta: float) -> void:
	# the hills are a backdrop: never closer, however far one walks
	var cam := get_viewport().get_camera_3d()
	if cam:
		for h in _hills:
			h.position = cam.global_position


func _tree(kind: String, x: float, z: float, tall: float) -> void:
	var foot := Vector3(x, Field.height(x, z) - 0.1, z)
	if not _woods.has(kind):
		_woods[kind] = [] as Array[Vector4]
	_woods[kind].append(Vector4(foot.x, foot.y, foot.z, tall))
	_shade.add(Kit.tex("tree_" + kind), foot, tall)


func _trees() -> void:
	_tree("orange", 23.5, -9.5, 9.5)
	_tree("gold", 21, -33, 9)
	_tree("orange", 5, -44, 10)
	_tree("green", 9, -52, 9)
	_tree("gold", 33, -30, 10)
	# behind the station
	_tree("green", -17, 0, 10)
	_tree("orange", -17.5, -9, 11.5)
	_tree("gold", -17, -17, 10.5)
	_tree("orange", -23, -26, 11)
	_tree("green", -29, -34, 12)
	var kinds := ["orange", "gold", "orange", "green"]
	for i in 34:
		var z := _rng.randf_range(-150, -72)
		var x := 15.0 - (17.0 - z) * tan(Kit.YAW + _rng.randf_range(-0.6, 0.6))
		if absf(x - Field.track(z).x) > 7.0:
			_tree(kinds[_rng.randi() % 4], x, z, _rng.randf_range(6, 10))
	for kind: String in _woods:
		Kit.cutout_crowd(self, "tree_" + kind, _woods[kind], 0.012)


func _fence() -> void:
	var wood := Kit.flat_mat(Color("a58468"), 0.5)
	var z := 14.0
	while z > -40.0:
		var a := Field.track(z, 4.9)
		var b := Field.track(z - 2.4, 4.9)
		if absf(z - 5.0) > 0.7: # leave the footpath open
			Kit.box(self, a + Vector3(-0.07, -0.1, -0.07), a + Vector3(0.07, 1.15, 0.07), wood)
		if not (z > 3.0 and z - 2.4 < 6.4 and z < 8.0):
			for h: float in [0.45, 0.92]:
				var l := a.distance_to(b)
				var rail := Kit.box(self, Vector3(-0.03, -0.06, -l * 0.5), Vector3(0.03, 0.06, l * 0.5), wood)
				rail.look_at_from_position((a + b) * 0.5 + Vector3.UP * h, b + Vector3.UP * h)
		z -= 2.4


func _distance() -> void:
	# hedgerows between the far fields
	var hedges: Array[Vector4] = []
	for row: Array in [[-60.0, -8.0, 9], [-84.0, -40.0, 14], [-108.0, -60.0, 17], [-136.0, -80.0, 20]]:
		for i: int in row[2]:
			var x: float = row[1] + i * 8.6
			var z: float = row[0] - i * 1.4
			if absf(x - Field.track(z).x) > 8.0 or z < -90.0:
				hedges.append(Vector4(x, Field.height(x, z) - 0.2, z, 2.2))
	Kit.cutout_crowd(self, "hedge", hedges)
	var ahead := Vector3(-sin(Kit.YAW), 0, -cos(Kit.YAW))
	var right := Vector3(cos(Kit.YAW), 0, -sin(Kit.YAW))
	var from := Vector3(15, 0, 17)
	_horizon("hills_far", 520, 170, -58.4, 0.0)
	_horizon("hills_mid", 380, 122, -42.4, 0.105)
	_horizon("hills_near", 250, 82, -28.4, -0.12)
	Kit.cutout(self, "village", from + ahead * 172 + right * 30 + Vector3.UP * 10, 17)


## A ring of hills around the viewer. `low` is its bottom edge, seen from eye height;
## `turn` slides the picture to the right of the station view, in radians.
func _horizon(name: String, radius: float, tall: float, low: float, turn: float) -> void:
	var picture := Kit.tex(name)
	var repeats := roundf(TAU * radius / (tall * picture.get_width() / picture.get_height()))
	var steps := 48
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in steps + 1:
		var a := (float(i) / steps - 0.5) * TAU # 0 is straight ahead in the station view
		var out := Vector3(sin(a - Kit.YAW), 0, -cos(a - Kit.YAW)) * radius
		for v: float in [0.0, 1.0]:
			st.set_uv(Vector2(0.5 + (a - turn) / TAU * repeats, v))
			st.add_vertex(out + Vector3.UP * (low + tall * (1.0 - v)))
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/horizon.gdshader")
	m.set_shader_parameter("picture", picture)
	var n := MeshInstance3D.new()
	n.mesh = st.commit()
	n.material_override = m
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)
	_hills.append(n)


func _leaves() -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * 0.17
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = Kit.tex("leaf")
	mat.vertex_color_use_as_albedo = true
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED # tumbling leaves stay lit through
	quad.material = mat
	# leaves lying on the ground
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = quad
	mm.instance_count = 900
	for i in mm.instance_count:
		var a := _rng.randf() * TAU
		var r := sqrt(_rng.randf())
		var p := Vector3(23.5 + cos(a) * r * 7.0, 0, -9 + sin(a) * r * 6.0)
		if i % 3 == 0:
			p = Vector3(_rng.randf_range(5.2, 15), 0, _rng.randf_range(-10, 11))
		elif i % 7 == 0:
			p = Vector3(_rng.randf_range(-6.5, -2.8), 0, _rng.randf_range(-18, 4))
		p.y = (0.92 if p.x < -2.4 else Field.height(p.x, p.z) + _rng.randf_range(0.03, 0.12))
		var b := Basis.from_euler(Vector3(-PI * 0.5 + _rng.randf_range(-0.4, 0.4), _rng.randf() * TAU, 0))
		mm.set_instance_transform(i, Transform3D(b, p))
		mm.set_instance_color(i, LEAVES[_rng.randi() % 4])
	var still := MultiMeshInstance3D.new()
	still.multimesh = mm
	still.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(still)
	# leaves on the wind
	var p := CPUParticles3D.new()
	p.mesh = quad
	p.amount = 70
	p.lifetime = 11.0
	p.preprocess = 11.0
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = Vector3(12, 3, 16)
	p.position = Vector3(18, 6, -4)
	p.direction = Vector3(-0.86, -0.1, -0.5)
	p.spread = 22.0
	p.initial_velocity_min = 0.9
	p.initial_velocity_max = 2.4
	p.gravity = Vector3(0, -0.12, 0)
	p.particle_flag_rotate_y = true
	p.angle_max = 360.0
	p.angular_velocity_min = -160.0
	p.angular_velocity_max = 160.0
	var ramp := Gradient.new()
	ramp.colors = PackedColorArray(LEAVES)
	ramp.offsets = PackedFloat32Array([0.0, 0.33, 0.66, 1.0])
	p.color_initial_ramp = ramp
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(p)
