import bpy,json
from pathlib import Path
r={}
p=bpy.data.lightprobes.new('TEMP API probe','PLANE')
r['plane']={x.identifier:{'value':str(getattr(p,x.identifier)), 'help':x.description} for x in p.bl_rna.properties}
bpy.data.lightprobes.remove(p)
s=bpy.context.scene
r['fast_gi']={p.identifier:p.description for p in s.eevee.bl_rna.properties if 'gi_' in p.identifier}
m=bpy.data.materials['CITY3 | Dark quiet ground']
r['ground']=[{'name':n.name,'type':n.type,'values':[(i.name,str(i.default_value)) for i in n.inputs if hasattr(i,'default_value') and not i.is_linked]} for n in m.node_tree.nodes]
r['groundlinks']=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]
(Path(__file__).resolve().parents[1]/'Artifacts/Item2Grounding/api.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
print('API_OK')
