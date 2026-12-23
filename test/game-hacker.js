import { readFileSync } from 'node:fs'
import { Texture } from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { HACKER_URL, loadOutfitTextures } from '../src/player.js'

// Node has no browser image decoder. Keep the real rig, clips and outfit files.
export async function gameHacker() {
  const file = readFileSync(HACKER_URL)
  const loader = new GLTFLoader().register(() => ({
    name: 'test-texture',
    loadTexture: async () => new Texture(),
  }))
  const asset = await loader.parseAsync(file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength), '')
  asset.outfitTextures = await loadOutfitTextures({
    loadAsync: async (url) => new Texture(readFileSync(new URL(url))),
  })
  return asset
}
