import bpy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
b=json.loads((ROOT/'Artifacts/FashionPlate/baseline.json').read_text(encoding='utf-8'));bpy.context.scene.frame_set(1);bpy.context.view_layer.update();a=geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects)
diff={k:{f:{'before':b['architecture'].get(k,{}).get(f),'after':v} for f,v in row.items() if v!=b['architecture'].get(k,{}).get(f)} for k,row in a.items() if row!=b['architecture'].get(k)}
print(json.dumps(diff,ensure_ascii=False),flush=True)
print('CAMERA',bpy.context.scene.camera.name,json.dumps(camera_snapshot(bpy.context.scene.camera)),flush=True)
print('HUB',json.dumps(camera_snapshot(bpy.data.objects['HUB.01 | Room'])),flush=True)
print('SCENE',bpy.context.scene.frame_end,bpy.context.scene.render.fps,bpy.context.scene.render.fps_base,flush=True)
print('PLATE',[list(v.co) for v in bpy.data.objects['FH ITEM2 | Filmed character — right foreground'].data.vertices],flush=True)
if '--adopt-current' in sys.argv:
    expected={'CITY3 | A High link to B','CITY3 | A Lower occupied link to B','CITY3 | A Lower link back wall','Cube.023'}
    assert set(diff)==expected,'Additional master edits need review'
    (ROOT/'Artifacts/FashionPlate/concurrent_master_changes.json').write_text(json.dumps(diff,indent=2,ensure_ascii=False),encoding='utf-8')
    b['architecture']=a
    (ROOT/'Artifacts/FashionPlate/render_baseline.json').write_text(json.dumps(b,indent=2,ensure_ascii=False),encoding='utf-8')
