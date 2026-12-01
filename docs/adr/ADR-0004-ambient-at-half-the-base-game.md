# ADR-0004: Ambient light at half the base game's

- Status: accepted (2026-12-01)
- Context: game ETS2 1.62, Better Flares Base 4.9.1 + City Lights 4.9; follows [ADR-0001](ADR-0001-generated-city-lights-files.md)
  and replaces the last line of [ADR-0003](ADR-0003-generated-lamp-models-and-vanilla-floors.md) ("`ambient_color`
  stays at Better Flares' value")

## Context
After 1.1.0 one value of a light unit was still below the base game's: the strength (first component) of
`ambient_color`. The lever for it (`ambient`) has existed since round T1 and was never switched on, because one
lever group goes into a test build at a time and a large ambient raise was expected to risk a flat look.

Measured on 2026-12-01 (695 base-game `light_source` units, 632 with an `ambient_color`):

- Better Flares writes a flat **0.1** on 624 of them. The base game has 0.2 to 12 (0.5 on 316 units, 5 on 143, 1 on
  47, 0.3 on 43, 2 on 33, 8 to 12 on 30). Ratio to the base game: median 0.2, a third of the units at 0.05 or less.
- All 624 sit in files this mod already ships.
- Next to a unit's own light the ambient is small: at the base game's value it would be under 1% of the diffuse
  value on lamp units and up to 14% on the weak `light.fill.*.weak.*` fills. So fill-lit interiors (underground
  depots, bus-station halls, garages) are where a change could show.
- What the renderer does with `ambient_color` is not documented; it is assumed to be a non-directional term inside
  the light's range. A test build had to decide.

Options were the base game's own value (`ambient` 1.0, which meets the "never darker than the base game" rule of
ADR-0003), a fraction of it, or leaving Better Flares' 0.1.

## Decision
1. **`ambient` = 0.5** (the user's choice, 2026-12-01): `ambient_color` strength := max(Better Flares, 0.5 x base
   game) for every unit present in both with the same `setup`, restored units included. Same code path as the
   intensity lever of ADR-0001; no new code.
2. Hue and saturation of the ambient stay Better Flares', as for diffuse and specular.
3. The "never darker than the base game" rule of ADR-0003 has **one stated exception**: on this axis every raised
   unit stays at half the base game's value. `ambient` 1.0 would close it; a change of the factor is a new version
   with its own test round.

## Consequences
- 623 `ambient_color` lines in 101 of the 124 shipped unit files go from 0.1 to 0.15 - 6 (x1.5 to x5 on 412 units,
  x10 to x15 on 35, x25 on 143, x30 to x60 on 33); the one unit with a base value of 0.2 is already at half. Nothing
  else changes: the lamp models are byte-identical to 1.1.0, and the neutral run still equals Better Flares.
- After the raise the ambient is under 0.4% of a lamp's diffuse value and up to 7% on the weak fills.
- Test round T5 (`docs/tuning.md`): one night run with 1.2.0-dev.1, console camera, at the København underground
  depot, the Helsinki bus-station hall, the Eindhoven museum and two street-lamp spots, after the T4 spot list.
  Surfaces keep their shadow side, no interior looks evenly lit, log clean. The run was not repeated with 1.1.0,
  so how much of the look comes from the ambient raise was not measured; the verdict is "fine as it is".
- 4 base units have an ambient strength of 0 and 62 have no `ambient_color`; they are not touched.
