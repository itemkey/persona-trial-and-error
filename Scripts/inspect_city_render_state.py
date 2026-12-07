import bpy
from mathutils import Vector
s=bpy.data.scenes['Fashion | City'];bpy.context.window.scene=s;bpy.context.view_layer.update()
for u,v in [(.8,.6),(.65,.5),(.95,.5),(.35,.5),(.4,.12)]:
    direction=(s.camera.matrix_world.to_3x3()@Vector(((u-.5)*1.8,(v-.5)*1.8*9/16,-1))).normalized()
    hit,loc,normal,index,ob,matrix=s.ray_cast(bpy.context.evaluated_depsgraph_get(),s.camera.matrix_world.translation,direction)
    print('PIXEL_SURFACE',u,v,ob.name if ob else None,list(loc),[m.name if m else None for m in ob.data.materials] if ob else None)
print('COMPOSITOR',s.compositing_node_group.name,s.render.use_compositing,'DITHER',s.render.dither_intensity)
for o in s.objects:
    if o.type=='MESH' and o.visible_get() and not o.hide_render:
        bounds=[o.matrix_world@Vector(c) for c in o.bound_box]
        if max(v.z for v in bounds)<3:print('LOW_OBJECT',o.name,'Z',min(v.z for v in bounds),max(v.z for v in bounds),'XY',min(v.x for v in bounds),max(v.x for v in bounds),min(v.y for v in bounds),max(v.y for v in bounds))
        mats=[m.name if m else None for m in o.data.materials]
        if any(not m or not m.startswith('CITY3 |') for m in mats):print('OTHER_MAT',o.name,mats)
print('GROUND_NODES',[(n.name,n.type) for n in bpy.data.materials['CITY3 | Dark quiet ground'].node_tree.nodes])
for n in s.compositing_node_group.nodes:print('COMPOSITING_NODE',n.name,n.type)
for p in s.render.bl_rna.properties:
    if 'compositor' in p.identifier or 'dither' in p.identifier:print('RENDER',p.identifier,getattr(s.render,p.identifier))
