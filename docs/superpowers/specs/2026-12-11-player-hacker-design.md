# Player hacker model — design

Date: 2026-12-11

## Intent

LaserBattle is moving from an overhead "commander" game to one where the player has a body
on the battlefield. Orders become physical acts: the player runs through crossfire, plants a
hacking device on an enemy robot, deploys a satellite dish to set the rally point, and aims
at a unit to focus it. This work creates that body: a human **hacker** model, animated for
those acts, rendered in the game, and built so players can customise how it looks.

This document covers the model, its animations, its export, and the render path that shows
it with player-chosen colours. Gameplay (controls, collision, planting rules) is a separate
later project. This work only has to make it possible.

## Goals

- A clearly **human** hacker, detailed enough for a close follow camera and still readable
  as a silhouette from the zoomed-out overhead camera, in motion, next to the robots.
- Animation clips for the planned actions: idle, run, dodge, crouch-and-plant, aim, deploy dish.
- **Colour skins** (customisation level 1): the player picks the colours of the hacker's
  material slots, applied at runtime with no re-export.
- **Ready for swappable parts** (customisation level 2, later): the model is built as
  separate head, torso, legs and back-pack pieces on named attachment bones, so swapping a
  hood for a helmet means attaching a different mesh, not rebuilding the character.
- Built like everything else: a procedural Blender 5 Python script is the source of truth.

## Non-goals

- Player controls, movement, collision, laser dodging, planting/hack rules, dish placement
  logic. (Later gameplay project.)
- Swappable parts themselves (level 2). Only the structure that allows them.
- A customisation menu UI for real players. A dev preview is enough for now (see below).
- Multiplayer or saving skins.

## Anti-goals (failure even if it works)

- **The hacker reads as a robot.** No chamfered armour shells, no robot plating, no lens-ring
  eyes. The robot construction rules in the README do not apply to players.
- **The hacker is as neon as the robots.** Players are subdued: dark, muted clothing and gear.
  Glow is limited to one small team accent and the device lights.
- **Can't tell whose hacker it is.** A muted look must still show team at a glance.
- **Part swapping later forces a rebuild.** If heads or packs are baked into one mesh with
  the body, the structure has failed.

## Cameras (user decided)

Players will be able to choose from three views:

1. **Zoomed-out third person.** Today's whole-arena camera, about 42 units across. The hacker
   is about 40–60 px tall here.
2. **Close third-person follow camera.** The hacker is large on screen.
3. **First person** from the hacker's eyes. The player doesn't see their own model, but sees
   other players' hackers at any distance.

So the model is **built for the close follow camera** (clothing, visor, gloves, face are worth
modelling) and **must still read as a silhouette when zoomed out** (hood, pack, pose and the
ground ring carry it at 40–60 px). The dev preview shows the hacker at both the current
overhead camera and a close follow camera.

Camera switching itself, and a first-person view of your own hands or device, are gameplay
work and not part of this project. The socket grouping makes it easy to hide the
`socket_head` group, or use the arms alone, for a first-person view later *(call)*.

## Look (user decided: human, not robotic, subdued)

Proposals marked *(call)* are mine and can be overruled:

- **Small among the machines** *(call)*: about 1.1 world units tall, roughly half an
  Enforcer's on-screen height (~2.35). This sells the danger and keeps robots dominant.
- **Gear, not armour** *(call)*: hooded or high-collared tactical jacket, cargo trousers,
  boots, gloves, a visor or goggles over the eyes. On the back, a pack holding the hack device
  (a handheld puck) and a folded satellite dish. The pack and hood give a distinct overhead
  silhouette.
- **Stylised, low-poly, rigid parts**: each body segment (upper arm, forearm, thigh, shin,
  etc.) is a separate rigid mesh, shaped like clothed limbs with cuffs, padding and collars
  hiding the joint seams. No weight painting.
- **Team accent** *(call)*: one thin glowing line on the visor and a wrist display, plus the
  device lights, in the team colour. Everything else is matte and dark.

## Colour slots (call)

The hacker uses its own slot set, separate from the robots' seven, because its materials are
cloth, skin and gear rather than armour:

| Slot | Job | Default (muted) |
|---|---|---|
| `jacket` | Hood/jacket, main body colour | charcoal |
| `trousers` | Legs | dark slate |
| `gear` | Pack, straps, gloves, boots, holsters | near-black olive |
| `trim` | Zips, buckles, device casing, visor frame | dull gunmetal |
| `skin` | Face (lower), any visible skin | player choice from a skin-tone range |
| `visor` | Visor/goggle lens (dark, glossy) | smoked dark |
| `accent` | The only glow: visor line, wrist display, device lights | team colour |

- `accent` always follows the **team colour** and is not player-choosable, so team identity
  survives any skin. *(call)*
- Every other slot is player-choosable. Ship 4–6 preset skins (e.g. charcoal, urban grey,
  desert, night navy, forest) as data.
- Material names follow the existing convention `slot | display name`, and each Blender
  material carries a `slot` custom property, exported to glTF as material extras.

## Approaches considered

- **A. Extend the robots' `.bin` pipeline** (rigid parts, multi-clip exporter, per-slot
  colour uniforms). One format, cheapest to draw. Rejected: grows a custom format, and part
  swapping later would need masks or exporting every combination by hand.
- **B. Rigid parts on an armature, exported as glTF. CHOSEN by the user.** Each part is
  rigid and parented to one bone. Each action is a named animation. Three.js loads it
  with its bundled GLTFLoader and AnimationMixer, so there's no new npm dependency. Supports
  many clips and blending, and part swapping later is "attach a different mesh to a bone".
  Cost: a second render path next to the robots.
- **C. Smooth skinned (weight-painted) mesh in glTF.** Most natural look. Rejected: weight
  painting is fiddly to write procedurally, every clothing swap needs matching weights, and
  at the overhead camera distance rigid parts read nearly as well.

## How it's built

### Blender source (`Models/hacker/`)

- `Models/hacker/hacker.py` builds the hacker procedurally in Blender 5, facing -Y like the
  droids, with an armature and every part rigidly bone-parented (the same pattern as
  `Models/gait.py`).
- A **materials helper** for the hacker's slots and preset palettes. It can live in a new
  `Models/hacker_kit.py` or in `droid_kit.py`. Builder's choice, but don't overload the robot
  `PALETTES`.
- The `--blend` and `--render` CLI work like the droids (hero render on the existing stage,
  `Models/hacker/Hacker.png`). The stage is styled neutrally or in the team colour.
- **Attachment bones for level 2**, named and stable: `socket_head`, `socket_torso`,
  `socket_legs`, `socket_back`. In this build, each group of parts (head with hood/visor,
  jacket torso and arms, trousers and boots, pack) is grouped under its socket so a future
  variant can replace that group. Arms belong to the torso group, since the jacket covers
  them. *(call)*
- Hand attachments: a `prop_hand_r` bone (device, later a weapon) and the dish's own bones
  so the deploy animation can unfold it.

### Animations

Named actions, each in its own NLA track or action, exported as separate glTF clips:

| Clip | Loop | Notes |
|---|---|---|
| `idle` | yes | slight breathing / scanning |
| `run` | yes | in place (no forward travel, as with the robots), fast and low |
| `dodge_l`, `dodge_r` | no | sideways roll or dive and recover, ~0.6 s, in place. The game moves the body. Two clips, not runtime mirroring, so the pack and right-hand prop stay correct *(call)* |
| `plant` | no | crouch, reach forward, press the device onto a target at a hand height of about 0.5 world units (mid-height for most robots), stand. Reaching very low (Centipede) or high (Bastion, hovering Dragonfly) is a later runtime reach adjustment, not extra clips *(call)* |
| `aim` | yes | arm extended with the wrist/device raised forward. **Keys upper-body bones only** so it can layer over `idle` or `run`. Pointing the arm at a specific target's direction and height is left to the gameplay project *(call)* |
| `deploy` | no | swing the pack off, set the dish down, the dish unfolds |

The motion is keyframed procedurally in the script. Timing and style are left to the builder.
Root motion is removed; the game will drive position.

### Device and dish props *(call)*

The planted device stays on the robot and the dish stays at the rally point while the
hacker runs off. So both are **separate props**, not parts that end up permanently on the
hacker:

- The hacker's pack carries a stowed dish and the hand carries a device puck, attached to
  `prop_hand_r` and a `prop_back_dish` bone so they animate with the clips.
- The same glb also exports a standalone `prop_device` (with a `planted` idle blink) and a
  standalone `prop_dish` (with an `unfold` clip and an `idle` slow-sweep loop). The game
  spawns these into the world at the end of `plant` and `deploy`.
- The API exposes `showProp(name, visible)` so the game can hide the carried copy once the
  world copy is placed. Whether and when it reappears (recharge) is gameplay.

### Export

- `tools/export_hacker.py` (or a mode of the existing exporter) runs headless in Blender and
  writes `public/players/hacker.glb` via Blender's built-in glTF exporter, with animations,
  material extras on, and no textures.
- Keep it light: the target is under ~8k triangles (raised for the close camera) and under ~30 bones. Use limited-dissolve
  simplification as the robots do.
- Y-up and facing -Z in the file, to match the game's convention for robots.

### Game side

- `src/player.js` (new): loads the glb with `GLTFLoader`, replaces every material with one
  shared-style hacker `ShaderMaterial` (or a lit `MeshStandardMaterial` per slot. Builder's
  choice, but it must sit visually with the robots' stylised shading and the bloom pass). Each
  mesh is coloured by its material's `slot` extra.
- **Skin API**: `createHacker(asset, { skin, tone, team })` returns an object with `mesh`,
  `play(clipName)` (crossfades the full-body clip), `layer(clipName | null)` (an
  upper-body layer over the full-body clip, used for `aim`), `setSkin(skin)`, `setTone(tone)`,
  `setTeam(team)`, `showProp(name, visible)` and `update(dt)`.
- `team` is the **match-side index**, the same as robots' `u.team`. `accent` uses that side's
  main team colour, exactly as robot glows do *(call)*.
- An outfit skin is plain data: `{ jacket: '#hex', trousers, gear, trim, visor }`. **Skin tone
  is separate** from the outfit (`tone`), chosen from a fixed list of about 8 tones, so
  picking an outfit never changes the character's skin *(call)*.
- Outfit presets and tones go in `src/skins.js` (new).
- The hacker gets the same team-coloured ground ring the robots use. That is the main way to
  tell sides apart at a distance, with the accent glow as backup *(call)*.
- `createProp(asset, name, team)` for the world copies of the device and dish.
- Level 2 hook: `createHacker` locates the `socket_*` bones and keeps a reference, so a
  future `setPart(socket, mesh)` can be added without changing the asset layout.
- **Dev preview** *(call)*: no gameplay exists yet, so add a way to see it. For example, a
  `?hacker` URL flag that places one hacker in the arena next to the robots, with keys or a
  small panel to cycle clips, skins and team. It's used to judge scale, readability from the
  real camera, and skin colours. Not shipped as a player feature.

### Tests

- A node test that parses `public/players/hacker.glb` (the JSON chunk is enough). It checks
  that at least the listed clips exist by name (more are allowed), every material has a known `slot` extra, the four
  `socket_*` nodes exist, and the triangle and bone budgets hold.
- A unit test for skin data: every outfit preset defines all five outfit slots, and every
  tone is a valid colour.

## Constraints

- Blender 5.0 at `C:/Program Files/Blender Foundation/Blender 5.0/blender.exe`, headless.
- three ^0.180, Vite. No new npm dependencies (GLTFLoader ships with three in `three/addons`).
- The working tree is being actively changed, for example `src/factions.js` appearing for the
  roster. Integrate against the code as it stands when building.
- Memory/README rules: robots must read as robots, and every model uses swappable colour
  slots. The hacker keeps the slot rule but is exempt from the robot look.

## Left to the builder

- Exact proportions, clothing shapes, and poly distribution within the budget.
- Animation timing and keyframing style.
- Shader approach for the hacker, as long as it is muted, lit to sit with the robots, and
  recolourable per slot.
- Preset skin names and colours (muted).
- Whether the exporter is a new script or a mode of `export_units.py`.
- Dev preview controls.
