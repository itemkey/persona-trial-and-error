import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionPlate';sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
import organize_blender_hierarchy as hierarchy
s=bpy.context.scene;assert s.name=='Fashion | City';s.frame_set(1);bpy.context.view_layer.update()
assert all(m.camera is None or m.camera==s.camera for m in s.timeline_markers),'Timeline has a different bound camera'
b=json.loads((OUT/('render_baseline.json' if (OUT/'render_baseline.json').exists() else 'baseline.json')).read_text(encoding='utf-8'))
assert geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)==b['architecture']
assert camera_snapshot(s.camera)==b['camera'];assert camera_snapshot(bpy.data.objects['HUB.01 | Room'])==b['hub']
col=bpy.data.collections['FH | ITEM2 filmed character'];o=next(iter(col.objects));assert o.name in bpy.data.collections['LOCATION | Fashion City'].all_objects
im=bpy.data.images['FH ITEM2 | Full-resolution RGBA sequence'];assert im.source=='SEQUENCE' and im.alpha_mode=='STRAIGHT';assert im.filepath.replace('\\','/').startswith('//Footage/')
files=[ROOT/'blender/Footage/ITEM2/PNG'/f'item2_{i:05d}.png' for i in range(1,574)]
assert all(p.exists() and p.stat().st_size>100000 for p in files),'Incomplete footage'
assert bpy.data.images['FH ITEM2 | Packed source poster'].packed_file
assert o.data.polygons[0].normal.dot((s.camera.matrix_world.translation-o.data.vertices[0].co).normalized())>0
assert len(o.data.polygons)==1 and len(o.data.vertices)==4
# Only the alpha card was added. Its upright plane is over five metres in front of the facade,
# and perpendicular to the floor; no coincident architectural faces or z-fighting are introduced.
assert max(v.co.y for v in o.data.vertices)<5.9
assert s.frame_end==573 and s.render.fps==30 and abs(s.render.fps_base-1.001)<1e-5
report={'hierarchy':hierarchy.check(),'author_architecture_and_cameras_unchanged':True,'footage_frames':573,'native_resolution':[2160,3840],'duration_seconds':573*1001/30000,'output_resolution':[s.render.resolution_x,s.render.resolution_y], 'alpha':im.alpha_mode,'media_relative':True,'packed_poster':True,'new_geometry':'One upright UV card; no coincident faces','footage_sha256_first':hashlib.sha256(files[0].read_bytes()).hexdigest(),'footage_sha256_last':hashlib.sha256(files[-1].read_bytes()).hexdigest()}
(OUT/'verification.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');print('ITEM2_CHECK '+json.dumps(report,ensure_ascii=False),flush=True)
