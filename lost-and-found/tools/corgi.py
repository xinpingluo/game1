"""Builds the corgi as a Blender file with a real armature. Runs inside Blender 4.5 LTS:

  blender -b --factory-startup -P tools/corgi.py -- --save blender/corgi.blend [--hairs 90000] [--force]

This makes the dog once: body, coat, armature, and first "walk", "run" and "idle" actions as keyframes.
To add one action to an existing file and leave everything else in it alone:

  blender -b blender/corgi.blend -P tools/corgi.py -- --save blender/corgi.blend --add run

After that the .blend is the master: open it, edit in Pose Mode, save, and render with
tools/render_corgi.py. Running this again would throw such edits away, so it needs --force.

Everything is in metres at real corgi size. Rest pose faces -Y, Z is up.
The light and camera angles are the game's own (see scripts/main.gd, scripts/kit.gd),
so the painted light on the fur agrees with the world whichever way the dog turns.
"""
import argparse, math, os, sys, time
import bpy
import numpy as np
from mathutils import Matrix, Vector, kdtree

ap = argparse.ArgumentParser()
ap.add_argument("--save", required=True)
ap.add_argument("--hairs", type=int, default=90000)
ap.add_argument("--force", action="store_true")
ap.add_argument("--add", default="")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
if os.path.exists(A.save) and not A.force and not A.add:
    sys.exit(A.save + " exists and may hold hand-made poses. Use --force to replace it.")

# --- shared with the game -------------------------------------------------
YAW, PITCH = math.radians(25), math.radians(20)
SUN = (0.93, 0.42, -0.20)       # Godot direction towards the sun
LENGTH = {"walk": 24, "run": 32, "idle": 36}   # frames on the timeline; 29 a second is true speed, the run is then in slow motion
VIEW, CENTRE = 1.16, 0.32       # metres shown by one square frame, height of its middle

rng = np.random.default_rng(3)
V = lambda *a: np.array(a, float)
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

# --- skeleton: name -> (start, end, reach) --------------------------------
J = {}
for s, n in ((-1, "R"), (1, "L")):
    J["fu" + n] = (V(s * .072, -.190, .220), V(s * .076, -.135, .145), .036)
    J["fl" + n] = (V(s * .076, -.135, .145), V(s * .068, -.175, .062), .026)
    J["fp" + n] = (V(s * .068, -.175, .062), V(s * .068, -.200, .020), .028)
    J["hu" + n] = (V(s * .068, .190, .230), V(s * .078, .130, .150), .055)
    J["hl" + n] = (V(s * .078, .130, .150), V(s * .070, .235, .085), .032)
    J["hp" + n] = (V(s * .070, .235, .085), V(s * .070, .205, .020), .028)
    J["ear" + n] = (V(s * .050, -.322, .525), V(s * .078, -.322, .628), .042)
    J["fs" + n] = (V(s * .050, -.135, .345), V(s * .080, -.195, .225), .058)   # shoulder blade
J["chest"] = (V(0, -.22, .26), V(0, -.08, .26), .125)
J["loin"] = (V(0, -.02, .26), V(0, .06, .26), .125)
J["pelvis"] = (V(0, .10, .26), V(0, .26, .26), .125)
J["neck"] = (V(0, -.23, .32), V(0, -.300, .42), .105)
J["head"] = (V(0, -.330, .47), V(0, -.440, .44), .075)
J["tail1"] = (V(0, .285, .310), V(0, .345, .365), .030)
J["tail2"] = (V(0, .345, .365), V(0, .362, .440), .030)
J["tail3"] = (V(0, .362, .440), V(0, .325, .500), .030)
BONES = list(J)
EAR = math.radians(48)


def seg_dist(p, a, b):
    t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * (b - a)), axis=1)


def ear_out(s):
    """The way an ear opens: forwards and outwards."""
    return V(s * math.sin(EAR), -math.cos(EAR), 0)


# --- body shape -----------------------------------------------------------
def build_body():
    balls = []

    def ball(c, r):
        balls.append((c, r if hasattr(r, "__len__") else (r, r, r)))

    def limb(a, b, r0, r1, n=7):
        for i in range(n):
            t = i / (n - 1)
            ball(a + (b - a) * t, r0 + (r1 - r0) * t)

    ball((0, -.160, .228), (.106, .140, .128))           # deep chest: the elbows sit inside it
    ball((0, -.245, .255), (.088, .075, .108))
    ball((0, .02, .240), (.102, .185, .118))
    ball((0, .185, .248), (.108, .120, .120))
    limb(V(0, -.17, .262), V(0, .20, .264), .096, .097, 14)          # level back, no waist
    limb(J["neck"][0], J["neck"][1], .108, .080)
    ball((0, -.335, .478), (.076, .078, .064))
    for s, n in ((-1, "R"), (1, "L")):
        ball((s * .070, -.165, .262), (.046, .060, .082))   # shoulder blade and its muscle
        ball((s * .040, -.352, .450), (.040, .052, .042))
        ball((s * .024, -.392, .490), (.024, .022, .018))
        limb(J["fu" + n][0], J["fu" + n][1], .052, .036)
        limb(J["fl" + n][0], J["fl" + n][1], .040, .032)
        ball((s * .068, -.193, .024), (.029, .040, .023))
        limb(J["hu" + n][0], J["hu" + n][1], .080, .056)
        limb(J["hl" + n][0], J["hl" + n][1], .044, .027)
        limb(J["hp" + n][0], J["hp" + n][1], .027, .025)
        ball((s * .070, .195, .022), (.028, .040, .022))
        a, b = J["ear" + n][0], J["ear" + n][1]
        out = ear_out(s)
        across = V(-out[1], out[0], 0)
        for i in range(13):                                 # cupped, and turned outwards
            t = i / 12
            w = .047 * math.sqrt(max(0, 1 - (t * .97) ** 2.4)) * (.80 + .20 * math.sin(math.pi * min(1, t * 1.3))) + .002
            for u in np.linspace(-1, 1, 11):
                ball(a + (b - a) * t + across * u * w - out * .015 * (1 - u * u) * (1 - t * .5), .0075)
    limb(V(0, -.385, .452), V(0, -.452, .446), .036, .024)   # muzzle
    limb(V(0, -.370, .418), V(0, -.432, .404), .022, .014)   # open lower jaw
    limb(J["tail1"][0], J["tail1"][1], .030, .024, 5)
    limb(J["tail2"][0], J["tail2"][1], .024, .020, 5)
    limb(J["tail3"][0], J["tail3"][1], .020, .010, 5)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1)
    unit_ball = bpy.context.object
    bv = np.array([v.co for v in unit_ball.data.vertices])
    bf = [list(p.vertices) for p in unit_ball.data.polygons]
    bpy.data.objects.remove(unit_ball)
    vs, fs = [], []
    for c, r in balls:
        k = len(vs) * len(bv)
        vs.append(bv * np.array(r) + np.array(c))
        fs += [[i + k for i in f] for f in bf]
    me = bpy.data.meshes.new("corgi")
    me.from_pydata(np.concatenate(vs).tolist(), [], fs)
    ob = bpy.data.objects.new("corgi", me)
    bpy.context.collection.objects.link(ob)
    m = ob.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size = "VOXEL", .0055
    m = ob.modifiers.new("s", "SMOOTH")
    m.factor, m.iterations = .5, 9
    dg = bpy.context.evaluated_depsgraph_get()
    done = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = done
    done.polygons.foreach_set("use_smooth", [True] * len(done.polygons))
    return ob


def weights(p):
    """Soft bone weights from distance to each bone, measured in bone widths."""
    w = np.stack([np.exp(-1.7 * (seg_dist(p, a, b) / r) ** 2) for a, b, r in (J[k] for k in BONES)], 1)
    # a limb only holds its own side; ears only what is above the skull
    for i, k in enumerate(BONES):
        if k[-1] in "LR":
            w[:, i] *= smooth(-.005, .02, p[:, 0] * (1 if k[-1] == "L" else -1))
        if k.startswith("ear"):
            w[:, i] *= smooth(.515, .555, p[:, 2]) * 6
        if k[:2] in ("fu", "hu"):
            w[:, i] *= smooth(.27, .19, p[:, 2])
        if k[:2] == "fl":
            w[:, i] *= smooth(.150, .105, p[:, 2])
        if k[:2] == "fs":
            w[:, i] *= 1.8 * smooth(.13, .20, p[:, 2]) * smooth(-.27, -.22, p[:, 1])
    w += 1e-9
    return w / w.sum(1, keepdims=True)


# --- coat: colour, length and lie of the hair, from the rest position ------
GOLD, DEEP, CREAM, WHITE, PINK = V(.68, .27, .058), V(.46, .165, .038), V(.88, .62, .31), V(.97, .95, .91), V(.86, .56, .46)


def coat(p, n):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    ax = np.abs(x)
    wob = .008 * np.sin(x * 90 + z * 70) + .006 * np.sin(y * 110 - z * 60)
    mix = lambda a, b, t: a + (b - a) * np.clip(t, 0, 1)[:, None]
    head = np.maximum(smooth(-.255, -.30, y) * smooth(.40, .43, z), smooth(-.345, -.365, y) * smooth(.36, .38, z))
    ear = smooth(.535, .555, z)
    tail = smooth(.292, .315, y) * smooth(.30, .33, z)
    under = np.maximum(smooth(-.275, -.24, y) * smooth(-.085, -.115, y), smooth(.085, .115, y)) * smooth(.030, .045, ax)
    legs = np.maximum(smooth(.110, .088, z) * under, smooth(.075, .065, z))
    c = np.tile(GOLD, (len(p), 1))
    c = mix(c, DEEP, smooth(.32, .37, z) * (1 - head) * (1 - tail) * .55)       # darker saddle
    c = mix(c, CREAM, smooth(.20, .285, y) * smooth(.31, .20, z) * .7)         # pale breeches
    c = mix(c, CREAM, smooth(.17, .12, z) * .45)
    c = mix(c, WHITE, smooth(.150, .125, z + wob) * np.maximum(smooth(.075, .05, ax), smooth(.09, .06, y)))                               # belly
    c = mix(c, WHITE, smooth(-.215, -.245, y + wob) * smooth(.445, .42, z) )    # chest and bib
    c = mix(c, WHITE, smooth(-.17, -.20, y + wob) * smooth(.335, .30, z) * smooth(.105, .07, ax))
    c = mix(c, WHITE, smooth(-.185, -.215, y + wob) * smooth(-.315, -.290, y) * smooth(.33, .355, z) * (1 - head) * .92)   # white collar
    blade = np.exp(-((y + .085 + (z - .26) * .35 + wob) / .020) ** 2) * smooth(.15, .19, z) * smooth(.345, .31, z)
    c = mix(c, CREAM, blade * .55)                                                # paler hair in the groove behind the shoulder
    c = mix(c, WHITE, legs)
    c = mix(c, WHITE, head * smooth(.452, .438, z + wob * .5 - ax * .10))       # cheeks and jaw
    c = mix(c, WHITE, head * smooth(-.392, -.405, y + ax * .15))                # muzzle
    c = mix(c, WHITE, head * smooth(.017, .009, ax + wob * .25) * (1 - ear))    # blaze
    c = mix(c, DEEP, ear * .35)
    inner = ear * smooth(.30, .62, (n * np.where((x > 0)[:, None], ear_out(1), ear_out(-1))).sum(1))
    c = mix(c, PINK, inner * .85)
    c = mix(c, CREAM, tail * smooth(.44, .50, z) * .8)
    c = c * rng.normal(1, .08, (len(p), 1))

    ln = np.full(len(p), .031)
    ln += .026 * smooth(-.10, -.22, y) * (1 - head) * smooth(.15, .22, z)       # ruff
    ln += .028 * smooth(.14, .25, y) * smooth(.12, .18, z) * (1 - tail)         # breeches
    ln += .016 * smooth(.19, .14, z)
    ln = ln * (1 - legs) + .008 * legs
    ln += .012 * legs * smooth(.060, .085, z) * (n[:, 1] > .2)                     # feathering behind the legs
    ln = np.where(z < .045, .005, ln)
    face = .0085 + .016 * smooth(.040, .075, ax) * smooth(.475, .44, z) * smooth(-.385, -.35, y)
    face = face * (1 - smooth(-.385, -.41, y)) + .0038 * smooth(-.385, -.41, y)
    ln = ln * (1 - head) + face * head
    ln = ln * (1 - ear) + (.0065 - .003 * inner) * ear
    ln = ln * (1 - tail) + .046 * tail
    ln *= rng.uniform(.72, 1.12, len(p))

    # lie: backwards along the body, down the chest and legs, away from the nose on the face
    d = np.tile(V(0, 1, -.38), (len(p), 1))
    d = mix(d, V(0, .25, -1), smooth(-.20, -.25, y))
    d = mix(d, V(0, .20, -1), legs)
    d = mix(d, V(0, .55, -1), smooth(.20, .27, y) * smooth(.33, .27, z))
    d = d * (1 - head[:, None]) + unit(p - V(0, -.47, .455) + V(0, 0, 0)) * head[:, None]
    d = d * (1 - ear[:, None]) + V(0, .1, 1) * ear[:, None]
    along = np.where((z < .37)[:, None], V(0, .6, .6), np.where((z < .44)[:, None], V(0, .1, 1), V(0, -.7, .8)))
    d = d * (1 - tail[:, None]) + along * tail[:, None]
    lift = .33 + .25 * tail + .12 * smooth(-.16, -.24, y) * (1 - head) - .12 * head
    return c.clip(0, 1), ln, unit(d), lift


def groom(me, count):
    """Rest-pose strands: roots follow the skin, tips gather into soft clumps."""
    me.calc_loop_triangles()
    vco = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", vco); vco = vco.reshape(-1, 3)
    vno = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("normal", vno); vno = vno.reshape(-1, 3)
    tri = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", tri); tri = tri.reshape(-1, 3)
    a, b, c = vco[tri[:, 0]], vco[tri[:, 1]], vco[tri[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    # the short-haired face needs finer cover than the body
    mid = (a + b + c) / 3
    dense = area * (1 + 1.6 * smooth(-.27, -.32, mid[:, 1]) * smooth(.38, .42, mid[:, 2]))
    f = rng.choice(len(tri), count, p=dense / dense.sum())
    u, v = rng.random(count), rng.random(count)
    k = u + v > 1
    u[k], v[k] = 1 - u[k], 1 - v[k]
    bary = np.stack([1 - u - v, u, v], 1)
    root = np.einsum("ij,ijk->ik", bary, vco[tri[f]])
    nor = unit(np.einsum("ij,ijk->ik", bary, vno[tri[f]]))
    keep = np.ones(count, bool)
    for s in (-1, 1):
        keep &= np.linalg.norm(root - V(s * .0345, -.4015, .4835), axis=1) > .0160   # eyes
    keep &= np.linalg.norm((root - V(0, -.476, .456)) / V(1, 1, .8), axis=1) > .015   # nose
    keep &= ~((root[:, 1] < -.385) & (np.abs(root[:, 2] - .4225) < .011) & (np.abs(root[:, 0]) < .03))  # mouth
    root, nor = root[keep], nor[keep]
    col, ln, lie, lift = coat(root, nor)
    lie = unit(lie - nor * (lie * nor).sum(1, keepdims=True))
    lie = unit(lie + rng.normal(0, .16, lie.shape))
    P = 6
    t = np.linspace(0, 1, P)[None, :, None]
    L = ln[:, None, None]
    # rises from the skin, then lies over and sags a little
    pts = root[:, None] + L * (nor[:, None] * (lift[:, None, None] * (t - .45 * t ** 2) * 1.5) + lie[:, None] * (.35 * t + .65 * t ** 2) + V(0, 0, -.22) * t ** 3)
    # clumping
    g = rng.choice(len(root), len(root) // 26, replace=False)
    kd = kdtree.KDTree(len(g))
    for i, j in enumerate(g):
        kd.insert(root[j], i)
    kd.balance()
    near = g[np.array([kd.find(r)[1] for r in root])]
    hold = (.62 * smooth(.008, .03, ln))[:, None, None] * t ** 1.4
    pts = pts * (1 - hold) + pts[near] * hold
    pts += rng.normal(0, .035, pts.shape) * L * t
    col *= (1 + .16 * (rng.random(len(root))[near] - .5))[:, None]
    return root, pts, col.clip(0, 1), ln, near, f[keep], bary[keep], vco, vno


# --- motion ---------------------------------------------------------------
def rot(axis, ang, at):
    m = np.eye(4)
    m[:3, :3] = np.array(Matrix.Rotation(ang, 3, axis))
    m[:3, 3] = at - m[:3, :3] @ at
    return m


def move(v):
    m = np.eye(4); m[:3, 3] = v
    return m


_h = J["head"][0]
HEAD_SIZE = move(_h) @ np.diag([1.2, 1.12, 1.17, 1]) @ move(-_h)   # big, friendly head


def turn_to(a0, b0, a1, b1):
    """Carries bone a0-b0 onto a1-b1, turning only in the side plane."""
    ang = math.atan2(*(b1 - a1)[[2, 1]]) - math.atan2(*(b0 - a0)[[2, 1]])
    return move(a1 - a0) @ rot("X", ang, a0)


def apply(m, p):
    return m[:3, :3] @ p + m[:3, 3]


def keys(q, *pts):
    """Smooth value through (time, value) pairs."""
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if q <= b:
            return x + (y - x) * float(smooth(a, b, q))
    return pts[-1][1]


# Gait tables. start = when each foot lands, duty = share of the stride it stays down,
# reach = half the distance a planted paw travels under the body.
# WALK was measured from a corgi filmed side-on on a treadmill: stride 0.83 s, paws down about
# 72 %, each hind paw landing about a quarter stride before the front paw on its own side.
WALK = dict(start={"hR": 0, "fR": .25, "hL": .5, "fL": .75}, duty=17 / 24, reach=.115, keys=(0, 3, 6, 10, 14, 17, 19, 20, 22, 23))
# RUN was measured from a corgi filmed at 240 fps: a gallop with two moments in the air, one gathered
# (.34 to .56) and one stretched (.88 to 1). Stride about 0.23 s. Front paws right-left, hind paws left-right.
RUN = dict(start={"fR": 0, "fL": 4 / 32, "hL": 18 / 32, "hR": 21 / 32}, duty=7 / 32, reach=.105, keys=(0, 2, 5, 7, 9, 12, 15, 19, 22, 25, 28, 30))
GAIT = {"walk": WALK, "run": RUN}


def foot_path(front, q):
    """Paw offset from rest and how far the wrist or heel is rolled over the toes."""
    g = WALK
    duty, R = g["duty"], g["reach"]
    y, z, curl = 0.0, 0.0, 0.0
    if q < duty:                                            # planted: carried back at ground speed
        s = q / duty
        y = -R + 2 * R * s
        curl = keys(s, (0, -.10), (.15, 0), (.62, .08), (1, .50 if front else .55))
        z = .006 * float(smooth(.85, 1, s))
    else:
        s = (q - duty) / (1 - duty)
        y = R - 2 * R * keys(s, (0, 0), (.92, 1.03), (1, 1))
        if front:                                           # wrist folds right back, then flicks straight
            z = keys(s, (0, .006), (.42, .050), (.82, .020), (1, 0))
            curl = keys(s, (0, .50), (.38, 1.45), (.80, .05), (1, -.10))
        else:                                               # hind paw swings low and flat
            z = keys(s, (0, .006), (.45, .026), (.85, .012), (1, 0))
            curl = keys(s, (0, .55), (.35, .62), (.85, .0), (1, -.10))
    return V(0, y + (.006 if front else .008), z), curl


def run_path(front, q):
    """The same for the gallop, where a paw spends most of the stride in the air."""
    duty, R = RUN["duty"], RUN["reach"]
    mid = .034 if front else -.008                             # hind paws land well under the belly
    if q < duty:
        s = q / duty
        return V(0, mid - R + 2 * R * s, .006 * float(smooth(.7, 1, s))), keys(s, (0, -.10), (.4, .05), (1, .60))
    s = (q - duty) / (1 - duty)
    if front:   # folds up under the chest, stays tucked, then reaches out
        path = ((0, mid + R, .006, .60), (.12, .135, .045, 1.15), (.28, .100, .072, 1.55), (.50, .020, .082, 1.45), (.70, -.080, .085, .90), (.88, -.135, .050, .05), (1, mid - R, 0, -.10))
    else:       # trails out behind with the sole showing, then swings through under the body
        path = ((0, mid + R, .006, .60), (.09, .165, .065, 1.15), (.20, .205, .125, 1.65), (.34, .175, .105, 1.45), (.60, .035, .048, .60), (.84, -.110, .030, .10), (1, mid - R, 0, -.10))
    y, z, curl = (keys(s, *[(k[0], k[i]) for k in path]) for i in (1, 2, 3))
    return V(0, y, z), curl


def pose(anim, t):
    """Bone matrices for time t in 0..1."""
    w = 2 * math.pi
    c = lambda at, n=1: math.cos(n * w * (t - at))
    M = {}
    mid = V(0, 0, .26)
    drop, loin = 0, V(.007 * c(.10), 0, -.004 * c(.24, 2)) * (anim == "walk")
    if anim == "walk":
        # Each end of the body rises over its own standing leg, so front and back rock in turn.
        # The rump swings over the hind leg that carries it: the corgi waddle.
        chest = move(V(-.006 * c(.62), 0, .0055 * c(.12, 2) - .013)) @ rot("Y", .040 * c(.62), mid) @ rot("Z", .045 * c(.26), V(0, -.15, .26))
        pelvis = move(V(-.012 * c(.36), 0, .0065 * c(.36, 2) - .013)) @ rot("Y", .095 * c(.36), mid) @ rot("Z", .085 * c(0), V(0, .10, .26))
        nod, neck_down = .030 * c(.20, 2), .40
        turn, lean, flap = -.045 * c(.30), -.030 * c(.64), .035 * c(.28, 2)
        wag, late, loll = .30 * c(.42), .34 * c(.54), .05 * c(.35, 2)
    elif anim == "run":
        # The back works like a spring: it rounds while all legs are gathered and opens as the hind legs push.
        # The chest rises on the push, the rump rises while the front legs carry.
        lift = .014 * c(.45, 2) - .006
        dip = .15 * c(.20) + .06 * c(.46)
        chest = move(V(0, -.018 * c(.97), .020 * c(.76) + lift)) @ rot("X", dip, V(0, -.08, .26)) @ rot("Y", .025 * c(.10), mid) @ rot("Z", .03 * c(.05), V(0, -.15, .26))
        pelvis = move(V(0, .038 * c(.97), .020 * c(.05) + lift)) @ rot("X", .30 * c(.96) + .06, V(0, .09, .26)) @ rot("Y", .035 * c(.70), mid) @ rot("Z", .04 * c(.62), V(0, .10, .26))
        loin = V(0, 0, .013 * c(.47) + .003)
        nod, neck_down = -.8 * dip + .05 * c(.20), .54       # the head stays level while the body rocks
        turn, lean, flap = 0, .02 * c(.10), .42 + .36 * c(.72)   # ears stand on the front legs, fold back on the push
        wag, late, loll, drop = .10 * c(.2), .12 * c(.35), .22 * c(.32), -.75 + .28 * c(.12)
    else:
        chest = move(V(0, 0, .0015 * math.sin(w * t)))
        pelvis = move(V(.004 * math.sin(3 * w * t - .3), 0, 0)) @ rot("Z", .03 * math.sin(3 * w * t - .3), V(0, .1, .26))
        nod, neck_down = .02 * math.sin(w * t + .5), 0
        turn, lean, flap = 0, .06 * math.sin(w * t), 0
        wag, late, loll = .55 * math.sin(3 * w * t), .55 * math.sin(3 * w * t - .8), .10 * math.sin(3 * w * t - 1)
    M["chest"], M["pelvis"] = chest, pelvis
    # the loin bridges the two ends: it gives a little between steps and bends sideways as the hips swing
    M["loin_shift"] = move(loin)
    M["tag"] = rot("X", .15 * math.sin(2 * w * t), V(0, -.384, .33))
    M["tongue"] = rot("X", .16 + loll, HEAD_SIZE[:3, :3] @ V(0, -.405, .418) + HEAD_SIZE[:3, 3])
    h = J["head"][0]
    M["neck"] = chest @ rot("X", nod * .5 + neck_down, J["neck"][0])
    M["head"] = M["neck"] @ rot("X", nod * .5 - neck_down * .85, h) @ rot("Y", lean, h) @ rot("Z", turn, h)
    for n, s in (("L", 1), ("R", -1)):
        f = flap if anim != "idle" else .10 * max(0, math.sin(w * t + s)) ** 6
        M["ear" + n] = M["head"] @ rot("X", -f, J["ear" + n][0]) @ rot("Y", s * abs(f) * .5, J["ear" + n][0])
    M["tag"], M["tongue"] = M["neck"] @ M["tag"], M["head"] @ M["tongue"]
    M["tail1"] = pelvis @ rot("Y", wag * .5, J["tail1"][0]) @ rot("Z", wag * .4, J["tail1"][0]) @ rot("X", drop, J["tail1"][0])
    M["tail2"] = M["tail1"] @ rot("Y", late * .45, J["tail2"][0])
    M["tail3"] = M["tail2"] @ rot("Y", late * .45, J["tail3"][0])
    for leg in ("fL", "fR", "hL", "hR"):
        k, n = leg
        front = k == "f"
        a0, b0 = J[k + "u" + n][:2]
        c0, e0 = J[k + "p" + n][:2]
        foot, curl = V(0, 0, 0), 0.0
        if anim != "idle":
            foot, curl = (run_path if anim == "run" else foot_path)(front, (t - GAIT[anim]["start"][leg]) % 1)
        a1 = apply(chest if front else pelvis, a0)
        if front:                                           # the shoulder blade slides with the leg
            slide = V(0, .40 * foot[1], .10 * max(foot[2], 0))
            a1 = a1 + slide
            top, low = J["fs" + n][:2]                      # it pivots near the withers, and its top edge
            load = max(0.0, 1 - abs(foot[1]) / .10) * (foot[2] < .008) * (anim != "idle")   # rises over a loaded leg
            M["fs" + n] = turn_to(top, low, apply(chest, top) - slide * .22 + V(0, 0, .010 * load), apply(chest, low) + slide)
        M["paw" + leg] = move(foot) @ rot("X", curl, e0)    # the toes are the pivot; IK bends the leg to suit
    return M


# --- scene ----------------------------------------------------------------
def material(name, color, rough=.6, attr=None, coat_w=0.0, soft=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat_w
    if soft:                                        # light passing through ears and tongue
        b.inputs["Subsurface Weight"].default_value = soft
        b.inputs["Subsurface Radius"].default_value = (1, .32, .16)
        b.inputs["Subsurface Scale"].default_value = .012
    noise = m.node_tree.nodes.new("ShaderNodeTexNoise")   # nothing real is evenly shiny
    noise.inputs["Scale"].default_value = 140
    span = m.node_tree.nodes.new("ShaderNodeMapRange")
    span.inputs["To Min"].default_value, span.inputs["To Max"].default_value = rough * .7, min(1, rough * 1.4)
    m.node_tree.links.new(noise.outputs[0], span.inputs[0])
    m.node_tree.links.new(span.outputs[0], b.inputs["Roughness"])
    if attr:
        n = m.node_tree.nodes.new("ShaderNodeAttribute")
        n.attribute_name = attr
        m.node_tree.links.new(n.outputs["Color"], b.inputs["Base Color"])
    return m


def fur_material():
    """Hair that scatters light inside: lit edges glow when the sun is behind them."""
    m = bpy.data.materials.new("fur")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    h = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    h.model, h.parametrization = "CHIANG", "COLOR"
    h.inputs["Roughness"].default_value = .42
    h.inputs["Radial Roughness"].default_value = .55
    h.inputs["Random Roughness"].default_value = .25
    h.inputs["Coat"].default_value = .1
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = "col"
    nt.links.new(a.outputs["Color"], h.inputs["Color"])
    nt.links.new(h.outputs[0], out.inputs["Surface"])
    return m


def bead(name, c, r, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20)
    o = bpy.context.object
    o.name = name
    o.data.transform(Matrix.Translation(c) @ Matrix.Diagonal((*r, 1)))
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


# --- armature ------------------------------------------------------------
NAME = {"chest": "chest", "pelvis": "hips", "loin": "loin", "neck": "neck", "head": "head", "tail1": "tail.1", "tail2": "tail.2", "tail3": "tail.3"}
for _n in "LR":
    NAME.update({"ear" + _n: "ear." + _n, "fs" + _n: "shoulder." + _n,
                 "fu" + _n: "upper_arm." + _n, "fl" + _n: "forearm." + _n, "fp" + _n: "front_paw." + _n,
                 "hu" + _n: "thigh." + _n, "hl" + _n: "shin." + _n, "hp" + _n: "hind_paw." + _n})


KNEE = {"forearm.": (math.radians(-110), math.radians(58)), "shin.": (math.radians(-60), math.radians(110))}


def aim_legs(ob):
    """IK: each leg reaches for its paw, and its elbow or knee points at an aim bone so it cannot splay.
    The aim bones tilt with the chest and the hips, which keeps them square to the leg even in a gallop."""
    legs = (("upper_arm.", "forearm.", "front_paw.", "elbow_aim.", 1, "chest"), ("thigh.", "shin.", "hind_paw.", "knee_aim.", -1, "hips"))
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    E = ob.data.edit_bones
    for up, lo, paw, aim, side, body in legs:
        for n in "LR":
            e = E.get(aim + n) or E.new(aim + n)
            e.head = E[lo + n].head + Vector((0, side * .5, 0))
            e.tail = e.head + Vector((0, 0, .05))
            e.parent, e.use_deform = E[body], False
    bpy.ops.object.mode_set(mode="POSE")
    P = ob.pose.bones
    for up, lo, paw, aim, side, body in legs:
        for n in "LR":
            b = P[lo + n]
            k = b.constraints.get("reach the paw") or b.constraints.new("IK")
            k.name, k.target, k.subtarget, k.chain_count, k.use_stretch = "reach the paw", ob, paw + n, 2, False
            k.pole_target, k.pole_subtarget, k.pole_angle, k.iterations = ob, aim + n, math.radians(90 * side), 2000
            P[up + n].lock_ik_y = False
            b.lock_ik_y = b.lock_ik_z = b.use_ik_limit_x = True     # elbow and knee are hinges with an end
            b.ik_min_x, b.ik_max_x = KNEE[lo]
            for c in ob.data.collections:
                if c.name.startswith("Helpers"):
                    c.assign(P[aim + n].bone)


def build_armature():
    """Spine chain, shoulder blades that carry the front legs, IK legs moved by paw controls, tail chain."""
    ob = bpy.data.objects.new("corgi_rig", bpy.data.armatures.new("corgi_rig"))
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    E = ob.data.edit_bones

    def bone(name, a, b, parent=None, connect=False, deform=True):
        e = E.new(name)
        e.head, e.tail = Vector(a), Vector(b)
        d = (e.tail - e.head).normalized()
        e.align_roll(Vector((1, 0, 0)).cross(d))            # every bone bends about its own X
        if parent:
            e.parent, e.use_connect = E[parent], connect
        e.use_deform = deform

    bone("root", (0, .20, 0), (0, -.20, 0), deform=False)
    bone("torso", (0, .10, .26), (0, -.10, .26), "root", deform=False)
    bone("chest", (0, -.06, .26), (0, -.22, .26), "torso")
    bone("hips", (0, .10, .26), (0, .26, .26), "torso")
    bone("loin", *J["loin"][:2], "torso")
    bone("neck", *J["neck"][:2], "chest")
    bone("head", *J["head"][:2], "neck")
    at = apply(HEAD_SIZE, V(0, -.405, .418))
    bone("tongue", at, at + V(0, -.05, 0), "head")
    bone("tag", V(0, -.384, .33), V(0, -.384, .30), "neck")
    bone("tail.1", *J["tail1"][:2], "hips")
    bone("tail.2", *J["tail2"][:2], "tail.1", True)
    bone("tail.3", *J["tail3"][:2], "tail.2", True)
    for n in "LR":
        bone("ear." + n, *J["ear" + n][:2], "head")
        bone("shoulder." + n, *J["fs" + n][:2], "chest")
        for k, up, lo, paw, parent in (("f", "upper_arm.", "forearm.", "front_paw.", "shoulder." + n), ("h", "thigh.", "shin.", "hind_paw.", "hips")):
            a, b = J[k + "u" + n][:2]
            c, e = J[k + "p" + n][:2]
            bone(up + n, a, b, parent)
            bone(lo + n, b, c, up + n, True)
            ctrl = ("front_paw_ctrl." if k == "f" else "hind_paw_ctrl.") + n
            bone(ctrl, V(e[0], e[1], 0) + V(0, 0, e[2]), V(e[0], e[1] - .07, e[2]), "root", deform=False)
            bone(paw + n, c, e, ctrl)                       # turns about the toes; its top is where the leg must reach
    bpy.ops.object.mode_set(mode="POSE")
    P = ob.pose.bones
    for b in P:
        b.rotation_mode = "XYZ"
    aim_legs(ob)
    k = P["loin"].constraints.new("ARMATURE")
    k.name = "between chest and hips"
    for t in ("chest", "hips"):
        g = k.targets.new()
        g.target, g.subtarget, g.weight = ob, t, .5

    # handles you can see and grab; helper bones go in a hidden collection
    def shape(name, verts, edges):
        m = bpy.data.meshes.new(name)
        m.from_pydata(verts, edges, [])
        o = bpy.data.objects.new(name, m)
        shapes.objects.link(o)
        return o

    shapes = bpy.data.collections.new("handle_shapes")
    bpy.context.scene.collection.children.link(shapes)
    ring = [(math.cos(a), 0, math.sin(a)) for a in np.linspace(0, 2 * math.pi, 33)[:-1]]
    circle = shape("handle_ring", ring, [(i, (i + 1) % 32) for i in range(32)])
    sole = [(x, y, 0) for x, y in ((-.5, -.35), (.5, -.35), (.5, .8), (0, 1.15), (-.5, .8))]
    foot = shape("handle_paw", sole, [(i, (i + 1) % 5) for i in range(5)])
    shapes.hide_render = True
    bpy.context.view_layer.layer_collection.children["handle_shapes"].exclude = True
    size = {"root": .34, "torso": .24, "chest": .19, "hips": .19, "loin": .16, "neck": .16, "head": .15, "tail.1": .06, "tail.2": .055, "tail.3": .05,
            "ear.L": .05, "ear.R": .05, "shoulder.L": .06, "shoulder.R": .06, "tongue": .03, "tag": .03}
    main_c, help_c = ob.data.collections.new("Controls"), ob.data.collections.new("Helpers (legs follow the paws)")
    for b in P:
        if b.name in size:
            b.custom_shape, b.use_custom_shape_bone_size = circle, False
            b.custom_shape_scale_xyz = [size[b.name]] * 3
            if b.name == "root":
                b.custom_shape_rotation_euler.x = math.pi / 2
        elif "ctrl" in b.name:
            b.custom_shape, b.use_custom_shape_bone_size = foot, False
            b.custom_shape_scale_xyz = [.085] * 3
        (main_c if b.custom_shape else help_c).assign(b.bone)
        b.color.palette = "THEME01" if b.name.endswith(".L") else "THEME04" if b.name.endswith(".R") else "THEME09"
    help_c.is_visible = False
    ob.show_in_front = True
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def bake(ob, anim):
    """Writes the measured motion as keyframes: eight body poses a stride, and each paw where it lands, rolls, lifts and folds."""
    act = bpy.data.actions.new(anim)
    act.use_fake_user = True
    ob.animation_data_create().action = act
    n = LENGTH[anim]
    rest = {b.name: np.array(b.matrix_local) for b in ob.data.bones}
    P = ob.pose.bones
    inv = np.linalg.inv
    # bone, its matrix in pose(), its parent's matrix in pose()
    body = [("chest", "chest", None), ("hips", "pelvis", None), ("neck", "neck", "chest"), ("head", "head", "neck"), ("tongue", "tongue", "head"), ("tag", "tag", "neck"),
            ("tail.1", "tail1", "pelvis"), ("tail.2", "tail2", "tail1"), ("tail.3", "tail3", "tail2"), ("ear.L", "earL", "head"), ("ear.R", "earR", "head")]
    step = n // 8 if anim != "idle" else 3
    jobs = [(b, m, p, set(range(0, n + 1, step))) for b, m, p in body]
    for leg in ("fL", "fR", "hL", "hR"):
        at = {0, n}
        if anim in GAIT:
            land = round(GAIT[anim]["start"][leg] * n)
            at |= {(land + e) % n for e in GAIT[anim]["keys"]}
        jobs.append((("front" if leg[0] == "f" else "hind") + "_paw_ctrl." + leg[1], "paw" + leg, None, at))
        if leg[0] == "f":
            jobs.append(("shoulder." + leg[1], "fs" + leg[1], "chest", at))
    for name, m, parent, at in jobs:
        b = P[name]
        for f in sorted(at):
            M = pose(anim, (f % n) / n)
            want = M[m] if parent is None else inv(M[parent]) @ M[m]
            loc, q, _ = Matrix((inv(rest[name]) @ want @ rest[name]).tolist()).decompose()
            b.location, b.rotation_euler = loc, q.to_euler("XYZ")
            b.keyframe_insert("location", frame=f, group=name)
            b.keyframe_insert("rotation_euler", frame=f, group=name)
    for f in range(0, n + 1, step):
        b = P["loin"]
        b.location = Vector(rest["loin"][:3, :3].T @ pose(anim, (f % n) / n)["loin_shift"][:3, 3])
        b.keyframe_insert("location", frame=f, group="loin")
    act.use_frame_range, act.frame_start, act.frame_end, act.use_cyclic = True, 0, n, True
    for fc in act.fcurves:
        fc.modifiers.new("CYCLES")
        paw = "paw_ctrl" in fc.data_path
        for k in fc.keyframe_points:
            k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED" if not paw else "AUTO"
        if anim in GAIT and paw and fc.data_path.endswith("location"):       # a planted paw moves back at the speed of the ground
            leg = ("f" if "front" in fc.data_path else "h") + fc.data_path.split('"')[1][-1]
            land, down = round(GAIT[anim]["start"][leg] * n), round(GAIT[anim]["duty"] * n)
            for k in fc.keyframe_points:
                if (k.co.x - land) % n < down:
                    k.interpolation = "LINEAR"
        fc.update()
    return act


def check(ob, anim):
    """How far the armature strays from the measured gait, and how much a planted paw slides."""
    sc = bpy.context.scene
    g = GAIT[anim]
    n, worst, reach, down = LENGTH[anim], 0, (0, ""), round(g["duty"] * LENGTH[anim])
    speed = 2 * g["reach"] / g["duty"] / n
    seen = {}
    for f in range(n):
        sc.frame_set(f)
        M = pose(anim, f / n)
        rest = ob.data.bones
        for name, m in (("chest", "chest"), ("hips", "pelvis"), ("head", "head"), ("front_paw.L", "pawfL"), ("hind_paw.R", "pawhR"), ("shoulder.L", "fsL")):
            want = apply(M[m], np.array(rest[name].tail_local))
            worst = max(worst, float(np.linalg.norm(want - np.array(ob.pose.bones[name].tail))))
        for k, lo, paw in (("f", "forearm.", "front_paw."), ("h", "shin.", "hind_paw.")):
            for s in "LR":
                reach = max(reach, ((ob.pose.bones[lo + s].tail - ob.pose.bones[paw + s].head).length, f"{paw}{s} frame {f}"))
                q = (f - round(g["start"][k + s] * n)) % n
                if q <= down:
                    seen.setdefault(k + s, []).append(ob.pose.bones[paw + s].tail.y - speed * q)
    slide = max(max(v) - min(v) for v in seen.values())
    print("check %s: largest difference from the measured gait %.1f mm, leg to paw gap %.1f mm (%s), planted paw slide %.1f mm" % (anim, worst * 1000, reach[0] * 1000, reach[1], slide * 1000))


def fur_nodes(length):
    """Fur follows the moving skin, then a breeze and the bounce of each step run through it."""
    g = bpy.data.node_groups.new("fur", "GeometryNodeTree")
    g.is_modifier = True
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for name, v in (("Cycle length", float(length)), ("Bounces per cycle", 2.0), ("Bounce", 1.0), ("Preview share", .3)):
        g.interface.new_socket(name, in_out="INPUT", socket_type="NodeSocketFloat").default_value = v
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, link = g.nodes, g.links.new
    gi, go = N.new("NodeGroupInput"), N.new("NodeGroupOutput")

    def math_(op, *a):
        m = N.new("ShaderNodeMath"); m.operation = op
        for i, x in enumerate(a):
            if isinstance(x, (int, float)):
                m.inputs[i].default_value = x
            else:
                link(x, m.inputs[i])
        return m.outputs[0]

    def attr(name):
        a = N.new("GeometryNodeInputNamedAttribute"); a.data_type = "FLOAT"; a.inputs["Name"].default_value = name
        return a.outputs["Attribute"]

    # the viewport shows a share of the hairs so posing stays quick
    view = N.new("GeometryNodeIsViewport").outputs[0]
    drop = N.new("GeometryNodeDeleteGeometry"); drop.domain = "CURVE"
    link(gi.outputs["Geometry"], drop.inputs["Geometry"])
    both = N.new("FunctionNodeBooleanMath"); both.operation = "AND"
    link(view, both.inputs[0]); link(math_("GREATER_THAN", attr("pick"), gi.outputs["Preview share"]), both.inputs[1])
    link(both.outputs[0], drop.inputs["Selection"])
    on = N.new("GeometryNodeDeformCurvesOnSurface")
    link(drop.outputs[0], on.inputs[0])

    w = math_("MULTIPLY", math_("DIVIDE", N.new("GeometryNodeInputSceneTime").outputs["Frame"], gi.outputs["Cycle length"]), 2 * math.pi)
    ph, y, ln = attr("phase"), attr("along"), attr("length")
    tip = math_("MULTIPLY", math_("POWER", N.new("GeometryNodeSplineParameter").outputs["Factor"], 1.6), ln)
    puff = math_("SINE", math_("ADD", math_("SUBTRACT", math_("MULTIPLY", w, gi.outputs["Bounces per cycle"]), math_("MULTIPLY", y, 9.0)), math_("MULTIPLY", ph, .35)))
    gust = math_("ADD", 1.0, math_("MULTIPLY", .6, math_("SINE", math_("SUBTRACT", math_("ADD", w, math_("MULTIPLY", ph, .5)), math_("MULTIPLY", y, 6.0)))))
    v = N.new("ShaderNodeCombineXYZ")
    link(math_("MULTIPLY", math_("MULTIPLY", gust, -.10), tip), v.inputs[0])
    link(math_("MULTIPLY", math_("MULTIPLY", gust, .05), tip), v.inputs[1])
    link(math_("MULTIPLY", math_("MULTIPLY", math_("MULTIPLY", puff, .10), gi.outputs["Bounce"]), tip), v.inputs[2])
    put = N.new("GeometryNodeSetPosition")
    link(on.outputs[0], put.inputs["Geometry"]); link(v.outputs[0], put.inputs["Offset"])
    link(put.outputs[0], go.inputs[0])
    return g


def bind(ob, rig, bone=None):
    """Follows the armature; whole objects hang on one bone."""
    if bone:
        ob.vertex_groups.new(name=bone).add(list(range(len(ob.data.vertices))), 1, "REPLACE")
    m = ob.modifiers.new("armature", "ARMATURE")
    m.object = rig
    ob.parent = rig


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    skin = build_body()
    me = skin.data
    t0 = time.time()
    roots, hair, col, ln, near, tri, bary, vco, vno = groom(me, A.hairs)
    print("strands", len(roots), "groom %.1fs" % (time.time() - t0))
    W, Wh = weights(vco), weights(roots)
    sc_col = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    vc = coat(vco, vno)[0] * .75
    vc[(vco[:, 1] < -.385) & (np.abs(vco[:, 2] - .4225) < .011)] = V(.05, .012, .014)   # inside of the mouth
    sc_col.data.foreach_set("color", np.c_[vc, np.ones(len(vc))].ravel())
    me.materials.clear()
    me.materials.append(material("skin", (.5, .3, .2), .9, "col", soft=.5))

    # the big head becomes part of the resting shape
    big = lambda p, share: p + share * (p @ HEAD_SIZE[:3, :3].T + HEAD_SIZE[:3, 3] - p)
    on_head = [i for i, k in enumerate(BONES) if k == "head" or k.startswith("ear")]
    me.vertices.foreach_set("co", big(vco, W[:, on_head].sum(1)[:, None]).astype("f4").ravel())
    hair = big(hair, Wh[:, on_head].sum(1)[:, None, None])
    for n in "LR":
        a, b, r = J["ear" + n]
        J["ear" + n] = (apply(HEAD_SIZE, a), apply(HEAD_SIZE, b), r)
    me.update()

    rig = build_armature()
    for i, k in enumerate(BONES):
        g = skin.vertex_groups.new(name=NAME[k])
        for v in np.nonzero(W[:, i] > .004)[0]:
            g.add([int(v)], float(W[v, i]), "REPLACE")
    bind(skin, rig)
    skin.add_rest_position_attribute = True
    # every face gets its own small square of UV space, so each hair knows its spot on the skin
    side = math.ceil(math.sqrt(len(me.polygons)))
    uv = np.zeros((len(me.loops), 2))
    for p in me.polygons:
        k = p.loop_total
        cx, cy = p.index % side, p.index // side
        for j in range(k):
            a = 2 * math.pi * (j + .5) / k
            uv[p.loop_start + j] = ((cx + .5 + .42 * math.cos(a)) / side, (cy + .5 + .42 * math.sin(a)) / side)
    me.uv_layers.new(name="hair_roots").data.foreach_set("uv", uv.astype("f4").ravel())
    lt = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("loops", lt); lt = lt.reshape(-1, 3)
    root_uv = np.einsum("ij,ijk->ik", bary, uv[lt[tri]])

    n, P = hair.shape[:2]
    cu = bpy.data.hair_curves.new("fur")
    cu.add_curves([P] * n)
    fur = bpy.data.objects.new("fur", cu)
    bpy.context.collection.objects.link(fur)
    fur.parent = rig
    cu.points.foreach_set("position", hair.astype("f4").ravel())
    cu.surface, cu.surface_uv_map = skin, "hair_roots"
    cu.attributes.new("surface_uv_coordinate", "FLOAT2", "CURVE").data.foreach_set("vector", root_uv.astype("f4").ravel())
    cu.attributes.new("col", "FLOAT_COLOR", "CURVE").data.foreach_set("color", np.c_[col, np.ones(n)].ravel())
    for name, v in (("phase", rng.random(n)[near] * 6.28), ("along", roots[:, 1]), ("length", ln), ("pick", rng.random(n))):
        cu.attributes.new(name, "FLOAT", "CURVE").data.foreach_set("value", v.astype("f4"))
    thick = (.00042 + .00028 * smooth(.008, .03, ln))[:, None] * np.linspace(1, .18, P)[None]
    rad = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")
    rad.data.foreach_set("value", thick.ravel())
    cu.materials.append(fur_material())
    fur.modifiers.new("fur", "NODES").node_group = fur_nodes(LENGTH["walk"])
    fur.hide_select = skin.hide_select = True

    dark = material("dark", (.012, .008, .008), .25, coat_w=.6)
    iris = material("iris", (.055, .020, .008), .12, coat_w=1)
    tongue_m = material("tongue", (.78, .20, .20), .35, coat_w=.3, soft=.6)
    parts = [bead("eyeL", (.0345, -.4015, .4835), (.0142, .0110, .0148), iris), bead("eyeR", (-.0345, -.4015, .4835), (.0142, .0110, .0148), iris),
             bead("nose", (0, -.4775, .4565), (.0165, .0120, .0125), dark)]
    glint = material("glint", (1, 1, 1))
    glint.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, .97, .9, 1)
    glint.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.0
    for s in (-1, 1):
        parts.append(bead("glint", (s * .0345 + .0040, -.4118, .4895), (.0034, .0020, .0034), glint))
    tongue = bead("tongue", (0, -.438, .4150), (.0135, .034, .0042), tongue_m)
    bpy.ops.mesh.primitive_torus_add(major_segments=64, major_radius=1, minor_radius=.075)
    collar = bpy.context.object
    ax = unit(J["neck"][1] - J["neck"][0])
    collar.data.transform(Matrix.Translation(V(0, -.272, .372)) @ Vector(ax).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((.112, .116, .19, 1)))
    collar.data.materials.append(material("collar", (.03, .13, .42), .5))
    tag = bead("tag", (0, -.384, .312), (.013, .004, .013), material("tag", (.85, .52, .12), .25))
    navy, red = material("navy", (.020, .034, .10), .8), material("band", (.52, .045, .03), .7)
    cap = []

    def disc(z, rx, ry, depth, mat, y=0.0):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1, depth=1)
        o = bpy.context.object
        o.data.transform(Matrix.Translation((0, y, z)) @ Matrix.Diagonal((rx, ry, depth, 1)))
        b = o.modifiers.new("b", "BEVEL"); b.width, b.segments = .006, 4
        o.data.materials.append(mat)
        bpy.ops.object.shade_smooth()
        cap.append(o)

    disc(.008, .036, .038, .018, red)
    disc(.027, .046, .047, .022, navy)
    disc(.002, .033, .022, .006, dark, y=-.031)
    cap.append(bead("badge", (0, -.0385, .010), (.0075, .003, .0075), tag.data.materials[0]))
    seat = Matrix.Translation(V(0, -.338, .5385)) @ Matrix.Rotation(.10, 4, "X")
    for o in cap:
        for m in list(o.modifiers):
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.modifier_apply(modifier=m.name)
        o.data.transform(seat)
    parts += cap
    head = Matrix(HEAD_SIZE.tolist())
    for o in parts + [tongue]:
        o.data.transform(head)
    for o in parts:
        bind(o, rig, "head")
    bind(tongue, rig, "tongue"); bind(collar, rig, "neck"); bind(tag, rig, "tag")
    for o in parts + [tongue, collar, tag]:
        o.hide_select = True

    g2b = lambda v: Vector((v[0], -v[2], v[1])).normalized()
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 6.2, math.radians(1.5), (1, .82, .58)
    sun.rotation_euler = g2b(SUN).to_track_quat("Z", "Y").to_euler()
    bpy.context.collection.objects.link(sun)
    world = bpy.data.worlds.new("sky")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    # blue sky above, warm light bounced up from the field below
    geo, sep, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = .44, (.46, .38, .16, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = .58, (.52, .64, .92, 1)
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "MULTIPLY_ADD"; add.inputs[1].default_value = add.inputs[2].default_value = .5
    nt.links.new(geo.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], add.inputs[0])
    nt.links.new(add.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.15
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", VIEW
    d = Vector((math.sin(YAW) * math.cos(PITCH), -math.cos(YAW) * math.cos(PITCH), math.sin(PITCH)))
    cam.location = Vector((0, 0, CENTRE)) + d * 5
    cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    bpy.context.collection.objects.link(cam)
    sc.camera = cam

    sc.render.resolution_x = sc.render.resolution_y = 320
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.fps = 29
    bake(rig, "idle")
    run = bake(rig, "run")
    rig.animation_data.action_slot = run.slots[0]
    check(rig, "run")
    walk = bake(rig, "walk")
    rig.animation_data.action_slot = walk.slots[0]
    check(rig, "walk")
    rig.rotation_euler.z = YAW + 4 * math.pi / 8 - math.pi / 4   # three-quarter view through the game camera
    sc.frame_start, sc.frame_end = 0, LENGTH["walk"] - 1
    sc.frame_set(0)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="POSE")
    # open on the dog, close up, in its real colours
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                v = area.spaces[0]
                v.shading.type = "MATERIAL"
                v.shading.use_scene_lights = v.shading.use_scene_world = True
                v.clip_start = .01
                r = v.region_3d
                r.view_perspective, r.view_distance, r.view_location = "PERSP", 1.5, Vector((0, 0, .27))
                r.view_rotation = d.to_track_quat("Z", "Y")
    os.makedirs(os.path.dirname(os.path.abspath(A.save)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save), compress=True)
    print("saved", A.save)


def add(anim):
    """One more action for a file that already exists. Nothing else in it changes."""
    if anim in bpy.data.actions:
        if not A.force:
            sys.exit(f"The file already has a '{anim}' action. Use --force to replace that action.")
        bpy.data.actions.remove(bpy.data.actions[anim])
    for n in "LR":
        a, b, r = J["ear" + n]
        J["ear" + n] = (apply(HEAD_SIZE, a), apply(HEAD_SIZE, b), r)
    sc, rig = bpy.context.scene, bpy.data.objects["corgi_rig"]
    aim_legs(rig)
    was, frame = rig.animation_data.action, sc.frame_current
    act = bake(rig, anim)
    rig.animation_data.action_slot = act.slots[0]
    if anim in GAIT:
        check(rig, anim)
    if was:
        rig.animation_data.action = was
        rig.animation_data.action_slot = was.slots[0]
        if was.name in GAIT:
            check(rig, was.name)                            # what was there must still be right
    sc.frame_set(frame)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save), compress=True)
    print("added", anim, "- actions now:", ", ".join(a.name for a in bpy.data.actions))


add(A.add) if A.add else main()
