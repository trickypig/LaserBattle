# Hacker 2 outfits

These 1024 × 1024 sRGB color maps use the UVs of `../Hacker2-rigged.glb`. The original
Charcoal texture is embedded in that file. In Three.js, use `flipY = false`.

Run `npm run dev` and open `/hacker.html?model=2&outfit=forest`. Select a swatch or
press **O** to cycle outfits. The URL tracks the current selection.

Rebuild with Blender 5 from the repository root after changing the model's UVs.

```sh
blender -b --factory-startup --python-exit-code 1 -P tools/bake_hacker2_outfits.py
```

Based on [Hacker & هکر | Character](https://sketchfab.com/3d-models/hacker-character-1599180593d44ece83d7eb4d6434e548)
by [BakhtiarSource](https://sketchfab.com/iranan), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The model was simplified and UV unwrapped for LaserBattle. These maps add alternate fabric
colors, sleeve bands and a camouflage pattern to the baked texture.
