class_name Shade
extends SubViewport
## Shadows of things that never move, drawn once from above into a map of the land.
## Ground, grass and walls look it up, so a thousand trees cost the same as one.

const DOTS := 8.0 ## map pixels per metre
const MAX_SIZE := 4096

static var _map: Image

var _trees: Array[Array] = [] ## [picture, foot, height]


## 0 in the sun, 1 in the shade. For things whose light is painted in.
static func at(p: Vector3) -> float:
	if _map == null:
		return 0.0
	# follow the sunbeam on to where it meets the ground
	var g := p - Kit.SUN * maxf(p.y - Field.height(p.x, p.z), 0.0) / Kit.SUN.y
	var sum := 0.0
	for o: Vector2 in [Vector2(-0.3, 0), Vector2(0.3, 0), Vector2(0, -0.3), Vector2(0, 0.3)]:
		var u := Vector2i((Vector2(g.x - Field.RECT.x, g.z - Field.RECT.y) + o) / Field.RECT.z * _map.get_width())
		if Rect2i(Vector2i.ZERO, _map.get_size()).has_point(u):
			sum += 1.0 - _map.get_pixelv(u).r
	return sum * 0.25


func add(picture: Texture2D, foot: Vector3, tall: float) -> void:
	_trees.append([picture, foot, tall])


## Call once, after everything was added.
func bake() -> void:
	_map = null
	size = Vector2i.ONE * mini(int(Field.RECT.z * DOTS), MAX_SIZE)
	disable_3d = true
	render_target_update_mode = SubViewport.UPDATE_ONCE
	var paper := ColorRect.new()
	paper.size = size
	add_child(paper)
	var canvas := Node2D.new()
	canvas.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	canvas.draw.connect(_paint.bind(canvas))
	add_child(canvas)
	await RenderingServer.frame_post_draw
	var image := get_texture().get_image()
	image.convert(Image.FORMAT_L8)
	image.generate_mipmaps()
	_map = image
	RenderingServer.global_shader_parameter_set("shade_map", ImageTexture.create_from_image(image))
	queue_free()


func _paint(canvas: Node2D) -> void:
	var px := size.x / Field.RECT.z
	var corner := Vector2(Field.RECT.x, Field.RECT.y)
	var dot := Kit.soft_dot()
	var side := Vector2(cos(Kit.sun_yaw()), -sin(Kit.sun_yaw()))
	var fall := -Vector2(Kit.SUN.x, Kit.SUN.z) / Kit.SUN.y # shadow per metre of height
	for t: Array in _trees:
		var picture: Texture2D = t[0]
		var foot := Vector2(t[1].x, t[1].z)
		var drop: float = t[2]
		for i in 3: # the ground may rise or sink on the way
			var p := foot + fall * drop
			drop = maxf(t[2] + t[1].y - Field.height(p.x, p.y), 0.0)
		var half: Vector2 = side * t[2] * picture.get_width() / picture.get_height() * 0.5
		var tip := foot + fall * drop
		var c := PackedVector2Array([tip - half, tip + half, foot + half, foot - half])
		for i in 4:
			c[i] = (c[i] - corner) * px
		canvas.draw_polygon(c, PackedColorArray([Color.BLACK]), PackedVector2Array([Vector2.ZERO, Vector2(1, 0), Vector2.ONE, Vector2(0, 1)]), picture)
		var r: float = t[2] * 0.13 # darker right at the foot
		canvas.draw_texture_rect(dot, Rect2((foot - Vector2.ONE * r - corner) * px, Vector2.ONE * r * 2.0 * px), false, Color(0, 0, 0, 0.6))
