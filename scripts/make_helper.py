"""Build upload-helper/: a local page that mirrors MakerWorld's upload form with copy buttons.

Usage: python make_helper.py spec1.json spec2.json [spec2.json:alt ...]
Writes upload-helper/index.html and upload-helper/files/<id>/ (copies of ONLY the files meant for upload,
so the private source photos are never served). Serve with start_helper.sh (localhost only).
"""
import json, os, re, shutil, sys, zipfile

# Raw Model Files formats accepted by the MakerWorld upload form (as shown on the page).
SUPPORTED = set("3ds amf dwg dxf f3d factory fcstd iges ipt obj ply rsdoc scad shape shapr skp sldasm sldprt slvs step stl stp studio3 zip 3mf stpz".split())
SCRIPT_ZIP = "make_holder_script.zip"

OUT = os.environ.get("MAKERWORLD_HELPER_DIR") or os.path.join(os.getcwd(), "upload-helper")   # run from the project root


def blocks(spec):
    def table(md):
        parts = md.split("\n\n"); out = []
        for p in parts:
            lines = [l for l in p.split("\n") if l.strip()]
            if lines and lines[0].startswith("|"):
                rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines if not re.match(r"^\|[-\s|]+\|$", l)]
                out.append({"table": rows})
            else: out.append({"p": p})
        return out
    b = [{"p": spec["summary"]}, {"p": spec["intro"]}] + table(spec["table"])
    b += [{"h": "Details"}, {"ul": [l[2:] for l in spec["details"].split("\n")]},
          {"h": "How the half-size feet work"},
          {"p": "A 1.5-unit bin cannot use normal 42 mm feet, because the half unit would land on a baseplate ridge. Nine 21 mm feet drop into any standard Gridfinity baseplate instead, so the holder sits on a half-cell offset. Two holders side by side take exactly three cells. A single holder leaves a half-cell strip next to it."},
          {"h": "Printing"}, {"ul": ["Layer height: 0.20 mm", "Walls: 2", "Infill: 15%", "Supports: none", "Material: PLA", "Orientation: as loaded, feet down", "Sliced for a Bambu Lab A1 with the 0.4 mm nozzle: " + spec["print_text"]]},
          {"h": "Need a different size?"}, {"p": "The parametric Python script is included in make_holder_script.zip (MakerWorld does not accept .py files directly). Change the pocket size at the top and re-run it to generate a new STL."},
          {"h": "Remix credit"},
          {"p": "Remix of {{orig_title}} ({{orig_link}}) by {{orig_author}}. What changed: " + spec["what_changed"] + " Gridfinity is by Zack Freedman."}]
    return b


def build(specs):
    os.makedirs(os.path.join(OUT, "files"), exist_ok=True); listings = []
    for path, alt in specs:
        spec = json.load(open(path))
        if alt: spec = {**spec, **spec["alt"]}
        D = spec["dir"]; out_dir = spec.get("out_dir", "makerworld"); src = os.path.join(D, out_dir)
        lid = os.path.basename(D).replace("-bottle-holder", "") + ("-no-pills" if alt else "")
        dst = os.path.join(OUT, "files", lid); os.makedirs(dst, exist_ok=True)
        for f in os.listdir(dst): os.remove(os.path.join(dst, f))
        jpgs = sorted(f for f in os.listdir(src) if f.endswith(".jpg"))
        for f in jpgs: shutil.copy(os.path.join(src, f), dst)
        with zipfile.ZipFile(os.path.join(D, SCRIPT_ZIP), "w", zipfile.ZIP_DEFLATED) as z: z.write(os.path.join(D, "make_holder.py"), "make_holder.py")
        files = [spec["threemf"], spec["stl"], SCRIPT_ZIP]
        bad = [f for f in files if f.rsplit(".", 1)[-1].lower() not in SUPPORTED]
        assert not bad, "not a supported upload format: %s" % bad
        for f in files: shutil.copy(os.path.join(D, f), dst)
        info = [{"name": f, "path": os.path.join(dst, f), "size": os.path.getsize(os.path.join(dst, f))} for f in files]
        listings.append({"id": lid, "ufiles": info, "ufolder": dst, "label": ("Walmart, pills blurred" if alt else spec["title50"].split()[1]), "title": spec["title50"], "tags": [t.strip() for t in spec["tags"].split(",")],
            "dir": D, "folder": "files/" + lid, "threemf": spec["threemf"], "stl": spec["stl"], "blocks": blocks(spec),
            "covers": [f for f in jpgs if f.startswith(("01_cover", "02_cover"))], "real": [f for f in jpgs if "_real_" in f],
            "pics": [f for f in jpgs if not ("_real_" in f or f.startswith(("01_cover", "02_cover")))]})
    html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "helper_template.html")).read()
    open(os.path.join(OUT, "index.html"), "w").write(html.replace("/*DATA*/null", json.dumps(listings)))
    print("wrote", os.path.join(OUT, "index.html"), [l["id"] for l in listings])


if __name__ == "__main__":
    build([(a.split(":")[0], a.endswith(":alt")) for a in sys.argv[1:]])
