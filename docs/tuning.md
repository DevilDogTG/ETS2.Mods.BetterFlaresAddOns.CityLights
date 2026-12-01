# Tuning log

Levers live at the top of `tools/generate_citylights.py` (`LEVERS`). One lever group per test build; each round is
logged here with its values and the in-game verdict. At release this becomes the Tx table of released values.

Released: **1.2.1** ships the T5 values (1.2.0-dev.1; 1.2.0 itself was built but not released) plus the flare-colour
fix below; **1.1.0** shipped the T4 values (dev.1); **1.0.0** shipped the T3 values (dev.3, all three rounds passed).

| Round | Build | Lever group | Values | What to check | Verdict |
|---|---|---|---|---|---|
| T1 | 1.0.0-dev.1 | brightness + restore | `intensity` 1.0 (diffuse / specular = max(BF, base game)), `ambient` BF's, `restore` on | City street at night vs BF alone; a highway tunnel (8,000 → 63,700 lm); København underground depot (`goto 7449;-46;-27992`) and a player garage (restored fills) | **Looks right** (2026-11-19). Drive: Iberian motorways at night, 18 Nov; log clean (no light / unit errors, mounted above all BF packs). Restored fills (depot, garage) not seen yet - check in the next round |

| T2 | 1.0.0-dev.2 | env sprites + BF Base restore | `env` on (BF sprite table on untouched env flares), restore widened to BF Base; T1 levers unchanged | Photographer camera flash, plane / obstruction lights, green lamps, roadwork orange blinkers; restored fills from T1 (København depot, garage) | **Pass** (2026-11-21, checked on dev.3, which carries T2 unchanged). Lit: lighthouse `flare.model.plane.blink` (blinks); `flare.model.green` on the Þórshöfn statue, both lake/harbour steamers and both military ships; restored fills in the København underground depot, Helsinki bus station, Eindhoven museum and a player garage. Not seen: photographer flash (crowd movers and Special Transport cutscenes only) and jet flyover plane lights (mover). `orange.blink2-5` are on no 1.62 model, log check only |
| T3 | 1.0.0-dev.3 | `tr_light_flares.sii` restore | restore covers BF Base's `tr_light_flares.sii` (TrafficLights deprecated); twin rule; T2 levers unchanged | T2's points still open; `flare.traffic.white.rh` is used by no 1.62 model (scan 2026-11-21: only `white.r`, 8 tram signals), so it is a log check only; normal and tram traffic lights unchanged | **Pass** (2026-11-21). Two night runs with the console camera, dev.3 only; log clean (no light, flare, hookup or model warnings). Street lamps lit; one traffic signal seen lit from a distance; tram signals not visited |
| T4 | 1.1.0-dev.1 | lamp models + floors | `lamps` on (flares on bare lamps, light parity), `reach` on, `cone` on; T3 levers unchanged | The Iberian motorway stretch of the report (`lamp_02_ibe`: flare on every lamp); a T-shape parity lamp; a gas station and a junction (cone: pool as wide as vanilla); a lamp Better Flares re-hooks, e.g. `lamp_01_ger` (cone on an already bright lamp: too bright?); log clean (no hookup / model warnings). Spots: plan report `t4-test-spots.md` | **Pass** (2026-12-01). Night drive on Iberian motorways, 30 Nov, dev.1 only (1 h 20 min): looks right; a lit junction shows a flare on every lamp; log clean (no lamp model, hookup, locator, variant or flare line; mounted above all BF packs). `cone` stays on. The spot list was not visited one by one: the T-shape and formerly unlit parity lamps, `tollgate_lamp_no_light`, `port_lamp` and the five not-judged variants are covered by the generator's checks and the log only |
| T5 | 1.2.0-dev.1 | ambient | `ambient` 0.5 (`ambient_color` strength = max(BF, 0.5 x base game)); T4 levers unchanged | Same spot with 1.1.0 and with dev.1 (screenshot pairs): fill-lit interiors first (København underground depot, Helsinki bus station, Eindhoven museum, a player garage), then a highway tunnel, a junction and a gas station. Look for a flat look (surfaces near a lamp lose their shadow side) or interiors that are too bright; log clean | **Pass** (2026-12-01, user: "ambient is ok for now"; another factor would be a later version). One night run with dev.1 only, console camera, after the T4 spot list: København underground depot, Helsinki bus-station hall, Eindhoven museum, `lamp_01_ger`, `lamp_02_ibe`. Surfaces keep their shadow side, no interior evenly lit; log clean (no light, hookup or model line; mounted above all BF packs). Not done: the same spots with 1.1.0 (no screenshot pairs), a player garage, junction / fuel station / tunnel as T5 spots. [ADR-0004](adr/ADR-0004-ambient-at-half-the-base-game.md) |

## Effect of T5 (generator report, 2026-12-01)
- Better Flares writes a flat 0.1 as `ambient_color` strength on 624 of the 632 base-game light units that have
  one; the base game has 0.2 to 12 (0.5 on 316 units, 5 on 143). With `ambient` 0.5, 623 units in 101 files go to
  half the base game's value (0.15 to 6); the one unit with a base value of 0.2 is already there. Hue and saturation
  stay Better Flares'.
- Raise against 1.1.0: x1.5 to x5 on 412 units (359 of them x1.5 or x2.5: the fill lights and template lamps),
  x10 to x15 on 35, x25 on 143 (most street lamps and tunnels), x30 to x60 on 33 (junction lamps, the gas-station
  lamp, `heigh10m`, ferry interiors). After it the ambient is under 0.4% of a lamp's own diffuse value and up to
  7% on the weak `light.fill.*.weak.*` units.
- Half, not the base game's own value, is the user's choice for this round: on this axis every unit stays below
  the base game (0.5x). `ambient` 1.0 would close it.
- Only `ambient_color` lines change. 124 unit files shipped as before, 111 lamp models byte-identical; neutral run
  157 files identical to Better Flares.

## 1.2.1, after T5: flare in the light's colour (2026-12-01)
- Not a lever and not part of round T5. Seen in the T4 spot run (Berlin, `goto 10676.5;-9.5;-10162.6`): double
  lanterns with white light and yellow flares.
- Generator report: 3 flare locators re-hooked in 2 models, 1 moved in a third.
  - `model2/lamp/lamp_small_02_gr.pmg` (new in the mod, from the base model; 208 placements):
    `flare.street.lamp.y` -> `.n` twice on the part of variant `white`.
  - `model/lamp/tollgate_lamp_no_light.pmg` (67 placements): `flare.street.lamp.n` -> `.y`, beside the yellow
    light the parity pass added in 1.1.0.
  - `model2/lamp/lamp_small_03_gr.pmg` (new in the mod, from the base model; 679 placements, both variants
    together): its one flare, `flare.street.lamp.y`, sat on a part both variants show, so variant `default`
    (white light) had a yellow flare. The locator is gone from the shared part; `flare.street.lamp.n` is on the
    white variant's part and `flare.street.lamp.y` on the yellow one's, at the same spot.
- 113 lamp models shipped; the other 110 and all 124 unit files are byte-identical to the T5 build. Scans over
  all 427 lamp models, per part and per variant: 0 flares of a colour their lights do not have (was 2 parts and
  1 more variant).
- Not checked in the game before release. To look at: Berlin as above (white flares), a toll-gate lamp
  `goto 28673;78;8747` (yellow flare), and `lamp_small_03_gr` lanterns in Greece, `goto 77639;4;76653` (34 within
  300 m; a white light must show a white flare, a yellow light a yellow one).

## Effect of T4 (generator report, 2026-11-30)
- 111 lamp models written (74 from base-game models, 37 from Better Flares copies, 5.7 MB): 211 flare locators on
  160 bare variants (107 `flare.street.lamp.y`, 104 `.n`); 26 variants in 16 model files (one LOD file included) raised to
  the base model's light. Left bare: `lamp_10_poc`, `lamp_small_05_gr`, `lamp_small_06_gr` (fill / omni lights only).
- Not judged: 5 Better Flares copies lack a variant of the 1.62 model (`lamp_03_ibe` white, `lamp_04_at` yellow,
  `lamp_t_shape_04_at` yellow, `lamp_fin_06` / `lamp_fin_07` white); curve model `lamp_02_hr_blkw`.
- Floors: `range` raised on 42 units, `cut_range` on 19, `inner_angle` on 244, `outer_angle` on 124.
- 124 unit files shipped (95 in 1.0.0); neutral run 157 files identical to Better Flares, no model written.

## Effect of T3 (generator report, 2026-11-19)
- BF Base `tr_light_flares.sii`: `flare.traffic.white.rh` restored, BF-styled from twin `flare.traffic.white.r`
  (`scale_factor` 2 -> 1.5, own `tr_yellow_tram` sprite). Every BF traffic unit byte-identical.
- 3 dangling BF models kept as BF ships them (`flare.traffic.*_left` -> `tr_left_*.pmd`, not in base 1.62).
- 95 files shipped (94 from T2, unchanged, + 1).

## Effect of T2 (generator report, 2026-11-19)
- 8 env flares given BF's sprite: photographer camera flash x3 (`lamp_4k`), plane flares white + white blink (`lamp_4k`),
  red (`bf_r3`), green (`bf_gr`), `flare.model.green` (`bf_gr`).
- 13 env flares kept vanilla (BF has no sprite): blue beacons x8, `flare.model.orange.blink2-5`, yellow garage lamp.
- 24 untouched env lights kept as base (BF's style at base brightness = base).
- BF Base `light_blinking.sii`: 4 dropped orange blinkers restored. 94 files shipped (88 from T1 + 6).

## Effect of T1 (generator report, 2026-11-18)
- 530 BF-styled lights: 440 raised to base-game intensity, 84 already at or above it (kept), 6 kept BF's
  (3 other setup unit, 3 without a base twin).
- 143 restored units: 141 BF-styled from their sibling, 2 garage units as base.
- 88 of BF CL's 139 base-path files change; the other 51 stay BF's (not shipped).
