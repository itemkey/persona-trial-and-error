import bpy,json
from mathutils import Vector
from pathlib import Path
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;s.frame_set(1);bpy.context.view_layer.update()
r={}
for ob in bpy.data.collections['CITY3 | City Lighters'].all_objects:
    if ob.type!='MESH':continue
    r[ob.name]={'location':list(ob.location),'rotation':list(ob.rotation_euler),'scale':list(ob.scale),'materials':[m.name if m else None for m in ob.data.materials],'faces':[]}
    for p in ob.data.polygons:
        m=ob.data.materials[p.material_index]
        if m and ('source' in m.name or 'opening' in m.name or m.name=='lighter'):
            r[ob.name]['faces'].append({'index':p.index,'mat':m.name,'vertices':[list(ob.matrix_world@ob.data.vertices[i].co) for i in p.vertices],'normal':list(ob.matrix_world.to_3x3().inverted().transposed()@p.normal)})
print(json.dumps(r),flush=True)
Path('E:/github/persona-trial-and-error/Artifacts/FashionHazeBloom/apertures.json').write_text(json.dumps(r,indent=2))
