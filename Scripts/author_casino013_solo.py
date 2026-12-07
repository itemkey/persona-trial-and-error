"""An independent, editable seated NPC opponent beside the card dealer."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER,organize_master
import bpy
from mathutils import Matrix
require_master();s=bpy.context.scene
if not s.get('casino013_solo_source'):
    c=bpy.data.collections.new('D09 | Solo card opponent 013');bpy.data.collections['LOCATION | 03 Casino'].children.link(c)
    src=bpy.data.objects['Heist Occupant Rig'];rig=src.copy();rig.data=src.data.copy();c.objects.link(rig);rig.name='Casino013 solo opponent rig';rig.animation_data_clear();rig.animation_data_create();rig.animation_data.action=bpy.data.actions['Heist Seated'].copy();rig.animation_data.action.name='Casino013 solo opponent seated';rig.location=(-1.9,2.85,0);rig.rotation_euler=(0,0,0);rig['casino_dynamic']=True
    for child in src.children:
        o=child.copy();o.data=child.data.copy();c.objects.link(o);o.parent=rig;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4);o['casino_dynamic']=True
        for m in o.modifiers:
            if m.type=='ARMATURE':m.object=rig
    library=bpy.data.collections['CASINO | Gameplay resources 013'];g=bpy.data.collections.new('Casino solo chair');library.children.link(g);g['casino_resource']='NPCChair';g['export_origin']=[0,0,0]
    src=bpy.data.objects['Cards editable chair 0'];o=src.copy();o.data=src.data.copy();g.objects.link(o);o.name='Casino013 solo chair source';o.location=(0,0,.535);o.rotation_euler.z=math.pi;o.hide_render=False
    rig['unreal_relative']=[140,-135,0];s['casino013_solo_source']=True;organize_master();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False)
print('CASINO013_SOLO_SOURCE_OK')
