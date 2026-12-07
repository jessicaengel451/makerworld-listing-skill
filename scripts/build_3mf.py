"""Build a Bambu Studio A1 project (.3mf) from one or more STLs, one plate.

Usage: python build_3mf.py OUT.3mf PART.stl [PART2.stl ...] [--by-object]
Settings (0.20 mm Standard, Bambu PLA Basic, 15% infill, 2 walls, A1) come from
template/Metadata/project_settings.config, copied from a known-good A1 project.
Parts are centred on the 256 x 256 mm bed, spaced 80 mm apart in X.
"""
import datetime, json, os, sys, uuid, zipfile
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
T = os.path.join(HERE, "template")
HDR = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
       'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
       'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
       'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n')


def build(out, stls, by_object=False, title="Print"):
    files, res, build_items, ms, inst, asm, rels = {}, [], [], [], [], [], []
    n_items = len(stls)
    for n, f in enumerate(stls, 1):
        name = os.path.splitext(os.path.basename(f))[0]
        x, y = 128 + (n - 1 - (n_items - 1) / 2) * 80, 128
        m = trimesh.load(f); v = m.vertices.copy()
        c = (m.bounds[0] + m.bounds[1]) / 2
        v[:, 0] -= c[0]; v[:, 1] -= c[1]; v[:, 2] -= m.bounds[0][2]
        pid, oid = 2 * n - 1, 2 * n
        s = HDR + ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n  <object id="%d" p:UUID="%04d0000-81cb-4c03-9d28-80fed5dfa1dc" type="model">\n   <mesh>\n    <vertices>\n' % (pid, n)
        s += ''.join('     <vertex x="%.6g" y="%.6g" z="%.6g"/>\n' % tuple(p) for p in v)
        s += '    </vertices>\n    <triangles>\n' + ''.join('     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(t) for t in m.faces)
        s += '    </triangles>\n   </mesh>\n  </object>\n </resources>\n <build/>\n</model>\n'
        files['3D/Objects/object_%d.model' % n] = s
        rels.append(' <Relationship Target="/3D/Objects/object_%d.model" Id="rel-%d" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n' % (n, n))
        res.append('  <object id="%d" p:UUID="%08d-61cb-4c03-9d28-80fed5dfa1dc" type="model">\n   <components>\n    <component p:path="/3D/Objects/object_%d.model" objectid="%d" p:UUID="%04d0000-b206-40ff-9872-83e8017abed1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>\n' % (oid, n, n, pid, n))
        build_items.append('  <item objectid="%d" p:UUID="%08d-b1ec-4553-aec9-835e5b724bb4" transform="1 0 0 0 1 0 0 0 1 %g %g 0" printable="1"/>\n' % (oid, oid, x, y))
        ms.append('''  <object id="%d">
    <metadata key="name" value="%s"/>
    <metadata key="extruder" value="1"/>
    <metadata face_count="%d"/>
    <part id="%d" subtype="normal_part">
      <metadata key="name" value="%s"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <metadata key="source_file" value="%s"/>
      <metadata key="source_object_id" value="0"/>
      <metadata key="source_volume_id" value="0"/>
      <metadata key="source_offset_x" value="0"/>
      <metadata key="source_offset_y" value="0"/>
      <metadata key="source_offset_z" value="0"/>
      <mesh_stat face_count="%d" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
  </object>
''' % (oid, name, len(m.faces), pid, name, os.path.basename(f), len(m.faces)))
        inst.append('    <model_instance>\n      <metadata key="object_id" value="%d"/>\n      <metadata key="instance_id" value="0"/>\n      <metadata key="identify_id" value="%d"/>\n    </model_instance>\n' % (oid, 100 + n))
        asm.append('   <assemble_item object_id="%d" instance_id="0" transform="1 0 0 0 1 0 0 0 1 %g 0 0" offset="0 0 0" />\n' % (oid, n * 80))
    today = datetime.date.today().isoformat()
    files['3D/3dmodel.model'] = (HDR + ' <metadata name="Application">BambuStudio-02.05.00.66</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
        ' <metadata name="CreationDate">%s</metadata>\n <metadata name="ModificationDate">%s</metadata>\n <metadata name="Title">%s</metadata>\n <resources>\n' % (today, today, title)
        + ''.join(res) + ' </resources>\n <build p:UUID="%s">\n' % uuid.uuid4() + ''.join(build_items) + ' </build>\n</model>\n')
    R = '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
    files['3D/_rels/3dmodel.model.rels'] = R + ''.join(rels) + '</Relationships>\n'
    files['_rels/.rels'] = R + ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n'
    files['[Content_Types].xml'] = open(os.path.join(T, '[Content_Types].xml')).read()
    files['Metadata/model_settings.config'] = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + ''.join(ms) + '''  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value=""/>
    <metadata key="locked" value="false"/>
    <metadata key="filament_map_mode" value="Auto For Flush"/>
    <metadata key="filament_maps" value="%s"/>
    <metadata key="filament_volume_maps" value="%s"/>
''' % (" ".join(["1"] * n_items), " ".join(["0"] * n_items)) + ''.join(inst) + '  </plate>\n  <assemble>\n' + ''.join(asm) + '  </assemble>\n</config>\n')
    cfg = json.load(open(os.path.join(T, 'Metadata/project_settings.config')))
    cfg['print_sequence'] = 'by object' if by_object else 'by layer'
    files['Metadata/project_settings.config'] = json.dumps(cfg, indent=4)
    files['Metadata/slice_info.config'] = open(os.path.join(T, 'Metadata/slice_info.config')).read()
    order = ['[Content_Types].xml', '_rels/.rels', '3D/3dmodel.model', '3D/_rels/3dmodel.model.rels']
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for k in order + sorted(k for k in files if 'Objects' in k or 'Metadata' in k):
            z.writestr(k, files[k])
    return out


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    print(build(a[0], a[1:], by_object="--by-object" in sys.argv, title=os.path.splitext(os.path.basename(a[0]))[0]))
