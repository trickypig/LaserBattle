# Player Hacker Model Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A procedurally built, animated human hacker with its device and dish props, exported as one glb and drawn in three.js with per-slot colour skins, plus a dev preview page.

**Architecture:** A Blender 5 script builds the hacker from rigid parts parented to the bones of an armature named `hacker`. It also builds two small prop armatures, `prop_device` and `prop_dish`. A headless export script writes `public/players/hacker.glb` with named actions as clips and each material's `slot` as glTF extras. `src/player.js` loads the glb, gives each instance its own per-slot shader materials, and plays clips through an `AnimationMixer` with a full-body track and an upper-body layer. `src/skins.js` holds outfit presets and skin tones as data.

**Tech Stack:** Blender 5.0 Python (bpy) with the built-in glTF exporter; three ^0.180 (`GLTFLoader` from `three/addons/loaders/GLTFLoader.js`, `AnimationMixer`); Vite 7; `node --test`.

**Spec:** `docs/superpowers/specs/2026-12-11-player-hacker-design.md`

## Global Constraints

- Blender: `C:/Program Files/Blender Foundation/Blender 5.0/blender.exe`, run headless with `-b --factory-startup --python-exit-code 1`.
- No new npm dependencies. Import GLTFLoader from `three/addons/...`.
- Hacker colour slots, exactly: `jacket`, `trousers`, `gear`, `trim`, `skin`, `visor`, `accent`. Blender material names are `slot | display name`, and each material carries a custom property `slot`.
- `accent` is the only glowing slot, always shows the team colour, and players can't choose it.
- Height: about 1.1 world units, in the range 1.05–1.15. The glb is Y-up and faces -Z, like the robots in game.
- Budgets: under 8000 triangles for the `hacker` subtree, at most 30 bones in the hacker armature, and at most 60 mesh nodes under `hacker`. Join parts that share a bone and slot before export.
- Socket bones, exactly: `socket_head`, `socket_torso`, `socket_legs`, `socket_back`. Prop bones: `prop_hand_r`, `prop_back_dish`. Carried prop objects: `carried_device`, `carried_dish`. They are kept separate and never joined.
- Hacker clips: `idle`, `run`, `dodge_l`, `dodge_r`, `plant`, `aim`, `deploy`. `aim` keys upper-body bones only. Root motion is removed from all clips.
- Prop clips. These are deliberately prefixed so names stay unique in one glb, which refines the spec's bare `unfold`/`idle`: `device_blink` (loop), `dish_unfold` (one-shot), `dish_sweep` (loop).
- Look: human, not robotic. No chamfered armour shells, plating or lens-ring eyes. Muted outfit colours. The robot art rules in the README don't apply to players.
- The working tree is being changed by other work, and `src/renderer.js` changes often. Re-read it before Task 5, and commit only the files each task names.
- **Most of the game is uncommitted.** `src/`, `test/`, `public/` and `package.json` are untracked, and `README.md` has the user's uncommitted edits. Committing `src/renderer.js` or `README.md` would sweep in work that isn't ours, so before either commit, stop and ask the user. New files we create are safe to commit.

## Review Focus

- **Partial or bad skin data** from a future menu or a saved setting. Missing slots keep their current colour. A bad colour string throws an error naming the slot. Pinned in Task 1 and Task 4.
- **Two hackers sharing one loaded asset.** Recolouring or animating one must not change the other. Pinned in Task 4.
- **Calling `play` with an unknown clip name.** It throws an error listing the available clips instead of silently freezing in the bind pose. Pinned in Task 4.
- **Replaying clips.** `play(sameLoop)` while that loop is running does nothing. `play(oneShot)` restarts it, holds the last frame, and calls `onDone` once. Pinned in Task 4.
- **The model faces the wrong way, or is the wrong size, after export.** The export script asserts that the visor lies on the -Z side and that the height is within 1.05–1.15. Pinned in Task 2.

---

### Task 1: Skin data

**Files:**
- Create: `src/skins.js`
- Test: `test/skins.test.js`

**Interfaces:**
- Produces:
  - `OUTFIT_SLOTS = ['jacket','trousers','gear','trim','visor']`
  - `outfits`: an object keyed `charcoal`, `urban`, `desert`, `navy`, `forest`, each value `{jacket,trousers,gear,trim,visor}` as `'#rrggbb'`
  - `tones`: an array of 8 `'#rrggbb'` skin tones, light to dark
  - `DEFAULT_SKIN = { outfit: 'charcoal', tone: 3 }`
  - `skinColors(outfit: string | Partial<Outfit>, tone: number) -> {jacket,trousers,gear,trim,visor,skin}`. A string looks up a preset. An object is merged over `charcoal`. It throws `Error('Unknown outfit: x')`, `Error('Bad colour for jacket: x')`, or `Error('Unknown tone: n')` (for a non-integer or out-of-range tone).

- [ ] **Step 1: Write the failing tests** in `test/skins.test.js`
  - `every outfit defines every outfit slot as a hex colour`: each `outfits[k]` has exactly `OUTFIT_SLOTS`, each matching `/^#[0-9a-f]{6}$/i`.
  - `outfits are muted`: for every outfit colour, converted to HSL, `l <= 0.45` and `s <= 0.45`. This is the spec's "subdued, not neon" anti-goal.
  - `there are 8 valid tones`: `tones.length === 8`, all hex.
  - `skinColors resolves a preset with a tone`: `skinColors('navy', 0)` deep-equals `{...outfits.navy, skin: tones[0]}`.
  - `skinColors merges a partial outfit over charcoal`: `skinColors({jacket:'#112233'}, 2).trousers === outfits.charcoal.trousers`, and `.jacket === '#112233'`.
  - `skinColors rejects bad input`: throws `/Unknown outfit/` for `'neon'`, `/Bad colour for jacket/` for `{jacket:'red'}`, and `/Unknown tone/` for `8`, `-1` and `1.5`.
- [ ] **Step 2: Run them and check they fail.** Run `npm test -- test/skins.test.js`. Expected: FAIL, because the module isn't found.
- [ ] **Step 3: Implement `src/skins.js`.** Choose muted colours that pass the test, and a realistic range of 8 skin tones.
- [ ] **Step 4: Run them and check they pass.** Run `npm test -- test/skins.test.js`. Expected: PASS.
- [ ] **Step 5: Commit.** `git add src/skins.js test/skins.test.js; git commit -m "Add hacker skin presets and tones"`

### Task 2: Hacker model, rig and export

**Files:**
- Create: `Models/hacker_kit.py`. This holds the hacker slots, the default `charcoal` palette (the same hex values as `src/skins.js`, converted to linear RGB), a `material(slot, display, rgb, roughness, glow=0)` helper that sets `mat["slot"]`, and simple rounded human-part helpers.
- Create: `Models/hacker/hacker.py`. This builds the armature, parts, sockets and carried props, then poses and renders. It supports `--blend` / `--render` through `droid_kit.cli()`.
- Create: `tools/export_hacker.py`
- Create: `Models/hacker/Hacker.blend`, `Models/hacker/Hacker.png` (generated)
- Create: `public/players/hacker.glb` (generated)
- Test: `test/hacker-asset.test.js`

**Interfaces:**
- Consumes: the default outfit colours from Task 1, which Python mirrors as constants.
- Produces: `public/players/hacker.glb` with root nodes `hacker`, `prop_device` and `prop_dish`. In it:
  - every material has `extras.slot` set to one of the 7 slots;
  - nodes `socket_head`, `socket_torso`, `socket_legs` and `socket_back` exist under `hacker`, with each part group parented beneath its socket (the arms under `socket_torso`);
  - `carried_device` sits under `prop_hand_r` and `carried_dish` under `prop_back_dish`.

  The test helper `readGlb(path) -> json` (parse the GLB header and the JSON chunk) lives in `test/glb.js` for reuse in Task 3.

- [ ] **Step 1: Write the failing test** `test/hacker-asset.test.js`, using `test/glb.js`:
  - `hacker glb has the three roots`: the scene's root node names include `hacker`, `prop_device` and `prop_dish`.
  - `every material is tagged with a known slot`: every `materials[i].extras.slot` is in the 7-slot list, and `accent` appears in at least one.
  - `sockets and carried props exist under hacker`: walk the children of `hacker`. All four `socket_*` names, `prop_hand_r`, `prop_back_dish`, `carried_device` and `carried_dish` are found. `carried_device` is a descendant of `prop_hand_r`.
  - `hacker stays within budget`: the sum of (index accessor count / 3) over the mesh primitives under `hacker` is `< 8000`, and the number of mesh nodes under `hacker` is `<= 60`.
- [ ] **Step 2: Run it and check it fails.** Run `npm test -- test/hacker-asset.test.js`. Expected: FAIL with ENOENT for `hacker.glb`.
- [ ] **Step 3: Build `Models/hacker/hacker.py`.** Build facing -Y in Blender, like the droids.
  - **Proportions:** a slightly stylised adult. Hood or high collar, tactical jacket, cargo trousers, boots, gloves, a visor across the eyes with a thin accent line, and a wrist display (`accent`).
  - **Back pack:** a pack (`gear`) with the folded dish.
  - **Rig:** about 25 bones, including the hips root, spine, neck, head, arms, legs and the six named socket and prop bones. Every part is rigid and bone-parented.
  - **Joins:** join parts that share (bone, slot), except the carried props.
  - **End of build:** assert `len(arm.data.bones) <= 30` and an overall height of 1.05–1.15.
  - **Hero render:** pose it and render on the `droid_kit` stage with a neutral stage.
- [ ] **Step 4: Render and inspect the hero image.** Run `& "C:/Program Files/Blender Foundation/Blender 5.0/blender.exe" -b --factory-startup --python-exit-code 1 -P Models/hacker/hacker.py -- --blend Models/hacker/Hacker.blend --render Models/hacker/Hacker.png --samples 16`. Open `Models/hacker/Hacker.png`. Expected: clearly human, not robotic, muted colours, glow only on the visor line, wrist and device.
- [ ] **Step 5: Write `tools/export_hacker.py`.**
  - Open `Hacker.blend`, rotate the three roots 180° about Z so the glb faces -Z, and apply limited dissolve (27°) to the meshes.
  - Export with `bpy.ops.export_scene.gltf(filepath=..., export_format='GLB', export_extras=True, export_yup=True, export_animations=True, export_animation_mode='ACTIONS', export_image_format='NONE')`.
  - **Before export, assert** in Blender that the visor material's world centre has `y > 0` after the rotation (which becomes -Z in glTF), and that the height is 1.05–1.15.
- [ ] **Step 6: Export.** Run `& "C:/Program Files/Blender Foundation/Blender 5.0/blender.exe" -b --factory-startup --python-exit-code 1 -P tools/export_hacker.py`. Expected: exit code 0, and `public/players/hacker.glb` is written.
- [ ] **Step 7: Run the test and check it passes.** Run `npm test -- test/hacker-asset.test.js`. Expected: PASS.
- [ ] **Step 8: Commit.** `git add Models/hacker_kit.py Models/hacker tools/export_hacker.py public/players/hacker.glb test/hacker-asset.test.js test/glb.js; git commit -m "Add hacker player model, rig and glb export"`

### Task 3: Animations and props

**Files:**
- Modify: `Models/hacker/hacker.py`. Add the clip authoring and the `prop_device` and `prop_dish` armatures with their parts.
- Modify: `test/hacker-asset.test.js`
- Regenerate: `Hacker.blend`, `Hacker.png`, `public/players/hacker.glb`

**Interfaces:**
- Consumes: the rig and bone names from Task 2.
- Produces: glb animations named `idle`, `run`, `dodge_l`, `dodge_r`, `plant`, `aim`, `deploy`, `device_blink`, `dish_unfold`, `dish_sweep`. The prop parts use the same slot materials, with `accent` for the lights.

- [ ] **Step 1: Add the failing tests**
  - `all clips are exported`: `animations.map(a => a.name)` includes all 10 names. Extra clips are allowed.
  - `aim keys only upper-body nodes`: every channel target node of `aim` is a descendant of the spine bone (name it `spine` in Task 2), never `hips` or the leg bones.
  - `hacker clips have no root translation`: no channel in the 7 hacker clips targets `translation` on the `hacker` node or the `hips` bone, other than a vertical bob. Each such translation output keeps x and z within ±0.02.
  - `prop clips target their own prop`: the `device_*` channels target only nodes under `prop_device`, and the `dish_*` channels only nodes under `prop_dish`.
- [ ] **Step 2: Run them and check they fail.** Run `npm test -- test/hacker-asset.test.js`. Expected: FAIL on the clips.
- [ ] **Step 3: Author the clips in `hacker.py`.** Keyframe each clip as its own action, stashed on its armature so `ACTIONS` mode exports it.
  - **`idle`:** a loop of about 2 s.
  - **`run`:** a loop of about 0.6 s, low and fast.
  - **`dodge_l` / `dodge_r`:** about 0.6 s each, a dive or roll and recovery. Author them as two separate clips; don't mirror one at runtime.
  - **`plant`:** about 1.2 s. Crouch and press `carried_device` forward at a hand height of about 0.5 units, then stand.
  - **`aim`:** a loop of the right arm raised forward with the wrist display out, spine and upward only.
  - **`deploy`:** about 1.8 s. Swing the pack and set `carried_dish` down on the ground in front.
  - **`device_blink`:** a pulsing light, done by scaling a light part.
  - **`dish_unfold`:** about 1 s, petals opening.
  - **`dish_sweep`:** a slow yaw loop.
- [ ] **Step 4: Regenerate.** Run the Task 2 Step 4 render command, then the Step 6 export command. Expected: both exit 0.
- [ ] **Step 5: Run the tests and check they pass.** Run `npm test`. Expected: PASS for all tests, including the existing `units` and `battle` tests.
- [ ] **Step 6: Commit.** `git add Models/hacker public/players/hacker.glb test/hacker-asset.test.js; git commit -m "Animate hacker and add device and dish props"`

### Task 4: Runtime player module

**Files:**
- Create: `src/player.js`
- Test: `test/player.test.js`. This runs in node. three's `Object3D`, `AnimationMixer` and `ShaderMaterial` need no WebGL.

**Interfaces:**
- Consumes: `skinColors`, `DEFAULT_SKIN` and `outfits` from Task 1. The asset shape `{ scene, animations }` that GLTFLoader returns for the Task 2/3 glb.
- Produces:
  - `loadHackerAsset(url = import.meta.env.BASE_URL + 'players/hacker.glb') -> Promise<{scene, animations}>`
  - `createHacker(asset, { outfit = 'charcoal', tone = 3, team = 0, teams }) -> Hacker`. Here `teams` is an array of `THREE.Color`, indexed by the match-side `team`, the same as robots.
  - `Hacker` has:
    - `mesh` (a clone of the `hacker` node)
    - `play(name, onDone?)`
    - `layer(name | null)`
    - `setSkin(outfit, tone?)`
    - `setTeam(team)`
    - `showProp('device' | 'dish', visible)`
    - `sockets` (`{head, torso, legs, back}` as `Object3D`)
    - `materials` (`{slot: ShaderMaterial}`)
    - `update(dt)`
    - `dispose()`
  - `createProp(asset, 'device' | 'dish', team, teams) -> { mesh, play(name), update(dt), dispose() }`
  - `hackerMaterial(color: THREE.Color, glow: boolean) -> ShaderMaterial`

- [ ] **Step 1: Write the failing tests** with a synthetic asset. The test builds a `Group` named `hacker` with bones and sockets as `Object3D`s, meshes whose materials have `userData.slot`, `carried_device` and `carried_dish`, plus a `prop_device` group. Its clips are hand-made `AnimationClip`s named `idle`, `run` (looping, on `spine.rotation`), `plant` (one-shot) and `aim` (on the arm only).
  - `colours each slot from the skin`: after `createHacker(asset,{outfit:'navy',tone:0,teams})`, `h.materials.jacket.uniforms.color.value.getHexString()` equals the navy jacket colour, converted the way `paint()` converts colours in `renderer.js`. Write one `toLinear` helper and use it in both the test and the module.
  - `accent follows team`: `setTeam(1)` makes `materials.accent.uniforms.color.value` equal `teams[1]`. `setTeam(2)` with two teams throws `/team/`.
  - `partial skins keep other slots`: `setSkin({jacket:'#112233'})` changes `jacket` and leaves `trousers` at its previous colour. `setSkin({jacket:'nope'})` throws `/Bad colour for jacket/`.
  - `instances are independent`: two hackers from one asset. Recolouring A doesn't change B's jacket uniform, and `A.mesh !== B.mesh`.
  - `unknown clip throws with the list`: `play('fly')` throws an error whose message contains `idle`.
  - `loops don't restart, one-shots do and report once`: `play('run')`, `update(0.3)`, then `play('run')` leaves the action time at 0.3 or more. `play('plant', done)` followed by `update(5)` calls `done` exactly once, and the plant action is clamped (`clampWhenFinished`).
  - `aim layers over the body clip`: `play('run'); layer('aim')` leaves both actions running. `layer(null)` fades out aim.
  - `showProp hides the carried copy`: `showProp('dish', false)` sets the visibility of the clone's `carried_dish` to false.
  - `sockets are found`: `h.sockets.back.name === 'socket_back'`.
  - `dispose frees materials`: each material's `dispose` is called (spy on it).
- [ ] **Step 2: Run them and check they fail.** Run `npm test -- test/player.test.js`. Expected: FAIL, because the module isn't found.
- [ ] **Step 3: Implement `src/player.js`.**
  - **Cloning:** `Object3D.clone()` is enough (the parts are rigid, so no SkeletonUtils). Give each instance its own material per slot.
  - **Crossfades:** about 0.15 s between full-body clips; the `aim` layer runs at weight 1 over them.
  - **Shader:** derive it from the robots' fragment shader in `src/renderer.js`, with the same key light, edge and sky terms. Use the slot colour as the base, a team rim term at about 0.3× the robots' strength (subdued), lower specular for cloth slots, and stronger specular for `visor` and `trim`. `accent` renders as `team*1.15+0.08`, like robot signal lights, so it blooms.
  - **Missing-asset guard:** `loadHackerAsset` wraps GLTFLoader's `loadAsync`. It throws `Error('Missing hacker.glb')` if the request fails, matching `loadUnit`'s error style.
- [ ] **Step 4: Run the tests and check they pass.** Run `npm test`. Expected: PASS for all tests.
- [ ] **Step 5: Commit.** `git add src/player.js test/player.test.js; git commit -m "Add hacker runtime: per-slot skins, clip layers, props"`

### Task 5: Dev preview page

**Files:**
- Create: `hacker.html`, `src/hacker-preview.js`. These are served by the Vite dev server only. Leave the build inputs unchanged.
- Modify: `src/renderer.js`. Add `export` only to `loadUnit`, `robot`, `pad` and `paint` (re-read the file first, as other work changes it). Don't change their behaviour.

**Interfaces:**
- Consumes: everything Task 4 produces, plus `arena(stage, reflectionTexture)` from `src/arena.js`, and `loadUnit`, `robot` and `pad` from `renderer.js`.

- [ ] **Step 1: Export the four renderer helpers.** Run `npm test`. Expected: PASS, and `npm run build` succeeds.
- [ ] **Step 2: Build `src/hacker-preview.js`.**
  - **Scene:** the arena floor; an Enforcer standing 2.5 units to the hacker's right, through `robot()` with a stub unit (`{type:'enforcer', team:1, home:1, index:0, x, z, angle, moving:false, fired:0, hit:0}`, adjusted to whatever fields `robot()` reads now); one hacker on a team ring (`pad()`, scale about 1.2); a device prop on the Enforcer's flank; and a dish prop.
  - **Cameras:** toggle with `V`. The **overhead** camera uses the game's framing (fov 34, a 42-unit-wide frame, the same pitch formula as `resize()` in `renderer.js`). The **follow** camera sits about 3.5 units behind and 2 units above the hacker.
  - **Keys:** `C` cycles the body clips, `A` toggles the aim layer, `O` cycles outfits, `K` cycles tones, `Y` swaps the team, and `P` toggles the carried props' visibility. An on-screen line shows the current clip, outfit, tone, team and camera.
  - **Rendering:** render without the bloom pass (keep it simple). Add a comment that the in-game look includes bloom.
- [ ] **Step 3: Check it in the browser.** Run `npm run dev`, then open `/hacker.html`. Expected, at both cameras:
  - the hacker is about half the Enforcer's height and clearly human;
  - every clip plays and loops or holds as specified;
  - outfits and tones recolour it live;
  - the accent and the ring change with the team;
  - at the overhead camera the hood and pack silhouette is still readable.

  Take a screenshot at each camera.
- [ ] **Step 4: Commit.** `git add hacker.html src/hacker-preview.js src/renderer.js; git commit -m "Add hacker dev preview page"`

### Task 6: Documentation

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Add a "Players" section** after "Teams". Cover:
  - the hacker's role (the player's body on the battlefield);
  - that the robot art rules don't apply, and players are subdued humans;
  - the 7 hacker slots and that `accent` follows the team;
  - the outfits and tones in `src/skins.js`;
  - the sockets, ready for swapping parts later;
  - the render and export commands (Task 2 Steps 4 and 6);
  - the `/hacker.html` dev preview.

  Add `hacker` to the project-layout tree.
- [ ] **Step 2: Check the doc and tests.** Run `npm test`. Expected: PASS. Check that the README renders: the tables are well-formed.
- [ ] **Step 3: Commit.** `git add README.md; git commit -m "Document the hacker player model"`
