import * as T from 'three'
import { clone as cloneSkeleton } from 'three/addons/utils/SkeletonUtils.js'
import { DEFAULT_SKIN, OUTFIT_SLOTS, outfits, skinColors } from './skins.js'

// Share the rigged asset and textures. Each actor gets its own bones, mixer and materials.
export const HACKER_URL = new URL('../Models/hacker2/Hacker2-rigged.glb', import.meta.url)

export const SLOTS = ['jacket', 'trousers', 'gear', 'trim', 'skin', 'visor', 'accent']
const LOOPS = new Set(['idle', 'run', 'aim', 'device_blink', 'dish_sweep'])
const PROPS = { device: 'carried_device', dish: 'carried_dish' }
const SOCKETS = { head: 'socket_head', torso: 'socket_torso', legs: 'socket_legs', back: 'socket_back' }
const FADE = 0.15
// The aim layer shares the upper-body bones with the body clip. Three averages tracks by
// weight, so a heavy weight lets aim win (about 95%) while the legs keep running.
const AIM_WEIGHT = 20
const SHINE = { visor: 0.9, trim: 0.5, skin: 0.15 }

// Same conversion as the robots (renderer.js paint): shaders work in raw sRGB values.
const paint = (hex) => new T.Color(hex).convertLinearToSRGB()

export async function loadOutfitTextures(loader = new T.TextureLoader()) {
  const names = Object.keys(outfits).filter(name => name !== 'charcoal')
  return Object.fromEntries(await Promise.all(names.map(async (name) => {
    const url = new URL(`../Models/hacker2/outfits/${name}.jpg`, import.meta.url)
    const texture = await loader.loadAsync(url.href)
    texture.colorSpace = T.SRGBColorSpace
    texture.flipY = false // Match the embedded glTF texture.
    return [name, texture]
  })))
}

export async function loadHackerAsset(url = HACKER_URL.href) {
  const { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js')
  try {
    const [asset, textures] = await Promise.all([
      new GLTFLoader().loadAsync(url),
      url === HACKER_URL.href ? loadOutfitTextures() : null,
    ])
    asset.outfitTextures = textures
    return asset
  } catch (cause) {
    throw Error('Could not load ' + url, { cause })
  }
}

export function hackerMaterial(color, glow, team = color, shine = 0.08, map = null) {
  return new T.ShaderMaterial({
    side: T.DoubleSide,
    defines: map ? { HACKER_TEXTURE: 1 } : {},
    uniforms: {
      albedo: { value: map },
      color: { value: color },
      team: { value: team },
      glow: { value: glow ? 1 : 0 },
      shine: { value: shine },
    },
    vertexShader: `
      #include <skinning_pars_vertex>
      varying vec3 world;
      varying vec2 texCoord;
      void main(){
        texCoord=uv;
        vec3 transformed=position;
        #include <skinbase_vertex>
        #include <skinning_vertex>
        vec4 w=modelMatrix*vec4(transformed,1.);
        world=w.xyz;
        gl_Position=projectionMatrix*viewMatrix*w;
      }`,
    // The robots' lighting, toned down: a faint team rim, cloth stays matte.
    fragmentShader: `
      uniform vec3 color,team;
      uniform float glow,shine;
      uniform sampler2D albedo;
      varying vec2 texCoord;
      varying vec3 world;
      void main(){
        if(glow>.5){ gl_FragColor=vec4(color*1.15+vec3(.08),1.); return; }
        vec3 N=normalize(cross(dFdx(world),dFdy(world)));
        vec3 V=normalize(cameraPosition-world);
        float edge=pow(1.-abs(dot(N,V)),2.);
        vec3 R=reflect(-V,N);
        float key=max(0.,dot(N,normalize(vec3(-.3,1.,.48))));
        vec3 base=color;
        #ifdef HACKER_TEXTURE
          base=sRGBTransferOETF(texture2D(albedo,texCoord)).rgb;
        #endif
        vec3 light=base*(.34+.8*key)+team*(.01+.16*edge+.07*max(0.,-N.y));
        light+=vec3(.65,.73,1.)*pow(max(R.y,0.),18.)*.74*shine;
        #ifdef HACKER_PORTRAIT
          // The setup camera faces the shadow side and renders without arena bloom.
          light+=base*(.34+.28*max(0.,dot(N,V)))+team*.12*edge;
        #elif defined(HACKER_TEXTURE)
          // Roll off bright cloth before arena bloom, keeping the hue and dark folds.
          float peak=max(max(light.r,light.g),light.b);
          float excess=max(0.,peak-.36);
          if(excess>0.) light*=(.36+excess/(1.+3.5*excess))/peak;
        #endif
        gl_FragColor=vec4(light,1.);
      }`,
  })
}

function teamColor(teams, team) {
  if (!teams?.[team]) throw Error('Unknown team: ' + team)
  return teams[team]
}

// Clone one root of the glb, give it fresh per-slot materials and its own mixer.
function instance(asset, rootName, colors, team, teams, allowed) {
  const source = asset.scene.getObjectByName(rootName)
  if (!source) throw Error('Missing ' + rootName + ' in hacker asset')
  const root = source.getObjectByProperty('isSkinnedMesh', true) ? cloneSkeleton(source) : source.clone()
  const mesh = new T.Group() // heading goes here; the authored root keeps its turn
  mesh.name = rootName + ' instance'
  mesh.add(root)
  const accent = teamColor(teams, team)
  const materials = {}
  for (const slot of SLOTS)
    materials[slot] =
      slot === 'accent' ? hackerMaterial(accent, true) : hackerMaterial(paint(colors[slot]), false, accent, SHINE[slot])
  root.traverse((object) => {
    if (!object.isMesh) return
    const slot = object.material?.userData?.slot
    if (slot === 'textured' && object.material.map) {
      materials.textured = hackerMaterial(new T.Color(), false, accent, .08, object.material.map)
    }
    if (!materials[slot]) throw Error('Part ' + object.name + ' has no known slot: ' + slot)
    object.material = materials[slot]
  })
  const clips = new Map(asset.animations.filter((clip) => allowed(clip.name)).map((clip) => [clip.name, clip]))
  const mixer = new T.AnimationMixer(mesh)
  const actions = new Map()
  const callbacks = new Map()
  mixer.addEventListener('finished', ({ action }) => {
    const done = callbacks.get(action)
    callbacks.delete(action)
    done?.()
  })
  function action(name) {
    if (!clips.has(name)) throw Error(`Unknown clip ${name}; available: ${[...clips.keys()].join(', ')}`)
    if (!actions.has(name)) {
      const created = mixer.clipAction(clips.get(name))
      if (!LOOPS.has(name)) {
        created.setLoop(T.LoopOnce, 1)
        created.clampWhenFinished = true
      }
      actions.set(name, created)
    }
    return actions.get(name)
  }
  function setTeam(next) {
    const color = teamColor(teams, next)
    for (const slot of Object.keys(materials)) {
      materials[slot].uniforms.team.value = color
      if (slot === 'accent') materials[slot].uniforms.color.value = color
    }
  }
  function dispose() {
    mixer.stopAllAction()
    mixer.uncacheRoot(mesh)
    root.traverse((object) => {
      if (object.isSkinnedMesh) object.skeleton.dispose()
    })
    for (const material of Object.values(materials)) material.dispose()
  }
  return { mesh, root, materials, mixer, action, callbacks, setTeam, dispose }
}

export function createHacker(asset, { outfit = DEFAULT_SKIN.outfit, tone = DEFAULT_SKIN.tone, team = 0, teams } = {}) {
  let colors = skinColors(outfit, tone)
  let currentTone = tone
  const it = instance(asset, 'hacker', colors, team, teams, (name) => !/^(device|dish)_/.test(name))
  const { mesh, root, materials, action, callbacks } = it
  const albedo = materials.textured?.uniforms.albedo
  const charcoal = albedo?.value
  let body = null,
    upper = null

  function applyColors(preset) {
    // Keep the current fabric when only the tone or an equipment slot changes.
    if (albedo && typeof preset === 'string') albedo.value = asset.outfitTextures?.[preset] ?? charcoal
    for (const slot of [...OUTFIT_SLOTS, 'skin']) materials[slot].uniforms.color.value = paint(colors[slot])
  }
  applyColors(outfit)

  return {
    mesh,
    materials,
    sockets: Object.fromEntries(Object.entries(SOCKETS).map(([key, name]) => [key, root.getObjectByName(name)])),
    action,
    // Play a full-body clip. Loops already playing carry on; one-shots restart, hold their
    // last frame and call onDone once.
    play(name, onDone) {
      const next = action(name)
      if (next === body && LOOPS.has(name) && next.isRunning()) return
      next.reset().setEffectiveWeight(1).play()
      if (body && body !== next) {
        // The replaced clip keeps running through the crossfade; it must not report.
        callbacks.delete(body)
        next.crossFadeFrom(body, FADE, false)
      }
      if (onDone) callbacks.set(next, onDone)
      else callbacks.delete(next)
      body = next
    },
    // An upper-body clip over the body clip (aim), or null to fade it out.
    layer(name) {
      const next = name === null ? null : action(name)
      if (upper && upper !== next) upper.fadeOut(FADE)
      if (next && (next !== upper || !next.isRunning())) next.reset().setEffectiveWeight(AIM_WEIGHT).fadeIn(FADE).play()
      upper = next
    },
    // A preset name or a partial outfit (merged over the current one); tone optional.
    setSkin(next, nextTone = currentTone) {
      const merged = typeof next === 'string' ? next : { ...pickOutfit(colors), ...next }
      colors = skinColors(merged, nextTone)
      currentTone = nextTone
      applyColors(next)
    },
    setTone(nextTone) {
      colors = skinColors(pickOutfit(colors), nextTone)
      currentTone = nextTone
      applyColors()
    },
    setTeam: it.setTeam,
    showProp(name, visible) {
      if (!PROPS[name]) throw Error('Unknown prop: ' + name)
      root.getObjectByName(PROPS[name]).visible = visible
    },
    update(dt) {
      it.mixer.update(dt)
    },
    dispose: it.dispose,
  }
}

function pickOutfit(colors) {
  return Object.fromEntries(OUTFIT_SLOTS.map((slot) => [slot, colors[slot]]))
}

// The world copy of the device or dish, left behind after plant / deploy.
export function createProp(asset, kind, team, teams) {
  if (!PROPS[kind]) throw Error('Unknown prop: ' + kind)
  const colors = { ...outfits.charcoal, skin: '#000000' }
  const it = instance(asset, 'prop_' + kind, colors, team, teams, (name) => name.startsWith(kind + '_'))
  let current = null
  return {
    mesh: it.mesh,
    materials: it.materials,
    play(name) {
      const next = it.action(name)
      next.reset().play()
      if (current && current !== next) next.crossFadeFrom(current, FADE, false)
      current = next
    },
    setTeam: it.setTeam,
    update(dt) {
      it.mixer.update(dt)
    },
    dispose: it.dispose,
  }
}
