# MakerWorld upload flow (from the user's own screenshots, Dec 2026)

The upload form is three steps. Everything below is what the page asks, in order, so the listing sheet and
image set can be prepared to match. The user clicks through the form; Claude prepares the files and text.

## Step 1: Upload
- "Do you have a Bambu Studio file (.3mf) for this model?" Yes (earns extra points) / "I have STL/CAD files or other types of 3MF".
- Bambu Studio File (Print Profile): drag a 3MF. "Only 3mf files produced by Bambu Studio are supported."
  -> Upload the file exported by Bambu Studio itself (`slice_3mf.sh` re-saves a hand-built 3MF through the Bambu Studio CLI). Needs Bambu Studio 02.09+ on macOS, older CLI crashes.
- Raw Model Files (optional). Supported formats shown on the page: 3ds, amf, dwg, dxf, f3d, factory, fcstd, iges, ipt, obj, ply, rsdoc, scad, shape, shapr, skp, sldasm, sldprt, slvs, step, stl, stp, studio3, zip, 3mf, stpz.
  - A `.py` script is NOT accepted, not even inside a `.zip` (the user tried it). Do not offer the generator script as an upload; share it elsewhere (e.g. GitHub) if wanted. A STEP file would improve cloud slicing, but these models are meshes, so only STL is offered.
  - "Check off the open source" lets people download raw models; the page says uploading the original (e.g. STEP) separately improves cloud slicing.

## Step 2: Model Information
- Radio: Original / Remix / Share. Remix = pick the original model to link.
- Raw Model Files again, with Browse / New folder.
- "Does this model include a Laser & Cut model?" Yes / No.
- Model Covers: jpg/gif/png, <= 30 MB, "Please use real print photos".
  - Web/App cover 4:3 (required)
  - App cover 3:4 (prioritized in the app, shown larger)
  - There is no 1:1 slot.
- Model Videos (new): max 30 s, mp4/mov, shown first on the detail page. Optional.
- Real life photos (0/16, REQUIRED): at least 3 photos of the printed model covering 3 views.
- Model Pictures (0/16): photos of the printed model, png/jpg/webp/gif, <= 30 MB each, 4:3 recommended. Infographics and renders go here.
- Model Name (required, 50 characters max).
- Category (required, quick search by keyword).
- Tags (0/50 tags, each up to 100 characters; pick similar tags from the dropdown).
- License (required): "Allow adaptations of your work to be shared?" Yes / Yes share-alike / Yes but derivatives only on MakerWorld /
  Yes, MakerWorld-only plus SDFL-C / No. "Allow commercial uses?" Yes / No. "Allow sharing or redistributing?" Yes / No.
  "Supported only for printing through Bambu Handy?" Yes / No. Shows "Standard Digital File License" in a dropdown.
  Screens showed No selected on each question.
- Visibility (required): Public / Private.
- Description (required): rich text editor (Boost Me AI helper). Creator center > Customization can add a header/footer to every description.
- Community Post toggle (off), Documentation (assembly guide / other files), Exclusive Model Program ("Not Eligible" for this account).
- Buttons: Previous / Save to draft / Add Print Profile.

## Step 3: Print Profile Information
Filled from the 3MF (not yet captured in screenshots).

## What this means for prepared files
- Covers: 4:3 at 2000x1500 and 3:4 at 1500x2000, real photos of the print (renders are not cover material).
- >= 3 real-life photos, different views.
- Model Pictures: 4:3 images (diagrams, renders).
- Title <= 50 characters.
- Remix: need the original model's link, author and license before publishing.

## Image file naming / order
Files are numbered in upload-form order: `01_cover_4x3`, `02_cover_3x4`, then the real photos (`03_real_*`, `04_real_*`, ...), then the model pictures (fit, specs, what-is-1.5x1.5, bottle dimensions, renders). Real photos always come before model pictures. `images.py` does this in `renumber()`; `make_helper.py` and `listing_md.py` classify files by `_real_` / `_cover_` in the name.
