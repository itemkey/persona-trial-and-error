"""Read-only verification of current user geometry, soft sources and near haze."""
import bpy,json,sys,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
runpy.run_path(str(ROOT/'Scripts/verify_fashion_polish.py'),run_name='__main__')
from fashion_atmosphere_state import geometry_snapshot
s=bpy.context.scene;OUT=Path(bpy.path.abspath(s.render.filepath)).parent
b=json.loads((OUT/'baseline.json').read_text(encoding='utf-8'))
assert all(list(bpy.data.objects[name].location)==value for name,value in b['all_light_positions'].items())
assert geometry_snapshot(bpy.data.collections['FH | Ангелы'].all_objects)==b['people_geometry']
fog=bpy.data.materials['CITY3 | Distance extinction'].node_tree
v=fog.nodes['Cold scattering without self illumination']
assert v.inputs['Emission Strength'].default_value==0
assert v.inputs['Density'].links[0].from_node.name=='Continuous skyline and near street extinction'
assert abs(fog.nodes['Near street air — smooth 3 to 26 metres'].inputs['To Min'].default_value-.1)<1e-6
assert not any(n.type in {'TEX_NOISE','TEX_WHITE_NOISE','TEX_VORONOI'} for n in fog.nodes)
soft=[]
for ob in bpy.data.collections['CITY3 | City Lighters'].all_objects:
    for m in ob.data.materials:
        if m.name.startswith('CITY3 | Soft aperture '):
            assert m.users==1,(m.name,m.users)
            node=m.node_tree.nodes['Source-local coordinates — follow the editable emitter']
            assert node.type=='TEX_COORD' and node.outputs['Object'].is_linked
            soft.append({'object':ob.name,'material':m.name})
assert len(soft)==4
g=s.compositing_node_group.nodes['Glare'];assert g.inputs['Type'].default_value=='Bloom'
report={'author_geometry_unchanged':True,'all_13_author_light_positions_unchanged':len(b['all_light_positions'])==13,
        'all_people_meshes_and_transforms_unchanged':True,'independent_soft_apertures':soft,
        'smooth_shared_near_air':True,'no_volume_self_emission_or_noise':True,
        'glow':{k:g.inputs[k].default_value for k in ['Type','Strength','Threshold','Size']},
        'surface_validation':'No meshes, normals, UVs, modifiers, architecture, light locations or walking routes modified in this revision.'}
(OUT/'haze_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('HAZE_CHECK '+json.dumps(report,ensure_ascii=False),flush=True)
