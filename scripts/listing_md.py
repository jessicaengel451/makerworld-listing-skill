"""Write makerworld/listing.md, laid out in the order of MakerWorld's upload form.

Usage: python listing_md.py spec.json [--alt]
Spec keys used: dir, out_dir (alt), title50, summary, tags, intro, table, details, what_changed,
print_text, stl, threemf, photos_note, alt_note.
"""
import json, os, sys

spec = json.load(open(sys.argv[1])); alt = "--alt" in sys.argv
if alt: spec = {**spec, **spec["alt"]}
D = spec["dir"]; out_dir = spec.get("out_dir", "makerworld"); O = os.path.join(D, out_dir)
jpgs = sorted(f for f in os.listdir(O) if f.endswith(".jpg"))
real = [f for f in jpgs if "_real_" in f]
pics = [f for f in jpgs if not "_real_" in f and not f.startswith(("01_cover", "02_cover"))]
title = spec["title50"]
assert len(title) <= 50, "MakerWorld model names are limited to 50 characters"
bl = lambda items: "\n".join("  - `%s`" % i for i in items)
s = f"""# MakerWorld upload sheet: {title}

Follows the upload form step by step. Image folder: `{out_dir}/`.

## Step 1: Upload

- "Do you have a Bambu Studio file (.3mf)?": **Yes** (earns extra points)
- Bambu Studio File (Print Profile): `{spec['threemf']}` (a genuine Bambu Studio export, already sliced, which the form requires)
- Raw Model Files (optional): `{spec['stl']}` and `make_holder_script.zip` (the form does not accept `.py`, but `.zip` is supported). Tick "open source" if you want people to be able to download them.
  - Supported formats: 3ds, amf, dwg, dxf, f3d, factory, fcstd, iges, ipt, obj, ply, rsdoc, scad, shape, shapr, skp, sldasm, sldprt, slvs, step, stl, stp, studio3, zip, 3mf, stpz

## Step 2: Model Information

- Original / Remix / Share: **Remix** (pick the original model; see "Remix credit" below)
- Does this model include a Laser & Cut model?: **No**
- Web/App cover 4:3 (required): `01_cover_4x3.jpg`
- App cover 3:4: `02_cover_3x4.jpg`
- Model Videos: none
- Real life photos (required, 3 or more, covering 3 views, up to 16):
{bl(real)}
- Model Pictures (up to 16, 4:3 recommended), in this order:
{bl(pics)}

### Model Name (50 characters max, this is {len(title)})

{title}

### Category

Search "Organizers" (Household > Organizers).

### Tags

{spec['tags']}

### License

Your choice. Because this is a remix, it has to be compatible with the original's license, so pick the same or stricter options for "Allow adaptations", "commercial uses" and "sharing or redistributing". The form defaults to No on all three. "Supported only for Bambu Handy": No.

### Visibility

Public (or Private while you check it).

### Description (paste into the editor)

{spec['summary']}

{spec['intro']}

{spec['table']}

**Details**

{spec['details']}

**How the half-size feet work**

A 1.5-unit bin cannot use normal 42 mm feet, because the half unit would land on a baseplate ridge. Nine 21 mm feet drop into any standard Gridfinity baseplate instead, so the holder sits on a half-cell offset. Two holders side by side take exactly three cells. A single holder leaves a half-cell strip next to it.

**Printing**

- Layer height: 0.20 mm
- Walls: 2
- Infill: 15%
- Supports: none
- Material: PLA
- Orientation: as loaded, feet down
- Sliced for a Bambu Lab A1 with the 0.4 mm nozzle: {spec['print_text']}

**Need a different size?**

The parametric Python script is included in `make_holder_script.zip` (the upload form does not accept `.py` files directly). Change the pocket size at the top and re-run it to generate a new STL.

**Remix credit**

Remix of ORIGINAL TITLE (LINK TO ORIGINAL MODEL HERE) by ORIGINAL AUTHOR. What changed: {spec['what_changed']} Gridfinity is by Zack Freedman.

- Community Post: off. Documentation: skip.
- Exclusive Model Program: your account showed "Not Eligible", so nothing to do.

## Step 3: Print Profile Information

Filled in from the 3MF. Check the plate shows one holder and the A1 / 0.20 mm Standard / PLA settings.

## Remix credit (fill in before publishing)

- Original model link: LINK TO ORIGINAL MODEL HERE
- Original author: ORIGINAL AUTHOR
- Original license (must allow remixes): ORIGINAL LICENSE

## Photos and privacy

{spec.get('photos_note', '')}
- Do not upload anything from `_private_source_photos/`. Those are the original photos with labels unredacted.
- Photos in `{out_dir}/` have location metadata removed.
{spec.get('alt_note', '')}
"""
open(os.path.join(O, "listing.md"), "w").write(s); print("wrote", os.path.join(O, "listing.md"), "(%d chars)" % len(s))
