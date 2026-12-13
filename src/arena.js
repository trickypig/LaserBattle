import * as T from 'three'
import { CAPTURE_DURATION, lootColor } from './loot.js'
import { cityBuildings } from './buildings.js'
import { field, obstacles } from './field.js'

let seed = 41
function rand() {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
  return seed / 4294967296
}
function surface(w, h) {
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  return canvas.getContext('2d')
}
function texture(ctx) {
  const t = new T.CanvasTexture(ctx.canvas)
  t.anisotropy = 4
  return t
}
function bloom(c, x, y, r, color, alpha) {
  c.save()
  const g = c.createRadialGradient(x, y, 0, x, y, r)
  g.addColorStop(0, color)
  g.addColorStop(1, color + '00')
  c.fillStyle = g
  c.globalAlpha *= alpha
  c.fillRect(x - r, y - r, 2 * r, 2 * r)
  c.restore()
}
function light(c, x, y, w, h, color, blur = 10) {
  c.shadowColor = c.fillStyle = color
  c.shadowBlur = blur
  c.fillRect(x, y, w, h)
  c.shadowBlur = 0
}

// A distant city painted in layers, with gaps between the towers for atmospheric light.
export function skyline() {
  const c = surface(2400, 760)
  const sky = c.createLinearGradient(0, 0, 0, 760)
  sky.addColorStop(0, '#070c25')
  sky.addColorStop(0.62, '#5147a2')
  sky.addColorStop(1, '#111533')
  c.fillStyle = sky
  c.fillRect(0, 0, 2400, 760)
  bloom(c, 1220, 420, 480, '#cf76ff', 0.65)
  for (let i = 0; i < 560; i++) {
    c.fillStyle = 'rgba(213,232,255,.45)'
    c.fillRect(rand() * 2400, rand() * 460, rand() * 2, 1)
  }
  for (let layer = 0; layer < 5; layer++) {
    let x = -60
    while (x < 2400) {
      const w = 18 + rand() * 32 + layer * layer * 5
      const distance = Math.abs(x - 1200) / 1200
      const y = 300 + layer * 71 - rand() * (170 + layer * 32) - distance * (130 + layer * 70)
      const color = [x < 1200 ? '#14cfff' : '#ff256d', '#a771ff', '#476eff', '#ee46df'][
        Math.floor(rand() ** 2 * 4)
      ]
      const face = ['#403c84', '#2a2c64', '#191c48', '#0f1331', '#080d20'][layer]
      c.fillStyle = face
      c.fillRect(x, y, w, 780)
      c.fillRect(x + w * 0.14, y - 12, w * 0.55, 12)
      if (rand() < 0.6) {
        const h = rand() * 115
        c.fillRect(x + w * 0.29, y - h, 3, h)
        light(c, x + w * 0.29, y - h, 3, 3, '#ff466d')
      }
      c.fillStyle = '#02051968'
      c.fillRect(x, y, w * 0.32, 780)
      c.fillStyle = '#939df628'
      c.fillRect(x + w * 0.32, y, 1, 780)
      c.globalAlpha = 0.28 + 0.14 * layer
      const step = 4 + layer * 1.6
      const flood = rand()
      for (let row = y + 7; row < 742; row += step * 1.32) {
        if (rand() < 0.23) continue
        const lit = rand() < 0.07
        c.fillStyle = lit ? color : rand() < 0.5 ? '#839fe674' : '#7483e440'
        for (let i = x + 4; i < x + w - step; i += step) {
          if (lit || rand() < flood * 0.76) c.fillRect(i, row, step * 0.56, step * 0.32)
        }
      }
      if (layer > 0 && rand() < 0.68) {
        const ix = x + w * (rand() < 0.5 ? 0.04 : 0.91)
        light(c, ix, y + 3, 1 + layer * 0.56, rand() * 335, color, 13)
        if (rand() < 0.5) light(c, x + 2, y, w - 4, 2, color, 8)
        for (let j = 0; j < 4; j++) light(c, ix - 4, y + 30 + j * 8, 1.5, 4, color, 0)
      }
      if (layer >= 3 && rand() < 0.24) {
        const top = y + 50 + rand() * 120
        c.fillStyle = '#0a1030'
        c.fillRect(x + 6, top - 12, 33, 130)
        c.font = 'bold 24px sans-serif'
        c.shadowBlur = 12
        c.shadowColor = c.fillStyle = color
        ;[...'ネオン'].forEach((s, i) => c.fillText(s, x + 10, top + 22 + i * 32))
        c.shadowBlur = 0
      }
      c.globalAlpha = 1
      x += w + rand() * 26
    }
    bloom(c, 1200, 650, 700, '#804cff', 0.22)
  }
  bloom(c, 320, 510, 590, '#086dff', 0.36)
  bloom(c, 2090, 510, 590, '#ee006e', 0.26)
  return texture(c)
}

function deck(colors) {
  const c = surface(3200, 1920)
  c.translate(1600, 960)
  c.fillStyle = '#090f22'
  c.fillRect(-1600, -960, 3200, 1920)
  for (const side of [-1, 1]) {
    const color = colors[side === -1 ? 0 : 1]
    c.save()
    c.scale(side, 1)
    for (let i = 0; i < 1600; i += 160)
      for (let j = -960; j < 960; j += 160) {
        c.fillStyle = 'rgba(65,94,150,' + rand() * 0.12 + ')'
        c.fillRect(i + 2, j + 2, 156, 156)
        c.fillStyle = '#040717'
        c.fillRect(i, j, 160, 3)
        c.fillRect(i, j, 3, 160)
        c.fillStyle = color + '46'
        c.fillRect(i, j, 160, 1.5)
        c.fillRect(i, j, 1.5, 160)
        c.fillStyle = '#8598c5'
        c.fillRect(i - 6, j, 12, 1)
        c.fillRect(i, j - 6, 1, 12)
        for (let n = 0; n < 4; n++) c.fillRect(i + 6 + n * 4, j + 7, 2, 1)
      }
    c.strokeStyle = c.shadowColor = color
    function line(points, width, alpha, blur = 0) {
      c.lineWidth = width
      c.globalAlpha = alpha
      c.shadowBlur = blur
      c.beginPath()
      for (const [x, y] of points) c.lineTo(x, y)
      c.stroke()
      c.shadowBlur = 0
    }
    for (const flip of [-1, 1]) {
      c.save()
      c.scale(1, flip)
      line(
        [
          [8, 847],
          [1350, 847],
          [1500, 697],
          [1500, 0],
        ],
        5,
        0.94,
        20,
      )
      line(
        [
          [8, 832],
          [1345, 832],
          [1485, 692],
          [1485, 0],
        ],
        2,
        0.65,
      )
      line(
        [
          [235, 260],
          [422, 447],
          [1260, 447],
          [1380, 327],
          [1380, 0],
        ],
        3,
        0.38,
        9,
      )
      line(
        [
          [34, 381],
          [34, 628],
          [164, 758],
          [1390, 758],
        ],
        2,
        0.45,
        7,
      )
      line(
        [
          [0, 354],
          [0, 840],
        ],
        4,
        0.65,
        12,
      )
      for (let n = 0; n < 8; n++)
        line(
          [
            [1140 + n * 22, 773],
            [1158 + n * 22, 804],
          ],
          9,
          0.6,
        )
      for (let n = 0; n < 13; n++)
        line(
          [
            [0, 375 + n * 36],
            [n % 3 ? 9 : 20, 375 + n * 36],
          ],
          2,
          0.7,
        )
      for (let n = 0; n < 3; n++)
        line(
          [
            [512 + n * 370, 847],
            [656 + n * 370, 847],
          ],
          9,
          1,
          24,
        )
      c.restore()
    }
    function arc(r, a, b, width, alpha, blur = 0) {
      c.globalAlpha = alpha
      c.lineWidth = width
      c.shadowBlur = blur
      c.beginPath()
      c.arc(0, 0, r, a, b)
      c.stroke()
      c.shadowBlur = 0
    }
    arc(350, -1.56, 1.56, 2, 0.65)
    arc(314, -1.55, 1.55, 5, 1, 22)
    arc(306, -1.54, 1.54, 1, 1)
    arc(236, -1.56, 1.56, 2, 0.55)
    arc(100, -1.56, 1.56, 2, 0.6)
    for (let n = -32; n <= 32; n++) arc(332, n * 0.0478, n * 0.0478 + 0.009, n % 4 ? 7 : 19, 0.85)
    for (let n = -3; n <= 3; n++) arc(265, n * 0.45 - 0.15, n * 0.45 + 0.15, 7, 0.45, 14)
    line(
      [
        [0, -58],
        [58, 0],
        [0, 58],
      ],
      5,
      1,
      15,
    )
    line(
      [
        [0, -34],
        [34, 0],
        [0, 34],
      ],
      2,
      0.7,
    )
    c.restore()
  }
  // The east-west boulevard runs between the two rows of towers.
  c.fillStyle = '#657391'
  for (const z of [-135, 135])
    for (let x = -1480; x < 1480; x += 116) c.fillRect(x, z, 43, 3)
  for (const x of [-690, 690])
    for (let z = -202; z < 202; z += 44) c.fillRect(x - 21, z, 42, 14)
  return texture(c)
}

function plates(parts, block) {
  const across = block.width > block.depth
  return function plate(x, y, z, w, h, d, color, tilt = 0) {
    const part = new T.Object3D()
    part.position.set(x, y, z)
    part.rotation.z = tilt
    part.scale.set(w, h, d)
    if (!across) {
      part.position.set(z, y, -x)
      part.rotateOnWorldAxis(new T.Vector3(0, 1, 0), Math.PI / 2)
    }
    part.position.x += block.x
    part.position.z += block.z
    part.updateMatrix()
    parts.push({ matrix: part.matrix, color: new T.Color(color).convertLinearToSRGB() })
  }
}

export function pickupCrate() {
  const parts = []
  const length = 5.6, width = 2.4
  const block = { x: 0, z: 0, width: length, depth: width }
  const lidParts = []
  const lidPlate = plates(lidParts, block)
  const plate = plates(parts, block)
  const amber = 0xffb431
  plate(0, 0.16, 0, length, 0.32, width, 0x252d4c)
  plate(0, 0.39, 0, length - 0.14, 0.3, width - 0.16, 0x10172e)
  for (const side of [-1, 1]) {
    plate(0, 1.44, side * (width / 2 - 0.14), length - 0.14, 2.28, 0.16, 0x10172e)
    plate(side * (length / 2 - 0.14), 1.44, 0, 0.16, 2.28, width - 0.16, 0x10172e)
  }
  lidPlate(0, 2.62, 0, length, 0.2, width, 0x475575)
  lidPlate(0, 2.76, 0, length - 0.24, 0.1, width - 0.28, 0x1b2643)
  for (const side of [-1, 1]) {
    const end = side * (length / 2 - 0.26)
    const edge = side * (width / 2 - 0.04)
    plate(end, 1.42, 0, 0.5, 2.24, width, 0x354264)
    lidPlate(end, 2.83, 0, 0.13, 0.05, width - 0.48, amber)
    plate(0, 1.38, edge, length - 1.3, 1.34, 0.065, 0x28365b)
    plate(0, 0.49, edge, length - 1, 0.08, 0.07, amber)
    plate(0, 2.36, edge, length - 1, 0.11, 0.07, amber)
    lidPlate(0, 2.82, side * (width / 2 - 0.32), length - 1, 0.055, 0.09, amber)
    plate(side * (length / 2 - 0.01), 1.48, 0, 0.04, 1.44, 0.18, amber)
    for (let i = -1; i <= 1; i++) plate(i * 0.48, 1.4, edge, 0.2, 0.73, 0.08, amber, -0.45)
  }
  for (let x = -0.9; x <= 0.91; x += 0.3) lidPlate(x, 2.83, 0, 0.14, 0.055, width - 0.98, 0x080d1a)
  const mesh = new T.Group()
  mesh.scale.setScalar(0.25)
  const body = batch(parts)
  const hinge = new T.Group()
  hinge.position.set(0, 2.52, -width / 2)
  const lid = batch(lidParts, body.material)
  lid.position.copy(hinge.position).negate()
  hinge.add(lid)
  const glow = new T.MeshBasicMaterial({ color: 0xffffff })
  const tray = new T.Mesh(new T.BoxGeometry(length - 0.75, 0.12, width - 0.6), glow)
  tray.position.y = 1.85
  const ribbons = Array.from({ length: 30 }, (_, i) => {
    const angle = i * 2.4 + Math.random() * 0.4
    const spread = 2 + Math.random() * 4.5
    return { vx: Math.cos(angle) * spread, vz: Math.sin(angle) * spread,
      vy: 10 + Math.random() * 6, spin: 5 + Math.random() * 8 }
  })
  const confetti = new T.InstancedMesh(new T.PlaneGeometry(0.52, 0.25),
    new T.MeshBasicMaterial({ side: T.DoubleSide }), ribbons.length)
  const palette = [0xff509a, 0x53efff, 0xffdc56, 0xa18aff, 0x81ff76]
  ribbons.forEach((_, i) => confetti.setColorAt(i, new T.Color(palette[i % palette.length])))
  confetti.instanceMatrix.setUsage(T.DynamicDrawUsage)
  confetti.frustumCulled = false
  confetti.visible = false
  // Decorative particles should never intercept a click on another crate.
  confetti.raycast = () => {}
  const flake = new T.Object3D()
  mesh.add(body, hinge, tray, confetti)

  function update(crate, time) {
    const capture = crate.capture
    const age = capture ? time - capture.start : 0
    const open = capture ? T.MathUtils.smoothstep(age, 0, 0.32)
      * (1 - T.MathUtils.smoothstep(age, 1.05, CAPTURE_DURATION)) : 0
    hinge.rotation.x = -1.68 * open
    const pulse = 0.5 + 0.5 * Math.sin(time * 5)
    body.material.color.setScalar(crate.item ? 1 + pulse * 0.45 : 0.22 + open * 1.22)
    tray.visible = open > 0
    if (capture) glow.color.set(lootColor(capture.item)).multiplyScalar(open * (1.4 + pulse))

    const flight = age - 0.24
    confetti.visible = !!capture && flight >= 0 && flight < 1.1
    if (!confetti.visible) return
    const size = 1 - T.MathUtils.smoothstep(flight, 0.74, 1.1)
    ribbons.forEach(({ vx, vy, vz, spin }, i) => {
      flake.position.set(vx * flight, Math.max(0.08, 2.6 + vy * flight - 13 * flight * flight), vz * flight)
      flake.rotation.set(spin * flight + i, i + flight * 2, spin * flight)
      flake.scale.setScalar(size)
      flake.updateMatrix()
      confetti.setMatrixAt(i, flake.matrix)
    })
    confetti.instanceMatrix.needsUpdate = true
  }
  return { mesh, update }
}

function batch(parts, material = new T.MeshBasicMaterial({ vertexColors: true })) {
  const geometry = new T.BoxGeometry()
  const normals = geometry.attributes.normal,
    shades = []
  for (let i = 0; i < normals.count; i++) {
    const light = normals.getY(i) > 0 ? 1 : normals.getZ(i) ? 0.88 : 0.72
    shades.push(light, light, light)
  }
  geometry.setAttribute('color', new T.Float32BufferAttribute(shades, 3))
  const mesh = new T.InstancedMesh(
    geometry,
    material,
    parts.length,
  )
  parts.forEach(({ matrix, color }, i) => {
    mesh.setMatrixAt(i, matrix)
    mesh.setColorAt(i, color)
  })
  return mesh
}

export function barricades(streetView = { value: false }, blocks = obstacles) {
  const parts = []
  for (const block of blocks.filter(b => !b.height)) {
    const plate = plates(parts, block)
    // Broken chassis panels, strapped battery modules and exposed bus bars.
    plate(0, 0.16, 0, block.depth, 0.32, block.width, 0x31333e)
    for (let i = 0; i < 5; i++) {
      const x = i - 2
      const lean = Math.sin(i * 3 + block.x) * 0.19
      plate(x, 0.55, 0, 0.94, 0.65, 2.18, 0x454956, lean)
      plate(x + 0.05, 1.03, -0.28, 1.12, 0.33, 1.45, 0x62545a, -lean)
      plate(x, 0.96, 0.68, 0.73, 0.63, 0.75, 0x283c42, lean)
      for (const strap of [-0.24, 0.24])
        plate(x + strap, 1.03, 0.69, 0.075, 0.67, 0.76, 0x879186, lean)
      plate(x, 1.28, 0.7, 0.19, 0.08, 0.66, 0x85cd98)
    }
    plate(-0.56, 1.58, -0.17, 2.8, 0.22, 1.5, 0x756575, 0.16)
    plate(0.58, 1.75, -0.23, 1.76, 0.72, 1.18, 0x394255, -0.21)
    for (let i = 0; i < 6; i++)
      plate(0.04 + i * 0.19, 1.95 - i * 0.04, 0.38, 0.09, 0.27, 0.07, 0xa68467, -0.21)
  }
  const mesh = batch(parts)
  const cover = new T.Group()
  cover.add(mesh, cityBuildings(blocks.filter(block => block.height), streetView))
  return cover
}

export function arena(scene, reflection) {
  const city = skyline()
  const sky = new T.Mesh(
    new T.PlaneGeometry(2, 2),
    new T.ShaderMaterial({
      uniforms: { city: { value: city }, horizon: { value: 0.27 } },
      depthTest: false,
      depthWrite: false,
      vertexShader: 'varying vec2 v; void main(){v=uv;gl_Position=vec4(position.xy,1.,1.);}',
      fragmentShader: `
      uniform sampler2D city;
      uniform float horizon;
      varying vec2 v;
      void main(){
        float y=(1.-v.y)/horizon;
        vec3 light=texture2D(city,vec2(v.x,1.-min(y,1.))).rgb;
        float fade=1.-smoothstep(1.,1.55,y);
        gl_FragColor=vec4(light*smoothstep(0.,.55,y)*.88*fade,1.);
      }`,
    }),
  )
  sky.renderOrder = -100
  sky.frustumCulled = false
  scene.add(sky)
  const floor = new T.Mesh(
    new T.PlaneGeometry(field.width, field.depth),
    new T.ShaderMaterial({
      uniforms: { deck: { value: null }, reflection: { value: reflection }, city: { value: city } },
      vertexShader: `varying vec2 v; varying vec4 screen;
      void main(){v=uv;screen=projectionMatrix*modelViewMatrix*vec4(position,1.);gl_Position=screen;}`,
      fragmentShader: `
      varying vec2 v;
      varying vec4 screen;
      uniform sampler2D deck,city,reflection;
      float grain(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711,.00584))));}
      void main(){
        vec2 p=screen.xy/screen.w*.5+.5;
        float noise=grain(gl_FragCoord.xy)-.5;
        float ripple=grain(floor(v*vec2(180.,1600.)))-.5;
        vec2 d=vec2(noise*.003,noise*.014+ripple*.023);
        vec3 base=texture2D(deck,v).rgb;
        vec3 lights=texture2D(city,vec2(p.x,v.y*.78)+d*2.).rgb;
        vec3 refl=texture2D(reflection,p+d*.52).rgb;
        float haze=pow(v.y,3.);
        vec3 color=base+lights*(.17+.32*haze)+refl*.48+vec3(.055,.038,.105)*haze;
        gl_FragColor=vec4(color+noise*.025,1.);
      }`,
    }),
  )
  floor.rotation.x = -Math.PI / 2
  scene.add(floor)
  // Armoured parapet with team-coloured light bars.
  const strips = [new T.MeshBasicMaterial(), new T.MeshBasicMaterial()]
  function box(x, y, z, w, h, d, color) {
    const mesh = new T.Mesh(
      new T.BoxGeometry(w, h, d),
      color.isMaterial ? color : new T.MeshBasicMaterial({ color }),
    )
    mesh.position.set(x, y, z)
    scene.add(mesh)
  }
  const back = -field.depth / 2 + 0.35
  box(0, 0.26, back, field.width + 5, 0.52, 0.6, 0x090b1e)
  for (let i = -8; i < 8; i++) {
    const x = 3.8 * (i + 0.5),
      color = strips[i < 0 ? 0 : 1]
    box(x, 0.43, back + 0.33, 3.55, 0.11, 0.1, color)
    box(x, 0.08, back + 0.35, 2.8, 0.04, 0.1, 0x7984b4)
    box(x, 0.53, back - 0.01, 1, 0.32, 0.78, 0x171d38)
    box(x, 0.64, back + 0.41, 0.64, 0.06, 0.06, color)
  }
  return {
    horizon: sky.material.uniforms.horizon,
    setColors(colors) {
      strips.forEach((m, i) => m.color.set(colors[i]))
      const map = floor.material.uniforms.deck
      map.value?.dispose()
      map.value = deck(colors)
    },
  }
}
