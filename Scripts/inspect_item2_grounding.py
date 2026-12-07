import bpy, json, sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'Artifacts/Item2Grounding'; OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
s=bpy.context.scene; s.frame_set(518); bpy.context.view_layer.update()
col=bpy.data.collections['FH | ITEM2 filmed character']
def obj(o):
    return {'name':o.name,'type':o.type,'matrix':[list(r) for r in o.matrix_world], 'bounds': [list(o.matrix_world@Vector(v)) for v in o.bound_box], 'hidden':[o.hide_render,o.hide_viewport,o.hide_get()], 'shadow':o.visible_shadow,'materials':[x.material.name if x.material else None for x in o.material_slots], 'vertices':[list(o.matrix_world@v.co) for v in o.data.vertices] if o.type=='MESH' and len(o.data.vertices)<20 else None}
def graph(m):
    def val(v):
        try:return list(v)
        except:return v if isinstance(v,(str,int,float,bool)) else str(v)
    return {'nodes':[{'name':n.name,'type':n.bl_idname,'inputs':{x.name:val(x.default_value) for x in n.inputs if hasattr(x,'default_value') and not x.is_linked}} for n in m.node_tree.nodes],'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]}
objects=[obj(o) for o in col.all_objects]
city=bpy.data.collections['LOCATION | Fashion City']
floors=[obj(o) for o in city.all_objects if o.type=='MESH' and any(t in o.name.lower() for t in ['ground','asphalt','forecourt','foreground','wall'])]
lights=[{'name':o.name,'pos':list(o.matrix_world.translation),'type':o.data.type,'direction':list(o.matrix_world.to_quaternion()@Vector((0,0,-1))),'energy':o.data.energy,'shadow':o.data.use_shadow,'size':getattr(o.data,'size',0)} for o in city.all_objects if o.type=='LIGHT' and not o.hide_render]
actor=bpy.data.objects['FH ITEM2 | Filmed character — right foreground']
r={'frame':s.frame_current,'camera_name':s.camera.name,'camera':camera_snapshot(s.camera),'hub':camera_snapshot(bpy.data.objects['HUB.01 | Room']),'architecture':geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects),'objects':objects,'floors':floors,'lights':lights,'actor_material':graph(actor.active_material),'eevee':{p.identifier:str(getattr(s.eevee,p.identifier)) for p in s.eevee.bl_rna.properties if not p.is_readonly},'plate':geometry_snapshot([actor])}
(OUT/'before.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
print('CAMERA',r['camera_name'],r['camera'],flush=True)
print('OBJECTS',json.dumps(objects,ensure_ascii=False),flush=True)
print('FLOORS',json.dumps(floors,ensure_ascii=False),flush=True)
print('LIGHTS',json.dumps(lights,ensure_ascii=False),flush=True)
s.render.filepath=str(OUT/'before_518.png');bpy.ops.render.render(write_still=True)
