extends Node3D
## The station dog: a corgi rendered in Blender (tools/corgi.py).
## Strolls between the crossing and the field, stopping to look around. No player control yet.

const SCALE := 2.0 ## dogs are the people here, so they are drawn large
const VIEW := 1.16 * SCALE ## keep VIEW, CENTRE and PITCH in step with tools/corgi.py
const CENTRE := 0.32 * SCALE
const PITCH := deg_to_rad(20.0)
## Ground covered per cycle (2 x reach / duty in tools/corgi.py), and the speeds that follow from filmed stride times.
const STRIDE := {"walk": 0.23 / (17.0 / 24.0) * SCALE, "run": 0.21 / (7.0 / 32.0) * SCALE}
const WALK_SPEED := 0.23 / (17.0 / 24.0) * SCALE / 0.83
const RUN_SPEED := 0.21 / (7.0 / 32.0) * SCALE / 0.25
const RUN_FROM := 2.6 ## above this speed it gallops
const BRAKE := 5.0
const DIRECTIONS := 16
const TURN := 2.6 ## how fast it swings round, radians per second
const FRAMES := {"walk": 24, "run": 16, "idle": 12}
const PATH: Array[Vector2] = [Vector2(6.9, 4.9), Vector2(8.4, 4.6), Vector2(10.6, 3.2), Vector2(12.0, 1.0), Vector2(13.6, -2.4), Vector2(14.9, -7.0), Vector2(14.0, -13.0)]

var _sheets := {}
var _skins: Array[ShaderMaterial] = []
var _curve := Curve3D.new()
var _along := 0.0
var _way := 1.0
var _wait := 2.5
var _heading := Kit.YAW + PI * 0.25
var _speed := 0.0
var _clock := 0.0
var _cycle := 0.0 ## strides so far


func _ready() -> void:
	for anim: String in FRAMES:
		_sheets[anim] = Kit.tex("corgi_" + anim)
	for i in PATH.size():
		var p := PATH[i]
		var slope := (PATH[mini(i + 1, PATH.size() - 1)] - PATH[maxi(i - 1, 0)]) * 0.17
		_curve.add_point(Vector3(p.x, 0, p.y), -Vector3(slope.x, 0, slope.y), Vector3(slope.x, 0, slope.y))
	Kit.contact(self, Vector3.ZERO, Vector2(1.7, 1.3), 0.6)
	var body := _quad("dog", Vector3(-PITCH, Kit.YAW, 0))
	body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var shadow := _quad("dog_shadow", Vector3(0, Kit.sun_yaw(), 0))
	shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY


func _quad(shader: String, turn: Vector3) -> MeshInstance3D:
	var mesh := QuadMesh.new()
	mesh.size = Vector2.ONE * VIEW
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % shader)
	if shader == "dog":
		m.set_shader_parameter("wind_map", Kit.tex("wind"))
	mesh.material = m
	_skins.append(m)
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.position.y = CENTRE
	n.rotation = turn
	add_child(n)
	return n


## The way the path runs from here.
func _course(length: float) -> float:
	var ahead := _curve.sample_baked(clampf(_along + 0.35, 0.0, length), true) - _curve.sample_baked(clampf(_along - 0.35, 0.0, length), true)
	return atan2(ahead.x * _way, ahead.z * _way)


func _process(delta: float) -> void:
	_clock += delta
	var length := _curve.get_baked_length()
	var left := length - _along if _way > 0.0 else _along
	var anim := "idle"
	var heading: float
	if _wait > 0.0:
		_wait -= delta
		heading = Kit.YAW + PI * 0.25 * _way # faces us, half turned to where it goes next
	elif _speed == 0.0 and absf(angle_difference(_heading, _course(length))) > 0.5:
		heading = _course(length) # turns to face the way first, then sets off
	else:
		# strolls out to the field, gallops home; brakes in time and never stops short
		var top := WALK_SPEED if _way > 0.0 else RUN_SPEED
		var brake := sqrt(2.0 * BRAKE * left)
		_speed = clampf(minf(_speed + (1.3 if _way > 0.0 else 6.0) * delta, brake), WALK_SPEED * 0.2, top)
		var step := minf(_speed * delta, left)
		_along += step * _way
		anim = "run" if _speed > RUN_FROM else "walk"
		_cycle += step / float(STRIDE[anim]) # follows distance, not time: paws stay where they are planted
		heading = _course(length)
		if left - step <= 0.001:
			_wait = 4.0
			_speed = 0.0
			_way = -_way
	var here := _curve.sample_baked(_along, true)
	position = Vector3(here.x, Field.height(here.x, here.z), here.z)
	_heading = rotate_toward(_heading, heading, TURN * maxf(1.0, _speed / 2.0) * delta)
	var row := posmod(roundi((_heading - Kit.YAW) / (TAU / DIRECTIONS)), DIRECTIONS)
	var frame := int((_clock / 1.3 if anim == "idle" else _cycle) * FRAMES[anim]) % int(FRAMES[anim])
	_skins[0].set_shader_parameter("shade", Scenery.shade(position + Vector3.UP * 0.6))
	for m in _skins:
		m.set_shader_parameter("sheet", _sheets[anim])
		m.set_shader_parameter("columns", float(FRAMES[anim]))
		m.set_shader_parameter("cell", Vector2(frame, row))
