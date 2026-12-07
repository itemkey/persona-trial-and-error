"""Remove visible coplanar wall overlaps while retaining editable input boxes."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from persona_paths import require_master,MASTER,organize_master
import bpy
require_master();s=bpy.context.scene
if s.get('casino013_walls_joined'):raise SystemExit(0)
previous=[]
def activate(l,inside=False):
    previous.append((l,l.exclude));own=l.name=='D09 | Physical arrival vestibule 013';sub=[activate(c,inside or own) for c in l.children];l.exclude=not(inside or own or any(sub));return inside or own or any(sub)
activate(bpy.context.view_layer.layer_collection)
group=bpy.data.collections['D09 | Physical arrival vestibule 013'];walls=[o for o in group.objects if o.name.startswith('Casino013 vestibule ')]
assert len(walls)==6
joined=walls[0].copy();joined.data=walls[0].data.copy();group.objects.link(joined);joined.name='Casino013 vestibule walls joined'
bpy.ops.object.select_all(action='DESELECT');joined.select_set(True);bpy.context.view_layer.objects.active=joined
for o in walls[1:]:
    mod=joined.modifiers.new('Physical union '+o.name,'BOOLEAN');mod.operation='UNION';mod.solver='EXACT';mod.object=o;bpy.ops.object.modifier_apply(modifier=mod.name)
for o in walls:o.hide_render=True;o['source_only']=True
s['casino013_walls_joined']=True
for l,exclude in reversed(previous):l.exclude=exclude
organize_master();bpy.ops.wm.save_as_mainfile(filepath=str(MASTER),check_existing=False);print('CASINO013_WALLS_JOINED')
