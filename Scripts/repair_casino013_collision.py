"""Physical cards must answer a simple interaction trace with their triangles."""
import unreal as u,json
from pathlib import Path
rows=[]
for name in ['SM_Card_%02d'%i for i in range(52)]+['SM_Card_Back']:
    mesh=u.load_asset('/Game/Persona/Casino/Meshes/'+name)
    if not mesh:raise RuntimeError('Missing physical card '+name)
    body=mesh.get_editor_property('body_setup');before=body.get_editor_property('collision_trace_flag');changed=before!=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    if changed:body.set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    if changed and not u.EditorAssetLibrary.save_loaded_asset(mesh,False):raise RuntimeError('Cannot save card collision '+name)
    rows.append({'mesh':name,'changed':changed,'complex_for_simple_interaction':True})
Path(__file__).resolve().parents[1].joinpath('Artifacts/Overhaul013/card_collision.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('CASINO013_CARD_COLLISION_OK',sum(r['changed'] for r in rows))
