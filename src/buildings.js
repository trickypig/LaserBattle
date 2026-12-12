import * as T from 'three'

// The facade uses the skyline's dark glass, broken window rows, luminous corner
// strips and stepped rooflines. All towers share one geometry and draw call.
export function cityBuildings(blocks, streetView) {
  const parts = []
  const matrix = new T.Matrix4()
  for (const { x, z, width: w, depth: d, height: h } of blocks) {
    const accent = x < 0 ? (z < 0 ? 0x24ceff : 0x857aff) : (z < 0 ? 0xff408f : 0xd65aff)
    function box(dx, bottom, dz, width, height, depth, color, glass = false) {
      matrix.makeScale(width, height, depth).setPosition(x + dx, bottom + height / 2, z + dz)
      parts.push({ matrix: matrix.clone(), color, glass })
    }
    // Opaque street-level shopfront, recessed doors, and illuminated canopy.
    box(0, 0, 0, w, 0.22, d, 0x485574)
    box(0, 0.22, 0, w - 0.12, 1.3, d - 0.12, 0x171c35)
    for (const side of [-1, 1]) {
      box(0, 0.24, side * (d / 2 - 0.045), w * 0.54, 0.94, 0.04, 0x344267)
      box(0, 1.25, side * (d / 2 - 0.04), w * 0.82, 0.065, 0.055, accent)
    }
    box(0, 1.52, 0, w, 0.14, d, 0x525373)
    box(0, 1.66, 0, w * 0.93, h - 3.06, d * 0.92, 0x181e41, true)
    box(w * 0.06, h - 1.4, 0, w * 0.72, 1.0, d * 0.72, 0x2c3057, true)
    box(w * 0.06, h - 0.4, 0, w * 0.75, 0.09, d * 0.75, accent)
    box(-w * 0.18, h - 0.4, 0, 0.07, 0.4, 0.07, 0xa6aaca)
    for (const side of [-1, 1])
      box(side * w * 0.46, 1.66, side * d * 0.46, 0.055, h - 3.06, 0.055, accent)
  }
  const geometry = new T.BoxGeometry()
  geometry.setAttribute('glass', new T.InstancedBufferAttribute(Float32Array.from(parts, p => Number(p.glass)), 1))
  const material = new T.ShaderMaterial({
    uniforms: { streetView },
    vertexShader: `
      attribute float glass;
      varying vec3 p, n, tint;
      varying float windows;
      void main() {
        vec4 block = instanceMatrix * vec4(position, 1.);
        p = block.xyz;
        n = normal;
        tint = instanceColor;
        windows = glass;
        gl_Position = projectionMatrix * modelViewMatrix * block;
      }`,
    fragmentShader: `
      uniform bool streetView;
      varying vec3 p, n, tint;
      varying float windows;
      void main() {
        // Screen-door fading keeps depth correct across windows, robots and reflections.
        float coverage = 1. - .97 * smoothstep(1.55, 6.8, p.y);
        float grain = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056,.00583715))));
        if (!streetView && grain > coverage) discard;
        vec3 color = tint * (.77 + .16*n.x + .2*n.z + .25*n.y);
        if (windows > .5 && abs(n.y) < .5) {
          vec2 grid = vec2((abs(n.x) > .5 ? p.z : p.x) * 2.5, p.y * 2.1);
          vec2 cell = fract(grid);
          float lamp = fract(sin(dot(floor(grid), vec2(17.3,83.1))) * 4375.3);
          float pane = step(.16,cell.x)*step(cell.x,.81)*step(.43,cell.y)*step(cell.y,.76);
          vec3 neon = p.x < 0. ? vec3(.13,.76,1.) : vec3(1.,.24,.63);
          color += pane * mix(vec3(.06,.09,.16), neon, smoothstep(.51,.94,lamp));
        }
        gl_FragColor = vec4(color,1.);
      }`,
  })
  const mesh = new T.InstancedMesh(geometry, material, parts.length)
  parts.forEach((p, i) => {
    mesh.setMatrixAt(i, p.matrix)
    mesh.setColorAt(i, new T.Color(p.color).convertLinearToSRGB())
  })
  return mesh
}
