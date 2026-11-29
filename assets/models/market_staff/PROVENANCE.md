# Marlow's Market staff office

The five meshes and the 256 × 256 staff atlas were authored for this checkout. The office cutaway on the owner's board 05 informed the laminate top, painted file pedestal, olive upholstery and charcoal monitor. The atlas uses drawn pixel marks for laminate, enamel wear, cloth seams, receiver controls, vents and key legends. Each shell, handle, caster and cable section comes from dimensions in the generator.

The active mesh factory in `scenes/world/original_office_props.gd` supplies the dimensional reference. The placements come from `scenes/world/market.gd`. `ASSET_CREDITS.md` identifies the legacy office sampler and the first-pass procedural props. Neither legacy meshes nor their atlases fed this build. The reference image supplied no pixels. The computer tower is a separate existing prop.

Run from the checkout root with Python, Pillow and NumPy. Supply one of `desk`, `chair`, `phone`, `crt` or `keyboard`. Each invocation also writes the same shared atlas. Keep the PNG beside the GLBs.

```sh
PYTHONDONTWRITEBYTECODE=1 python tools/market_staff/generate.py desk
ALSOFT_DRIVERS=null SDL_AUDIODRIVER=dummy PULSE_SERVER=unix:/tmp/unavailable-staff-audio blender -b --factory-startup -noaudio -t 2 --python-exit-code 1 -P tools/market_staff/review.py -- desk
```

The build reuses the project's glTF writer in `tools/cooler/mesh.py`, atlas-region and pixel-lettering helpers in `tools/cooler/atlas.py`, and the project's hand-authored Marlow glyph masks in `tools/fonts/glyphs.json`. New geometry is in `tools/market_staff/generate.py`. New artwork is in `tools/market_staff/paint.py`. All five models use opaque rough surfaces. The atlas sampler uses nearest magnification and nearest texels with linear interpolation between mip levels. The CRT glass has a separate untextured standby material and full-image UVs for the live feed.
