# Vision (draft 2, 2026-12-23)

Items marked **[proposed]** are Claude's suggestions, not yet confirmed.

## The game in one paragraph

You work at a busy station. Every morning you wake up, the trains come in, and regulars and strangers fill the hall. Nobody hands you a quest: you watch, follow, listen and connect clues until you understand what someone needs, then help. Everyone has their own day, their own lane and an incomplete, sometimes wrong, picture of the world. Helping earns karma, which opens new places and changes how people treat you.

**Feel:** the warmth of Stardew Valley and Animal Crossing, the autonomous lives of The Sims, the observation of Papers, Please, and the detail of a GTA street.

## Pillars

1. **Watching is playing.** Following one person for a day is rewarding by itself.
2. **Missions are discovered.** They come from what NPCs want, know and get wrong.
3. **Everyone stays in their lane.** Each NPC has a role and a short list of possible actions.
4. **Small acts, visible change.** A solved problem gives a big reward and shows up in later days.

## Decisions

| Topic | Decision |
|---|---|
| Characters | All dogs, no humans |
| Setting | Small UK countryside station on a sunny, windy autumn day; fields and footpaths opposite |
| Player | Station worker (a dog); the job is the reason to be anywhere and talk to anyone |
| Day | 5-10 real minutes; aim for 8 **[proposed]** |
| NPCs | About 15 on screen, mostly regulars, simplified simulation when unseen |
| Beliefs | NPCs know only what they saw or heard, and can be wrong |
| Dialogue | Suggested choices, no free typing |
| Karma | Unlocks areas/abilities and changes how NPCs treat you |
| Failure | Small setbacks only |
| Camera | Angled top-down, click/tap or stick to move **[proposed]** |
| Art | Painted flat cut-outs standing in a 3D world, like Coldridge |
| Dogs | Modelled, groomed and lit in Blender 4.5 LTS, then used in the game as flat pictures from 16 directions; one breed for now, the corgi |
| Engine | Godot 4.8, GDScript |
| Hardware | Ordinary laptop, no separate graphics card; AI runs in the cloud |
| Release | Steam on Windows first; browser demo second; mobile last **[proposed]** |

## How NPC minds work

- **Simulation (code):** movement, schedules, needs, arrivals.
- **Mind (data):** traits, goal, memories, relationships, beliefs with a source ("Mara told me").
- **LLM (cloud, through our own small server):** proposes plans, dialogue and reflections by picking from the NPC's allowed actions. The game validates every pick.
- **Timing:** plan the next day while the player sleeps, and prepare dialogue choices before they are needed.
- **Fallback:** if the network or LLM fails, NPCs follow their normal schedule with written lines.

## Not doing (for now)

- Free-typed or voice conversations
- A city, vehicles or combat; the world is one station
- More than 15 deep NPCs
- Multiplayer
- Console, and mobile until the PC version works
- LLM-controlled movement, or missions written by the LLM without game checks
- Realistic cloth and fluid physics; rain and cloth are visual effects

## Path

1. **Game 1, Lost & Found (the world, no LLM):** sniff a lost item, follow its scent trail, return it to its owner. One station, one 8-minute day, 3 items, about 5 dogs on fixed routes. *Must prove: walking around and following trails is fun.* Each step is approved before the next:
   1. One picture (built in `lost-and-found/`, awaiting approval)
   2. Movement
   3. Scent
   4. The day
   5. Playtest
2. **Browser check:** run Game 1 in a browser before Game 2.
3. **Text-only NPC prototype:** 3 minds talking in a terminal. *Must prove: they stay in lane, and false beliefs create interesting situations.*
4. **Game 2, The Waiting Room (LLM):** one small room reusing Game 1's art, 3 dogs, suggested choices. *Must prove: unscripted missions appear and can be solved.*
5. **One great day** of the full game, then expand.

## Main risks

1. **Fun:** clever NPCs, dull game. Game 1 tests this without AI.
2. **Running cost:** a one-time purchase must pay for ongoing LLM use. Measure cost per hour in Game 2.
3. **Service dependency:** the game relies on our server staying up.
4. **Store rules:** Steam requires disclosure of live-generated AI content and a description of its guardrails.
