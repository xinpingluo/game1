class_name Kit
## Small helpers for building the world from code.

const YAW := deg_to_rad(25.0) ## camera heading; cut-outs face it
const SUN := Vector3(0.93, 0.42, -0.20) ## towards the sun; keep in step with tools/corgi.py
const CELL := 40.0 ## built things are drawn in areas this big
const WIDE_CELL := 160.0 ## and flat pictures: so few triangles that fewer draw calls matter more

static var _materials := {}


static func sun_yaw() -> float:
	return atan2(SUN.x, SUN.z)


static func tex(name: String) -> Texture2D:
	return load("res://art/%s.png" % name)


static func _surface() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/surface.gdshader")
	m.set_shader_parameter("wind_map", tex("wind"))
	return m


## Equal requests share one material, so the pieces using it can be merged.
static func _shared(key: Array, params: Dictionary) -> ShaderMaterial:
	if not _materials.has(key):
		var m := _surface()
		for k: String in params:
			m.set_shader_parameter(k, params[k])
		_materials[key] = m
	return _materials[key]


## Material that lays a texture on in world metres.
static func world_mat(name: String, metres: Vector2) -> ShaderMaterial:
	return _shared([name, metres], {"picture": tex(name), "metres": metres})


## Material that follows the mesh's own UVs.
static func uv_mat(name: String, repeat := Vector2.ONE, shine := 0.15) -> ShaderMaterial:
	return _shared([name, repeat, shine], {"picture": tex(name), "by_uv": true, "uv_repeat": repeat, "shine": shine})


## Plain colour; `wear` chips the paint.
static func flat_mat(color: Color, wear := 0.0, shine := 0.2) -> ShaderMaterial:
	return _shared([color, wear, shine], {"tint": color, "wear": wear, "shine": shine})


static func soft_dot() -> GradientTexture2D:
	var g := Gradient.new()
	g.colors = PackedColorArray([Color.WHITE, Color(1, 1, 1, 0.45), Color(1, 1, 1, 0)])
	g.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	return t


## Soft dark patch where something meets the ground.
static func contact(parent: Node3D, at: Vector3, size: Vector2, dark := 0.5) -> void:
	if not _materials.has(dark):
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.albedo_texture = soft_dot()
		m.albedo_color = Color(0.08, 0.06, 0.12, dark)
		m.render_priority = -1
		_materials[dark] = m
	var q := QuadMesh.new()
	q.size = size
	q.orientation = PlaneMesh.FACE_Y
	q.material = _materials[dark]
	var n := MeshInstance3D.new()
	n.mesh = q
	n.position = at + Vector3.UP * 0.025
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(n)


static func multimesh(mesh: Mesh, where: Array[Transform3D]) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = where.size()
	for i in where.size():
		mm.set_instance_transform(i, where[i])
	return mm


## Many copies of one mesh. A MultiMesh is drawn whole or not at all, so it is split by area.
static func crowd(parent: Node3D, mesh: Mesh, where: Array[Transform3D], cell := CELL) -> void:
	var cells := {}
	for t in where:
		var key := _cell(t.origin, cell)
		if not cells.has(key):
			cells[key] = [] as Array[Transform3D]
		cells[key].append(t)
	for key: Vector2i in cells:
		var n := MultiMeshInstance3D.new()
		n.multimesh = multimesh(mesh, cells[key])
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(n)


## Many upright pictures of one kind. `spots` holds x, y, z of the foot, and the height.
static func cutout_crowd(parent: Node3D, name: String, spots: Array[Vector4], sway := 0.0) -> void:
	var where: Array[Transform3D] = []
	for s in spots:
		where.append(Transform3D(Basis(Vector3.UP, YAW).scaled(Vector3.ONE * s.w), Vector3(s.x, s.y, s.z)))
	crowd(parent, _cutout_mesh(name, 1.0, sway, Color.WHITE), where, WIDE_CELL)


static func _cell(p: Vector3, cell := CELL) -> Vector2i:
	return Vector2i(floori(p.x / cell), floori(p.z / cell))


## Joins the parent's still, built pieces that share a material and an area into one mesh each.
## The Compatibility renderer never does this by itself, and every piece costs a draw call.
static func merge(parent: Node3D) -> void:
	var groups := {}
	for n in parent.get_children():
		if n is MeshInstance3D and _mat_of(n) in _materials.values():
			var key := [_mat_of(n), n.cast_shadow, _cell(n.position)]
			if not groups.has(key):
				groups[key] = []
			groups[key].append(n)
	for key: Array in groups:
		var st := SurfaceTool.new()
		for n: MeshInstance3D in groups[key]:
			var one := SurfaceTool.new() # gives every piece an index, or appending loses it
			one.create_from(n.mesh, 0)
			one.index()
			st.append_from(one.commit(), 0, n.transform)
			n.free()
		var all := MeshInstance3D.new()
		all.mesh = st.commit()
		all.material_override = key[0]
		all.cast_shadow = key[1]
		parent.add_child(all)


static func _mat_of(n: MeshInstance3D) -> Material:
	return n.material_override if n.material_override else n.mesh.surface_get_material(0)


static func box(parent: Node3D, from: Vector3, to: Vector3, mat: Material) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = (to - from).abs()
	mesh.material = mat
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.position = (from + to) * 0.5
	parent.add_child(n)
	return n


## Four corners: top-left, top-right, bottom-right, bottom-left.
static func quad(parent: Node3D, c: Array[Vector3], mat: Material, uv := Vector2.ONE) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_normal((c[1] - c[0]).cross(c[3] - c[0]).normalized() * -1.0)
	var uvs := [Vector2.ZERO, Vector2(uv.x, 0), uv, Vector2(0, uv.y)]
	for i: int in [0, 1, 2, 0, 2, 3]:
		st.set_uv(uvs[i])
		st.add_vertex(c[i])
	var n := MeshInstance3D.new()
	n.mesh = st.commit()
	n.material_override = mat
	parent.add_child(n)
	return n


static func _cutout_mesh(name: String, height: float, sway: float, tint: Color) -> QuadMesh:
	var t := tex(name)
	var mesh := QuadMesh.new()
	mesh.size = Vector2(height * t.get_width() / t.get_height(), height)
	mesh.center_offset = Vector3(0, height * 0.5, 0)
	mesh.subdivide_depth = 1 if sway > 0.0 else 0
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/cutout.gdshader")
	m.set_shader_parameter("picture", t)
	m.set_shader_parameter("sway", sway)
	m.set_shader_parameter("tint", Vector3(tint.r, tint.g, tint.b))
	mesh.material = m
	return mesh


## A painted picture standing upright, its bottom edge at `at`.
static func cutout(parent: Node3D, name: String, at: Vector3, height: float, sway := 0.0, tint := Color.WHITE, yaw := YAW) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = _cutout_mesh(name, height, sway, tint)
	n.position = at
	n.rotation.y = yaw
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(n)
	return n


## Flat pictures would cast thin shadows in side light, so a hidden copy faces the sun.
static func sun_shadow(picture: MeshInstance3D) -> void:
	var s: MeshInstance3D = picture.duplicate()
	s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	picture.get_parent().add_child(s)
	s.global_rotation = Vector3(0, sun_yaw(), 0)
