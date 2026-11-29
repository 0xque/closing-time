# Mara and Ben

Two standalone customer meshes for Closing Time. Each GLB embeds one skinned surface, one 512 × 512 nearest-sampled color atlas and the 21 original clips.

Codex authored the garment patterns, profile meshes, boot uppers and soles, cloth and leather pixels, character head edits, and garment weights for this checkout. Mara has a flared split raincoat over a brown lining, a dropped hood, a layered short haircut and straight denim. Ben has an open work vest over plaid, rolled trouser hems, high work boots, a paneled bill cap and a shaped beard. The approved People of Bellwick board guided the profiles, colors and layering by eye.

The source donor is the owner's PSX-char Jamie V4, recorded in [the original provenance](../original/PROVENANCE.md) and [source manifest](../original/manifest.json). The build checks the SHA-256 of `assets/models/characters/original/jamie_lod0.glb` before reading it. Both models reuse its 17 joint nodes, inverse bind matrices, clips, and selected triangles and atlas islands for the face, neck, hands and exposed wrists. Each head is reshaped. Garments, hair locks, beard, cap and boots have their own geometry in the skinned surface. The atlas generator copies the selected donor islands and paints the garment regions separately. Cloth grain seeds are 4441 for Mara and 4442 for Ben.

## Rebuild from the repository root

The build uses Python 3, NumPy and Pillow. It reads the verified donor and embeds all runtime dependencies in each GLB. Individual builds accept `Mara` or `Ben` as an argument.

```sh
PYTHONDONTWRITEBYTECODE=1 python tools/market_cast/build.py
mkdir -p local/review/market-cast
PYTHONDONTWRITEBYTECODE=1 python tools/market_cast/verify.py
ALSOFT_DRIVERS=null OMP_NUM_THREADS=2 blender -b -noaudio -t 2 --factory-startup --python-exit-code 1 -P tools/market_cast/review.py -- mara ben
PYTHONDONTWRITEBYTECODE=1 python tools/market_cast/motion.py
PYTHONDONTWRITEBYTECODE=1 python tools/market_cast/proof.py
```

The review scripts run sequentially. Blender reimports the finished files. The Godot script copies the files, the six original LODs, and the existing original-character test into a temporary project beneath the review directory. The temporary project and its import cache are removed on exit.
