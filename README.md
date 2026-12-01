# DriveDogs: Better Flares City Lights

An ETS2 add-on for **Better Flares v4.9 - City Lights Addon** (by Avelium). Environment lights keep the Better
Flares look (flare sprites, colour shift, beam shape) but light the world about as brightly as the base game, the
lights City Lights drops on game 1.62 come back, and environment lights Better Flares never touches get the same
style.

**Status: `1.2.1`** (1.1.0 + ambient light at half the base game's + flares in their light's colour; 1.2.0 was
built but not released on its own). ETS2 1.62 only, Better Flares Base 4.9.1 + City Lights 4.9. An ATS twin
repo comes later.

## Load order
Top = highest priority in Mod Manager:
1. DriveDogs: Better Flares City Lights
2. DriveDogs: Better Flares More Visibility (optional)
3. Better Flares - Traffic Addon (optional)
4. Better Flares - Headlights.2 (optional)
5. Better Flares - Headlights.1 (optional)
6. Better Flares - City Lights Addon v4.9
7. Better Flares - Base v4.9.1

## What it changes
- **Brightness:** City Lights sets environment lights to about 30% of the base game's lumen (median). This mod
  puts each light back to its own base-game lumen and keeps Better Flares' sprite, hue / saturation shift, cone
  angles and flare scaling.
- **1.62 restore:** City Lights ships whole copies of 139 `unit/hookup/lights/**` files made before 1.62, so
  143 newer `light_source` units are missing while it is loaded (underground / indoor fill lights: 1.62
  underground depots, player garages, Helsinki bus station, Eindhoven museum). The regenerated files carry the
  base game's full unit list, so they come back. Better Flares Base's `light_blinking.sii` (4 orange blinkers)
  and `tr_light_flares.sii` (`flare.traffic.white.rh`, the steady white tram aspect on red) have the same
  problem; they come back too, styled like their Better Flares twin where one exists.
- **Flares on bare lamps (1.1.0):** since 1.62 a lamp's light is a `template.light.lamp.*` unit with no sprite.
  Better Flares adds the glare through its own copies of the lamp models and leaves 91 lamp models (about a
  quarter of the lamps placed on the map) bare. This mod ships patched copies of those models with a
  `flare.street.lamp.*` point at every light ([ADR-0003](docs/adr/ADR-0003-generated-lamp-models-and-vanilla-floors.md)).
  Three lamp models lit only by fill or omni lights stay bare.
- **Flare in the light's colour (1.2.1):** a street-lamp flare beside a light of another colour is re-hooked to
  the flare of the light's colour. Three models today: the base game's `lamp_small_02_gr` (variant `white`: white
  light, yellow flares), `tollgate_lamp_no_light` (white flare beside the yellow light 1.1.0 gave it back) and
  the base game's `lamp_small_03_gr`, whose one yellow flare sits on a part both variants show: there the flare
  is moved to each variant's own part, white for the white light and yellow for the yellow one.
- **Never darker than the base game (1.1.0):** `range`, `cut_range` and the cone angles are never below the base
  game's, and 14 lamp models whose Better Flares copy lost a light (or points at a unit no file defines) are
  brought back to the base model's total. Brighter than the base game is left alone.
- **Ambient light (1.2.0):** Better Flares writes a flat 0.1 as the `ambient_color` strength of every
  environment light; the base game has 0.2 to 12. This mod raises it to half the base game's value on 623 units
  (hue and saturation stay Better Flares'). Half, not the full base value, is a choice
  ([ADR-0004](docs/adr/ADR-0004-ambient-at-half-the-base-game.md)), so on this one axis the lights stay below the
  base game.
- **Untouched environment flares:** photographers' camera flashes (crowd movers), plane / obstruction lights and green lamps get the
  sprite Better Flares uses for the same vanilla sprite elsewhere ([ADR-0002](docs/adr/ADR-0002-env-flares-and-bf-base-restore.md)).
  Blue beacons and the yellow garage lamp have no Better Flares sprite and stay vanilla; the untouched
  coloured / decorative lights (Akureyri pier, Genoa bridge, coloured omni, `dealer.int.big`) already match
  Better Flares' style at base-game brightness, so they are not shipped. Tunnels get no sprite (the base game
  has none).

Not here: headlights (MoreVisibility), traffic-light timing / locators / lens textures (DriveDogs World), vehicle
interior / plate lights.

## How it works
The `src/unit/` and `src/model*/` files are **generated, not hand-edited**, from the extracted base game 1.62 and Better Flares 4.9.1,
so a game or Better Flares update is a regenerate, not a re-edit. Design: [ADR-0001](docs/adr/ADR-0001-generated-city-lights-files.md),
[ADR-0003](docs/adr/ADR-0003-generated-lamp-models-and-vanilla-floors.md),
[ADR-0004](docs/adr/ADR-0004-ambient-at-half-the-base-game.md).

`tools/generate_citylights.py` takes each City Lights file at a base-game path and
- keeps every Better Flares unit's own block, raising only `diffuse_color` / `specular_color` intensity to
  `max(Better Flares, intensity x base game)`, and `ambient_color` the same way with its own lever (`ambient`);
- appends the base units City Lights' (and Better Flares Base's) copy lacks, styled from their Better Flares sibling
  or twin;
- raises `range`, `cut_range`, `inner_angle` and `outer_angle` to the base game's where Better Flares is below;
- writes only files that differ from Better Flares', and fails on any `model:` it introduces that doesn't resolve.

`tools/lamp_models.py` (called by the generator) patches lamp models: Better Flares' copy where it ships one, else
the base model, with flare locators added to bare variants, lights added where a variant is darker than the
base model, and street-lamp flares re-hooked (or moved to the variant's part) to match their light's colour. Only
changed `.pmg` files are written (113). The run fails if a patched model's geometry changed, an added hookup is
undefined, a flare would draw twice, any lamp variant is darker than the base game, or a part or variant keeps a
street-lamp flare of another colour than its light.

| Lever (`LEVERS`) | Effect |
|---|---|
| `intensity` | diffuse / specular target as a fraction of the base game (`1.0` = base-game brightness, `None` = BF's) |
| `ambient` | ambient target, same rule (`0.5` = half the base game's, `None` = BF's flat 0.1) |
| `restore` | re-add the units City Lights and Better Flares Base drop on 1.62 |
| `env` | Better Flares sprites on environment flares it leaves vanilla |
| `reach` | `range` / `cut_range` never below the base game's |
| `cone` | `inner_angle` / `outer_angle` never below the base game's |
| `lamps` | patched lamp models: flares on bare lamps, no lamp variant darker than the base model |

Test rounds and their values: [`docs/tuning.md`](docs/tuning.md).

## Build
```
python tools/generate_citylights.py                    # regenerate src/unit/hookup and the lamp models (--notes lists every change)
python tools/generate_citylights.py --neutral --out <dir>   # identity check: must equal City Lights byte-for-byte
python tools/generate_cover.py                         # src/cover.jpg from logo.png + manifest version (also run by prePack)
```
Packed with the `pack-mod` workflow (`pack.config.json`: `drivedog_bf_citylights`, game `ets2`). Output goes to
`output/` (ignored).

## Permission
Better Flares has no licence text. Its author allows add-ons that require the original mods. Referencing Better
Flares sprites is covered; shipping files derived from Better Flares' own is not yet cleared, so no public upload
before asking Avelium (SCS forum t=326854).
