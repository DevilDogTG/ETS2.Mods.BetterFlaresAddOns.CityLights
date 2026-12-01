"""
Module `lamp_models` (ADR-0003): patched copies of street-lamp models, generated from the base game and
Better Flares City Lights. Imported by generate_citylights.py; it writes nothing itself.

Why models: since 1.62 a lamp's light sits on a `template.light.lamp.*` locator, a unit with no sprite. Better
Flares draws the glare from extra `flare.street.lamp.*` locators in its own copies of the lamp models, so a
lamp it does not ship (or ships without them) lights the road but shows no flare. A unit file cannot fix that.

Per lamp model (`.pmg` in the lamp folders, LOD files included) the source is BF's copy where BF ships one,
else the base model. Three passes; parity and flare work per variant (the parts a variant shows come from the
source's `.pmd`), colour per part:

  parity  a variant of a BF copy whose lights total less than the base 1.62 model's (per measuring unit:
          lumen, lux, ...) is brought up to it: a hookup no unit defines is replaced by the base model's,
          then the brightest light locator is duplicated until the total is reached, or, where the copy has
          no light of that kind at all, the base model's light locators are added.
  colour  a `flare.street.lamp.<y|n|b>` locator on a part whose lights all carry another colour letter is
          re-hooked to the flare unit of the light's colour (same `.wide` / `.s1` form). Where the flare sits
          on a part that variants with lights of different colours share, it is taken off that part and a
          flare of each variant's colour is added to the part holding that variant's light.
  flare   a variant that has a light and no sprite gets one flare locator per light locator hooked to a
          street-lamp light unit - same part, position and rotation as the light, hookup
          `flare.street.lamp.<y|n|b>` (BF's own units and sprites).

Only the `.pmg` changes: locators live there, and the `.pmd` / `.pmc` of the source stay valid.
"""
from __future__ import annotations

import math
import re
import struct
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".agent-brains/profiles/scs-mod-developer/skills/megapack/scripts"))
sys.path.insert(0, str(Path.home() / ".agent-brains/profiles/scs-mod-developer/skills/extract-reference/scripts"))
import basegame  # noqa: E402
import pmg  # noqa: E402

LAMP_DIRS = ("model/lamp/", "model2/lamp/", "model/props/lamp/", "asset/props/lamp/")
TEMPLATE_RE = re.compile(r"^template\.light\.lamp\.([ynb])\.")       # the 1.62 lamp light units
NO_FLARE_RE = re.compile(r"\.([ynb])\..*\.no\.flare")                # older units named after their missing sprite
FLARE_UNIT = "flare.street.lamp.{}"
STREET_FLARE_RE = re.compile(r"^flare\.street\.lamp\.([ynb])((?:\..+)?)$")   # colour letter, then `.wide` / `.s1` / nothing
LIGHT_COLOUR_RE = re.compile(r"\.([ynb])(?:\.|$)")                   # colour letter in a light unit's name
NUM_RE = re.compile(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?")
ML_RE = re.compile(r"^ml(\d+)$")
SAME_SPOT = 0.01                                                     # m: lights closer than this share one flare
BELOW = 0.999                                                        # a variant is darker below this share of vanilla


class Unit:
    """What the passes need from one hookup unit."""

    def __init__(self, cls: str, values: dict[str, list[str]]):
        def first(key):
            return values.get(key, [None])[0]
        self.is_light = cls == "light_source"
        self.sprite = bool(first("model"))
        self.setup = first("setup") or ""
        nums = NUM_RE.findall(first("diffuse_color") or "")
        self.intensity = float(nums[0]) if nums else 0.0


def read_pmd(path: Path) -> tuple[list[str], list[list[bool]]]:
    """Variant names and, per variant, whether each part is shown (`.pmd` version 4)."""
    d = path.read_bytes()
    (ver, _mat, _look, _piece, var_n, part_n, pattr_n, aval_size, _mat_size,
     _look_off, var_off, pattr_off, aval_off, attr_off, _mat_off, _matdata_off) = struct.unpack_from("<16i", d, 0)
    if ver != 4:
        raise ValueError(f"{path}: pmd version {ver}, reader knows 4")
    names = [pmg.token(struct.unpack_from("<Q", d, var_off + 8 * i)[0]) for i in range(var_n)]
    ranges = [struct.unpack_from("<2i", d, pattr_off + 8 * i) for i in range(part_n)]
    attrs = [struct.unpack_from("<Q2i", d, attr_off + 16 * i) for i in range(pattr_n)]        # name, type, offset
    shown = []
    for v in range(var_n):
        row = []
        for a, b in ranges:
            on = True
            for k in range(a, b):
                name, _typ, off = attrs[k]
                if pmg.token(name) == "visible":
                    on = struct.unpack_from("<i", d, aval_off + v * aval_size + off)[0] != 0
            row.append(on)
        shown.append(row)
    return names, shown


class Model:
    """A `.pmg` with its `.pmd`: locators per part, kept editable until `data()`."""

    def __init__(self, root: Path, rel: str):
        self.rel, self.path = rel, root / rel
        self.pmg = pmg.Pmg.read(self.path)
        self.variants, self.shown = read_pmd(self.path.with_suffix(".pmd"))
        self.part_names = [p[0] for p in self.pmg.parts]
        if self.shown and len(self.part_names) != len(self.shown[0]):
            raise ValueError(f"{rel}: .pmg has {len(self.part_names)} parts, .pmd {len(self.shown[0])}")
        keys = self.pmg.locator_keys()
        self.parts: list[list[dict]] = []                            # per part: {loc, key, index, hookup, added, removed}
        for _name, _, _, count, first in self.pmg.parts:
            self.parts.append([dict(loc=self.pmg.locators[i], key=keys[i], index=i, hookup=self.pmg.locators[i].hookup,
                                    added=False, removed=False) for i in range(first, first + count)])
        numbers = [int(m.group(1)) for loc in self.pmg.locators if (m := ML_RE.match(loc.name))]
        self._next = max(numbers, default=0) + 1

    def parts_of(self, variant: str) -> list[int]:
        return [i for i, on in enumerate(self.shown[self.variants.index(variant)]) if on]

    def entries(self, variant: str) -> list[tuple[int, dict]]:
        return [(pi, e) for pi in self.parts_of(variant) for e in self.parts[pi] if e["hookup"] and not e["removed"]]

    def add(self, part: int, like: pmg.Locator, hookup: str) -> None:
        loc = pmg.Locator(f"ml{self._next}", like.position, hookup, like.scale, like.rotation)
        self._next += 1
        self.parts[part].append(dict(loc=loc, key=None, index=None, hookup=hookup, added=True, removed=False))

    def changed(self) -> bool:
        return any(e["added"] or e["removed"] or e["hookup"] != e["loc"].hookup for part in self.parts for e in part)

    def data(self) -> bytes:
        rename = {e["key"]: e["hookup"] for part in self.parts for e in part
                  if not e["added"] and not e["removed"] and e["hookup"] != e["loc"].hookup}
        model = pmg.Pmg(self.pmg.with_hookups(rename), self.rel) if rename else self.pmg
        drop = {e["index"] for part in self.parts for e in part if e["removed"]}
        if drop:
            model = pmg.Pmg(without_locators(model, drop), self.rel)
        added = {}
        for name, part in zip(self.part_names, self.parts):
            new = [e["loc"] for e in part if e["added"]]
            if new:
                added[name] = new
        return model.with_locators(added) if added else model.data


def without_locators(model: pmg.Pmg, drop: set[int]) -> bytes:
    """File bytes without the locators at these indexes. The pmg library re-hooks and adds only; taking a locator
    off a part means rewriting the locator table and every part's range, which its writer does from records."""
    keep = [i for i in range(model.locator_count) if i not in drop]
    parts = []
    for raw in model._raw_parts:
        raw = list(raw)
        count, first = raw[3], raw[4]
        if count:
            raw[3] = sum(1 for i in range(first, first + count) if i not in drop)
            raw[4] = sum(1 for i in keep if i < first)                # an emptied part keeps its place in the order
        else:
            raw[4] = min(first, len(keep))                            # a part that never had one: stay inside the table
        parts.append(raw)
    return model._write([model._raw_locators[i] for i in keep], [model.locators[i].hookup for i in keep], parts)


def name_of(hookup: str) -> str:
    """Unit name of a locator hookup (`unit#height:..;target:..` carries parameters after the name)."""
    return hookup.split("#")[0]


def unit_of(units: dict[str, Unit], hookup: str) -> Unit | None:
    return units.get(name_of(hookup))


def lights(units: dict[str, Unit], entries: list[tuple[int, dict]]) -> list[tuple[int, dict, Unit]]:
    out = []
    for pi, e in entries:
        u = unit_of(units, e["hookup"])
        if u and u.is_light:
            out.append((pi, e, u))
    return out


def totals(found: list[tuple[int, dict, Unit]]) -> dict[str, float]:
    """Sum of intensities per measuring unit (`setup`): lumen and lux lights cannot be added up."""
    out: dict[str, float] = {}
    for _, _, u in found:
        out[u.setup] = out.get(u.setup, 0.0) + u.intensity
    return out


def short(found: dict[str, float], want: dict[str, float]) -> list[str]:
    """The measuring units in which `found` is darker than `want`."""
    return [s for s, w in want.items() if w > 0 and found.get(s, 0.0) < w * BELOW]


def comparable(model: Model, base: Model, variant: str) -> str | None:
    """None when the variant of a BF copy can be compared with the base model's, else why not."""
    if variant not in model.variants:
        return "variant missing in BF's copy"
    if model.part_names == base.part_names and model.parts_of(variant) != base.parts_of(variant):
        return "BF's .pmd shows other parts"
    return None


def colour_of(hookup: str) -> str | None:
    name = name_of(hookup)
    m = TEMPLATE_RE.match(name) or NO_FLARE_RE.search(name)
    return m.group(1) if m else None


def show(found: dict[str, float]) -> str:
    return ", ".join(f"{v:g} {s.replace('_hue_saturation', '') or 'rgb'}" for s, v in sorted(found.items())) or "no light"


def parity_pass(model: Model, base: Model, units: dict[str, Unit], vanilla: dict[str, Unit],
                report: Counter, notes: list[str]) -> None:
    for variant in base.variants:
        want_lights = lights(vanilla, base.entries(variant))
        if not want_lights:
            continue
        want = totals(want_lights)
        why = comparable(model, base, variant)
        if why:
            report[f"lamp variants not judged ({why})"] += 1
            notes.append(f"not judged, {why}: {model.rel} [{variant}]")
            continue
        before = totals(lights(units, model.entries(variant)))
        if not short(before, want):
            continue
        steps = []
        # (a) hookups no unit defines -> the base model's nearest light hookup
        for _pi, e in model.entries(variant):
            if unit_of(units, e["hookup"]) is None and not e["added"]:
                near = min(want_lights, key=lambda w: math.dist(w[1]["loc"].position, e["loc"].position))
                steps.append(f"{name_of(e['hookup'])} -> {name_of(near[1]['hookup'])}")
                e["hookup"] = near[1]["hookup"]
        # (b) per measuring unit still short: duplicate the brightest light of that kind, or add the base model's
        shown = model.parts_of(variant)
        for setup in short(totals(lights(units, model.entries(variant))), want):
            found = [f for f in lights(units, model.entries(variant)) if f[2].setup == setup]
            plain = [f for f in found if not f[2].sprite]            # a unit with its own sprite would double the flare
            if plain:
                pi, e, u = max(plain, key=lambda f: f[2].intensity)
                if u.intensity <= 0:
                    raise ValueError(f"{model.rel} [{variant}]: brightest {setup} light has no intensity")
                copies = math.ceil((want[setup] * BELOW - sum(f[2].intensity for f in found)) / u.intensity)
                for _ in range(copies):
                    model.add(pi, e["loc"], e["hookup"])
                steps.append(f"+{copies} copy of {name_of(e['hookup'])}")
                continue
            holder = next((pi for pi in shown if model.parts[pi]), shown[0] if shown else None)
            if holder is None:
                raise ValueError(f"{model.rel} [{variant}]: no part shown, cannot add a light")
            for bpi, e, u in want_lights:
                if u.setup != setup:
                    continue
                name = base.part_names[bpi]
                same = model.part_names.index(name) if model.part_names.count(name) == 1 else None
                model.add(same if same in shown else holder, e["loc"], e["hookup"])
                steps.append(f"+ {name_of(e['hookup'])}")
        after = totals(lights(units, model.entries(variant)))
        report["lamp variants raised to the base model's light"] += 1
        notes.append(f"parity {show(before)} -> {show(after)} (base {show(want)}): {model.rel} [{variant}]  {'; '.join(steps)}")


def flare_mismatches(model: Model, units: dict[str, Unit]) -> list[tuple[int, dict, re.Match, set[str]]]:
    """Street-lamp flare locators whose colour letter is not one of the light colours on the same part.
    -> (part index, entry, match of the flare's unit name, the part's light colour letters)."""
    out = []
    for pi, part in enumerate(model.parts):
        letters = set()
        live = [e for e in part if e["hookup"] and not e["removed"]]
        for e in live:
            u = unit_of(units, e["hookup"])
            if u and u.is_light and (m := LIGHT_COLOUR_RE.search(name_of(e["hookup"]))):
                letters.add(m.group(1))
        if not letters:
            continue
        for e in live:
            m = STREET_FLARE_RE.match(name_of(e["hookup"]))
            if m and m.group(1) not in letters:
                out.append((pi, e, m, letters))
    return out


def variant_colours(model: Model, units: dict[str, Unit], variant: str) -> dict[str, set[int]]:
    """Light colour letter -> the parts holding such a light, over the parts a variant shows."""
    out: dict[str, set[int]] = {}
    for pi, e, _u in lights(units, model.entries(variant)):
        if m := LIGHT_COLOUR_RE.search(name_of(e["hookup"])):
            out.setdefault(m.group(1), set()).add(pi)
    return out


def variant_mismatches(model: Model, units: dict[str, Unit]) -> list[tuple[str, int, dict, set[str]]]:
    """Street-lamp flares whose colour letter no light of a variant showing them has (the light may sit on
    another part than the flare). -> (variant, part index, entry, the variant's light colour letters)."""
    out = []
    for variant in model.variants:
        letters = set(variant_colours(model, units, variant))
        if not letters:
            continue
        for pi, e in model.entries(variant):
            m = STREET_FLARE_RE.match(name_of(e["hookup"]))
            if m and m.group(1) not in letters:
                out.append((variant, pi, e, letters))
    return out


def flare_unit(model: Model, units: dict[str, Unit], letter: str, suffix: str) -> str:
    name = FLARE_UNIT.format(letter) + suffix
    if name not in units or not units[name].sprite:
        raise ValueError(f"{model.rel}: flare unit {name} is not defined with a sprite")
    return name


def colour_pass(model: Model, units: dict[str, Unit], report: Counter, notes: list[str]) -> None:
    """A street-lamp flare takes the colour of its light. Both stages act only where the answer is unambiguous;
    everything else is left as it is, and the checks at the end of `generate` then stop the run."""
    colours = {v: variant_colours(model, units, v) for v in model.variants}   # lights only: the stages do not change it
    # stage 1: flare and light on the same part
    for pi, e, m, letters in flare_mismatches(model, units):
        if len(letters) != 1:
            continue
        if any(m.group(1) in colours[v] for v in model.variants if pi in model.parts_of(v)):
            continue                                                 # a light of the flare's colour sits on another part: whose flare is it?
        old = name_of(e["hookup"])
        new = flare_unit(model, units, next(iter(letters)), m.group(2))
        e["hookup"] = new + e["hookup"][len(old):]
        report["lamp flares set to their light's colour"] += 1
        notes.append(f"flare colour {old} -> {new}: {model.rel} part {model.part_names[pi]}")
    # stage 2: the light sits on another part of the variant; the flare's part may be shared by variants
    for pi, part in enumerate(model.parts):
        users = [v for v in model.variants if pi in model.parts_of(v)]
        lit = [v for v in users if colours[v]]
        for e in list(part):
            m = STREET_FLARE_RE.match(name_of(e["hookup"])) if e["hookup"] and not e["removed"] and not e["added"] else None
            if not m or all(m.group(1) in colours[v] for v in lit):
                continue
            if len(lit) != len(users) or any(len(colours[v]) != 1 for v in lit):
                continue                                             # a variant with no coloured light, or with two colours
            wanted = {v: next(iter(colours[v])) for v in lit}
            old, params = name_of(e["hookup"]), e["hookup"][len(name_of(e["hookup"])):]
            if len(set(wanted.values())) == 1:                       # one colour for every variant: re-hook
                new = flare_unit(model, units, wanted[lit[0]], m.group(2))
                e["hookup"] = new + params
                report["lamp flares set to their light's colour"] += 1
                notes.append(f"flare colour {old} -> {new}: {model.rel} part {model.part_names[pi]}")
                continue
            # different colours: move. A target part must hold the variant's light and be shown only by variants
            # that show the shared part too and have that colour - any other variant would gain a flare. A variant
            # that ends up with two flares on one spot is caught by `doubled`, which stops the run.
            targets: dict[int, str] = {}                             # part -> colour letter
            for v in lit:
                c = wanted[v]
                own = [q for q in sorted(colours[v][c])
                       if all(w in users and set(colours[w]) == {c} for w in model.variants if q in model.parts_of(w))]
                if not own:
                    targets = {}
                    break
                targets[own[0]] = c
            if not targets:
                continue
            for q, c in sorted(targets.items()):
                model.add(q, e["loc"], flare_unit(model, units, c, m.group(2)) + params)
            e["removed"] = True
            report["lamp flares moved from a shared part to their variant's part"] += 1
            notes.append(f"flare moved, {old} on shared part {model.part_names[pi]} -> "
                         + ", ".join(f"{FLARE_UNIT.format(c) + m.group(2)} on {model.part_names[q]}" for q, c in sorted(targets.items()))
                         + f": {model.rel}")


def is_sprite(units: dict[str, Unit], entry: dict) -> bool:
    u = unit_of(units, entry["hookup"])
    return bool(u and u.sprite)


def doubled(model: Model, units: dict[str, Unit]) -> list[str]:
    """Variants where a locator this run added shares its spot with another sprite (the flare would draw twice)."""
    out = []
    for variant in model.variants:
        sprites = [e for _, e in model.entries(variant) if is_sprite(units, e)]
        for e in sprites:
            if e["added"] and any(o is not e and math.dist(o["loc"].position, e["loc"].position) < SAME_SPOT for o in sprites):
                out.append(f"{model.rel} [{variant}]: two sprites at {tuple(round(c, 2) for c in e['loc'].position)}")
                break
    return out


def flare_pass(model: Model, units: dict[str, Unit], report: Counter, notes: list[str]) -> None:
    def has_sprite(variant: str) -> bool:
        return any(is_sprite(units, e) for _, e in model.entries(variant))

    bare = [v for v in model.variants if lights(units, model.entries(v)) and not has_sprite(v)]
    with_flare = [v for v in model.variants if has_sprite(v)]         # judged before anything is added
    for variant in bare:
        found = lights(units, model.entries(variant))
        eligible = [(pi, e) for pi, e, _u in found if colour_of(e["hookup"])]
        if not eligible:
            report["lamp variants left bare (no street-lamp light unit)"] += 1
            notes.append(f"left bare, lit by {sorted({name_of(e['hookup']) for _, e, _ in found})}: {model.rel} [{variant}]")
            continue
        for pi, e in eligible:
            flare = FLARE_UNIT.format(colour_of(e["hookup"]))
            if flare not in units or not units[flare].sprite:
                raise ValueError(f"{model.rel}: flare unit {flare} is not defined with a sprite")
            pos = e["loc"].position
            if any(is_sprite(units, x) and math.dist(x["loc"].position, pos) < SAME_SPOT for _, x in model.entries(variant)):
                continue                                             # two lights on one spot, or a part another bare variant shares
            shared = [v for v in with_flare if pi in model.parts_of(v)]
            if shared:
                raise ValueError(f"{model.rel}: part {model.part_names[pi]} of bare variant {variant} is also shown by "
                                 f"{shared}, which has a flare - a flare here would double there")
            model.add(pi, e["loc"], flare)
            report["lamp flare locators added"] += 1
        report["lamp variants given flares"] += 1


def check_written(model: Model, data: bytes, units: dict[str, Unit]) -> None:
    """The patched file must parse, keep the geometry and every original locator the passes did not remove, give
    each part its own range of the locator table, and add only defined hookups."""
    new = pmg.Pmg(data, model.rel)
    if new.geometry_fingerprint() != model.pmg.geometry_fingerprint():
        raise ValueError(f"{model.rel}: geometry changed while patching")
    planned = [e for part in model.parts for e in part if not e["removed"]]
    old = Counter((e["loc"].name, e["loc"].position, e["loc"].rotation) for e in planned if not e["added"])
    kept = Counter((loc.name, loc.position, loc.rotation) for loc in new.locators)
    if old - kept:
        raise ValueError(f"{model.rel}: original locators lost while patching")
    if len(new.locators) != len(planned):
        raise ValueError(f"{model.rel}: {len(new.locators)} locators written, {len(planned)} planned")
    if [p[0] for p in new.parts] != model.part_names:
        raise ValueError(f"{model.rel}: parts changed while patching")
    spans = sorted((first, first + count) for _name, _, _, count, first in new.parts if count)
    if (sum(b - a for a, b in spans) != len(new.locators) or any(a < 0 or b > len(new.locators) for a, b in spans)
            or any(spans[i][1] > spans[i + 1][0] for i in range(len(spans) - 1))):
        raise ValueError(f"{model.rel}: part ranges overlap or do not cover the locator table: {spans}")
    if [len(part) - sum(e["removed"] for e in part) for part in model.parts] != [p[3] for p in new.parts]:
        raise ValueError(f"{model.rel}: locator counts per part differ from the plan")
    for name, part in zip(model.part_names, model.parts):
        want = Counter(e["hookup"] for e in part if not e["removed"])
        have = Counter(loc.hookup for loc in new.part_locators().get(name, []))
        if model.part_names.count(name) == 1 and want != have:
            raise ValueError(f"{model.rel}: part {name} was written with other hookups than planned")
    for part in model.parts:
        for e in part:
            if e["removed"]:
                continue
            if (e["added"] or e["hookup"] != e["loc"].hookup) and unit_of(units, e["hookup"]) is None:
                raise ValueError(f"{model.rel}: new hookup {e['hookup']} is defined by no unit")


def check_parity(models: dict[str, Model], base: Path, units: dict[str, Unit], vanilla: dict[str, Unit]) -> list[str]:
    """Every lamp variant lit in vanilla must total at least the base model's light. -> the ones that do not."""
    below = []
    for rel, m in models.items():
        b = Model(base, rel)
        for variant in b.variants:
            want = totals(lights(vanilla, b.entries(variant)))
            if not want or comparable(m, b, variant):
                continue
            have = totals(lights(units, m.entries(variant)))
            if short(have, want):
                below.append(f"{rel} [{variant}]: {show(have)} < {show(want)}")
    return below


def generate(base: Path, bf: Path, units: dict[str, Unit], vanilla: dict[str, Unit],
             report: Counter, notes: list[str]) -> dict[str, tuple[bytes, Path]]:
    """rel path -> (patched .pmg bytes, the file it was made from). `units` is the unit set the game will see
    (base, Better Flares, this mod's generated files); `vanilla` the base game's alone."""
    rels = sorted({p for d in LAMP_DIRS for p in basegame.ref_list(base, d, ".pmg")})
    basegame.ref_fetch(base, rels + [r[:-1] + "d" for r in rels])
    out: dict[str, tuple[bytes, Path]] = {}
    models: dict[str, Model] = {}
    for rel in rels:
        from_bf = (bf / rel).is_file()
        model = Model(bf if from_bf else base, rel)
        report["lamp models read"] += 1
        if from_bf:
            parity_pass(model, Model(base, rel), units, vanilla, report, notes)
        colour_pass(model, units, report, notes)
        flare_pass(model, units, report, notes)
        models[rel] = model
        if not model.changed():
            continue
        twice = doubled(model, units)
        if twice:
            raise ValueError("a flare would draw twice:\n  " + "\n  ".join(twice))
        data = model.data()
        check_written(model, data, units)
        out[rel] = (data, model.path)
        report["lamp models patched from BF's copy" if from_bf else "lamp models patched from the base game"] += 1
    below = check_parity(models, base, units, vanilla)
    if below:
        raise ValueError("lamp variants darker than the base game:\n  " + "\n  ".join(below))
    wrong = [f"{rel} part {m.part_names[pi]}: {name_of(e['hookup'])} beside light colour {sorted(letters)}"
             for rel, m in models.items() for pi, e, _match, letters in flare_mismatches(m, units)]
    wrong += [f"{rel} [{variant}] part {m.part_names[pi]}: {name_of(e['hookup'])}, the variant's lights are {sorted(letters)}"
              for rel, m in models.items() for variant, pi, e, letters in variant_mismatches(m, units)]
    if wrong:
        raise ValueError("street-lamp flares of another colour than their light:\n  " + "\n  ".join(wrong))
    return out
