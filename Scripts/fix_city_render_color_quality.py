"""Local render-only correction; run with Blender in background, then -- --verify-render."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'Scripts'))
from fashion_atmosphere_state import geometry_snapshot, camera_snapshot

OUT = ROOT / 'Artifacts' / 'CityRenderColorQuality'
OUT.mkdir(parents=True, exist_ok=True)
MASTER = PERSONA_MASTER
s = bpy.context.scene
assert s.name == 'Fashion | City'
actor = bpy.data.objects['FH ITEM2 | Filmed character — right foreground']
shadow = bpy.data.objects['FH ITEM2 | Shadow — editable silhouette']
g = s.compositing_node_group
actor_tex = [n for n in actor.active_material.node_tree.nodes if n.type == 'TEX_IMAGE']

def snapshot():
    return {
        'frame': s.frame_current,
        'geometry': geometry_snapshot(s.objects),
        'cameras': {o.name: camera_snapshot(o) for o in bpy.data.objects if o.type == 'CAMERA'},
        'active_camera': s.camera.name,
        'actor_source': [(n.name, n.image.name, n.image.filepath, n.image.source,
                          n.image_user.frame_start, n.image_user.frame_offset,
                          n.image_user.frame_duration) for n in actor_tex],
        'shadow_material': shadow.active_material.name,
        'shadow_visibility': [shadow.visible_shadow, actor.visible_shadow],
        'engine': s.render.engine,
    }

if '--verify-render' in sys.argv:
    before = json.loads((OUT / 'protected_state.json').read_text(encoding='utf-8'))
    assert json.loads(json.dumps(snapshot())) == before, 'Protected scene data changed'
    assert (s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage) == (3840, 2160, 100)
    assert g.nodes['Hue/Saturation/Value'].inputs['Saturation'].default_value == 1.0
    assert all(n.interpolation == 'Cubic' for n in actor_tex)
    assert s.eevee.shadow_pool_size == '1536'
    assert bpy.data.images['FH ITEM2 | Full-resolution RGBA sequence'].size[:] == (2160, 3840)
    print('CHECK: geometry, transforms, all cameras, frame, source timing and shadow preserved', flush=True)
    t = time.perf_counter()
    bpy.ops.render.render()
    elapsed = time.perf_counter() - t
    image_path = OUT / 'persona_color_quality_4k.png'
    bpy.data.images['Render Result'].save_render(str(image_path), scene=s)
    report = {'resolution': [3840, 2160], 'frame': s.frame_current,
              'cold_render_seconds': elapsed, 'output': str(image_path),
              'protected_state_unchanged': True, 'saturation': 1.0,
              'grain_multiplication_range': [0.99, 1.01], 'footage_interpolation': 'Cubic'}
    (OUT / 'verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('RESULT', json.dumps(report), flush=True)
else:
    backup = OUT / 'persona_01_before_color_quality.blend'
    assert not backup.exists(), 'Do not overwrite the original backup'
    shutil.copy2(MASTER, backup)
    (OUT / 'protected_state.json').write_text(json.dumps(snapshot(), ensure_ascii=False), encoding='utf-8')
    (OUT / 'previous_settings.json').write_text(json.dumps({
        'resolution': [s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage],
        'saturation': g.nodes['Hue/Saturation/Value'].inputs['Saturation'].default_value,
        'grain': [g.nodes['Grain amplitude'].inputs[i].default_value for i in (1, 2)],
        'interpolation': {n.name: n.interpolation for n in actor_tex},
    }, indent=2), encoding='utf-8')
    # Preserve the rendered viewport's scene colors, retaining existing bloom.
    g.nodes['Hue/Saturation/Value'].inputs['Saturation'].default_value = 1.0
    grain = g.nodes['Grain amplitude']
    assert grain.operation == 'MULTIPLY_ADD'
    grain.inputs[1].default_value = 0.02
    grain.inputs[2].default_value = 0.99
    for node in actor_tex:
        node.interpolation = 'Cubic'
    s.render.resolution_x = 3840
    s.render.resolution_y = 2160
    s.render.resolution_percentage = 100
    s.eevee.shadow_pool_size = '1536'  # 4K needs more shadow tiles than Full HD.
    bpy.ops.wm.save_as_mainfile(filepath=str(MASTER))
    print('SAVED: native color, lighter grain, cubic footage filtering, 4K output', flush=True)
