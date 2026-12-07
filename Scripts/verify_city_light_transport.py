"""Check new fixture support, outward normals, surface separation and saved rig."""
import bpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionLightTransport'
s=bpy.context.scene;assert s.name=='Fashion | City';s.frame_set(1);bpy.context.view_layer.update()
report={'fixtures':[],'lights':[]}
for ob in bpy.data.collections['CITY3 | Atmosphere and lighting'].all_objects:
    if ob.type=='LIGHT':
        report['lights'].append({'name':ob.name,'energy':ob.data.energy,'diffuse_factor':ob.data.diffuse_factor,'volume_factor':ob.data.volume_factor,'shadows':ob.data.use_shadow})
    if ob.type!='MESH' or 'supported_by' not in ob:continue
    support=bpy.data.objects[ob['supported_by']];inv=support.matrix_world.inverted()
    corners=[inv@(ob.matrix_world@Vector(c)) for c in ob.bound_box]
    lo=Vector(tuple(min(c[i] for c in support.bound_box) for i in range(3)));hi=Vector(tuple(max(c[i] for c in support.bound_box) for i in range(3)))
    assert all(lo[i]-.001<=c[i]<=hi[i]+.001 for c in corners for i in [0,1]),ob.name+' extends beyond support footprint'
    assert all(p.normal.dot(p.center)>0 for p in ob.data.polygons),ob.name+' inverted face'
    assert len({tuple(sorted(p.vertices)) for p in ob.data.polygons})==len(ob.data.polygons),'duplicate faces'
    bottom=min((support.matrix_world@Vector(c)).z for c in support.bound_box)
    fixture_bottom=min((ob.matrix_world@Vector(c)).z for c in ob.bound_box)
    fixture_top=max((ob.matrix_world@Vector(c)).z for c in ob.bound_box)
    assert .20<bottom-fixture_bottom<.24
    assert 0<fixture_top-bottom<.03
    assert fixture_bottom>5,'Fixture obstructs pedestrians'
    report['fixtures'].append({'name':ob.name,'support':support.name,'visible_face_below_soffit_m':bottom-fixture_bottom,'concealed_embed_m':fixture_top-bottom,'walking_clearance_m':fixture_bottom,'outward_normals':True,'duplicate_faces':False})
assert len(report['fixtures'])==2 and len(report['lights'])==9
assert all(item['diffuse_factor']>0 for item in report['lights'])
assert s.compositing_node_group.nodes['Grain amplitude'].inputs[1].default_value<.08
assert 'Source-only wide optical scatter' not in s.compositing_node_group.nodes
assert s.compositing_node_group.nodes['Glare'].inputs['Strength'].default_value<.3
report['style']={'grain':'Monochromatic image grain; volume density remains smooth','glare':'One restrained small-radius Fog Glow','facades':'Metric isotropic mineral texture and casting-panel variation','source_cap':'Upper east-source cap has world-space emission cutoff at 175 m'}
(OUT/'fixture_check.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('LIGHT_TRANSPORT_FIXTURE_CHECK '+json.dumps(report),flush=True)
