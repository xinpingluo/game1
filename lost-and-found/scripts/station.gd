extends Node3D
## Wagford station: building, canopy, platform and railway.

const FLOOR := 0.9
const WALL := 3.9
const Z0 := -15.0
const Z1 := 3.0
const FRONT := -7.0
const BACK := -13.0
const EDGE := -2.4

var _iron := Kit.flat_mat(Color("2c5346"), 0.7, 0.45)
var _white := Kit.flat_mat(Color("f3ecda"), 0.8)


func _ready() -> void:
	_platform()
	_building()
	_canopy()
	_furniture()
	_railway()
	Kit.merge(self)


func _platform() -> void:
	Kit.box(self, Vector3(-14, -0.2, -19), Vector3(EDGE - 0.12, FLOOR - 0.12, 14), Kit.world_mat("brick_red", Vector2(7.8, 3.4)))
	Kit.box(self, Vector3(-14, FLOOR - 0.12, -19), Vector3(EDGE - 0.3, FLOOR, 14), Kit.world_mat("paving", Vector2(4, 4)))
	Kit.box(self, Vector3(EDGE - 0.32, FLOOR - 0.14, -19.05), Vector3(EDGE, FLOOR + 0.01, 14), _white)


func _building() -> void:
	var top := FLOOR + WALL
	var stone := Kit.world_mat("stone", Vector2(9, 9))
	Kit.box(self, Vector3(BACK, FLOOR, Z0), Vector3(FRONT - 0.02, top, Z1), stone)
	var face := Kit.uv_mat("facade")
	Kit.quad(self, [Vector3(FRONT, top, Z1), Vector3(FRONT, top, Z0), Vector3(FRONT, FLOOR, Z0), Vector3(FRONT, FLOOR, Z1)], face)

	var mid := (FRONT + BACK) * 0.5
	var ridge := top + 2.7
	for z: float in [Z0, Z1]:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		st.set_normal(Vector3(0, 0, signf(z + 6)))
		for p in [Vector3(BACK, top, z), Vector3(mid, ridge, z), Vector3(FRONT, top, z)]:
			st.add_vertex(p)
		var gable := MeshInstance3D.new()
		gable.mesh = st.commit()
		gable.material_override = stone
		add_child(gable)
		# white barge boards
		for s: float in [-1.0, 1.0]:
			var a := Vector3(mid, ridge + 0.12, z)
			var b := Vector3(mid + s * 3.4, top - 0.26, z)
			var board := Kit.box(self, Vector3(-0.06, -0.13, -a.distance_to(b) * 0.5), Vector3(0.06, 0.13, a.distance_to(b) * 0.5), _white)
			board.position = (a + b) * 0.5 + Vector3(0, 0, signf(z + 6) * 0.4)
			board.look_at_from_position(board.position, board.position + (b - a), Vector3.FORWARD)
			board.rotate_object_local(Vector3.BACK, PI * 0.5)
	for s: float in [-1.0, 1.0]:
		var slate := Kit.uv_mat("slate", Vector2.ONE, 0.35)
		var eave := Vector3(mid + s * 3.45, top - 0.25, 0)
		var c: Array[Vector3] = [Vector3(mid, ridge + 0.1, Z1 + 0.4), Vector3(mid, ridge + 0.1, Z0 - 0.4), Vector3(eave.x, eave.y, Z0 - 0.4), Vector3(eave.x, eave.y, Z1 + 0.4)]
		if s < 0:
			c = [c[1], c[0], c[3], c[2]]
		Kit.quad(self, c, slate, Vector2(2.6, 0.62))
	Kit.box(self, Vector3(mid - 0.12, ridge, Z0 - 0.4), Vector3(mid + 0.12, ridge + 0.2, Z1 + 0.4), Kit.flat_mat(Color("9a5a44")))
	var cream := Kit.world_mat("brick_cream", Vector2(3.9, 3.4))
	for z: float in [-12.2, -2.4]:
		Kit.box(self, Vector3(mid - 0.45, ridge - 0.7, z - 0.7), Vector3(mid + 0.45, ridge + 1.5, z + 0.7), cream)
		Kit.box(self, Vector3(mid - 0.56, ridge + 1.5, z - 0.8), Vector3(mid + 0.56, ridge + 1.68, z + 0.8), _white)
		for k: float in [-0.36, 0.36]:
			var pot := CylinderMesh.new()
			pot.top_radius = 0.14
			pot.bottom_radius = 0.19
			pot.height = 0.6
			pot.radial_segments = 10
			pot.material = Kit.flat_mat(Color("c4693f"))
			var n := MeshInstance3D.new()
			n.mesh = pot
			n.position = Vector3(mid, ridge + 1.95, z + k)
			add_child(n)


func _canopy() -> void:
	var y1 := FLOOR + WALL - 0.02
	var y0 := y1 - 0.28
	var x1 := FRONT + 2.5
	var za := Z1 - 0.8
	var zb := Z0 + 0.8
	var lead := Kit.uv_mat("slate", Vector2.ONE, 0.35)
	Kit.quad(self, [Vector3(FRONT, y1, za), Vector3(FRONT, y1, zb), Vector3(x1, y0, zb), Vector3(x1, y0, za)], lead, Vector2(2.2, 0.28))
	var boards := StandardMaterial3D.new()
	boards.albedo_texture = Kit.tex("valance")
	boards.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	boards.alpha_antialiasing_mode = BaseMaterial3D.ALPHA_ANTIALIASING_ALPHA_TO_COVERAGE
	boards.roughness = 1.0
	var drop := 0.6
	Kit.quad(self, [Vector3(x1, y0 + 0.05, za), Vector3(x1, y0 + 0.05, zb), Vector3(x1, y0 - drop, zb), Vector3(x1, y0 - drop, za)], boards, Vector2(za - zb, 1) * Vector2(0.75, 1))
	for z: float in [za, zb]:
		Kit.quad(self, [Vector3(FRONT, y1, z), Vector3(x1, y0 + 0.05, z), Vector3(x1, y0 - drop, z), Vector3(FRONT, y1 - drop, z)], boards, Vector2(1.9, 1))
	for i in 5:
		var z := lerpf(za - 0.5, zb + 0.5, i / 4.0)
		var x := x1 - 0.35
		Kit.box(self, Vector3(x - 0.06, FLOOR, z - 0.06), Vector3(x + 0.06, y0, z + 0.06), _iron)
		Kit.contact(self, Vector3(x, FLOOR, z), Vector2(0.9, 0.9), 0.55)
		Kit.box(self, Vector3(x - 0.13, FLOOR, z - 0.13), Vector3(x + 0.13, FLOOR + 0.5, z + 0.13), _iron)
		for s: float in [-1.0, 1.0]: # brackets
			var b := Kit.box(self, Vector3(-0.04, -0.45, -0.04), Vector3(0.04, 0.45, 0.04), _iron)
			b.position = Vector3(x, y0 - 0.42, z + s * 0.3)
			b.rotation.x = s * PI * 0.25


func _furniture() -> void:
	var shade := Color(0.86, 0.82, 0.88)
	for c: Array in [[-6.5, -0.5, 0.9, 2.4], [-6.5, -9.7, 0.9, 2.4], [-5.7, -3.4, 1.5, 3.0], [-6.2, -7.0, 0.9, 0.9], [-5.9, -7.7, 0.9, 0.9]]:
		Kit.contact(self, Vector3(c[0], FLOOR, c[1]), Vector2(c[2], c[3]), 0.65)
	# the wall and the platform darken where they meet
	Kit.contact(self, Vector3(FRONT, FLOOR, (Z0 + Z1) * 0.5), Vector2(1.5, 21), 0.6)
	var face := PI * 0.5 # flat against the wall, looking at the rails
	Kit.sun_shadow(Kit.cutout(self, "bench", Vector3(-6.5, FLOOR, -0.5), 1.05, 0.0, shade, face))
	Kit.sun_shadow(Kit.cutout(self, "bench", Vector3(-6.5, FLOOR, -9.7), 1.05, 0.0, shade, face))
	Kit.sun_shadow(Kit.cutout(self, "trolley", Vector3(-5.7, FLOOR, -3.4), 1.6, 0.0, Color.WHITE, face - 0.35))
	Kit.sun_shadow(Kit.cutout(self, "churn", Vector3(-6.2, FLOOR, -7.0), 0.95, 0.0, shade, face - 0.4))
	Kit.sun_shadow(Kit.cutout(self, "churn", Vector3(-5.9, FLOOR, -7.7), 0.95, 0.0, shade, face - 0.4))
	Kit.sun_shadow(Kit.cutout(self, "sign", Vector3(-3.5, FLOOR, -17.0), 1.9, 0.0, Color.WHITE, 0.75))
	Kit.sun_shadow(Kit.cutout(self, "lamp", Vector3(-3.3, FLOOR, -14.9), 3.3))
	Kit.sun_shadow(Kit.cutout(self, "lamp", Vector3(-3.3, FLOOR, 3.4), 3.3))
	Kit.cutout(self, "signal", Field.track(-34, 5.0), 6.2) # its shadow is in the shade map


func _railway() -> void:
	var steel := Kit.flat_mat(Color("6f5650"))
	var shine := Kit.flat_mat(Color("c9c2ba"), 0.0, 0.9)
	var sleepers: Array[Transform3D] = []
	for side: float in [-1.75, 1.75]:
		for g: float in [-0.72, 0.72]:
			_ribbon(side + g, 0.07, 0.10, 0.25, steel)
			_ribbon(side + g, 0.035, 0.25, 0.262, shine)
		var z := 26.0
		while z > -80.0:
			var p := Field.track(z, side)
			var dir := Field.track(z - 0.5, side) - p
			sleepers.append(Transform3D(Basis(Vector3.UP, atan2(-dir.x, -dir.z)), p + Vector3.UP * 0.05))
			z -= 0.72
	var mesh := BoxMesh.new()
	mesh.size = Vector3(2.45, 0.12, 0.26)
	mesh.material = Kit.flat_mat(Color("5b4648"))
	Kit.crowd(self, mesh, sleepers)
	# boards where the footpath crosses
	var wood := Kit.flat_mat(Color("8f6b52"))
	for i in 7:
		Kit.box(self, Vector3(-2.3, 0.12, 4.0 + i * 0.3), Vector3(4.5, 0.235, 4.26 + i * 0.3), wood)


## A bar that follows the curve of the line.
func _ribbon(side: float, half: float, low: float, high: float, mat: Material) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var z := 26.0
	while z > -80.0:
		var a := Field.track(z, side - half)
		var b := Field.track(z, side + half)
		var c := Field.track(z - 2.0, side + half)
		var d := Field.track(z - 2.0, side - half)
		for f in [[Vector3.UP, a, high, d, high, c, high, b, high], [Vector3.RIGHT, b, high, c, high, c, low, b, low], [Vector3.BACK, a, high, b, high, b, low, a, low]]:
			var q := [f[1] + Vector3.UP * f[2], f[3] + Vector3.UP * f[4], f[5] + Vector3.UP * f[6], f[7] + Vector3.UP * f[8]]
			st.set_normal(f[0])
			for i: int in [0, 1, 2, 0, 2, 3]:
				st.add_vertex(q[i])
		z -= 2.0
	var n := MeshInstance3D.new()
	n.mesh = st.commit()
	n.material_override = mat
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)
