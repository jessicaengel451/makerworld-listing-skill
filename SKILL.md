---
name: makerworld-listing
description: Prepare a complete MakerWorld (Bambu Lab) listing for a 3D print - sliced Bambu Studio 3MF, correctly sized 4:3 / 3:4 listing images, redacted real photos, Blender renders, listing text, and a local copy/paste "mirror" page of the upload form (with Show-in-Finder buttons for the files). Use this whenever the user wants to add, post, publish or list a model on MakerWorld (they may type "makerworld", "mzkerworld", "bambu makerworld" or "upload my print"), make a remix of an existing MakerWorld model, prep cover/model pictures with the right aspect ratios, write a MakerWorld description or tags, or make a Gridfinity holder for an object and list it. Also use it for any 3D-print listing that has photos of labelled items (medication bottles, packaging) that need identifying info blurred first.
---

# MakerWorld listing workflow

This skill captures a workflow worked out with the user over a long session (two Gridfinity 1.5x1.5 pill-bottle holders: Rinvoq and Walmart). The user does the actual clicking and uploading on makerworld.com; Claude prepares every file and every piece of text so each form box is a copy/paste or drag.

Read `references/upload-form.md` first. It lists every field of the three-step upload form and its constraints (image ratios, 50-character title, 3 real photos, supported file formats, Bambu-Studio-only 3MF). Most listing mistakes come from those rules, so the scripts enforce them.

## Ground rules (the user cares about these)

- **Privacy first.** Photos of medication or other labelled items: leave the product/medication name readable, but blur the NDC number, strength, barcodes, pharmacy/patient text and any fine print. Keep the unredacted originals in `_private_source_photos/` and never copy them into any folder that is uploaded or served. Re-saving through PIL strips EXIF (location, device).
- **Colors.** Saturated lime green was "obnoxious". Use the muted teal accent in `images.py` (`ACCENT`, `DARK`) and a calm holder color in Blender.
- **Real photos before model pictures.** Files are numbered in upload-form order: `01_cover_4x3`, `02_cover_3x4`, `03_real_*`..., then model pictures (fit, specs, explainer, dimensions, renders). `images.py` does this in `renumber()`.
- **Sizes.** Covers: 4:3 (2000x1500, required) and 3:4 (1500x2000). There is no 1:1 slot. Other pictures 4:3. Title <= 50 characters (the listing script asserts it). At least 3 real-life photos of the print, different views.
- **Remixes.** If the model is based on someone's model, the form has a Remix radio that needs the original's link. Ask the user for the link, author and license; don't invent them. Leave visible placeholders until they supply them.
- **Never upload or publish anything yourself.** Uploading, accepting terms, and choosing license/visibility are the user's actions in the browser. You can prepare, explain, and fill in text for them to paste.
- **Raw files must be a supported format.** `.py` generator scripts are rejected by the upload form, even inside a `.zip` (the user tried both). Upload only the STL and the Bambu 3MF; keep `make_holder.py` out of the upload set (publish it on GitHub if the user wants to share it). `make_helper.py` asserts every upload file is on the supported list (stl, 3mf, step, ...).

## Workflow

Work in a project folder per listing (e.g. `<name>-holder/`) and run scripts from the folder that will contain `upload-helper/`. Scripts live next to this file in `scripts/`. A Python venv with `manifold3d numpy trimesh pillow matplotlib` is needed for geometry/images; create one in the scratchpad if none exists. Blender (3.3+, `/Applications/Blender.app`) and Bambu Studio >= 02.09 (`/Applications/BambuStudio.app`) are used for renders and slicing.

1. **Understand the object and the listing set.** Ask how many listings (one per object is the user's preference), which photos exist, whether it is a remix, and what to redact. Measure the object with the user (calipers) if the model depends on it.
2. **Model.** For Gridfinity holders copy `assets/make_holder_template.py` into the project as `make_holder.py`, edit the `HOLDERS` entry (shape `square`/`round`, pocket size rounded up from the measured object) and run it to get the STL. Geometry: 1.5x1.5 = 62.5 x 62.5 x 30.1 mm, nine 21 mm half-pitch feet so it sits on any half-cell offset, 20 mm pocket + 3.75 mm lip. For other objects write the CAD in the same manifold3d/trimesh style. If the user's printer is PETG press-fit, see the `press-fit-tolerances-petg` memory.
3. **Bambu 3MF.** MakerWorld only accepts 3MF files produced by Bambu Studio. `python scripts/build_3mf.py out.3mf part.stl` builds an A1 project from `scripts/template/` (0.20 mm, PLA, 15% infill, 2 walls), then `scripts/slice_3mf.sh built.3mf final.3mf` re-saves it through the Bambu Studio CLI and prints print time and grams (use these in `print_text`).
4. **Photos.** Put source photos in `_private_source_photos/`. In the spec, each `photos` entry has `src`, `out`, optional `rotate`, `crop`, and `redact` boxes (pixel boxes, pixelate + blur). Zoom into the result with a pixel ruler to check no ID text survives and the product name does. Optional pill/contents blur goes in an `alt` block (second listing set).
5. **Renders (optional).** `blender -b --factory-startup -P scripts/render_holder.py -- <stl> <walmart|rinvoq|none> <out.png> <samples> <w> <h> [hero|empty|front|side]`. The stand-in bottle has no real label; a `front`/`side` orthographic pair feeds the dimension-arrow picture. Add or adapt a bottle kind in `render_holder.py` for new objects.
6. **Spec.** Write `listing_spec.json` (see `assets/example_listing_spec.json`): `dir`, `stl`, `threemf`, `title`, `title50`, `subtitle`, `cover_stats`, `shape`, `pocket`, `bottle`, `fit_rows`, `specs`, `photos`, `cover_photo`, `explainer_photo`, `underside_photo`, `bottle_dims`, `renders`, `summary`, `tags`, `intro`, `table`, `details`, `what_changed`, `print_text`, `photos_note`, and optional `alt`.
7. **Generate.** From the project root:
   - `python scripts/images.py <spec> [--alt]` -> `makerworld/` (or `alt.out_dir`): covers, real photos, fit/specs/"what does 1.5x1.5 mean" pictures, optional dimensions picture, renders; wipes old jpgs first, then renumbers.
   - `python scripts/listing_md.py <spec> [--alt]` -> `listing.md` in the order of the form (title, category, tags, license, description, files, images).
   - `python scripts/make_helper.py a/listing_spec.json b/listing_spec.json b/listing_spec.json:alt` -> `upload-helper/index.html` and copies of only the upload files under `upload-helper/files/<id>/`.
   - `bash scripts/start_helper.sh` serves it on `http://localhost:8765/` (127.0.0.1 only; `/api/reveal` opens Finder and is restricted to `upload-helper/files`).
8. **Review with the user.** Look at every generated image yourself first (cover crops, text overflow, blur boxes). Then tell the user the Remix fields they still need to fill, and point them to the helper page: each text field has a Copy button, and every file or image group has a Show in Finder button that opens Finder with those files selected, so the user drags them from Finder into the form; the two-digit prefix in each file name is the order to add them. They click through the actual form.

## The helper page

A dark local page mirroring the form: tabs per listing, Remix details inputs (original link/author/license), Step 1 files with Show in Finder, covers, real photos, model pictures (each group has a "Show these N in Finder, selected" button), name/category/tags/license, and the description with "Copy with formatting" (rich text) and plain-text copy, plus per-section done checkboxes saved in localStorage.

Images are NOT copied or dragged out of the browser: that was tried first and did not work for the user (browser clipboard/drag-out of images is unreliable and MakerWorld's upload slots expect real files). The working flow is Finder: reveal the files selected, drag from Finder into the upload box, ordered by the number in the file name. If the browser pane shows a stale page, reload with `?v=N`.

## Gotchas learned

- Older Bambu Studio CLI crashes on macOS; use 02.09+.
- Pixel-box blur can clip the product name: zoom to check after every box change.
- Title longer than 50 characters is rejected by the form; `title50` is what gets pasted.
- Don't claim a 1:1 cover slot exists.
- Step 3 (print profile) is filled from the 3MF and has not been documented from screenshots; ask the user for a screenshot if something needs to be set there.
- Nothing here publishes; if the user asks you to click the form for them, remember that accepting terms/submitting needs their explicit go-ahead.
