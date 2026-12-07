#!/bin/zsh
# Re-save a hand-built 3MF as a genuine Bambu Studio export (MakerWorld only accepts
# 3MF files produced by Bambu Studio). Needs Bambu Studio >= 02.09 (older CLI crashes on macOS).
# Usage: slice_3mf.sh built.3mf out.3mf   -> prints time/filament per plate
set -e
IN="$1"; OUT="$2"; TMP=$(mktemp -d)
/Applications/BambuStudio.app/Contents/MacOS/BambuStudio --debug 2 --slice 0 --outputdir "$TMP" --export-3mf sliced.3mf "$IN" > "$TMP/log.txt" 2>&1
python3 - "$TMP" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]+"/result.json")); print(r['error_string'])
for p in r['sliced_plates']:
    print('plate',p['id'],[o['name'] for o in p['objects']],round(p['total_predication']/60),'min',round(p['filaments'][0]['total_used_g'],1),'g')
PY
cp "$TMP/sliced.3mf" "$OUT"; echo "wrote $OUT"
