"""Finish observed surface defects; --check audits the reopened master without saving."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy, bmesh, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'Artifacts/FashionCity'
sys.path.insert(0, str(ROOT / 'Scripts'))
import organize_blender_hierarchy as hierarchy
from audit_blender_surfaces import audit

s = bpy.data.scenes['Fashion | City']
if '--check' not in sys.argv:
    # End the side walls at the inside faces of the end walls: a closed perimeter
    # with opposed contact faces, rather than overlapping visible corner caps.
    for side in ['West', 'East']:
        obj = bpy.data.objects['CITY | District retaining wall ' + side]
        obj.location.y = 165.5
        obj.dimensions.y = 353
    # Move the complete screen clear of the adjacent facade spine.
    for name in ['CITY | Public display housing', 'CITY | Recessed screen glass', 'CITY | Public message']:
        bpy.data.objects[name].location.x = -20.7
    # The obsolete display has a diffuse phosphor surface. Remove the observed
    # triangular specular highlight that obscured the scanlines below the text.
    screen = bpy.data.materials['CITY | Analogue public screen']
    bs = screen.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value = 1
    bs.inputs['Metallic'].default_value = 0
    bs.inputs['Specular IOR Level'].default_value = 0
    bs.inputs['Base Color'].default_value = (.025, .025, .025, 1)
    mod = next(n for n in screen.node_tree.nodes if n.type == 'MATH' and n.operation == 'MULTIPLY_ADD')
    mod.inputs[1].default_value = .035
    mod.inputs[2].default_value = .3
    s['surface_finish'] = 'Screen clear of facade; perimeter corner caps abut without overlap.'
    note = bpy.data.texts.get('Fashion | City guide')
    if note:
        note.write('\nМонолитные здания 265–490 м; верх растворяется в высотном тумане.\n')
    s.frame_set(1)
    hierarchy.check()
    bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
    print('CITY_SURFACE_FIX_SAVED', flush=True)
else:
    result = {'hierarchy': hierarchy.check()}
    bpy.context.window.scene = s
    s.frame_set(1)
    bpy.context.view_layer.update()
    volume = bpy.data.objects['FH | Atmospheric volume']
    volume.hide_render = True
    findings = audit(s, evaluated=True, distance=.0003)
    volume.hide_render = False
    (OUT / 'surfaces.json').write_text(json.dumps(findings, ensure_ascii=False, indent=2), encoding='utf-8')
    visible = [f for f in findings['candidates'] if not (f['normal'][2] < -.99 and f['point'][2] <= .001)]
    result['surface_candidates'] = len(findings['candidates'])
    result['visible_surface_defects'] = visible
    result['hidden_foundation_contacts'] = [
        {'objects': [f['a'], f['b']], 'point': f['point'], 'reason': 'Downward foundation faces buried below the continuous plaza surface.'}
        for f in findings['candidates'] if f not in visible
    ]
    result['modified_mesh_topology_errors'] = []
    for name in ['CITY | District retaining wall West', 'CITY | District retaining wall East', 'CITY | Public display housing', 'CITY | Recessed screen glass']:
        obj = bpy.data.objects[name]
        ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = ev.to_mesh()
        bm = bmesh.new(); bm.from_mesh(mesh)
        if any(not e.is_manifold for e in bm.edges) or bm.calc_volume(signed=True) <= 0:
            result['modified_mesh_topology_errors'].append(name)
        bm.free(); ev.to_mesh_clear()
    (OUT / 'final_surface_check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    previous = json.loads((OUT / 'verification.json').read_text(encoding='utf-8'))
    previous.update(result)
    previous['surface_pairs'] = list({(f['a'], f['b']) for f in findings['candidates']})
    (OUT / 'verification.json').write_text(json.dumps(previous, ensure_ascii=False, indent=2), encoding='utf-8')
    print('CITY_FINAL_SURFACES ' + json.dumps(result, ensure_ascii=False), flush=True)
    assert not visible and not result['modified_mesh_topology_errors']
