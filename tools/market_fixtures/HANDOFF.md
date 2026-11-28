# Marlow's checkout and grocery bays

All anchors below are world-space Godot coordinates in metres, with identity rotation and unit scale unless specified. The GLBs resolve a single sibling texture, `market_fixture_atlas.png`. Keep the sheet with the models and retain nearest sampling. The sheet uses the project's pixel lettering, seeded wear and original package illustrations.

## Checkout

Place `lane_counter.glb` at **(-6, 0, 4.25)**. The red Marlow's fascia faces the queue (−Z). On the cashier side (+Z), the open cubby under the left packing bench holds spare bags, the till sits at centre, and the belt feeds in from +X. The widest edge matches the existing 4.25 × 0.09 × 0.96 countertop box at (-6, 0.91, 4.25). The working surface reaches Y = 0.955. Keep the separate 4.10 × 0.86 × 0.80 carcass box.

Place `till_drawer.glb` at **(-5.8, 0.955, 4.33)**. Its origin is under the drawer centre. The right-hand thermal printer shares that origin. The drawer's 0.110 m top carries the existing CRT at Y = 1.065. The keyway faces the cashier. Keep the current terminal interaction box and CRT screen text, keyboard, scanner and service bell. The countertop's customer strip remains clear of the till across the scripted drop zone (X −5.95 to −4.4, Z 3.78 to 4.12). The left packing surface supports the two spare products and the envelope interaction.

## Main aisles

Use four consecutive 1.225 m bays per aisle. Their centre Z positions are **−2.7375, −1.5125, −0.2875 and 0.9375**. Place them at floor level, with X fixed to **−6, −3 or 0**. This fills Z −3.35 through 1.55. The three 0.91 m-wide bodies on 3 m centres leave 2.09 m between them. Keep one existing 0.91 × 1.80 × 4.90 collision box per row. The front endcap has its own footprint at Z 1.98 and carries the live restock slots. Preserve it, its stock gap, overhead signs and the queue crossing.

Use `gondola_bay.glb` for an empty bay and `gondola_stocked.glb` for the same fixture with 28 removable decorative packages. They occupy the same anchor. The stocked version instances three meshes across the two shelf faces. For uneven inventory, mix both versions and use singles to dress selected empty tiers. Deck tops are at Y **0.193, 0.583, 0.989 and 1.395**. All three package pivots sit on the shelf. Rotate by +90° around Y for a facing on the +X side, −90° for −X. Keep centres 0.20–0.30 m from the spine and allow half a pack width at each end.

| Single | Static display role | Suggested Z pitch |
|---|---|---|
| `ridge_oats.glb` | Folded breakfast carton | 0.21 m |
| `harvest_soup.glb` | Rolled-seam pantry tin | 0.12 m |
| `kettle_chips.glb` | Gusseted snack bag | 0.19 m |

All GLBs contain visual geometry only. The aisle boxes already provide movement collision for decorative stock. Keep existing pickup products and their interaction shapes. When swapping fixtures, remove only superseded faces from the combined retail visual, including baked stock in the bays being replaced. Preserve adjacent endcaps, department signs and other retail fixtures. Overlaying either replacement on the legacy faces will cause flicker.

## Rebuild and review

From the checkout root, run `python tools/market_fixtures/generate.py` with Pillow installed. The generator uses the repository's Y-up glTF writer and original bitmap alphabet. Run `blender -b --factory-startup -noaudio -t 2 --python-exit-code 1 -P tools/market_fixtures/review.py` for serial CPU reimports and individual PNGs under `local/review/market_fixtures/`. The integration pass should verify the sale, register readout, endcap restock and blackout views in the assembled game.
