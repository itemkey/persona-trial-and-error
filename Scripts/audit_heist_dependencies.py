"""Read-only check of editable heist data shared outside each location."""
import bpy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
result={}
for name in ['LOCATION | 05 Bank','LOCATION | 06 Train Heist','VEHICLE | Heist sedan','HEIST | Occupant poses']:
    root=bpy.data.collections.get(name)
    if not root:continue
    objects=set(root.all_objects);shared={}
    for obj in objects:
        blocks=[]
        if obj.data:blocks.append(obj.data)
        if hasattr(obj.data,'materials'):blocks.extend(m for m in obj.data.materials if m)
        if obj.animation_data and obj.animation_data.action:blocks.append(obj.animation_data.action)
        for block in blocks:
            users=[other.name for other in bpy.data.objects if other not in objects and (other.data==block or (hasattr(other.data,'materials') and block in other.data.materials[:]) or (other.animation_data and other.animation_data.action==block))]
            if users:shared[block.name]=users
    result[name]=shared
out=ROOT/'.work/HeistQA/dependencies.json';out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print('HEIST_DEPENDENCIES',json.dumps({n:list(v) for n,v in result.items()},ensure_ascii=False))
