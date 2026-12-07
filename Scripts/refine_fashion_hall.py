"""Local first-frame corrections; never rebuild existing sets or original assets."""

import sys as _persona_sys
from pathlib import Path as _PersonaPath
_persona_sys.path.insert(0,str(_PersonaPath(__file__).resolve().parent))
from persona_paths import MASTER as PERSONA_MASTER
from pathlib import Path
import sys
import bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Scripts'))
from author_fashion_hall import animate_angel, material, box
import organize_blender_hierarchy as hierarchy

s=bpy.data.scenes['Fashion | Hall'];bpy.context.window.scene=s
assert not s.get('fashion_first_refinement'), 'Already refined; apply targeted edits instead.'
# Repair copied bind transforms, keeping source geometry and bone setup intact.
for col in [bpy.data.collections['ANGEL']]+[bpy.data.collections['FH Angel '+chr(65+i)] for i in range(7)]:
    for obj in col.all_objects:
        src=bpy.data.objects.get(obj.get('asset_source',''))
        if src and obj.parent:
            obj.matrix_parent_inverse=src.matrix_parent_inverse.copy()
            obj.matrix_basis=src.matrix_basis.copy()
for i in range(7):
    prefix='FH Angel '+chr(65+i)
    root=bpy.data.objects[prefix+' | Path']
    args=(tuple(root['route_start']),tuple(root['route_direction']),root['speed_m_s'],root['cycle_frames'],root['phase_frames'])
    animate_angel(bpy.data.collections[prefix],bpy.data.objects[prefix+' | Rig'],i,*args)

for obj in s.objects:
    if obj.type=='LIGHT':
        if 'softbox' in obj.name:
            obj.data.energy*=.10
            obj.data.use_shadow=obj.name.endswith(' 0')
        elif 'Ceiling' in obj.name:obj.data.energy=1500
        elif 'foreground' in obj.name:obj.data.energy=2800
s.eevee.shadow_pool_size='1024'
bpy.data.materials['FH | Quiet wet stone'].node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.38
bpy.data.materials['FH | Foreground monolith'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.095,.105,.12,1)
dim=bpy.data.materials['FH | Window light']
dim.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.28
slit=material('FH | White light slits',(.78,.82,.9),1)
p=slit.node_tree.nodes['Principled BSDF']
p.inputs['Emission Color'].default_value=(.84,.92,1,1);p.inputs['Emission Strength'].default_value=3.5
arch=bpy.data.collections['FH | Архитектура']
for obj in list(arch.objects):
    if 'West light' in obj.name:
        for k,(offset,width) in enumerate([(-4.1,.7),(1.3,1.6),(4.7,.45)]):
            box(obj.name.replace(' light',' slit')+' '+str(k),(-24.7,obj.location.y+offset,obj.location.z),(.08,width,obj.dimensions.z-.3),slit,arch)
    elif 'North light' in obj.name:
        for k,(offset,width) in enumerate([(-2.8,.55),(1.1,1.1)]):
            box(obj.name.replace(' light',' slit')+' '+str(k),(obj.location.x+offset,66.7,obj.location.z),(width,.08,obj.dimensions.z-.3),slit,arch)
# Keep the atmosphere muted, with continuous depth separation.
s.view_settings.look='AgX - Medium High Contrast'
s.frame_set(1)
s['fashion_first_refinement']=True
hierarchy.organize()
for vl in bpy.data.scenes[hierarchy.SCENE].view_layers:
    vl.layer_collection.children[hierarchy.PROJECT].children['02 | Персонажи'].children['ANGEL'].exclude=True
text=bpy.data.texts.get('Fashion | Authoring source.py')
text.clear();text.write((ROOT/'Scripts/author_fashion_hall.py').read_text(encoding='utf-8'))
t=bpy.data.texts.new('Fashion | First-frame corrections.py');t.write(Path(__file__).read_text(encoding='utf-8'));t.use_module=False
hierarchy.check()
bpy.ops.wm.save_as_mainfile(filepath=str(PERSONA_MASTER))
print('FASHION_REFINEMENT_OK',flush=True)
