import * as T from 'three'

const disc = new T.PlaneGeometry(2, 2)
const wave = new T.RingGeometry(0.955, 1, 64)
const plate = new T.DodecahedronGeometry(1)
// Dark broken faces and a bright outer panel stay distinct as the fragments spin.
const normals = plate.attributes.normal
const faces = new T.BufferAttribute(new Float32Array(normals.count * 3), 3)
for (let i = 0; i < normals.count; i++) {
  const light = 0.18 + 0.82 * Math.max(0, normals.getY(i))
  faces.setXYZ(i, light, light, light)
}
plate.setAttribute('color', faces)
const flame = new T.Color(1, 0.32, 0.045)
const white = new T.Color(1, 1, 1)

// A camera-facing flash breaks up into hot pockets and cools to smoke.
function fireball() {
  return new T.Mesh(disc, new T.ShaderMaterial({
    transparent: true, depthWrite: false, side: T.DoubleSide, forceSinglePass: true,
    uniforms: { age: { value: 0 } },
    vertexShader: `
      varying vec2 p;
      void main(){
        p=position.xy;
        vec4 center=modelViewMatrix[3];
        center.xy+=p*length(modelViewMatrix[0].xyz);
        gl_Position=projectionMatrix*center;
      }`,
    fragmentShader: `
      uniform float age;
      varying vec2 p;
      void main(){
        vec2 q=p*5.-vec2(0.,age*4.);
        q+=.55*sin(q.yx*2.+age*5.);
        float billow=sin(q.x)*cos(q.y)+.45*cos(3.*q.x+q.y)*sin(q.y*3.);
        float r=length(p)+.115*billow;
        float heat=1.-smoothstep(.18,1.,r+age*1.85);
        vec3 col=mix(vec3(.105,.105,.15),vec3(1.,.22,.025),smoothstep(0.,.36,heat));
        col=mix(col,vec3(1.,.84,.28),smoothstep(.28,.7,heat));
        col=mix(col,vec3(1.),smoothstep(.68,.95,heat));
        float alpha=(1.-smoothstep(.46,.82,r))*(1.-smoothstep(.21,.85,age));
        gl_FragColor=vec4(col,alpha);
      }`,
  }))
}

// Reuse the same three draws for subsequent kills, including across rematches.
export function explosion(scene) {
  const group = new T.Group()
  const flash = fireball()
  const ring = new T.Mesh(wave, new T.MeshBasicMaterial({
    transparent: true, depthWrite: false, blending: T.AdditiveBlending,
  }))
  ring.rotation.x = -Math.PI / 2
  ring.position.y = 0.075
  const debris = new T.InstancedMesh(plate, new T.MeshBasicMaterial({ vertexColors: true }), 12)
  debris.instanceMatrix.setUsage(T.DynamicDrawUsage)
  debris.frustumCulled = false
  const pieces = Array.from({ length: debris.count }, () => ({
    body: new T.Object3D(), velocity: new T.Vector3(), spin: new T.Vector3(),
  }))
  const color = new T.Color(), tint = new T.Color()
  let age, size, height
  group.visible = false
  group.add(flash, ring, debris)
  scene.add(group)

  function start(origin, team, scale) {
    age = 0
    size = scale
    height = origin.y
    tint.copy(team)
    group.position.set(origin.x, 0, origin.z)
    group.visible = true
    pieces.forEach(({ body, velocity, spin }, i) => {
      const angle = (i + Math.random()) * 2 * Math.PI / pieces.length
      const speed = (1.5 + Math.random() * 3.5) * size
      velocity.set(Math.sin(angle) * speed, 2 + Math.random() * 5, Math.cos(angle) * speed)
      spin.randomDirection().multiplyScalar(5 + Math.random() * 13)
      body.position.set(0, height, 0)
      body.rotation.set(angle, angle * 2, 0)
    })
  }
  function update(dt) {
    if (!group.visible) return
    age += dt
    if (age >= 1.25) { group.visible = false; return }
    flash.visible = age < 0.85
    flash.position.y = height + age * 1.65
    flash.scale.setScalar(size * (0.62 + 1.85 * (1 - Math.exp(-age * 11))))
    flash.material.uniforms.age.value = age
    const phase = Math.min(1, age / 0.48)
    ring.visible = phase < 1
    ring.scale.setScalar(size * (0.45 + 3.2 * phase * (2 - phase)))
    ring.material.color.copy(white).lerp(tint, Math.min(1, phase * 2))
    ring.material.opacity = 1 - phase
    const fade = 1 - T.MathUtils.smoothstep(age, 0.82, 1.25)
    pieces.forEach(({ body, velocity, spin }, i) => {
      body.position.addScaledVector(velocity, dt)
      velocity.y -= 19 * dt
      if (body.position.y < 0.1) {
        body.position.y = 0.1
        velocity.multiplyScalar(0.38)
        velocity.y *= -1
        spin.multiplyScalar(0.45)
      }
      body.rotation.x += spin.x * dt
      body.rotation.y += spin.y * dt
      body.rotation.z += spin.z * dt
      body.scale.set(0.12 + 0.045 * (i % 4), 0.065, 0.27).multiplyScalar(size * fade)
      body.updateMatrix()
      debris.setMatrixAt(i, body.matrix)
      color.copy(i % 3 ? flame : tint).lerp(white, Math.max(0, 1 - age * 4))
      color.multiplyScalar(0.14 + 0.86 * Math.max(0, 1 - age * 1.35))
      debris.setColorAt(i, color)
    })
    debris.instanceMatrix.needsUpdate = debris.instanceColor.needsUpdate = true
  }
  return { group, start, update }
}
