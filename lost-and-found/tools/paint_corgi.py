"""Renders the corgi as a watercolour comic drawing instead of fur, to frames for tools/pack_dog.py.
Only reads the .blend: poses made there reach the game, and nothing is saved back.

  blender -b blender/corgi.blend -P tools/paint_corgi.py -- --out DIR [--anim walk,run,idle]
          [--dirs 0,1,..15] [--frames 0,3] [--size 320] [--samples 16]

The hair is left out. The skin is plumped up to where the coat was, painted in clean patches,
and everything is plain colour: the wash, the two-tone shade and the ink line are all part of the paint.
"""
import argparse, math, os, sys, time
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--anim", default="walk,run,idle")
ap.add_argument("--dirs", default=",".join(map(str, range(16))))
ap.add_argument("--frames", default="")
ap.add_argument("--size", type=int, default=320)
ap.add_argument("--samples", type=int, default=16)
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

YAW = math.radians(25)                       # the game camera's angle, see scripts/kit.gd
SUN = Vector((0.93, 0.20, 0.42)).normalized()   # Kit.SUN in Blender's axes
ACTIONS = {"walk": (24, 0), "run": (16, .035), "idle": (12, 0)}   # sprite frames, and how far to stand back
INK = (.085, .030, .022)
LINE = .0042                                 # metres; one sprite pixel is 3.6 mm

V = lambda *a: np.array(a, float)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
sc = bpy.context.scene
rig, skin = bpy.data.objects["corgi_rig"], bpy.data.objects["corgi"]
bpy.data.objects.remove(bpy.data.objects["fur"])
if rig.mode != "OBJECT":
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="OBJECT")

# --- the head as corgi.py enlarged it, and a cuter shape on top -------------
NECK, BIG = V(0, -.330, .47), V(1.2, 1.12, 1.17)


def cute(p):
    """A broad head with full cheeks and a short, soft muzzle. Positions before the head was enlarged."""
    p = p.copy()
    snout = smooth(-.375, -.40, p[:, 1]) * smooth(.52, .49, p[:, 2])
    p[:, 1] += snout * (-.385 - p[:, 1]) * .34
    p[:, 0] *= 1 + .22 * snout
    cheek = np.exp(-(((np.abs(p[:, 0]) - .050) / .03) ** 2 + ((p[:, 1] + .350) / .035) ** 2 + ((p[:, 2] - .452) / .03) ** 2))
    p[:, 0] += np.sign(p[:, 0]) * cheek * .013
    p[:, 0] *= 1 + .13 * smooth(.535, .50, p[:, 2])
    return p


def to_big(p, w=1.0):
    return p + np.reshape(w, (-1, 1)) * (NECK + (p - NECK) * BIG - p)


def from_big(p, w=1.0):
    w = np.reshape(w, (-1, 1))
    return (p - w * NECK * (1 - BIG)) / (1 + w * (BIG - 1))


# --- paint ------------------------------------------------------------------
def math_(nt, op, *a):
    m = nt.nodes.new("ShaderNodeMath"); m.operation = op
    for i, x in enumerate(a):
        if isinstance(x, (int, float)):
            m.inputs[i].default_value = x
        else:
            nt.links.new(x, m.inputs[i])
    return m.outputs[0]


def ramp(nt, x, lo, hi, a=0.0, b=1.0):
    m = nt.nodes.new("ShaderNodeMapRange"); m.interpolation_type = "SMOOTHSTEP"
    nt.links.new(x, m.inputs[0])
    for i, v in enumerate((lo, hi, a, b)):
        m.inputs[i + 1].default_value = v
    return m.outputs[0]


def mix(nt, fac, a, b, mode="MIX"):
    m = nt.nodes.new("ShaderNodeMix"); m.data_type, m.blend_type = "RGBA", mode
    for s, x in ((0, fac), (6, a), (7, b)):
        if isinstance(x, (int, float)):
            m.inputs[s].default_value = x
        elif isinstance(x, tuple):
            m.inputs[s].default_value = (*x, 1)
        else:
            nt.links.new(x, m.inputs[s])
    return m.outputs[2]


def paint(name, color=None, wash=1.0, shade=1.0):
    """Watercolour: pigment pools and thins, dries darker at the edge, and shade is a second glaze."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    attr = lambda n: (lambda a: (setattr(a, "attribute_name", n), a)[1])(nt.nodes.new("ShaderNodeAttribute"))
    if color is None:
        base, where, edge = attr("paint").outputs["Color"], attr("rest").outputs["Vector"], attr("edge").outputs["Fac"]
    else:
        base, where, edge = color, nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], None

    def noise(scale, detail):
        n = nt.nodes.new("ShaderNodeTexNoise")
        nt.links.new(where, n.inputs["Vector"])
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale * (1 if color is None else .15), detail
        return n.outputs[0]

    big, fine = noise(13, 3), noise(75, 2)
    c = mix(nt, ramp(nt, big, .42, .70, 0, .22 * wash), base, (1, .95, .84))                    # thin, watery places
    c = mix(nt, ramp(nt, big, .50, .32, 0, .42 * wash), c, mix(nt, 1.0, c, (.80, .58, .50), "MULTIPLY"))   # pooled pigment
    c = mix(nt, ramp(nt, fine, .45, .72, 0, .16 * wash), c, (1, .97, .90))                      # paper grain
    if edge:
        c = mix(nt, math_(nt, "MULTIPLY", edge, .55), c, mix(nt, 1.0, c, (.66, .42, .36), "MULTIPLY"))
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0]); dot.inputs[1].default_value = SUN
    lit = math_(nt, "ADD", dot.outputs["Value"], math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", big, .5), .5))
    c = mix(nt, ramp(nt, lit, .06, -.06, 0, shade), c, mix(nt, 1.0, c, (.60, .55, .74), "MULTIPLY"))
    c = mix(nt, ramp(nt, lit, .68, .82, 0, .20 * shade), c, (1, .93, .74))
    e, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    if isinstance(c, tuple):
        e.inputs[0].default_value = (*c, 1)
    else:
        nt.links.new(c, e.inputs[0])
    nt.links.new(e.outputs[0], out.inputs[0])
    return m


def flat(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    e, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    e.inputs[0].default_value = (*color, 1)
    nt.links.new(e.outputs[0], out.inputs[0])
    return m


def ink_line():
    """A slightly larger shell seen only from inside: it peeps out around every shape as a drawn line."""
    m = flat("ink line", INK)
    nt = m.node_tree
    e, out = next(n for n in nt.nodes if n.type == "EMISSION"), next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    geo, clear, pick = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(geo.outputs["Backfacing"], pick.inputs[0])
    nt.links.new(e.outputs[0], pick.inputs[1]); nt.links.new(clear.outputs[0], pick.inputs[2])
    nt.links.new(pick.outputs[0], out.inputs[0])
    return m


LINER = ink_line()


def outline(ob, width):
    ob.data.materials.append(LINER)
    m = ob.modifiers.new("ink", "SOLIDIFY")
    m.thickness, m.offset, m.use_flip_normals, m.use_rim = width, 1, True, False
    m.material_offset = len(ob.data.materials) - 1


# --- body -------------------------------------------------------------------
me = skin.data
n = len(me.vertices)
co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
no = np.empty(n * 3); me.vertices.foreach_get("normal", no); no = no.reshape(-1, 3)
groups = {g.index for g in skin.vertex_groups if g.name in ("head", "ear.L", "ear.R")}
w = np.array([sum(g.weight for g in v.groups if g.group in groups) for v in me.vertices]).clip(0, 1)
p = from_big(co, w)
x, y, z = p.T
ax = np.abs(x)
head = np.maximum(smooth(-.255, -.30, y) * smooth(.40, .43, z), smooth(-.345, -.365, y) * smooth(.36, .38, z))
ear = smooth(.535, .555, z)
tail = smooth(.292, .315, y) * smooth(.30, .33, z)
wob = .007 * np.sin(x * 90 + z * 70) + .006 * np.sin(y * 80 - z * 60)

GOLD, DEEP, CREAM, WHITE, PINK = V(.86, .30, .050), V(.66, .185, .035), V(.95, .66, .33), V(.97, .93, .85), V(.95, .47, .40)
c, edge = np.tile(GOLD, (n, 1)), np.zeros(n)


def patch(color, m, wet=True):
    """One brush-filled area. Paint gathers along its rim."""
    global c, edge
    m = np.clip(m, 0, 1)
    c = c + (color - c) * m[:, None]
    edge = edge * (1 - m)
    if wet:
        edge = np.maximum(edge, 4 * m * (1 - m))


patch(DEEP, smooth(.335, .36, z + wob) * (1 - head) * (1 - tail) * .6, False)                    # saddle
patch(CREAM, smooth(.235, .265, y + wob) * smooth(.29, .26, z) * .8, False)                      # breeches
patch(WHITE, smooth(.150, .138, z + wob) * np.maximum(smooth(.075, .06, ax), smooth(.09, .07, y)))      # belly
patch(WHITE, smooth(-.222, -.236, y + wob) * smooth(.445, .43, z) * (1 - head))                  # bib
patch(WHITE, smooth(-.17, -.185, y + wob) * smooth(.325, .31, z) * smooth(.10, .085, ax))
patch(WHITE, smooth(-.195, -.21, y + wob) * smooth(-.315, -.300, y) * smooth(.335, .35, z) * (1 - head))   # collar of white
patch(WHITE, np.maximum(smooth(.098, .088, z + wob * .5) * np.maximum(smooth(-.10, -.11, y), smooth(.10, .11, y)), smooth(.075, .068, z)))   # socks
patch(WHITE, head * smooth(.450, .443, z + wob * .3 - ax * .10))                                 # cheeks and jaw
patch(WHITE, head * smooth(-.390, -.397, y + ax * .15) * smooth(.470, .462, z + ax * .15))                    # muzzle
patch(WHITE, head * smooth(.018, .013, ax * 1.15 - .16 * np.maximum(0, .485 - z) + wob * .1) * (1 - ear))   # blaze
patch(DEEP, ear * .45, False)
out = np.stack([np.sign(x) * math.sin(math.radians(48)), np.full(n, -math.cos(math.radians(48))), np.zeros(n)], 1)
patch(V(.95, .50, .20), ear * smooth(.35, .55, (no * out).sum(1)))                                           # inside of the ears
patch(CREAM, tail * smooth(.455, .47, z + wob))
patch(PINK, .40 * np.exp(-(((ax - .060) / .015) ** 2 + ((z - .452) / .012) ** 2) ** 1.5) * smooth(-.33, -.35, y), False)   # blush
patch(V(.99, .80, .52), np.exp(-(((ax - .036) / .0085) ** 2 + ((z - .5065 - (ax - .036) * -.25) / .0050) ** 2) ** 2) * head, False)   # brow dabs

# plump out to where the hair ended, in soft tufts on ruff, thighs and tail
puff = .011 + .013 * smooth(-.12, -.21, y) * (1 - head) * smooth(.15, .22, z) + .013 * smooth(.14, .24, y) * smooth(.13, .18, z) * (1 - tail)
puff *= smooth(.045, .13, z)
puff = puff * (1 - head) + .004 * head * (1 - smooth(-.375, -.39, y))
puff = puff * (1 - ear) + .001 * ear
around = np.arctan2(x, y - .345)
tuft = 1 - np.abs(np.sin(around * 2.5 + z * 38))                                     # a few big locks, like a brush dipped in cream
puff = puff * (1 - tail) + (.006 + .024 * smooth(.33, .41, z) * smooth(.535, .45, z) + .011 * tuft * smooth(.36, .42, z)) * tail
RING, AXIS = V(0, -.272, .372), V(0, -.573, .819)                                     # the collar presses the coat flat
puff *= 1 - .75 * smooth(.050, .018, np.abs((p - RING) @ AXIS)) * smooth(-.16, -.20, y)
shape = cute(p) * head[:, None] + p * (1 - head[:, None])
co = to_big(shape, w) + no * puff[:, None]
co[:, 2] += tail * smooth(.485, .512, z) * .030                                         # ends in a point
co[:, 1] -= tail * smooth(.485, .512, z) * .012
me.vertices.foreach_set("co", co.astype("f4").ravel())
me.attributes.new("paint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[c, np.ones(n)].astype("f4").ravel())
me.attributes.new("edge", "FLOAT", "POINT").data.foreach_set("value", edge.astype("f4"))
me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", p.astype("f4").ravel())
me.update()
me.materials.clear()
me.materials.append(paint("coat"))
soft = skin.modifiers.new("soft", "SMOOTH"); soft.factor, soft.iterations = .5, 4
outline(skin, LINE)

# --- face and uniform ---------------------------------------------------------
me.calc_loop_triangles()
tree = BVHTree.FromPolygons([Vector(v) for v in co], [list(f.vertices) for f in me.polygons])


def on_face(x, z, lift):
    """The spot on the face seen from the front at x, z (before enlarging)."""
    q = to_big(V(x, -.40, z)[None])[0]
    hit, normal, *_ = tree.ray_cast(Vector((q[0], -1, q[2])), Vector((0, 1, 0)))
    return hit + normal * lift, normal


def hang(ob, bone):
    ob.vertex_groups.new(name=bone).add(list(range(len(ob.data.vertices))), 1, "REPLACE")
    m = ob.modifiers.new("armature", "ARMATURE")
    m.object = rig
    ob.parent = rig


def spot(at, normal, size, mat, thick=.35, tilt=0.0):
    """A flat round dab lying on the face."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16)
    o = bpy.context.object
    face = normal.to_track_quat("Y", "Z").to_matrix().to_4x4()
    o.data.transform(Matrix.Translation(at) @ face @ Matrix.Rotation(tilt, 4, "Y") @ Matrix.Diagonal((size[0], size[0] * thick, size[1], 1)))
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    hang(o, "head")
    return o


def stroke(points, width, mat):
    """A tapered pen stroke over the face through points given as x, z."""
    cu = bpy.data.curves.new("stroke", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", width, 3
    s = cu.splines.new("NURBS")
    t = np.linspace(0, 1, 24)
    s.points.add(len(t) - 1)
    for i, u in enumerate(t):
        q = np.array(points, float)
        while len(q) > 1:                       # a smooth curve pulled towards the points in between
            q = q[:-1] * (1 - u) + q[1:] * u
        at, _ = on_face(*q[0], width * .3)
        s.points[i].co = (*at, 1)
        s.points[i].radius = .45 + .55 * math.sin(math.pi * u)
    s.use_endpoint_u = True
    o = bpy.data.objects.new("stroke", cu)
    bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
    bpy.ops.object.convert(target="MESH")
    o = bpy.context.object
    o.data.materials.clear(); o.data.materials.append(mat)
    hang(o, "head")


for o in [o for o in bpy.data.objects if o.name.startswith(("eye", "glint"))]:
    bpy.data.objects.remove(o)
looks = {"dark": ("nose", (.035, .016, .018), .5), "tongue": ("tongue", (.96, .47, .43), .6), "collar": ("collar", (.05, .22, .62), 1),
         "tag": ("tag", (.98, .66, .14), .6), "navy": ("navy", (.045, .075, .22), 1), "band": ("band", (.74, .075, .045), 1)}
dressed = {}
for o in [o for o in bpy.data.objects if o.type == "MESH" and o.parent == rig and o is not skin and "stroke" not in o.name]:
    key = o.data.materials[0].name.split(".")[0]
    if key not in dressed:
        name, color, wash = looks[key]
        dressed[key] = paint("painted " + name, color, wash)
    if o.name.startswith(("nose", "tongue")):          # they move with the shorter muzzle
        q = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", q)
        q = to_big(cute(from_big(q.reshape(-1, 3))))
        if o.name.startswith("nose"):
            q = q.mean(0) + (q - q.mean(0)) * V(.80, 1.05, .86) + V(0, .001, .002)
        else:                                           # hangs out in front instead of lying in an open mouth
            hinge = V(0, q[:, 1].mean() - .006, q[:, 2].max())
            q = (q - hinge) @ np.array(Matrix.Rotation(math.radians(62), 3, "X")).T * V(1.05, 1.12, 1) + hinge + V(0, -.0075, .001)
        o.data.vertices.foreach_set("co", q.astype("f4").ravel())
    if key == "tag" and o.name.startswith("tag"):
        o.data.transform(Matrix.Translation((0, -.004, 0)))
    if key == "collar":                                 # roomier, so it stays on top when the neck bends
        q = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", q)
        q = q.reshape(-1, 3) - RING
        q = RING + q * 1.02 + (q @ AXIS)[:, None] * AXIS * .15
        o.data.vertices.foreach_set("co", q.astype("f4").ravel())
    o.data.materials.clear()
    o.data.materials.append(dressed[key])
    outline(o, LINE * (.55 if key in ("tag", "tongue", "dark") else .8))

eye, white, ink = flat("eye", (.030, .012, .010)), flat("glint", (1, 1, 1)), flat("ink", INK)
for s in (-1, 1):
    at, nor = on_face(s * .0385, .4830, 0)
    nor = (nor + Vector((s * .20, -.35, 0))).normalized()    # both look ahead, at you
    side, up = Vector((1, 0, 0)), Vector((0, 0, 1))
    spot(at, nor, (.0145, .0165), eye, .5)
    spot(at + nor * .0058 + side * .0035 + up * .0050, nor, (.0050, .0053), white, .3)
    stroke([(0, .4385), (s * .003, .4240), (s * .026, .4190), (s * .037, .4300), (s * .0385, .4400)], .0021, ink)   # curled smile

# --- render -------------------------------------------------------------------
sc.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
sc.cycles.device = "CPU"
for kind in ("OPTIX", "HIP", "CUDA"):
    try:
        prefs.compute_device_type = kind
        prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            sc.cycles.device = "GPU"
            break
    except TypeError:
        pass
sc.cycles.samples, sc.cycles.use_adaptive_sampling, sc.cycles.use_denoising = A.samples, False, False
sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 0, 12
sc.render.resolution_x = sc.render.resolution_y = A.size
sc.render.resolution_percentage = 100
sc.render.film_transparent = sc.render.use_persistent_data = True
sc.view_settings.view_transform = "Standard"
sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
os.makedirs(A.out, exist_ok=True)
t0, done = time.time(), 0
for name in A.anim.split(","):
    act = bpy.data.actions[name]
    count, back = ACTIONS[name]
    rig.animation_data.action = act
    rig.animation_data.action_slot = act.slots[0]
    length = act.frame_end - act.frame_start
    for f in ([int(k) for k in A.frames.split(",")] if A.frames else range(count)):
        at = act.frame_start + length * f / count
        sc.frame_set(int(at), subframe=at % 1)
        for k in [int(d) for d in A.dirs.split(",")]:
            turn = YAW + k * math.pi / 8           # 0 faces the camera, then turns to its left
            rig.rotation_euler.z = turn
            rig.location = (-back * math.sin(turn), back * math.cos(turn), 0)
            sc.render.filepath = os.path.join(A.out, f"{name}_{k}_{f:02d}.png")
            bpy.ops.render.render(write_still=True)
            done += 1
print(f"painted {done} frames, {(time.time() - t0) / done:.2f}s each, on {sc.cycles.device}")
