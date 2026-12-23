# Look and light

Goal: a painted world that feels real. Everything here must run on an ordinary laptop, so effects are cheap stand-ins, not true simulation.

| Idea | Verdict | How |
|---|---|---|
| Motivated light | Done | One low autumn sun lights everything; dogs darken under trees and clouds |
| Bounced light | Done | Warm light from the platform and field lifts walls and undersides (`surface.gdshader`) |
| Light shafts | Done | Soft see-through sheets, not volumetric fog (`shaft.gdshader`) |
| Light through thin things | Done | Leaves, grass tips, corgi ears and tongue |
| Imperfections, edge wear, smudges, uneven gloss | Done | Rain streaks, damp near the ground, chipped paint (`surface.gdshader`) |
| Overcast sky | Partly | Cloud shadows drift over; a full grey day fits Step 4, "The day" |
| Soft window light | Later | Needs dusk or an indoor waiting room |
| Fabric weave | Not in the game view | Smaller than a pixel at this distance; useful for close-up portraits |

## Staying fast as the world grows

Rule: cost follows what is on screen, not how big the world is.

| Part | How |
|---|---|
| Grass | One patch of single-triangle blades, reused for a ring of tiles around the camera (`field.gd`). It thins out with distance and ends at 72 m |
| Ground | Beyond the grass, the ground is painted in the same colours, gusts included (`ground.gdshader`) |
| Shadows of trees | Drawn once at start into a map of the land (`shade.gd`), then only looked up. Still things only |
| Shadows near the station | One live shadow map, up to 55 m. For dogs, posts, fence and furniture |
| Trees and hedges | Flat pictures, drawn in groups per 160 m (`Kit.cutout_crowd`) |
| Hills | Three painted rings that move with the camera (`horizon.gdshader`), so they never end or come closer |
| Built things | Pieces sharing a material are joined per 40 m (`Kit.merge`). Call it once everything is placed, and never on things that move |

To make the world bigger: set `RECT` in `field.gd` and `WORLD` in `make_art.py` to the same values, run `make_art.py ground`, and place more scenery. Knobs for slow computers: `TUFTS` and `REACH` in `field.gd`, and MSAA.
Limit: trees and hedges are flat and face one way (`Kit.YAW`). Moving the camera is fine; turning it far shows them edge-on.

Limit: past about 800 m the ground picture gets blurry up close; then it must be split into tiles.

Also added to make it feel alive: contact shadows, chimney smoke, rooks and dust in the sun.

Next candidates, best first: sound (wind, birds, paws), grass parting around dogs, a passing train that stirs leaves and grass, dust from paws, puddles after rain.
