class_name Field
extends Node3D
## The land: rolling ground, paths and the grass that moves in the wind.

const RECT := Vector3(-90, -170, 200) # x0, z0, size: keep in step with tools/make_art.py
const PATCH := 100.0 ## ground is cut into pieces this big, so those out of view are skipped
const HEIGHT_STEP := 2.0

# Grass is a fixed ring of tiles around the camera: its cost does not grow with the world.
const TILE := 12.0
const TUFTS := 20.0 ## per square metre close by
const FULL := 12.0 ## metres of full density
const REACH := 72.0 ## beyond this only the ground is painted as grass
const THIN := 1.3
const LEVELS := 10 ## each draws 0.7 of the tufts of the one before

var _levels: Array[MultiMesh] = []
var _tiles: Array[MultiMeshInstance3D] = []
var _where: Array[Vector2i] = []
var _ring := 2 * ceili(REACH / TILE) + 1
var _grassy: Image ## coarse, to skip bare tiles
var _seen := Vector2.INF
var _rng := RandomNumberGenerator.new()


static func height(x: float, z: float) -> float:
	var h := smoothstep(7.0, 24.0, x) * (sin(x * 0.075 + z * 0.05) * 0.8 + sin(z * 0.085 - x * 0.03) * 0.55)
	return h + smoothstep(-55.0, -170.0, z) * 13.0


## Middle of the railway, and points a given distance to its side.
static func track(z: float, side := 0.0) -> Vector3:
	var bend := maxf(-18.0 - z, 0.0)
	var slope := 0.024 * bend # dx/dz
	var n := Vector2(1.0, -slope).normalized()
	var x := 0.7 - 0.012 * bend * bend + n.x * side
	var zz := z + n.y * side
	return Vector3(x, height(x, zz), zz)


func _ready() -> void:
	_rng.seed = 11
	RenderingServer.global_shader_parameter_set("world_rect", RECT)
	var density := _density()
	_ground(density)
	_grass(density)


func _process(_delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam:
		var here := Vector2(cam.global_position.x, cam.global_position.z)
		if here.distance_to(_seen) > 1.0:
			_seen = here
			_follow(here)


func _density() -> Texture2D:
	var map := Kit.tex("grass_density").get_image()
	if map.is_compressed():
		map.decompress()
	map.clear_mipmaps()
	map.convert(Image.FORMAT_L8)
	# a trodden patch, so the dog's paws show
	var px := map.get_width() / RECT.z
	var mid := (Vector2(8.5, 5.4) - Vector2(RECT.x, RECT.y)) * px
	for y in range(int(mid.y - px * 1.25), int(mid.y + px * 1.25) + 1):
		for x in range(int(mid.x - px * 1.25), int(mid.x + px * 1.25) + 1):
			if Vector2(x, y).distance_to(mid) < px * 1.25:
				map.set_pixel(x, y, Color.BLACK)
	map.generate_mipmaps()
	_grassy = map.duplicate()
	_grassy.resize(int(RECT.z / 2.0), int(RECT.z / 2.0), Image.INTERPOLATE_TRILINEAR)
	return ImageTexture.create_from_image(map)


func _material(file: String, density: Texture2D) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % file)
	m.set_shader_parameter("ground_map", Kit.tex("ground"))
	m.set_shader_parameter("wind_map", Kit.tex("wind"))
	m.set_shader_parameter("density_map", density)
	m.set_shader_parameter("reach", REACH)
	return m


func _ground(density: Texture2D) -> void:
	var mat := _material("ground", density)
	var count := ceili(RECT.z / PATCH)
	var steps := int(PATCH / 2.5)
	for i in count * count:
		var corner := Vector2(RECT.x, RECT.y) + Vector2(i % count, i / count) * PATCH
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for k in (steps + 1) * (steps + 1):
			var x := corner.x + (k % (steps + 1)) * PATCH / steps
			var z := corner.y + (k / (steps + 1)) * PATCH / steps
			st.set_normal(Vector3(height(x - 1, z) - height(x + 1, z), 2.0, height(x, z - 1) - height(x, z + 1)).normalized())
			st.add_vertex(Vector3(x, height(x, z), z))
		for k in steps * steps:
			var a := k / steps * (steps + 1) + k % steps
			for v: int in [a, a + 1, a + steps + 2, a, a + steps + 2, a + steps + 1]:
				st.add_index(v)
		var n := MeshInstance3D.new()
		n.mesh = st.commit()
		n.material_override = mat
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(n)


## One tuft, one triangle per blade. Vertex colour: r = brightness, g = phase.
func _tuft(blades: int, half: float) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for b in blades:
		var a := (b + _rng.randf()) / blades * TAU
		var out := Vector3(cos(a), 0, sin(a))
		var root := out * _rng.randf_range(0.03, 0.2)
		var face := _rng.randf() * PI
		var side := Vector3(cos(face), 0, sin(face)) * half * _rng.randf_range(0.8, 1.2)
		var length := _rng.randf_range(0.6, 1.0)
		st.set_color(Color(_rng.randf(), _rng.randf(), 0))
		st.set_uv(Vector2(0, 0))
		st.add_vertex(root - side)
		st.add_vertex(root + side)
		st.set_uv(Vector2(0, 1))
		st.add_vertex(root + Vector3.UP * length + out * length * _rng.randf_range(0.1, 0.4))
	return st.commit()


func _grass(density: Texture2D) -> void:
	var cells := int(RECT.z / HEIGHT_STEP)
	var heights := Image.create(cells, cells, false, Image.FORMAT_RH)
	for i in cells * cells:
		var x := RECT.x + (i % cells + 0.5) * HEIGHT_STEP
		var z := RECT.y + (i / cells + 0.5) * HEIGHT_STEP
		heights.set_pixel(i % cells, i / cells, Color(height(x, z), 0, 0))
	var count := int(TUFTS * TILE * TILE)
	var mat := _material("grass", density)
	mat.set_shader_parameter("height_map", ImageTexture.create_from_image(heights))
	mat.set_shader_parameter("tufts", float(count))
	mat.set_shader_parameter("full", FULL)
	mat.set_shader_parameter("thin", THIN)
	# The R2 sequence: however many tufts are taken from the start, they lie evenly spread.
	var spots: Array[Transform3D] = []
	for i in count:
		var p := Vector2(fposmod(i * 0.7548776662, 1.0), fposmod(i * 0.5698402910, 1.0)) - Vector2.ONE * 0.5
		var grow := _rng.randf_range(0.34, 0.66)
		var wide := maxf(grow * 1.7, 0.8)
		var turn := Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3(wide, grow, wide))
		spots.append(Transform3D(turn, Vector3(p.x * TILE + _rng.randf_range(-0.1, 0.1), 0, p.y * TILE + _rng.randf_range(-0.1, 0.1))))
	var tuft := _tuft(4, 0.036)
	for level in LEVELS:
		_levels.append(Kit.multimesh(tuft, spots.slice(0, int(count * pow(2.0, -0.5 * level)))))
	for i in _ring * _ring:
		var n := MultiMeshInstance3D.new()
		n.material_override = mat
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.custom_aabb = AABB(Vector3(-TILE * 0.5 - 1, -3, -TILE * 0.5 - 1), Vector3(TILE + 2, 7, TILE + 2))
		n.visible = false
		add_child(n)
		_tiles.append(n)
		_where.append(Vector2i.MAX)


## Lays the ring of tiles around the viewer. A tile left behind is reused in front.
func _follow(here: Vector2) -> void:
	var mid := Vector2i((here / TILE).floor())
	var half := _ring / 2
	for i in _ring * _ring:
		var t := mid + Vector2i(i % _ring, i / _ring) - Vector2i(half, half)
		var slot := posmod(t.y, _ring) * _ring + posmod(t.x, _ring)
		var n := _tiles[slot]
		var centre := (Vector2(t) + Vector2.ONE * 0.5) * TILE
		if _where[slot] != t:
			_where[slot] = t
			n.position = Vector3(centre.x, height(centre.x, centre.y), centre.y)
			n.rotation.y = posmod(hash(t), 4) * PI * 0.5 # hides that every tile is the same
			n.set_meta("bare", _bare(centre))
		var gap := ((here - centre).abs() - Vector2.ONE * TILE * 0.5).max(Vector2.ZERO).length()
		n.visible = gap < REACH and not n.get_meta("bare")
		if n.visible:
			var keep := minf(pow(FULL / maxf(gap, 0.01), THIN), 1.0) * 1.15
			n.multimesh = _levels[clampi(floori(-2.0 * log(keep) / log(2.0)), 0, LEVELS - 1)]


func _bare(centre: Vector2) -> bool:
	var px := _grassy.get_width() / RECT.z
	var from := Vector2i(((centre - Vector2.ONE * TILE * 0.5 - Vector2(RECT.x, RECT.y)) * px).floor())
	var area := Rect2i(from, Vector2i.ONE * ceili(TILE * px + 1)).intersection(Rect2i(Vector2i.ZERO, _grassy.get_size()))
	for y in range(area.position.y, area.end.y):
		for x in range(area.position.x, area.end.x):
			if _grassy.get_pixel(x, y).r > 0.1:
				return false
	return true
