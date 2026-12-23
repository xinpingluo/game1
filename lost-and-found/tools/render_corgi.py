"""Renders the corgi's actions to frames for tools/pack_dog.py. The .blend is the master.

  blender -b blender/corgi.blend -P tools/render_corgi.py -- --out DIR [--anim walk,run,idle]
          [--dirs 0,1,..15] [--frames 0,3] [--size 320] [--samples 96]
"""
import argparse, math, os, sys, time
import bpy

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--anim", default="walk,run,idle")
ap.add_argument("--dirs", default=",".join(map(str, range(16))))
ap.add_argument("--frames", default="")
ap.add_argument("--size", type=int, default=320)
ap.add_argument("--samples", type=int, default=96)
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

YAW = math.radians(25)                       # the game camera's angle, see scripts/kit.gd
# sprite frames per action, and how the coat answers: bounces per cycle, strength;
# and how far back to stand (metres), so the stretched-out nose stays inside the picture
ACTIONS = {"walk": (24, 2, 1.0, 0), "run": (16, 1, 1.8, .035), "idle": (12, 1, .4, 0)}

sc = bpy.context.scene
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
print("render device:", sc.cycles.device)
sc.cycles.samples = A.samples
sc.cycles.use_denoising = False              # denoising smears hair
sc.cycles.max_bounces, sc.cycles.transmission_bounces = 10, 8
sc.render.resolution_x = sc.render.resolution_y = A.size
sc.render.resolution_percentage = 100
sc.render.film_transparent = True
sc.render.use_persistent_data = True
sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"

rig, fur = bpy.data.objects["corgi_rig"], bpy.data.objects["fur"]
mod = fur.modifiers["fur"]
sockets = {i.name: i.identifier for i in mod.node_group.interface.items_tree if i.in_out == "INPUT"}
os.makedirs(A.out, exist_ok=True)
for name in A.anim.split(","):
    act = bpy.data.actions[name]
    count, bounces, strength, back = ACTIONS[name]
    rig.animation_data.action = act
    rig.animation_data.action_slot = act.slots[0]
    length = act.frame_end - act.frame_start
    mod[sockets["Cycle length"]], mod[sockets["Bounces per cycle"]], mod[sockets["Bounce"]] = float(length), float(bounces), strength
    fur.update_tag()
    for f in ([int(x) for x in A.frames.split(",")] if A.frames else range(count)):
        at = act.frame_start + length * f / count
        sc.frame_set(int(at), subframe=at % 1)
        for k in [int(x) for x in A.dirs.split(",")]:
            rig.rotation_euler.z = YAW + k * math.pi / 8   # 0 faces the camera, then turns to its left
            rig.location = (-back * math.sin(rig.rotation_euler.z), back * math.cos(rig.rotation_euler.z), 0)
            sc.render.filepath = os.path.join(A.out, f"{name}_{k}_{f:02d}.png")
            t0 = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"{name} dir {k} frame {f}: {time.time() - t0:.1f}s", flush=True)
