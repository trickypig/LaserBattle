# LaserBattle

A web-based laser-combat game between teams of robots. Each team is a faction with its
own colours and its own silhouettes, but all teams belong to one shared world.

## Play the prototype

Choose Night Relay, Feral Circuit or Redline Legion, then select either of the
other teams as your AI opponent. Each side fields two of each of its four
robots. Each model has its own armor, damage, range, speed and attack timing.
Teams start with 1,144 armor each, distributed differently across their rosters.

- Night Relay pairs the fast Dragonfly and quick-striking Mantis with a durable
  Centipede and a long-range Stalker.
- Feral Circuit sends Trihorn and Raptor into close range while Stegosaur
  and Viper can attack from farther back.
- Redline Legion combines Bastion's armor and Reaper's reach with Enforcer's
  rapid fire and Cyclops's slow, heavy hits.

Click a team card to inspect its four robots and compare their combat stats.
**Cycle** plays idle, movement and attack in sequence. Choose **Idle**, **Move**
or **Attack** to loop just that animation. **Attack** plays at combat speed.
Drag a robot or use the arrow keys
while it has focus to rotate it. Double-click or press Home to reset its angle.

Use Node.js 22.12+ and a WebGL 2 browser. Run `npm ci` and `npm run dev`, then open
the local address printed by Vite. The game includes the fonts and animated models.
Blender is only needed to regenerate the assets.

Click **Deploy team** to see the matchup. You command the army on the left.
Pick an opening order and click **Start battle** or press Space. Your robots
move and fire automatically. Use **Change teams** before battle, in the pause
menu or after a match to return to the selection screen.

| Key | Order | Effect |
|---|---|---|
| W / S | Drive Hacker | Move forward or backward along your facing in either view |
| A / D | Turn Hacker | Turn left or right. The Hacker camera turns with you |
| Click empty ground | Move Hacker | Run to that spot without changing the army's current order |
| 1 | Advance | Frontline robots close in, ranged support seeks clear firing lanes, and flankers approach from the wings |
| 2 | Hold | Stand ground and reduce incoming damage by 26% |
| 3 | Rally | Run to the selected spot and deploy a satellite dish to call the formation |
| 4 | Focus | Close to within five units and toss a homing beacon onto an enemy. Clicking an enemy directly also works |
| 5 / 6 / 7 | Speed / Power / Shield | Deploy one matching satellite from inventory |
| H | Hack | Approach within 1.35 units and plant a device to borrow a robot for nine seconds or reclaim a stolen ally |
| M | Cycle map before battle | Cycle through Neon Boulevard, Switchback District and Lantern Grid. Lantern Grid has four east?west routes, staggered cross streets and Hacker-only service passages. |
| V | Switch camera | Toggle between the battlefield overview and a close view behind your Hacker |
| Esc | Cancel or pause | Cancel target selection or a pending Hacker action, otherwise open the pause menu |

The Hacker marked **YOU** follows the dashed route around cover. Robots keep their
previous order until the dish is placed or the beacon lands. A new assignment
replaces the pending one. Right-click to cancel. Advance and Hold are immediate.
Manual steering cancels the current Hacker assignment and keeps the army order.
Opening assignments start when the battle begins.

You start with one Override Chip and no satellites. Run to a lit crate to collect its item, or click the crate to send your Hacker. Action buttons show your stock. A completed hack spends one chip, and a completed boost deployment spends one matching satellite.

Both Hackers must reach a robot and complete the plant to change its allegiance.
The player's 16-second cooldown starts on success. If a target dies or rejoins
your side, the Hacker stops without spending the cooldown. Hackers are immune
to crossfire and never count as combatants, obstacles or targets.

The 56 × 34 deck has six amber barricades. These block movement and laser fire
for all robots, including Dragonflies. Each attacker needs an unobstructed line
between its centre and its target's centre. A hovered or focused enemy shows
**In cover** when every friendly robot in range has a blocked shot. Advance and
Focus route robots around cover. Hold keeps them in place. Rally points on a
barrier snap to open ground. Hackers also navigate around barriers.

Windup is the time from starting an attack to hitting the target. Attack interval
is the time between hits under sustained fire. Laser fire and damage land on
the animation's strike frame. If
the target moves behind cover, leaves range or becomes friendly during the
windup, the robot cancels the attack. Each attack deals damage once, including
clips with multiple swings or bursts.

The counts show how many robots each team currently controls. The bars show how
much armour remains on each original roster. Destroy the opposing roster or
have more armour left at the two-minute limit. Equal armour means a draw.

Run `npm test` to check the simulation and `npm run build` to create the static
site in `dist/`. Serve that folder over HTTP. Team rosters and colours are in
`src/factions.js`, game rules in `src/battle.js`, cover and navigation in `src/field.js`,
controls in `src/main.js`, and rendering in `src/renderer.js` and `src/arena.js`.

## Robot model and concept-art pipeline

Every model is built procedurally by a Python script run in Blender 5, so any
model can be rebuilt, restyled or re-rendered from source. To refresh all twelve
browser models from the Walk, Hover, Slither and Attack scenes, run this from the repository root
in PowerShell.

```powershell
& "C:/Program Files/Blender Foundation/Blender 5.0/blender.exe" -b --factory-startup --python-exit-code 1 -P tools/export_units.py
```

The exporter simplifies the geometry and samples rigid part transforms into
`public/units/*.bin`. It removes forward travel so the simulation can move each
robot independently. The shader uses material slots to change lights during hacks.
Each binary shares one mesh between the movement loop and the one-shot attack.
The exporter reads the Strike timeline marker or the scripted impact frame for
Feral Circuit. `src/attack.js` maps both parts of the clip to the gameplay clock.

## Art direction

- **Every unit is definitely a robot.** Units read as machines: plated armour,
  actuators, pistons, running lights and optics. Where a team borrows from animals,
  the result should look like a robot built to resemble that animal, never like an
  organic body part. For example, a claw is a machined, hinged blade, not a
  curved natural talon.
- **Each team has a theme that decides which animal-like parts it may use:**

  | Team | Theme | Animal-like parts |
  |---|---|---|
  | Night Relay | Insect-inspired | Encouraged: claws, mandibles, insect-like wings, compound eyes, segmented bodies, extra legs |
  | Feral Circuit | Dinosaur / reptile | Encouraged: jaws and teeth, tails, spines, scaled plating, reptile claws, crests |
  | Redline Legion | Humanoid / droid / mecha | **Avoid.** No claws, talons, fangs, mandibles, tails or creature wings. Use hands, tools, weapons, armour and machinery instead |
- **One construction language.** All models use the same building blocks:
  - armour sections with chamfered eight-sided profiles
  - glowing light strips set flush into the armour
  - turned hinge joints with a glowing ring
  - lenses made of concentric rings
- **One stage.** Each concept render sits on a smoked-mirror floor with a landing-pad
  ring in team colours, a coloured lighting rig and a glow effect added after
  rendering.
- **Team identity comes from palette and silhouette.** The construction language
  stays the same across teams.

## Teams

### Night Relay
Sleek, dark infiltration machines built to look like insects.

| | |
|---|---|
| Theme | Insect-inspired robots |
| Palette | Dark gunmetal ("obsidian"), petrol-blue ceramic, blue titanium |
| Lights | Ion cyan, ultraviolet rose, infrared aperture red |
| Feel | Stealthy, precise, nocturnal |

| Unit | Role / form | Files |
|---|---|---|
| Stalker | Six-legged walker | `Models/stalker/` (+ walk cycle) |
| Dragonfly | Hovering flier with foil wings and a compound optic | `Models/dragonfly/` (+ hover cycle) |
| Centipede | Low crawler with thirteen pairs of walking legs and front sensor whiskers | `Models/centipede/` (+ walk cycle) |
| Mantis | Upright scout with compound eyes, folded wing cases and hinged capture arms | `Models/mantis/` (+ walk cycle) |

### Feral Circuit
Aggressive predator frames built to look like dinosaurs and reptiles.

| | |
|---|---|
| Theme | Dinosaur / reptile robots |
| Palette | Jungle-green armour, olive ceramic, oxidised bronze |
| Lights | Bioluminescent green veins, ember-orange optics and furnace |
| Feel | Feral, hunting, hot-running |

| Unit | Role / form | Files |
|---|---|---|
| Raptor | Two-legged hunter with dorsal spines and a tail | `Models/raptor/` (+ walk cycle, pounce-bite attack) |
| Viper | Snake-like machine, raised cobra posture. Moved here from Night Relay | `Models/viper/` (+ slither cycle, cobra-strike attack) |
| Trihorn | Four-legged heavy line-breaker, triceratops-inspired: plate-fan shield frill with sensor ports, twin brow lances with furnace emitters, nose horn, bronze cutting beak | `Models/trihorn/` (+ walk cycle, lance-charge attack) |
| Stegosaur | Four-legged heavy walker: arched armoured back with two staggered rows of rim-lit heat-sink plates, chest furnace, cutter beak, four-spike tail | `Models/stegosaur/` (+ walk cycle, tail-whip attack) |

### Redline Legion
Disciplined military war machines: humanoids, droids and mecha.

| | |
|---|---|
| Theme | Humanoid / droid / mecha. No animal-like parts |
| Palette | Mirror-chrome endoskeleton, brushed steel, gunmetal armour |
| Lights | Arc white running lights, redline red, reactor-orange optics |
| Feel | Disciplined, heavily armed, military |

| Unit | Role / form | Files |
|---|---|---|
| Enforcer | Humanoid assault frame: rotary cannon arm and taloned off-hand | `Models/enforcer/` (+ head close-up) |
| Bastion | Heavy siege mecha: cockpit canopy, shoulder missile racks, shield-and-claw arm, twin heavy cannon | `Models/bastion/` |
| Reaper | Lean sniper/skirmisher: backward-bending legs on flat metal feet, sensor head, scythe forearm, long rail rifle | `Models/reaper/` |
| Cyclops | Hunched one-eyed brute: oversized head with a giant reactor eye under a V brow, single horn, compact pauldrons, armour hump, knuckled siege fist, forge maul | `Models/cyclops/` |

## Players

The player has a body on the battlefield: a human **hacker** who runs through the
crossfire, plants a hacking device on a robot, deploys a satellite dish to set the rally
point and throws a homing beacon to focus a target.

- **Players are not robots.** The art rules above are for units. A hacker is a human in
  a hooded tactical jacket, cargo trousers, boots, gloves and a smoked visor, with a pack
  that carries the folded dish. Players are subdued: dark, muted clothing, with very
  little glow.
- **Size.** About 1.1 world units tall, roughly a third of an Enforcer, small among the
  machines.
- **Colour slots.** The hacker has its own seven slots:

  | Slot | Job |
  |---|---|
  | `jacket` | Hood and jacket |
  | `trousers` | Legs |
  | `gear` | Pack, straps, gloves, boots, pouches |
  | `trim` | Zips, buckles, visor frame, device and dish casings |
  | `skin` | Face and neck |
  | `visor` | Visor lens |
  | `accent` | The only glow: visor line, wrist display, device and dish lights |

  `accent` always shows the team colour and players can't choose it. That way you can
  tell sides apart under any skin, together with the team ring on the ground.
- **Skins.** `src/skins.js` holds five muted outfit presets (`charcoal`, `urban`,
  `desert`, `navy`, `forest`) and eight skin tones, chosen separately so that picking an
  outfit never changes skin. A test rejects outfit colours that are too bright or
  saturated.
- **Ready for swappable parts.** Part groups hang under fixed socket bones:
  `socket_head` (face, hood, visor), `socket_torso` (jacket and arms), `socket_legs`
  (trousers, boots) and `socket_back` (the pack). A later version can replace one group,
  such as a helmet instead of the hood, without rebuilding. Hiding `socket_head` will also
  suit a first-person view.
- **Clips.** `idle`, `run`, `dodge_l`, `dodge_r`, `plant`, `aim` and `deploy`.
  - `aim` moves only the upper body, so `src/player.js` layers it over `idle` or `run`.
  - `plant` and `deploy` end at the moment of release. The game hides the carried device
    or dish (`showProp`), spawns the world copy (`createProp`), then plays `idle` or `run`.
  - The world copies have their own clips: `device_blink`, `dish_unfold` and `dish_sweep`.
- **Files.**
  - `Models/hacker/hacker.py` builds the model.
  - `Models/hacker/hacker_clips.py` keys the clips.
  - `Models/hacker_kit.py` holds the slots and mesh helpers.
  - `tools/export_hacker.py` writes `public/players/hacker.glb`.

Render the hero image and save the blend, then export for the game (PowerShell, from the
repository root):

```powershell
& "C:/Program Files/Blender Foundation/Blender 5.0/blender.exe" -b --factory-startup --python-exit-code 1 -P Models/hacker/hacker.py -- --blend "$PWD/Models/hacker/Hacker.blend" --render "$PWD/Models/hacker/Hacker.png" --samples 16
& "C:/Program Files/Blender Foundation/Blender 5.0/blender.exe" -b --factory-startup --python-exit-code 1 -P tools/export_hacker.py
```

Give `--blend` and `--render` absolute paths. Blender reads relative ones from the drive
root.

To see the hacker in the arena, run `npm run dev` and open `/hacker.html`. This dev
preview shows the hacker next to an Enforcer at the game's overhead camera or a close
follow camera (`V`). It has keys to cycle clips (`C`), the aim layer (`A`), outfits
(`O`), tones (`K`), team (`Y`), carried props (`P`) and a turntable (`R`).

## Team colours and hacking

During a battle a droid can be hacked and turned to the other side. A hacked droid
keeps its armour but lights up in its new team's colours. So that every model can be
shown in every team's colours:

- **Models ask for colour slots, never for colours.** Each team's palette, defined in
  `PALETTES` in `Models/droid_kit.py`, fills seven slots:

  | Slot | Job | Night Relay | Feral Circuit | Redline Legion |
  |---|---|---|---|---|
  | `armour` | Main dark body | Obsidian / satin | Jungle armour | Gunmetal armour |
  | `panel` | Secondary plating | Petrol ceramic | Olive ceramic | Mirror chrome |
  | `metal` | Rams, hinges, trim | Blue titanium | Oxidised bronze | Brushed steel |
  | `gasket` | Seals, recesses | Carbon gasketing | Carbon gasketing | Carbon gasketing |
  | `signal_a` | Dominant running light | Ion cyan | Biolume green | Redline red |
  | `signal_b` | Accent running light | Ultraviolet rose | Ember orange | Arc white |
  | `optic` | Eyes, reactor cores, muzzles | Infrared aperture | Furnace core | Reactor aperture |

  Each palette also lists three wing-foil tints for see-through membranes.
- **Material names are `slot | display name`**, for example `signal_a | Ion cyan`, and each
  material is tagged with its slot. The game can find every `signal_a` on a droid and
  recolour it.
- **Glow lives on its own materials.** Light strips, lenses and hinge rings are
  separate parts. Never mix glow into armour or paint it into a texture.
- **Use the glow slots consistently.** `signal_a` goes on the large light areas,
  `signal_b` on accents, `optic` on hot spots, so a hacked droid looks right in any
  team's colours.
- **Darker variants** such as the Bastion's canopy glass or the Dragonfly's compound
  eye come from `derived()`. They follow their parent slot, so a hack recolours them too.
- **Team markings** such as logos or crests should be separate parts on slot
  materials, never built into the shape.

## Project layout

Teams are tracked here in the README, not in file names, because droids can change
teams (the Viper already has) and every droid can be shown in every palette.

```
Models/
  droid_kit.py          shared kit: team palettes, --team/--hacked-by/--stage options,
                        stage, geometry helpers
  gait.py               shared walk-cycle rigging: IK legs, looping bake, travel
  feral_walks.py        walk scenes from saved display models (Feral; Redline via
                        redline_walks.py): hinged legs, sway, IK leg solver
  feral_attacks.py      Raptor, Trihorn and Stegosaur attack scenes
  contact_sheet.py      renders every droid in every palette into contact sheets
  contact_sheets/       the sheets (individual renders in cells/ are not committed)
  tools/encode_frames.py  PNG sequence -> MP4, using Blender's own FFmpeg
  <droid>/              one folder per droid:
    <droid>.py            build script (the source of truth)
    <Droid>.blend         saved build
    <Droid>.png           hero render in its home palette
    <Droid> - <Cycle>.*   animation blend / video, where there is one
  hacker_kit.py         player kit: hacker colour slots, mesh builder, pose helpers
  hacker/               the player hacker:
    hacker.py             build script (model, rig, props, hero render)
    hacker_clips.py       procedural clips for the hacker and its props
    Hacker.blend          saved build
    Hacker.png            hero render
tools/
  export_units.py       robot .bin export for the game
  export_hacker.py      hacker + props glb export (public/players/hacker.glb)
```

Droids: `stalker`, `dragonfly`, `centipede`, `mantis`, `viper`, `raptor`, `trihorn`,
`stegosaur`, `enforcer`, `bastion`, `reaper`, `cyclops`. Each script carries a default
palette, its home team's, used when `--team` isn't given. Change it when a droid
changes teams, and update the tables above.

## Pipeline

- `Models/droid_kit.py` holds the shared building blocks, materials helper, stage
  setup and command-line handling. The Stalker, Viper and Dragonfly scripts keep
  their own geometry helpers but take palettes and options from the kit. The
  Dragonfly also reuses the Stalker's helpers from `stalker/stalker.py`.
- Each script builds its droid facing front (-Y), turns it into a hero pose, then
  sets up the stage.
- Render a droid, or save its `.blend` file, without opening Blender:

  ```
  "C:/Program Files/Blender Foundation/Blender 5.0/blender.exe" -b -P Models/reaper/reaper.py -- --blend Models/reaper/Reaper.blend --render Models/reaper/Reaper.png [--samples 12]
  ```

  Use `--samples 12` for quick previews. Final renders use the default of 48.
- Every build script (including the Viper slither) takes the
  same team options:

  | Option | Effect |
  |---|---|
  | `--team T` | Full re-skin in team T's palette (`night_relay`, `feral`, `redline`) |
  | `--hacked-by T` | Keeps the droid's own armour; all glowing parts switch to team T's colours. This is how a hacked droid looks in the game |
  | `--stage S` | Stage colours: a team, or `neutral`. Defaults to the glow team |
  | `--percent P` | Render size as a percentage |

  The Dragonfly only overwrites its own `.blend` and `.png` on a plain build with
  no options.
- `python Models/contact_sheet.py` renders every droid in every palette and saves
  two sheets to `Models/contact_sheets/`: **Full Palettes** and **Hacked**. Individual
  renders are cached in `cells/`; pass `--fresh` to redo them.
- Animated units (Stalker walk, Viper slither, Dragonfly hover, Centipede walk,
  Mantis walk) have separate scripts or blends that add a rig and a looping in-place
  cycle. The Centipede and Mantis walks (`<droid>_walk.py`) are built on
  `Models/gait.py`, which records each part as the build script makes it, adds
  two-bone IK legs, bakes the gait and carries the rig forward on a travel empty.
  Save one with `-- --blend "Models/mantis/Mantis - Walk.blend"`, or render frames
  with `-- --frames C:/out/frame_`. The Centipede walks with its spine
  straightened, since the hero pose's curl can't walk a straight line.
  `Models/tools/encode_frames.py` turns a folder of rendered frames into an MP4.
- Feral Circuit attacks are one-shot clips, saved as `<Droid> - Attack.blend`. Each
  starts and ends on the hero pose so it can blend from and back to idle, and the
  `optic` glow (plus other glow slots on the Stegosaur) surges on the strike.
  The keys sit on the slot materials, so a hack recolour still applies.
  - `blender -b -P Models/feral_attacks.py [-- Raptor Trihorn Stegosaur]` opens the
    saved display models and rigs them on empties, like `feral_walks.py`. The feet
    stay planted: the legs are re-solved every frame as the torso moves.
    Raptor: coil, lunge, bite, talon rake, shake (36 frames). Trihorn: rear while
    the emitters charge, then a lance charge and goring toss (40). Stegosaur:
    crouch and forefoot stomp, tail raised and coiled to port, then a lagging whip
    across to starboard with overshoot and rebound (56).
  - `Models/viper/viper_strike.py` builds the Viper on its slither rig plus a jaw
    bone. The neck draws back, strikes forward and down with the jaw wide, bites
    and rears back up while the coil stays still (32 frames). Save with
    `-- --blend "Models/viper/Viper - Attack.blend"`. It takes the team options.

## Open questions

- Some existing units don't fully match their team theme yet:
  - **Viper** moved from Night Relay to Feral Circuit, since a snake is reptilian.
    Its build now defaults to the Feral palette. The earlier Night Relay stills are
    kept as `Viper - Night Relay palette.*`. The slither blend and video are still the
    Night Relay-coloured originals; re-render them with `viper_slither.py` to get
    Feral colours.
  - **Enforcer** (Redline) has toe claws, taloned fingers, fangs, a lit maw and
    horn-like vents.
  - **Bastion** (Redline) has a three-pronged crusher claw hand. This could stay as a
    mechanical gripper or become a hydraulic hand.
  - **Cyclops** (Redline) has a single horn.
- Night Relay, Feral Circuit and Redline Legion each have four units.
