import bpy,json,sys
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Artifacts/FashionLightTransport';OUT.mkdir(exist_ok=True,parents=True)
s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update();cam=s.camera
report={'camera':{'matrix':[list(r) for r in cam.matrix_world]},'lights':[],'faces':[]}
for o in bpy.data.collections['CITY3 | Atmosphere and lighting'].all_objects:
    if o.type=='LIGHT':
        d=o.data;report['lights'].append({'name':o.name,'pos':list(o.location),'dir':list(o.matrix_world.to_3x3()@Vector((0,0,-1))),'energy':d.energy,'volume':d.volume_factor,'diffuse':d.diffuse_factor,'specular':d.specular_factor,'shadow':d.use_shadow,'size':getattr(d,'size',None),'size_y':getattr(d,'size_y',None),'cutoff':d.cutoff_distance,'custom':d.use_custom_distance})
for o in bpy.data.collections['CITY3 | City Lighters'].all_objects:
    for p in o.data.polygons:
        if o.data.materials[p.material_index].name!='CITY3 | Cold white city source':continue
        vs=[o.matrix_world@o.data.vertices[i].co for i in p.vertices];center=sum(vs,Vector())/len(vs)
        n=(o.matrix_world.to_3x3().inverted().transposed()@p.normal).normalized()
        report['faces'].append({'object':o.name,'face':p.index,'normal':list(n),'center':list(center),'screen':list(world_to_camera_view(s,cam,center)), 'bounds':[[min(v[i] for v in vs),max(v[i] for v in vs)] for i in range(3)],'area':sum((vs[i]-vs[0]).cross(vs[i+1]-vs[0]).length/2 for i in range(1,len(vs)-1))})
(OUT/'light_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report['lights'],indent=2),flush=True)
print('COMPOSITOR_NODE_PROBE')
for typ in ['ShaderNodeTexNoise','ShaderNodeMath','ShaderNodeMixRGB','ShaderNodeTexWhiteNoise','CompositorNodeImage']:
    try:
        n=s.compositing_node_group.nodes.new(typ);print(typ,[(i.name,str(i.default_value)) for i in n.inputs if hasattr(i,'default_value')]);s.compositing_node_group.nodes.remove(n)
    except Exception as e:print(str(e))
dg=bpy.context.evaluated_depsgraph_get()
print('LIGHT_OCCLUSION')
for o in bpy.data.collections['CITY3 | Atmosphere and lighting'].all_objects:
    if o.type!='LIGHT' or o.data.type!='AREA':continue
    axes=o.matrix_world.to_3x3();n=axes@Vector((0,0,-1))
    for u,v in [(0,0),(-.4,0),(.4,0),(0,-.4),(0,.4)]:
        pos=o.location+axes@Vector((u*o.data.size,v*o.data.size_y,0))
        hit,loc,norm,face,obj,mat=s.ray_cast(dg,pos,n,distance=500)
        print(o.name,u,v,'first outward hit',obj.name if hit else None,round((loc-pos).length,2) if hit else None)
print('CAMERA_SURFACES')
fr=cam.data.view_frame(scene=s);bl=min(fr,key=lambda v:v.x+v.y);br=max(fr,key=lambda v:v.x-v.y);tl=min(fr,key=lambda v:v.x-v.y)
for u in [.1,.16,.22,.28,.4,.47,.52,.56]:
    for v in [.25,.4,.6,.8]:
        p=bl+(br-bl)*u+(tl-bl)*v;dire=(cam.matrix_world.to_3x3()@p).normalized()
        hit,loc,norm,face,obj,mat=s.ray_cast(dg,cam.matrix_world.translation,dire,distance=700)
        print(u,v,obj.name if hit else None,tuple(round(a,2) for a in loc) if hit else None)
