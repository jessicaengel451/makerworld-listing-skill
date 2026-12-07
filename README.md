# makerworld-listing

A Claude Code skill (plus plain Python scripts) that prepares a complete [MakerWorld](https://makerworld.com) listing for a 3D print:

- builds and slices a Bambu Studio `.3mf` (MakerWorld only accepts Bambu Studio exports)
- generates correctly sized listing images (4:3 and 3:4 covers, 4:3 pictures), numbered in upload-form order
- redacts identifying text on real photos (blur boxes, EXIF stripped)
- Blender renders and a Gridfinity 1.5x1.5 holder generator (`assets/make_holder_template.py`)
- writes the listing text in form order and builds a local copy/paste/drag mirror of the upload form

Nothing is uploaded for you; you click through the real form.

## Example
`docs/example.html` is a static example of the helper page (what it looks like and how to use it). Download the repo and open it in a browser, or serve the `docs/` folder. Placeholder tiles stand in for real photos.

## Use as a Claude Code skill
Copy this folder to `~/.claude/skills/makerworld-listing/`. See `SKILL.md` for the workflow and `references/upload-form.md` for the form rules.

## Requirements
Python 3 with `manifold3d numpy trimesh pillow matplotlib`; Blender 3.3+ for renders; Bambu Studio 02.09+ (macOS paths assumed) for slicing.

The files under `scripts/template/` are default A1 profile settings exported from Bambu Studio. MIT licensed (see `LICENSE`).
