import * as T from 'three'
import { boosts } from './boosts.js'

const shell = new T.SphereGeometry(1, 40, 24)
const additive = { transparent: true, depthWrite: false, blending: T.AdditiveBlending }

function barrier() {
  return new T.Mesh(shell, new T.ShaderMaterial({
    ...additive,
    uniforms: {
      tint: { value: new T.Color(boosts.shield.color).convertLinearToSRGB() },
      time: { value: 0 }, hit: { value: 0 },
    },
    vertexShader: `
      varying vec3 n, eye;
      varying vec2 v;
      void main(){
        vec4 p=modelViewMatrix*vec4(position,1.);
        n=normalMatrix*normal;
        eye=-p.xyz;
        v=uv;
        gl_Position=projectionMatrix*p;
      }`,
    fragmentShader: `
      varying vec3 n, eye;
      varying vec2 v;
      uniform vec3 tint;
      uniform float time, hit;
      void main(){
        float rim=pow(1.-max(0.,dot(normalize(n),normalize(eye))),2.);
        // Distance to the nearest edge of a repeating hexagonal cell.
        vec2 grid=vec2(1.,1.73205), p=v*vec2(24.,12.);
        vec2 a=mod(p,grid)-grid*.5, b=mod(p+grid*.5,grid)-grid*.5;
        vec2 h=abs(dot(a,a)<dot(b,b)?a:b);
        float d=.5-max(h.x,dot(h,vec2(.5,.866025)));
        float seam=1.-smoothstep(.015,.035+min(.12,fwidth(d)),d);
        float wave=pow(.5+.5*cos(6.283*v.y-time*3.),12.);
        float glow=.04+.66*rim+.085*wave+seam*(.08+.12*wave)+hit*(.18+.35*seam);
        gl_FragColor=vec4(mix(tint,vec3(1.),.4*hit),glow);
      }`,
  }))
}

// The narrow end trails behind the unit along local +Z.
const streak = new T.CylinderGeometry(0, 1, 1, 6, 1, true).translate(0, 0.5, 0).rotateX(Math.PI / 2)
const colors = new T.BufferAttribute(new Float32Array(streak.attributes.position.count * 3), 3)
const cyan = new T.Color(boosts.speed.color).convertLinearToSRGB()
for (let i = 0; i < colors.count; i++) {
  const intensity = 1 - streak.attributes.position.getZ(i)
  colors.setXYZ(i, cyan.r * intensity, cyan.g * intensity, cyan.b * intensity)
}
streak.setAttribute('color', colors)

function slipstream() {
  const mesh = new T.InstancedMesh(streak, new T.MeshBasicMaterial({ ...additive, vertexColors: true }), 5)
  const matrix = new T.Matrix4()
  for (let i = -2; i <= 2; i++) {
    const side = Math.abs(i)
    const width = side === 1 ? 0.082 : 0.05
    matrix.makeScale(width, width, [0.83, 1, 0.62][side])
    matrix.setPosition(i * 0.45, [0.3, 0.54, 0.38][side], 0)
    mesh.setMatrixAt(i + 2, matrix)
  }
  return mesh
}

// One reusable set per formation slot. A hack can overlap any one boost.
export function unitEffects(scene, weapons) {
  const shield = barrier(), trails = slipstream()
  scene.add(shield, trails)
  let x, z, lastTime, speed, nextSpark
  function reset() {
    shield.visible = trails.visible = false
    lastTime = undefined
    speed = nextSpark = 0
  }
  reset()
  function update(u, mesh, height, boost, time) {
    shield.visible = boost === 'shield'
    if (shield.visible) {
      const { min, max } = mesh.geometry.boundingBox
      const s = mesh.scale.x
      shield.rotation.copy(mesh.rotation)
      shield.position.copy(mesh.position)
      shield.translateZ((min.z + max.z) * s / 2)
      shield.position.y += (min.y + max.y) * s / 2
      shield.scale.set(
        Math.max(1.22, Math.max(-min.x, max.x) * s + 0.32),
        Math.max(0.92, (max.y - min.y) * s * 0.6 + 0.18),
        Math.max(1.32, (max.z - min.z) * s * 0.55 + 0.27),
      )
      shield.material.uniforms.time.value = time
      shield.material.uniforms.hit.value = u.hit / 0.15
    }
    // Travel may be sideways while firing. Use displacement instead of aim.
    if (boost === 'speed' && lastTime !== undefined) {
      const dx = x - u.x, dz = z - u.z
      const moving = Math.hypot(dx, dz) > 0.001
      if (moving) trails.rotation.y = Math.atan2(dx, dz)
      speed = T.MathUtils.damp(speed, moving ? 1 : 0, 14, time - lastTime)
    } else speed = 0
    lastTime = time
    x = u.x
    z = u.z
    trails.visible = speed > 0.05
    if (trails.visible) {
      trails.position.set(x, u.type === 'dragonfly' ? 1.1 : 0, z)
      trails.scale.set(u.heavy ? 1.35 : 1, height - trails.position.y, speed * (2.4 + u.speed * 0.72))
      trails.material.opacity = speed
    }
    if (u.until <= time) nextSpark = 0
    else if (time >= nextSpark) {
      weapons.shortCircuit(u, height)
      nextSpark = time + 0.13 + Math.random() * 0.14
    }
  }
  return { update, reset }
}
