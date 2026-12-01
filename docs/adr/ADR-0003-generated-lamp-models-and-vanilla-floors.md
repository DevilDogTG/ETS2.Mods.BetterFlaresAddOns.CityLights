# ADR-0003: Generated lamp model copies, and floors at the base game's reach and cone

- Status: accepted (2026-11-30)
- Context: game ETS2 1.62, Better Flares Base 4.9.1 + City Lights 4.9; follows [ADR-0001](ADR-0001-generated-city-lights-files.md)

## Context
A night drive on 1.0.0 showed motorway lamps that light the road but have no flare (`lamp_02_ibe`), next to lamps
that have one. An audit of every model in the lamp folders (375 models plus 51 LOD files, per variant) found:

- Since 1.62 a lamp's light sits on a `template.light.lamp.<colour>.*` locator. That unit has no sprite in the base
  game, in Better Flares or here. Better Flares draws the glare from extra `flare.street.lamp.<colour>` locators in
  its own copies of the lamp models (or re-hooks the lamp to an older unit that carries the sprite). A lamp it does
  not ship, or ships without those locators, stays bare: 91 lamp models, about 25% of the lamps placed on the map.
  A unit file cannot fix this: a sprite on the template units would draw twice on the ~150 models Better Flares
  already covers, and on indoor users of the templates.
- The rule the user set (2026-11-30): brighter than the base game is fine, darker is not. After 1.0.0 no light unit
  is below its base-game intensity, but three things still are:
  - 14 lamp models whose Better Flares copy has one light where the 1.62 model has two, a hookup no file defines, a
    flare with no light, or a weaker unit;
  - `range` on 42 units and `cut_range` on 19;
  - the cone: Better Flares sets inner 5 / outer 130 degrees on units whose base-game inner cone is 30 to 150
    degrees, which dims the pool away from the lamp's axis at equal intensity (244 units inner, 124 outer).

## Decision
1. **Module `lamp_models`** (`tools/lamp_models.py`, lever `lamps`). For every `.pmg` in `model/lamp`, `model2/lamp`,
   `model/props/lamp` and `asset/props/lamp` (LOD files included), take Better Flares' copy where it ships one, else
   the base model, and work per variant (the parts a variant shows are read from that source's `.pmd`):
   - **Parity** (Better Flares copies only). Where a variant's lights total less than the base model's, per
     measuring unit (lumen, lux): a hookup no unit defines becomes the base model's nearest light hookup; then the
     brightest light locator without a sprite of its own is duplicated until the total is reached; where the copy
     has no such light, the base model's light locators are added.
   - **Flare.** A variant that has a light and no sprite gets one locator per light hooked to
     `template.light.lamp.<c>.*` or a `*.<c>.*.no.flare*` unit: same part, position and rotation as the light,
     hookup `flare.street.lamp.<c>` (Better Flares' unit: y `lamp_2k`, n `lamp_6k`, b `lamp_9k`). One flare per
     spot. Variants lit only by fill or omni lights stay bare and are listed with `--notes`.
   - **Colour** (added in 1.2.1, between parity and flare, all models). The flare follows the light: a
     `flare.street.lamp.<d>` locator on a part whose lights all carry another colour letter `c` is re-hooked to
     `flare.street.lamp.<c>` (same `.wide` / `.s1` form). Found on the base game's `lamp_small_02_gr` (variant
     `white`) and on `tollgate_lamp_no_light` after the parity pass. Where the light sits on another part, the
     variants that show the flare's part decide: one colour for all of them is a re-hook; different colours
     (the base game's `lamp_small_03_gr`: one yellow flare on a part both variants show) is a move - the locator
     is taken off the shared part and a flare of each variant's colour is added, at the same spot, to the part
     that holds that variant's light. This is the one case where an original locator is not kept. 113 model
     files. The run fails if a part or a variant keeps a street-lamp flare of a colour none of its lights has.
   - A model is written only when it changed, and only its `.pmg`: locators live there, so the source's `.pmd` and
     `.pmc` stay valid (Better Flares' own flare copies have a byte-identical `.pmd` in the cases checked).
2. **Floors** (levers `reach`, `cone`) in the unit pass of ADR-0001: `range`, `cut_range`, `inner_angle` and
   `outer_angle` := max(Better Flares, base game) for each unit present in both, restored units included. Colour,
   sprite and scaling stay Better Flares'.
3. **Checks that fail the run before anything is written:** every patched model parses back with the same geometry
   fingerprint, parts and original locators; every hookup the run adds is defined by a unit; no added flare shares
   its spot with another sprite; no lamp variant totals less than the base model's (variants Better Flares' copy
   lacks, and one curve model whose `.pmd` shows other parts, are reported and not judged). The neutral run and
   the repeat run of ADR-0001 still hold (levers off: no model is written).

## Consequences
- The mod now ships 111 model files (74 made from base-game models, 37 from Better Flares copies), 5.7 MB, on top
  of the unit files. They must be regenerated on every game or Better Flares update; the version pins stop a stale
  run. The 37 Better Flares-derived files add to the open permission question (ADR-0001).
- A map or lamp mod that ships the same `.pmg` wins or loses by load order, as with Better Flares' own copies.
- Parity by duplication costs one more light on 11 models; the count then equals the base model's.
- Lamps Better Flares re-hooks to a pre-1.62 unit were already 2x to 31x the 1.62 model's lumen in 1.0.0 (the
  unit's own base value is the old, higher number). With the cone floor they also get the old, wider inner cone.
  Accepted for the test build; `cone` is the lever to turn off if they are too bright.
- Not covered: lamps on curve items and inside prefabs keep whatever model they use (the same files where the
  model is one of these); `city.tunnel.light` and `omni.b.20m`, whose measuring unit Better Flares changed, cannot
  be compared and stay Better Flares'; `ambient_color` stays at Better Flares' value (lever `ambient`, off).
  Since 1.2.0 the ambient is raised: [ADR-0004](ADR-0004-ambient-at-half-the-base-game.md).
