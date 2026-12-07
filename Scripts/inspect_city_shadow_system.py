import bpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];s=bpy.context.scene;s.frame_set(518);bpy.context.view_layer.update()
def props(x,words):
    return {p.identifier:str(getattr(x,p.identifier)) for p in x.bl_rna.properties if any(k in p.identifier.lower() for k in words)}
report={'lights':[], 'materials':{},'probes':[], 'world':[]}
for o in s.objects:
    if o.type=='LIGHT':
        report['lights'].append({'name':o.name,'visible':o.visible_get(),'render':not o.hide_render,'collections':[c.name for c in o.users_collection],'matrix':[list(r) for r in o.matrix_world],'data':props(o.data,['shadow','factor','energy','size','cutoff','distance','spread'])})
    if o.type=='LIGHT_PROBE':report['probes'].append({'name':o.name,'type':o.data.type,'visible':o.visible_get(),'data':props(o.data,['influence','clip','resolution','distance'])})
for name in ['FH ITEM2 | Integrated filmed wardrobe','CITY3 | Dark quiet ground']:
    m=bpy.data.materials[name];report['materials'][name]={'settings':props(m,['shadow','surface','blend','refraction','transparen','backface']),'nodes':[(n.name,n.type) for n in m.node_tree.nodes],'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]}
for n in s.world.node_tree.nodes:
    report['world'].append({'name':n.name,'type':n.type,'inputs':[(i.name,str(i.default_value)) for i in n.inputs if hasattr(i,'default_value')]})
o=bpy.data.objects['FH ITEM2 | Filmed character — right foreground'];report['actor_flags']=props(o,['visible','shadow']);report['actor_animation']=str(o.animation_data)
report['probe_rna']=[(p.identifier,p.description) for p in bpy.types.LightProbe.bl_rna.properties]
(ROOT/'Artifacts/Item2Grounding/shadow_system.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('SHADOW_SYSTEM_INSPECTED')
