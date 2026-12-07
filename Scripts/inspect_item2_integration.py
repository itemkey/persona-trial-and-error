import bpy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/Item2Integration';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'Scripts'))
from fashion_atmosphere_state import geometry_snapshot,camera_snapshot
s=bpy.context.scene;frame=s.frame_current;s.frame_set(223);bpy.context.view_layer.update()
def val(v):
    try:return list(v)
    except:return v if isinstance(v,(str,int,float,bool)) else str(v)
def nodes(mat):
    nt=mat.node_tree
    return {'nodes':[{'name':n.name,'type':n.bl_idname,'operation':getattr(n,'operation',None),'inputs':{f'{i}:{x.name}':val(x.default_value) for i,x in enumerate(n.inputs) if hasattr(x,'default_value') and not x.is_linked},'image':n.image.name if n.type=='TEX_IMAGE' and n.image else None} for n in nt.nodes],'links':[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in nt.links]}
o=bpy.data.objects.get('FH ITEM2 | Filmed character — right foreground');fog=bpy.data.objects['CITY3 | Bounded atmospheric medium']
report={'scene':s.name,'frame_before':frame,'camera_name':s.camera.name,'camera':camera_snapshot(s.camera),'hub':camera_snapshot(bpy.data.objects['HUB.01 | Room']), 'architecture':geometry_snapshot(bpy.data.collections['CITY3 | Urban blockout'].all_objects),'plate':geometry_snapshot([o]),'plate_material':nodes(o.active_material),'fog':geometry_snapshot([fog]),'fog_dimensions':list(fog.dimensions),'fog_material':nodes(fog.active_material),'lights':[{'name':l.name,'type':l.data.type,'position':list(l.location),'rotation':list(l.rotation_euler),'power':l.data.energy,'volume_factor':l.data.volume_factor,'diffuse_factor':l.data.diffuse_factor} for l in bpy.data.collections['LOCATION | Fashion City'].all_objects if l.type=='LIGHT' and not l.hide_render], 'world':nodes(s.world)}
(OUT/'inspection.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
print('CURRENT',s.name,s.camera.name,'frame',frame,'plate',o.name,'material',o.active_material.name,flush=True)
print('FOG_GRAPH',json.dumps(report['fog_material'],ensure_ascii=False),flush=True)
print('PLATE_GRAPH',json.dumps(report['plate_material'],ensure_ascii=False),flush=True)
print('LIGHT_LINKING_API',hasattr(o,'light_linking'),flush=True)
