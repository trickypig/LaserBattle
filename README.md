# LaserBattle

A web-based laser-combat game between teams of robots. Each team is a faction with its
own colours and its own silhouettes, but all teams belong to one shared world.

## Play the prototype

Choose Night Relay, Feral Circuit or Redline Legion, then select an AI opponent
or [play head-to-head](#head-to-head). Each side fields two of each of its four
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

For solo play, click **Deploy team** to see the matchup. You command the army on the left.
Pick an opening order and click **Start battle** or press Space. Your robots
move and fire automatically. Use **Change teams** before battle, in the pause
menu or after a match to return to the selection screen.

| Key | Order | Effect |
|---|---|---|
| W / S | Drive Hacker | Move forward or backward along your facing in either view |
| A / D | Turn Hacker | Turn left or right. The Hacker camera turns with you |
| Q / E | Strafe | Sidestep left or right without turning |
| Space | Jump during battle | Jump in place or while running. Cover still blocks movement |
| Enter | Pause | Open the pause menu. Online matches continue while the menu is open |
| Click empty ground | Move Hacker | Run to that spot without changing the army's current order |
| 1 | Advance | Frontline robots close in, ranged support seeks clear firing lanes, and flankers approach from the wings |
| 2 | Hold | Stand ground and reduce incoming damage by 26% |
| 3 | Rally | Run to the selected spot and deploy a satellite dish to call the formation |
| 4 | Focus | Close to within five units and toss a homing beacon onto an enemy. Clicking an enemy directly also works |
| 5 / 6 / 7 | Speed / Power / Shield | Deploy one matching satellite from inventory |
| H | Hack | Approach within 1.35 units and plant a device to borrow a robot for nine seconds or reclaim a stolen ally |
| M | Cycle map before battle | Cycle through Neon Boulevard, Switchback District and Lantern Grid. Lantern Grid has four east?west routes, staggered cross streets and Hacker-only service passages. |
| V | Switch camera | Toggle between the battlefield overview and a close view behind your Hacker |
| Esc | Cancel | Cancel target selection or a pending Hacker action |

The Hacker marked **YOU** follows the dashed route around cover. Robots keep their
previous order until the dish is placed or the beacon lands. A new assignment
replaces the pending one. Right-click to cancel. Advance and Hold are immediate.
Manual steering cancels the current Hacker assignment and keeps the army order.
Opening assignments start when the battle begins.

You start with one Override Chip and no satellites. Run to a lit crate to collect its item, or click the crate to send your Hacker. Action buttons show your stock. A completed hack spends one chip, and a completed boost deployment spends one matching satellite.

Each satellite boosts friendly robots inside its ring for 12 seconds. Deploying another replaces it.
Speed leaves cyan streaks and increases movement speed by 60%. Power makes robots look 50% bigger
and deal 50% more damage. Shield surrounds them with a violet barrier and cuts incoming damage by 40%.

Hacked robots throw off sparks while under enemy control.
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

## Head-to-head

For a local test, run `npm run dev` and open the same address in two tabs.
For two devices on one network, run these commands on the host computer.

```sh
npm ci
npm run build
npm start
```

Open `http://localhost:3000/` on the host and `http://<host-LAN-IP>:3000/`
on the other device. The Node server serves the build and accepts WebSockets
on the same port. Set `HOST` or `PORT` to override the defaults of `0.0.0.0` and `3000`.

1. The host chooses a team and map, then selects **Create Room** and shares
   the code.
2. The guest selects **Join a Game** and enters the six-character code. The
   host's team is greyed out. The guest picks one of the remaining teams and
   selects **Join as …**. The host starts on the left, the guest on the right.
   Each sees **YOU** above their own Hacker.
3. Choose opening orders and press **Ready** on both clients. The match runs
   continuously, including while a menu is open or a tab is in the background.
   Leaving during play forfeits the match. Create a new room for a rematch.

The server in `server/rooms.js` owns the clock, simulation, loot and result.
It assigns each connection one side and validates commands in `server/sync.js`.
Clients send orders, target IDs or ground coordinates, and steering changes.
The server ticks at 60 Hz and sends changes at 12 Hz plus the final result.
`src/multiplayer.js` interpolates position and heading between updates. Clients
load the map and models locally and handle outfits, animation, effects, camera,
sound and HUD. Solo matches run locally without a connection to the room server.

By default the client connects to `match` relative to the page. Set
`VITE_MATCH_URL` at build time to use a separate WebSocket server. A static
upload alone only serves solo play. Rooms live in memory, expire after five
minutes if unstarted and end on disconnect. There is no reconnect or persistent
account system.

### Production on Railway and IONOS

IONOS serves the browser game at `https://laser.trickypig.com/`. Reserve
`https://laser.trickypig.com/api` for future PHP/MySQL accounts, rankings
and match history. Use same-origin `/api` paths in the browser. When adding
PHP, preserve the `api/` directory across static site deployments or map it
outside the directory replaced by the upload. Railway runs the Node match
server. Private rooms work without a database or PHP endpoint.

1. Once the multiplayer files, `Dockerfile`, `.dockerignore` and `railway.json`
   are on GitHub, create a Railway project from `trickypig/LaserBattle` on
   branch `main`. Leave the root directory at the repository root. Both
   `src/` and `server/` are needed. Choose one region near the players.
2. Leave build and start command overrides empty. Railway reads
   [the project configuration](railway.json). The Docker build installs
   runtime dependencies and runs the multiplayer tests. The container starts
   `node server/start.js --match-only` and listens on Railway's injected
   `PORT`. No service variables are required for the default site origin.
3. In the service settings under **Networking → Public Networking**, select
   **Generate Domain**. Check that `https://<railway-host>/health` returns
   `ok`. A 404 at the domain root is expected. The WebSocket path is `/match`.
4. On the machine that builds the IONOS website, create `.env.production.local`
   in the project root with this line, replacing the example hostname.

   ```dotenv
   VITE_MATCH_URL=wss://your-service.up.railway.app/match
   ```

   This is public browser configuration. Keep credentials out of Vite variables.
   The file is ignored by Git. Run the usual production build and publish
   `dist/` to IONOS. A hostname change requires a new website build.
5. Open the IONOS page on two clients. On the first, choose a team and
   select **Create Room**. On the second, select **Join a Game**, enter the
   code and pick one of the remaining teams. Ready both players and test the
   guest controls and result.

The server accepts WebSocket upgrades from `https://laser.trickypig.com`
by default. To change this list, set `MATCH_ORIGINS` on
Railway to the complete comma-separated list of exact origins, including
the scheme, without paths or trailing slashes. This checks browser origins
only. Players are still anonymous. For local games, `npm run dev` keeps
the local match server. To run a LAN build, omit the production URL when
building so the game connects to the same host.

Keep **one always-on replica**. Room codes and matches are in process memory.
During replacement, the old instance stops taking new connections, closes
waiting rooms and has up to 135 seconds to finish active battles. A crash or
lost connection can still end a battle. Watch paths in `railway.json` avoid
restarting matches for art or UI changes. Add any new shared simulation
modules to those paths. Publish compatible client and server versions together.

See Railway's [deployment settings](https://docs.railway.com/config-as-code/reference),
[domain setup](https://docs.railway.com/networking/public-networking) and
[cost controls](https://docs.railway.com/pricing/cost-control).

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
| Enforcer | Light reverse-jointed gunner with a wedge chassis, slit scanner and twin rotary cannons | `Models/enforcer/` |
| Bastion | Heavy siege mecha: cockpit canopy, shoulder missile racks, shield-and-claw arm, twin heavy cannon | `Models/bastion/` |
| Reaper | Lean sniper/skirmisher: backward-bending legs on flat metal feet, sensor head, scythe forearm, long rail rifle | `Models/reaper/` |
| Cyclops | Hunched one-eyed brute: oversized head with a giant reactor eye under a V brow, single horn, compact pauldrons, armour hump, knuckled siege fist, forge maul | `Models/cyclops/` |

## Players

The player, AI commander and outfit preview all use `Models/hacker2/Hacker2-rigged.glb`.
The 3,600-triangle body is based on [Hacker & هکر | Character](https://sketchfab.com/3d-models/hacker-character-1599180593d44ece83d7eb4d6434e548)
by [BakhtiarSource](https://sketchfab.com/iranan), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
For LaserBattle we simplified, scaled, UV unwrapped, textured, rigged and animated the model.

- `src/player.js` shares the mesh geometry and textures. Each instance has its own
  skeleton, mixer and materials so the portrait and both teams animate and dress independently.
- Charcoal is embedded in the GLB. Urban, Desert, Navy, Forest and Crimson use the
  [alternate maps](Models/hacker2/outfits/README.md). The game saves the player's
  choice under `laserbattle.hacker.outfit`. The AI wears Charcoal. Team colours
  remain visible on equipment and the ground ring.
- The rig supports `idle`, `run`, `dodge_l`, `dodge_r`, `plant`, `aim` and `deploy`.
  The upper-body aim layer can play over running. On release, the game hides a
  carried prop and animates its world copy with `device_blink`, `dish_unfold` or `dish_sweep`.

Vite bundles the rig and outfit maps directly. To rebuild them with Blender 5,
run these commands from the repository root. The first step requires the original
download at `Models/hacker2_glb/source/Hacker.glb`. Skip it to reuse `Models/hacker2/Hacker2.glb`.

```powershell
$blender = "C:/Program Files/Blender Foundation/Blender 5.0/blender.exe"
& $blender -b --factory-startup --python-exit-code 1 -P tools/optimize_hacker.py
& $blender -b --factory-startup --python-exit-code 1 -P tools/rig_hacker2.py
& $blender -b --factory-startup --python-exit-code 1 -P tools/bake_hacker2_outfits.py
```

Run `npm run dev` and open `/hacker.html` to compare the Hacker with an Enforcer.
Use Space to preview the jump, V for the camera, C for clips, A for aim, O for outfits, Y for team, P for
props and R for rotation. M switches to the classic model (`/hacker.html?model=1`),
where K cycles skin tones. `tools/export_hacker.py` exports only that classic model.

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
  hacker2/              in-game Hacker rig, baked outfits and model previews
  hacker/               classic Hacker and shared animation sources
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
- To rebuild just the Enforcer, save its display blend first, then run Blender
  with `-b -P Models/redline_walks.py -- Enforcer`, `-b -P Models/redline_attacks.py -- Enforcer`
  and `-b -P tools/export_units.py -- Enforcer` in that order. The walk uses
  the model's joint pivots and the attack alternates the two rotary mounts.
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
  - **Bastion** (Redline) has a three-pronged crusher claw hand. This could stay as a
    mechanical gripper or become a hydraulic hand.
  - **Cyclops** (Redline) has a single horn.
- Night Relay, Feral Circuit and Redline Legion each have four units.
