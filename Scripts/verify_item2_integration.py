
import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/Item2Integration';sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
import organize_blender_hierarchy as hierarchy
s=bpy.context.scene;assert s.name=='Fashion | City';assert s.frame_current==223;b=json.loads((OUT/'inspection.json').read_text(encoding='utf-8'));bpy.context.view_layer.update()
assert geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)==b['architecture']
assert camera_snapshot(s.camera)==b['camera'];assert camera_snapshot(bpy.data.objects['HUB.01 | Room'])==b['hub']
actor=bpy.data.objects['FH ITEM2 | Filmed character — right foreground'];assert geometry_snapshot([actor])==b['plate']
fog=bpy.data.objects['CITY3 | Bounded atmospheric medium'];ctrl=bpy.data.objects['CITY3 | Fog control — move and scale'];fs=geometry_snapshot([fog])[fog.name];prev=b['fog'][fog.name]
assert fs['matrix_world']==prev['matrix_world'] and fs['geometry']==prev['geometry'];assert fog.parent==ctrl
gn=fog.active_material.node_tree.nodes['FOG CONTROLS'];assert gn.inputs['Общая плотность ×'].default_value==1
for name in ['Базовая плотность','Дальняя плотность','Туман у земли','Ближняя дымка']:assert gn.inputs[name].default_value>0
assert bpy.data.node_groups['CITY3 | Fog — artist controls'].nodes['Physical scattering — no emission'].inputs['Emission Strength'].default_value==0
# Parent and shader coordinates use the same editable control; validate G and S, then restore.
old=ctrl.matrix_world.copy();fm=fog.matrix_world.copy();dims=fog.dimensions.copy();point=Vector((12,30,2))
ctrl.location.z=5;bpy.context.view_layer.update();assert abs(fog.matrix_world.translation.z-fm.translation.z-5)<1e-5
assert (ctrl.matrix_world.inverted()@(point+Vector((0,0,5)))-point).length<1e-5
ctrl.location.z=0;ctrl.scale=(2,2,2);bpy.context.view_layer.update();assert (fog.dimensions-dims*2).length<1e-3
assert (ctrl.matrix_world.inverted()@(point*2)-point).length<1e-5
ctrl.matrix_world=old;bpy.context.view_layer.update();assert (fog.matrix_world.translation-fm.translation).length<1e-5
shadow=bpy.data.objects['FH ITEM2 | Soft silhouette contact on wall'];vs=[shadow.matrix_world@v.co for v in shadow.data.vertices]
assert all(abs(v.y-5.98)<1e-5 for v in vs) and min(v.x for v in vs)>.6 and max(v.z for v in vs)<95
assert shadow.data.polygons[0].normal.y<-.99
assert len(shadow.data.polygons)==1 and len(set(tuple(v) for v in vs))==4
assert abs(6-vs[0].y-.02)<1e-5,'Wall clearance must be 2cm'
for o in bpy.data.collections['FH | ITEM2 filmed character'].all_objects:
    if o.type!='MESH':continue
    for slot in o.material_slots:
        if not slot.material or not slot.material.use_nodes:continue
        for n in slot.material.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image and n.image.source=='SEQUENCE':
                assert n.image_user.frame_duration==573 and n.image_user.frame_start==1 and n.image_user.use_auto_refresh
report={'architecture_camera_and_plate_geometry_unchanged':True,'fog_geometry_unchanged':True,'fog_move_and_scale_checked':True,'shadow_clearance_m':.02,'source_sequence_preserved':True,'frame':223,'resolution':[s.render.resolution_x,s.render.resolution_y],'hierarchy':hierarchy.check()}
(OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print('ITEM2_INTEGRATION_CHECK '+json.dumps(report,ensure_ascii=False),flush=True)
if '--finish' in sys.argv:
    for v in shadow.data.vertices:
        if v.co.z<.03:v.co.z=-.1
    text=bpy.data.texts['READ ME | City fog and filmed character'];text.clear();text.write((ROOT/'Docs/FASHION_FOG_CONTROLS.md').read_text(encoding='utf-8'));text.use_module=False
    s.render.filepath='//../Artifacts/Item2Integration/persona_item2_integrated.png'
    bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
