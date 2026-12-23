import * as T from 'three'
import { weaponEffects } from './weapon-effects.js'
import { BEACON_RADIUS, BEACON_DURATION, boosts, boostFor, modelScale } from './boosts.js'
import { unitEffects } from './unit-effects.js'
import { lootColor } from './loot.js'
import { arena, barricades, pickupCrate } from './arena.js'
import { maps, distance } from './field.js'
import { types } from './factions.js'
import { attackPose } from './attack.js'
import { createHacker, loadHackerAsset } from './player.js'
import { commanderView } from './commander-view.js'
import { DEFAULT_SKIN } from './skins.js'

export const paint = (c) => new T.Color(c).convertLinearToSRGB()
export const sizes = {
  stalker: 0.69,
  mantis: 0.71,
  bastion: 0.74,
  enforcer: 0.76,
  reaper: 0.79,
  cyclops: 0.69,
  raptor: 0.53,
  trihorn: 0.59,
  stegosaur: 0.54,
  viper: 0.46,
  centipede: 0.57,
  dragonfly: 0.44,
}
const heights = {
  stalker: 2.8,
  mantis: 3,
  bastion: 3.6,
  enforcer: 2.5,
  reaper: 3.2,
  cyclops: 3.55,
  raptor: 2.1,
  trihorn: 2.1,
  stegosaur: 2.15,
  viper: 1.6,
  centipede: 0.8,
  dragonfly: 2.65,
}

export async function loadUnit(type) {
  const response = await fetch(import.meta.env.BASE_URL + 'units/' + type + '.bin')
  if (!response.ok) throw Error('Missing ' + type)
  return decodeUnit(await response.arrayBuffer())
}

export function decodeUnit(file) {
  const [count, indices, bones, frames, attackFrames, strike] = new Uint32Array(file, 0, 6)
  const data = new Float32Array(file, 24, bones * (frames + attackFrames) * 16)
  const vertices = new T.InterleavedBuffer(new Float32Array(file, 24 + data.byteLength, count * 5), 5)
  const geo = new T.BufferGeometry()
  geo.setAttribute('position', new T.InterleavedBufferAttribute(vertices, 3, 0))
  geo.setAttribute('slot', new T.InterleavedBufferAttribute(vertices, 1, 3))
  geo.setAttribute('bone', new T.InterleavedBufferAttribute(vertices, 1, 4))
  geo.setIndex(new T.BufferAttribute(new Uint16Array(file, file.byteLength - indices * 2), 1))
  geo.computeBoundingBox()
  // One row per frame, four RGBA texels per transform.
  const poses = new T.DataTexture(data, 4 * bones, frames + attackFrames, T.RGBAFormat, T.FloatType)
  poses.needsUpdate = true
  return { geo, poses, frames, attackFrames, strike }
}

export function robot(
  unit,
  asset,
  faction,
  teams = [paint(faction.color)],
  accents = [paint(faction.accent)],
) {
  const { geo, poses, frames } = asset
  const material = new T.ShaderMaterial({
    side: T.DoubleSide,
    uniforms: {
      poses: { value: poses },
      rows: { value: new T.Vector3() },
      attack: { value: new T.Vector4() },
      pulse: { value: 0 },
      power: { value: 0 },
      armor: { value: paint(faction.armor) },
      trim: { value: paint(faction.trim) },
      team: { value: teams[unit.team] },
      accent: { value: accents[unit.team] },
      flash: { value: 0 },
      home: { value: unit.home },
    },
    vertexShader: `
      attribute float slot,bone;
      uniform highp sampler2D poses;
      uniform vec3 rows;
      uniform vec4 attack;
      vec4 pose(float frame) {
        int row=int(frame), x=int(bone)*4;
        mat4 transform=mat4(texelFetch(poses,ivec2(x,row),0),texelFetch(poses,ivec2(x+1,row),0),
                            texelFetch(poses,ivec2(x+2,row),0),texelFetch(poses,ivec2(x+3,row),0));
        return transform*vec4(position,1.);
      }
      vec4 sampleClip(vec3 clip) {
        return mix(pose(clip.x),pose(clip.y),clip.z);
      }
      varying float mat;
      varying vec3 world;
      void main(){
        mat=slot;
        vec4 local;
        if(attack.w>=1.) local=sampleClip(attack.xyz);
        else {
          local=sampleClip(rows);
          if(attack.w>0.) local=mix(local,sampleClip(attack.xyz),attack.w);
        }
        world=(modelMatrix*local).xyz;
        gl_Position=projectionMatrix*viewMatrix*vec4(world,1.);
      }`,
    fragmentShader: `
      uniform vec3 team,accent,armor,trim;
      uniform float flash,home,pulse,power;
      varying float mat;
      varying vec3 world;
      void main(){
        vec3 N=normalize(cross(dFdx(world),dFdy(world)));
        vec3 V=normalize(cameraPosition-world);
        float edge=pow(1.-abs(dot(N,V)),2.);
        vec3 R=reflect(-V,N);
        float key=max(0.,dot(N,normalize(vec3(-.3,1.,.48))));
        vec3 metal=armor;
        if(mat>.5) metal*=1.62;
        if(mat>1.5) metal=trim;
        if(mat>2.5) metal=vec3(.052,.054,.09);
        vec3 light=metal*(.38+.84*key)+team*(.035+.54*edge+.23*max(0.,-N.y));
        light+=vec3(.65,.73,1.)*pow(max(R.y,0.),18.)*.74;
        light+=team*pow(max(0.,dot(N,normalize(vec3(1.-2.*home,.35,-.5)))),5.)*.49;
        if(mat>3.5) light=team*1.15+vec3(.08);
        if(mat>4.5) light=accent;
        if(mat>5.5) light=mix(accent,vec3(1.),.53);
        if(mat>3.5) light+=pulse*(team*.55+vec3(.32));
        light+=vec3(1.,.39,.09)*power*(.035+edge);
        gl_FragColor=vec4(light+flash*vec3(.7,.75,.8),1.);
      }`,
  })
  const mesh = new T.Mesh(geo, material)
  mesh.scale.setScalar(sizes[unit.type])
  let phase = unit.type === 'enforcer' ? 0 : unit.index * 0.13
  return {
    mesh,
    update(u, dt, t, previewPhase, boost) {
      const scale = modelScale(boost)
      if (previewPhase === undefined) mesh.scale.setScalar(sizes[u.type] * scale)
      material.uniforms.power.value = boost === 'power' ? 0.68 + 0.18 * Math.sin(t * 6) : 0
      if (boost === 'speed') dt *= boosts.speed.multiplier
      if (previewPhase !== undefined) phase = previewPhase
      else if (u.type === 'dragonfly') phase += dt / 3
      else if (u.moving) phase += dt * u.stridesPerSecond
      else if (u.type === 'enforcer') {
        // Finish the step at the next two-foot stance when the gunner stops.
        phase = Math.min(Math.ceil(phase * 2) / 2, phase + dt * u.stridesPerSecond)
      }
      const f = (phase % 1) * frames,
        frame = Math.floor(f)
      material.uniforms.rows.value.set(frame, (frame + 1) % frames, f % 1)
      const strike = attackPose(u, asset)
      const attack = material.uniforms.attack.value
      if (strike) {
        const a = Math.floor(strike.frame)
        attack.set(
          frames + a,
          frames + Math.min(a + 1, asset.attackFrames - 1),
          strike.frame % 1,
          strike.weight,
        )
      } else attack.w = 0
      material.uniforms.pulse.value = strike
        ? strike.weight * Math.max(0, 1 - Math.abs(strike.frame - asset.strike) / 6)
        : 0
      material.uniforms.team.value = teams[u.team]
      material.uniforms.accent.value = accents[u.team]
      material.uniforms.flash.value = u.hit * 4
      mesh.position.set(u.x, 0.025 + 0.025 * Math.sin(t * 3 + u.index), u.z)
      mesh.rotation.set(0, u.angle, 0, 'YXZ')
      if (u.type === 'dragonfly') mesh.position.y += 1.1 * scale
      if (u.type === 'viper') mesh.translateZ(-0.85 * scale)
    },
  }
}

export function pad() {
  const mesh = new T.Mesh(
    new T.PlaneGeometry(1, 1),
    new T.ShaderMaterial({
      uniforms: { color: { value: new T.Color() }, selected: { value: 0 } },
      transparent: true,
      depthWrite: false,
      vertexShader:
        'varying vec2 v; void main(){v=uv-.5; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      fragmentShader: `
      varying vec2 v;
      uniform vec3 color;
      uniform float selected;
      void main(){
        float r=length(v), a=atan(v.y,v.x);
        float band=abs(r-.298);
        float arc=step(.17,fract(a*1.273+.5));
        float glow=.56*exp(-band*47.)+.23*exp(-r*4.);
        float line=(1.-smoothstep(.002,.009,band))*arc;
        float mask=1.-smoothstep(.28,.49,r);
        float outer=selected*(1.-smoothstep(.004,.012,abs(r-.37)))*step(.5,sin(4.*a));
        gl_FragColor=vec4(color*(glow+line)+outer,mask*(.88-.43*smoothstep(.16,.28,r))+line+outer);
      }`,
    }),
  )
  mesh.rotation.x = -Math.PI / 2
  return mesh
}

// Extract bright pixels at half resolution, then spread them with two separable blurs.
export function post(renderer) {
  const target = () => new T.WebGLRenderTarget(1, 1, { depthBuffer: false })
  const src = new T.WebGLRenderTarget(1, 1),
    a = target(),
    b = target(),
    c = target(),
    d = target()
  const camera = new T.Camera()
  const quad = new T.Mesh(new T.PlaneGeometry(2, 2))
  quad.frustumCulled = false
  const pass = (map, body) =>
    new T.ShaderMaterial({
      uniforms: {
        map: { value: map.texture },
        stepUV: { value: new T.Vector2() },
        small: { value: b.texture },
        big: { value: d.texture },
      },
      vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',
      fragmentShader:
        'uniform sampler2D map,small,big;uniform vec2 stepUV;varying vec2 v;void main(){' + body + '}',
    })
  const blur = (map, cut) =>
    pass(
      map,
      `
    vec3 sum=vec3(0.);
    for(int i=-5;i<=5;i++){
      float f=float(i);
      vec3 col=texture2D(map,v+f*stepUV).rgb;
      ${cut ? 'col*=smoothstep(.44,.94,max(max(col.r,col.g),col.b));' : ''}
      sum+=col*exp(-f*f*.105)*.185;
    }
    gl_FragColor=vec4(sum,1.);`,
    )
  const passes = [
    blur(src, true),
    blur(a),
    blur(b),
    blur(c),
    pass(
      src,
      `
    vec3 col=texture2D(map,v).rgb+texture2D(small,v).rgb*.84+texture2D(big,v).rgb*1.12;
    gl_FragColor=vec4(col*(1.05-.64*dot(v-.5,v-.5)),1.);`,
    ),
  ]
  return {
    src,
    resize(w, h) {
      src.setSize(w, h)
      for (const rt of [a, b]) rt.setSize(w >> 1, h >> 1)
      for (const rt of [c, d]) rt.setSize(w >> 2, h >> 2)
      passes[0].uniforms.stepUV.value.set(1.6 / w, 0)
      passes[1].uniforms.stepUV.value.set(0, 1.6 / h)
      passes[2].uniforms.stepUV.value.set(5 / w, 0)
      passes[3].uniforms.stepUV.value.set(0, 5 / h)
    },
    finish() {
      ;[a, b, c, d, null].forEach((rt, i) => {
        renderer.setRenderTarget(rt)
        quad.material = passes[i]
        renderer.render(quad, camera)
      })
    },
  }
}

export async function createView(canvas) {
  const renderer = new T.WebGLRenderer({ canvas, alpha: false, antialias: false })
  const stage = new T.Scene(),
    robots = new T.Scene()
  const streetView = { value: false }
  let activeMap = maps[0]
  let field = activeMap.field
  let cover = barricades(streetView)
  const mapCovers = new Map([[activeMap, cover]])
  robots.add(cover)
  const overview = new T.PerspectiveCamera(29, 1, 0.5, 240)
  const shoulder = new T.PerspectiveCamera(62, 1, 0.08, 240)
  let camera = overview
  let heading
  let overviewHorizon
  const boom = new T.Ray()
  const hit = new T.Vector3()
  const boundsFor = map => map.obstacles.map(({ x, z, width, depth, height }) => new T.Box3(
    new T.Vector3(x - width / 2 - 0.2, 0, z - depth / 2 - 0.2),
    new T.Vector3(x + width / 2 + 0.2, height ?? 3.2, z + depth / 2 + 0.2),
  ))
  let coverBounds = boundsFor(activeMap)
  function follow(hacker, dt) {
    heading ??= hacker.angle
    const turn = hacker.angle - heading
    heading += Math.atan2(Math.sin(turn), Math.cos(turn)) * (1 - Math.exp(-9 * dt))
    const backX = Math.sin(heading), backZ = Math.cos(heading)
    boom.origin.set(hacker.x, 1.55, hacker.z)
    boom.direction.set(3 * backX + 0.55 * backZ, 0.65, 3 * backZ - 0.55 * backX)
    let length = boom.direction.length()
    boom.direction.normalize()
    for (const box of coverBounds) {
      if (boom.intersectBox(box, hit)) length = Math.min(length, boom.origin.distanceTo(hit))
    }
    boom.at(length, shoulder.position)
    shoulder.lookAt(hacker.x - 5 * backX, 1.05, hacker.z - 5 * backZ)
    shoulder.updateMatrixWorld()
    horizon.value = project(hacker.x - 90 * backX, 0, hacker.z - 90 * backZ).y / innerHeight
  }
  const reflection = new T.WebGLRenderTarget(1, 1)
  const streetscape = new T.Group()
  stage.add(streetscape)
  const { horizon, setColors } = arena(streetscape, reflection.texture)
  const teams = [new T.Color(), new T.Color()]
  const bloom = post(renderer)
  const assets = {}
  const [hackerAsset] = await Promise.all([
    loadHackerAsset(),
    ...types.map(async (type) => (assets[type] = await loadUnit(type))),
  ])
  const project = (x, y, z, lens = camera) => {
    const p = new T.Vector3(x, y, z).project(lens)
    return { visible: p.z >= -1 && p.z <= 1, x: ((1 + p.x) * innerWidth) / 2, y: ((1 - p.y) * innerHeight) / 2 }
  }
  let lastPreview = ''
  function resize() {
    lastPreview = ''
    const aspect = innerWidth / innerHeight
    const scale = Math.min(1.6, devicePixelRatio, Math.sqrt(2600000 / (innerWidth * innerHeight)))
    renderer.setPixelRatio(scale)
    renderer.setSize(innerWidth, innerHeight, false)
    const { width: w, height: h } = canvas
    bloom.resize(w, h)
    reflection.setSize(w >> 1, h >> 1)
    overview.aspect = aspect
    const width = Math.max(field.width + 7, (field.depth + 1) * aspect)
    const pitch = T.MathUtils.degToRad(Math.min(52, 58 / aspect))
    const tangent = Math.tan(T.MathUtils.degToRad(overview.fov / 2))
    let dist = width / (2 * tangent * aspect)
    if (activeMap !== maps[0]) {
      const nearEdge = field.depth / 2 * Math.cos(pitch)
      dist = Math.max(dist, nearEdge + (field.width / 2 + 2) / (tangent * aspect),
        nearEdge + (field.depth / 2 * Math.sin(pitch) + 2) / (0.90 * tangent))
    }
    overview.far = Math.max(240, dist + field.depth)
    overview.position.set(0, dist * Math.sin(pitch), dist * Math.cos(pitch))
    overview.lookAt(0, 0, 0)
    overview.setViewOffset(w, h, 0, -0.035 * h, w, h)
    overview.updateMatrixWorld()
    shoulder.aspect = aspect
    shoulder.updateProjectionMatrix()
    overviewHorizon = project(0, 0, -field.depth / 2 + 0.3, overview).y / innerHeight
    if (camera === overview) horizon.value = overviewHorizon
  }
  resize()
  window.addEventListener('resize', resize)
  const markers = document.querySelector('#markers')
  const commanders = teams.map((color, team) => {
    const visual = commanderView(hackerAsset, team, teams, heights)
    robots.add(visual.group)
    const ring = pad()
    ring.material.uniforms.color.value = color
    ring.material.uniforms.selected.value = 1
    ring.scale.setScalar(2.55)
    stage.add(ring)
    const label = document.createElement('div')
    label.className = 'commander'
    markers.append(label)
    return { visual, ring, label }
  })
  const destination = pad()
  destination.material.uniforms.selected.value = 1
  stage.add(destination)
  const models = []
  function makeMarker() {
    const ring = pad()
    stage.add(ring)
    const bar = document.createElement('div')
    bar.className = 'bar'
    bar.innerHTML = '<i></i><span></span>'
    markers.append(bar)
    return { ring, bar, status: unitEffects(robots, weapons) }
  }
  const rally = pad()
  rally.scale.setScalar(8)
  rally.material.uniforms.selected.value = 1
  stage.add(rally)
  const beaconFields = teams.map(() => {
    const field = new T.Group()
    const band = inner => {
      const material = new T.MeshBasicMaterial({ transparent: true, depthWrite: false })
      const ring = new T.Mesh(new T.RingGeometry(inner, BEACON_RADIUS, 96), material)
      ring.rotation.x = -Math.PI / 2
      field.add(ring)
      return ring
    }
    stage.add(field)
    return { field, perimeter: band(BEACON_RADIUS - 0.09), wave: band(BEACON_RADIUS - 0.3) }
  })
  const crateViews = []
  const weapons = weaponEffects(robots)
  const effects = []
  let matchup
  function deploy(game, outfit) {
    if (activeMap !== game.map) {
      robots.remove(cover)
      activeMap = game.map
      field = activeMap.field
      if (!mapCovers.has(activeMap)) mapCovers.set(activeMap, barricades(streetView, activeMap.obstacles))
      cover = mapCovers.get(activeMap)
      robots.add(cover)
      coverBounds = boundsFor(activeMap)
      streetscape.scale.set(field.width / maps[0].field.width, 1, field.depth / maps[0].field.depth)
      resize()
    }
    commanders.forEach(({ visual, label }, team) => {
      visual.setSkin(team === game.local ? outfit : DEFAULT_SKIN.outfit)
      label.textContent = team === game.local ? 'YOU' : game.multiplayer ? 'RIVAL' : 'AI'
    })
    destination.material.uniforms.color.value = rally.material.uniforms.color.value = teams[game.local]
    heading = undefined
    lastPreview = ''
    weapons.clear()
    for (const fx of effects) fx.life = 0
    const colors = game.sides.map((side) => side.color)
    const accents = game.sides.map((side) => paint(side.accent))
    if (matchup !== colors.join()) {
      matchup = colors.join()
      setColors(colors)
      teams.forEach((color, i) => color.copy(paint(colors[i])))
    }
    game.crates.forEach((crate, i) => {
      if (crateViews[i]) {
        crateViews[i].mesh.position.set(crate.x, 0, crate.z)
        crateViews[i].ring.position.set(crate.x, 0.045, crate.z)
        crateViews[i].update(crate, game.time)
        return
      }
      const { mesh, update } = pickupCrate()
      mesh.userData.crateIndex = i
      mesh.position.set(crate.x, 0, crate.z)
      const ring = pad()
      ring.position.set(crate.x, 0.045, crate.z)
      ring.material.uniforms.selected.value = 1
      robots.add(mesh)
      stage.add(ring)
      crateViews.push({ mesh, ring, update })
    })
    game.units.forEach((unit, i) => {
      const model = (models[i] ??= makeMarker())
      model.status.reset()
      if (model.bot) {
        robots.remove(model.bot.mesh)
        model.bot.mesh.material.dispose()
      }
      model.bot = robot(unit, assets[unit.type], game.sides[unit.home], teams, accents)
      robots.add(model.bot.mesh)
    })
  }
  const sparkShape = new T.OctahedronGeometry(1)
  function effect(game, type, u, v) {
    const scale = modelScale(boostFor(game, u))
    const origin = new T.Vector3(u.x, heights[u.type] * 0.64 * scale, u.z)
    const color = teams[u.team]
    if (type === 'beam') {
      const targetScale = modelScale(boostFor(game, v))
      const end = new T.Vector3(v.x, heights[v.type] * 0.55 * targetScale, v.z)
      weapons.fire(u, origin, end, color, scale, targetScale)
    } else if (type === 'destroy') {
      weapons.destroy(origin, color, (u.heavy ? 1.15 : 0.95) * Math.sqrt(scale))
    } else {
      for (let i = 0; i < 24; i++) {
        const mesh = new T.Mesh(
          sparkShape,
          new T.MeshBasicMaterial({ color: i % 3 ? color : 0xffffff, transparent: true }),
        )
        mesh.scale.setScalar(0.04 + Math.random() * 0.17)
        mesh.position.copy(origin)
        robots.add(mesh)
        const speed = new T.Vector3().randomDirection().multiplyScalar(2 + Math.random() * 6)
        effects.push({ mesh, speed, life: 0.65, duration: 0.65 })
      }
    }
  }
  const ray = new T.Raycaster()
  function point(x, y) {
    ray.setFromCamera({ x: (2 * x) / innerWidth - 1, y: 1 - (2 * y) / innerHeight }, camera)
    const p =
      ray.intersectObject(cover).find(hit => camera === shoulder || hit.point.y < 2.9)?.point ??
      ray.ray.intersectPlane(new T.Plane(new T.Vector3(0, 1, 0), 0), new T.Vector3())
    if (p && Math.abs(p.x) <= field.width / 2 && Math.abs(p.z) <= field.depth / 2)
      return { x: p.x, z: p.z }
  }
  const sight = new T.Ray()
  const targetPoint = new T.Vector3()
  function hiddenByCover(x, y, z) {
    if (camera !== shoulder) return false
    targetPoint.set(x, y, z)
    sight.origin.copy(camera.position)
    sight.direction.subVectors(targetPoint, sight.origin).normalize()
    const distanceSq = sight.origin.distanceToSquared(targetPoint)
    return coverBounds.some(box => !box.containsPoint(sight.origin) && sight.intersectBox(box, hit)
      && sight.origin.distanceToSquared(hit) < distanceSq)
  }
  function pick(game, x, y, enemiesOnly = true) {
    let best = 1,
      unit = null
    game.units.forEach((u) => {
      if (u.hp <= 0 || (enemiesOnly && u.team === game.local)) return
      const scale = modelScale(boostFor(game, u))
      const h = heights[u.type] * scale
      if (hiddenByCover(u.x, h * 0.6, u.z)) return
      const bottom = project(u.x, 0, u.z),
        top = project(u.x, h, u.z)
      if (!bottom.visible || !top.visible) return
      const height = bottom.y - top.y
      // Cover the head and tail as well as the ring for long, low bodies.
      const length = Math.min(2, assets[u.type].geo.boundingBox.max.z * sizes[u.type]) * scale
      const tip = Math.min(2, -assets[u.type].geo.boundingBox.min.z * sizes[u.type]) * scale
      const along = (offset) =>
        project(
          u.x + Math.sin(u.angle) * offset,
          h * 0.5,
          u.z + Math.cos(u.angle) * offset,
        )
      const a = along(-tip),
        b = along(length),
        dx = b.x - a.x,
        dy = b.y - a.y
      if (!a.visible || !b.visible) return
      const f = T.MathUtils.clamp(((x - a.x) * dx + (y - a.y) * dy) / (dx * dx + dy * dy || 1), 0, 1)
      const d = Math.hypot(
        (a.x + dx * f - x) / Math.max(20, height * 0.52, innerWidth * 0.019 * scale),
        (a.y + dy * f - y) / Math.max(24, height * 0.79),
      )
      if (d < best) {
        unit = u
        best = d
      }
    })
    return unit
  }
  function draw(game, dt, t, hover, running) {
    const task = game.hackers[game.local].task
    // The deployment screen only changes when the commander interacts.
    const preview = [
      game.mode,
      game.nextHack,
      game.focus?.index,
      game.rally?.x,
      game.rally?.z,
      task?.mode,
      task?.target.x,
      task?.target.z,
      hover?.index,
    ].join(',')
    if (!running && !effects.length && lastPreview === preview) return
    lastPreview = running || effects.length ? '' : preview
    if (camera === shoulder) follow(game.hackers[game.local], dt)
    commanders.forEach(({ visual, ring, label }, team) => {
      const h = game.hackers[team]
      visual.update(game, running ? dt : 0)
      ring.position.set(h.x, 0.04, h.z)
      const height = visual.labelHeight()
      const p = project(h.x, height, h.z)
      label.hidden = !p.visible || (camera === shoulder && team === game.local) || hiddenByCover(h.x, height, h.z)
      label.style.transform =
        'translate(' + Math.round(p.x) + 'px,' + Math.round(p.y) + 'px) translate(-50%,-100%)'
      label.style.color = game.sides[team].color
    })
    game.crates.forEach((crate, i) => {
      const { update, ring } = crateViews[i]
      const item = crate.item ?? crate.capture?.item
      ring.visible = !!item
      update(crate, game.time)
      if (item) {
        ring.material.uniforms.color.value.set(lootColor(item))
        ring.scale.setScalar(3.9 + 0.45 * Math.sin(t * 5))
      }
    })
    destination.visible = !!task
    if (task) {
      destination.position.set(task.target.x, 0.055, task.target.z)
      destination.scale.setScalar((task.target.type ? 7 : 4) + 0.4 * Math.sin(t * 6))
    }
    game.units.forEach((u, i) => {
      const { bot, ring, bar, status } = models[i]
      ring.visible = bot.mesh.visible = u.hp > 0
      bar.hidden = u.hp <= 0
      if (u.hp <= 0) return status.reset()
      const boost = boostFor(game, u)
      const scale = modelScale(boost)
      const height = heights[u.type] * scale
      bot.update(u, dt, t, undefined, boost)
      status.update(u, bot.mesh, height, boost, game.time)
      ring.position.set(u.x, 0.02, u.z)
      ring.scale.setScalar((u.heavy ? 5.8 : 4.52) * scale)
      ring.material.uniforms.color.value = teams[u.team]
      ring.material.uniforms.selected.value = Number(
        u === game.focus || u === hover || u === task?.target,
      )
      const p = project(u.x, height + 0.35, u.z)
      bar.hidden = !p.visible || hiddenByCover(u.x, height * 0.6, u.z)
      bar.style.transform =
        'translate(' + Math.round(p.x) + 'px,' + Math.round(p.y) + 'px) translate(-50%,-100%)'
      bar.style.setProperty('--team', game.sides[u.team].color)
      bar.firstChild.style.width = (u.hp / u.max) * 100 + '%'
      let label = u === game.focus ? 'FOCUS' : ''
      if (u === game.focus || u === hover) {
        const nearby = game.units.filter(
          (ally) => ally.team === game.local && ally.hp > 0 && distance(ally, u) <= ally.reach,
        )
        if (nearby.length && !nearby.some((ally) => game.map.robots.canSee(ally, u))) label = 'IN COVER'
      }
      if (boost) label = [label, boosts[boost].label.toUpperCase()].filter(Boolean).join(' · ')
      bar.lastChild.textContent = u.until ? 'HACK ' + Math.ceil(u.until - game.time) + 's ' + label : label
    })
    beaconFields.forEach(({ field, perimeter, wave }, side) => {
      const boost = game.players[side].boostBeacon
      field.visible = !!boost
      if (!boost) return
      field.position.set(boost.x, 0.075, boost.z)
      const phase = ((BEACON_DURATION - (boost.until - game.time)) / 1.4) % 1
      perimeter.material.color.set(boosts[boost.mode].color)
      perimeter.material.opacity = 0.65
      wave.material.color.copy(perimeter.material.color)
      wave.material.opacity = 0.9 - phase * 0.55
      wave.scale.setScalar(Math.max(0.01, phase))
    })
    rally.visible = !!game.rally
    if (game.rally) rally.position.set(game.rally.x, 0.033, game.rally.z)
    render(dt)
  }
  function render(dt) {
    weapons.update(dt)
    for (let i = effects.length - 1; i >= 0; i--) {
      const fx = effects[i]
      fx.life -= dt
      fx.mesh.material.opacity = fx.life / fx.duration
      if (fx.speed) {
        fx.speed.y -= 13 * dt
        fx.mesh.position.addScaledVector(fx.speed, dt)
      }
      if (fx.life <= 0) {
        robots.remove(fx.mesh)
        fx.mesh.material.dispose()
        effects.splice(i, 1)
      }
    }
    renderer.autoClear = true
    renderer.setRenderTarget(reflection)
    robots.scale.y = -1
    renderer.render(robots, camera)
    robots.scale.y = 1
    renderer.setRenderTarget(bloom.src)
    renderer.render(stage, camera)
    renderer.autoClear = false
    renderer.render(robots, camera)
    renderer.autoClear = true
    bloom.finish()
  }
  // Render the setup portraits on demand using the already loaded Hacker and battle renderer.
  const accent = new T.Color()
  const model = createHacker(hackerAsset, { teams: [accent] })
  const portraitScene = new T.Scene()
  portraitScene.background = new T.Color('#0a1121')
  portraitScene.add(model.mesh)
  model.materials.textured.defines.HACKER_PORTRAIT = 1
  model.showProp('dish', false)
  model.showProp('device', false)
  model.play('idle')
  model.update(0)
  const portraitCamera = new T.OrthographicCamera(-0.65, 0.65, 0.65, -0.65, 0.1, 10)
  portraitCamera.position.set(-0.95, 0.84, -2.8)
  portraitCamera.lookAt(0, 0.55, 0)
  function portrait(outfit, color, preview, avatar) {
    accent.copy(paint(color))
    model.setSkin(outfit)
    const viewport = renderer.getViewport(new T.Vector4())
    const size = Math.min(preview.width, canvas.width, canvas.height)
    const displaySize = size / renderer.getPixelRatio()
    renderer.setViewport(0, 0, displaySize, displaySize)
    renderer.render(portraitScene, portraitCamera)
    preview.getContext('2d').drawImage(canvas, 0, canvas.height - size, size, size, 0, 0, preview.width, preview.height)
    // Crop the head and shoulders from the same frame for the compact header button.
    avatar.getContext('2d').drawImage(preview, 122, 20, 140, 140, 0, 0, avatar.width, avatar.height)
    renderer.setViewport(viewport)
  }
  return {
    draw,
    finishExplosions(dt) {
      if (weapons.exploding) render(dt)
    },
    portrait,
    pickCrate(game, x, y) {
      ray.setFromCamera({ x: 2 * x / innerWidth - 1, y: 1 - 2 * y / innerHeight }, camera)
      const hits = ray.intersectObjects(crateViews.map(v => v.mesh))
      if (!hits.length) return
      let part = hits[0].object
      while (part.userData.crateIndex === undefined) part = part.parent
      const crate = game.crates[part.userData.crateIndex]
      if (crate.item && !hiddenByCover(crate.x, 0.4, crate.z)) return crate
    },
    toggleCamera(game) {
      camera = camera === overview ? shoulder : overview
      streetView.value = camera === shoulder
      heading = undefined
      if (camera === shoulder) follow(game.hackers[game.local], 0)
      else horizon.value = overviewHorizon
      lastPreview = ''
      return camera === shoulder
    },
    previewRobot(unit, faction) {
      return robot(unit, assets[unit.type], faction)
    },
    point,
    pick,
    effect,
    deploy,
  }
}
