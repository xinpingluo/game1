# Dog animation notes

Studied from corgi clips on [Mixkit](https://mixkit.co/free-stock-video/corgi/) (45868, 45869, 45871, 25094 and others).
The 720p clips are licensed for **personal use only**: we watched them to learn, and no footage or frames may go into this project.

## What we saw, and where it is used (`lost-and-found/tools/corgi.py`)

| Seen in the clips | In our corgi |
|---|---|
| Trot: diagonal legs move together, about 20 filmed frames per stride (25 fps, possibly slowed down) | Not in the game now: the walk replaced it. Kept here for a later trot |
| The back stays almost level; the bounce is small and happens twice per stride | `chest` and `hips` keys |
| Ears stand up as the body drops and flop when it lands | `flap`, slightly late |
| The tongue swings a moment after the head | `loll` |
| Short hair on face and legs, thick white ruff, long feathering on the rump | `coat()`: hair length by body area |
| Hair gathers in clumps, and the rump feathering puffs with each step | `groom()` clumping, bounce in the `fur` nodes |
| Low autumn sun from the side or behind makes hair edges glow | Hair material lets light through; the sun sits to the side |

## The walk

The first version only had a trot, studied from clips where grass hid the feet. The walk was then measured from
[a corgi on a treadmill](https://www.youtube.com/watch?v=GDMk9u5eYAg), filmed side-on (watched only, nothing downloaded),
with [a side-view walk reference](https://www.youtube.com/watch?v=MqmwFiYU1ik) for the wrist and
[a corgi from behind](https://www.youtube.com/watch?v=SSB8mo0ZRPQ) for the waddle.
[Maes et al. 2008](https://journals.biologists.com/jeb/article/211/1/138/17472/) was used as a cross-check on larger dogs.

| Measured by eye, about 1 frame (0.03 s) accuracy | Walk | Old trot |
|---|---|---|
| Time per stride | 0.83 s | 0.52 s |
| Share of the stride each paw is on the ground | about 72 % | 47 % |
| Order of landing | hind, front on the same side about a quarter stride later, then the other side | diagonal pairs |
| Paw travel under the body | about half the body length | half of that |
| Front leg swing | wrist folds right back, then straightens before landing | barely folded |
| Rump | swings over the hind leg that carries the weight | rigid |

In the game the walk frame follows distance covered, not time, so planted paws do not slide.

## Build, shoulders and coat

Checked against [a corgi running past at 240 fps](https://www.youtube.com/watch?v=oKfNOxewgJk) on tarmac, where the whole
leg shows, [a second run](https://www.youtube.com/watch?v=bEeWzB_yKzw), and the treadmill walk again. Watched only.

- **Legs:** what shows below the coat is about a quarter of the height. The upper leg is as long as on other dogs, but the
  elbow and knee sit inside the body and fur. So the body got deeper; the bones did not get shorter, and the stride stays.
- **Shoulder:** the blade pivots near the withers and swings with the leg, about 25 degrees each way. Its top edge rises over the
  loaded leg, and a paler groove shows behind it.
- **Back:** level from the side; the movement is sideways, between chest and hips. In a run the loin bunches up and stretches.
- **Neck:** thick, runs into the ruff, carried low and forward when walking and higher when standing.
- **Coat:** long on ruff, chest, belly and thighs; it swings a moment after each step. Lower legs are short-haired.
- **Ears:** cupped and turned outwards by about 45 degrees, so they stay readable from the side.

## The run

A gallop with two moments in the air per stride, timed frame by frame from the 240 fps clip above. If the clip plays at
the usual 30 fps, one stride takes about 0.23 s; the game uses 0.25 s.

| Share of the stride | What happens |
|---|---|
| 0 to 34 % | Right front lands, then left front. Rump high, ears up |
| 34 to 56 % | In the air, gathered: back rounded, all legs tucked under the body |
| 56 to 88 % | Left hind lands, then right hind, and they push. Chest rises, ears fold back |
| 88 to 100 % | In the air, stretched: back flat, hind soles showing behind |

Each paw is down for only about 22 % of the stride. In Blender the `run` action is 32 frames long, so it plays in slow motion there.
In the game the corgi walks below 2.6 units a second and gallops above it. A trot for the speeds in between is not built.

## Keeping the light right

The dog is rendered with the game's own sun and camera angles. If `SUN` or `YAW` changes in `scripts/kit.gd`,
turn the `sun` and `cam` in `blender/corgi.blend` the same way, change `YAW` in `tools/render_corgi.py`
and `tools/corgi.py`, and render the dog again.

## The painted look

The game shows the corgi as a watercolour comic drawing, not with fur. `tools/paint_corgi.py` makes it from the same `.blend`
and never saves the file, so poses and timing carry over. It leaves out the hair, plumps up the skin, and paints:

- clean colour patches with pooled pigment, thin spots and darker edges
- one bluish shade on the side away from the sun, and a brown ink line around every shape
- the face: a broad head with full white cheeks, orange patches split by a white stripe, small wide-set dot eyes,
  pale brow dabs, a small nose, and a thin curled smile with the tongue out. The simplicity was inspired by a flat vector
  set of corgis (Adobe Stock 196622623); no part of that picture is copied or used

Colours are at `GOLD, DEEP, ...`, the ink line at `LINE` and `INK`, the face under "face and uniform".
The Blender window still shows the furry dog. `tools/render_corgi.py` renders that version, which is no longer in the game.

## Posing the corgi in Blender

The corgi has a real armature. `lost-and-found/blender/corgi.blend` is the master: what you change there reaches the game.

1. Double-click `lost-and-found/pose.bat`. It opens in Pose Mode. **Space** plays the walk at true speed (29 frames a second).
2. Click a handle, then **G** to move or **R** to rotate, and **I** to store the pose as a keyframe.
3. The `walk`, `run` and `idle` actions are in the Dope Sheet, in *Action Editor* mode.

| Handle | Moves |
|---|---|
| Paw shapes, blue and red | One paw. The leg follows by itself (IK). Rotate it to roll over the toes |
| Shoulder rings | The shoulder blade, which carries the front leg |
| `chest`, `hips`, `loin` | The three parts of the back |
| `neck`, `head`, `ear`, `tongue`, `tag`, `tail.1` to `.3` | Each its own part |
| `elbow_aim`, `knee_aim` (hidden with the leg bones) | Which way elbows and knees point |
| `torso`, `root` | The body over planted paws; everything together |

The layout follows the wolf rig in Blender's own Rigify add-on: a spine chain, a shoulder that parents the front leg, legs moved
by a paw control, and a separate tail. It is smaller on purpose: toes, lips and brows would not show at this size.
The leg bones are in a hidden bone collection, because they follow the paws.

To bring changes into the game, from `lost-and-found`:

    blender -b blender/corgi.blend -P tools/paint_corgi.py -- --out FRAMES
    python tools/pack_dog.py FRAMES corgi walk run idle

`tools/corgi.py` built the file the first time: body, coat, armature and first keyframes. It refuses to overwrite it without
`--force`, because that would throw away poses made by hand. `--add NAME` adds one action and leaves the others alone.
