"""Read-only coplanar surface audit. Run manually through Blender with --disable-autoexec.

Example: blender -b blender/persona_01.blend --disable-autoexec --python
Scripts/audit_blender_surfaces.py -- --output Artifacts/BlenderSurfaceCleanup/audit.json
Candidates need review: hidden internal joins and intentional solid intersections are
not automatically defects. This script never changes geometry or saves the blend.
"""
import argparse
import collections
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def area(poly):
    return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))*.5


def intersection(subject, clip):
    if area(clip)<0: clip=list(reversed(clip))
    for a,b in zip(clip,clip[1:]+clip[:1]):
        old=subject; subject=[]
        if not old: break
        def side(p): return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
        p=old[-1]; dp=side(p)
        for q in old:
            dq=side(q)
            if (dp>=0)!=(dq>=0):
                t=dp/(dp-dq);subject.append((p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])))
            if dq>=0:subject.append(q)
            p,dp=q,dq
    return subject


def audit(scene, evaluated=True, distance=.00015):
    bpy.context.window.scene=scene
    bpy.context.view_layer.update()
    dep=bpy.context.evaluated_depsgraph_get()
    groups=collections.defaultdict(list); face_count=0
    for obj in scene.objects:
        if obj.type not in ('MESH','FONT','CURVE') or obj.hide_render or not obj.visible_get(): continue
        e=obj.evaluated_get(dep) if evaluated else obj
        temporary=evaluated or obj.type!='MESH'
        mesh=e.to_mesh() if temporary else obj.data
        if mesh is None:continue
        matrix=e.matrix_world; normal_matrix=matrix.to_3x3().inverted().transposed()
        coords=[matrix@v.co for v in mesh.vertices]
        for f in mesh.polygons:
            n=(normal_matrix@f.normal).normalized()
            if n.length<.9:continue
            axis=max(range(3),key=lambda i:abs(n[i])); sign=1 if n[axis]>0 else -1
            canonical=n*sign
            verts=[coords[i] for i in f.vertices]
            d=canonical.dot(verts[0])
            if max(abs(canonical.dot(v)-d) for v in verts)>distance:continue
            axes=[i for i in range(3) if i!=axis]
            p=[(v[axes[0]],v[axes[1]]) for v in verts]
            if abs(area(p))<1e-9:continue
            material=mesh.materials[f.material_index].name if f.material_index<len(mesh.materials) and mesh.materials[f.material_index] else ''
            key=tuple(round(x,3) for x in canonical)
            groups[key].append((d, min(v[0] for v in p), max(v[0] for v in p), min(v[1] for v in p), max(v[1] for v in p),p,obj.name,f.index,sign,material,tuple(canonical)))
            face_count+=1
        if temporary:e.to_mesh_clear()
    findings=[]; opposed=0
    for normal,faces in groups.items():
        faces.sort(key=lambda f:f[0])
        for i,a in enumerate(faces):
            for b in faces[i+1:]:
                if b[0]-a[0]>distance:break
                if a[2]<=b[1]+1e-7 or b[2]<=a[1]+1e-7 or a[4]<=b[3]+1e-7 or b[4]<=a[3]+1e-7:continue
                if Vector(a[10]).dot(Vector(b[10]))<.999999:continue
                overlap=intersection(a[5],b[5]); size=abs(area(overlap)) if overlap else 0
                if size<1e-7:continue
                if a[8]!=b[8]:
                    opposed+=1;continue
                axis=max(range(3),key=lambda j:abs(normal[j])); axes=[j for j in range(3) if j!=axis]
                center=[0.,0.,0.];center[axes[0]]=sum(p[0] for p in overlap)/len(overlap);center[axes[1]]=sum(p[1] for p in overlap)/len(overlap)
                center[axis]=(a[0]-sum(a[10][j]*center[j] for j in axes))/a[10][axis]
                findings.append({'a':a[6],'face_a':a[7],'material_a':a[9],'b':b[6],'face_b':b[7],'material_b':b[9],'area':round(size/abs(normal[axis]),7),'distance':round(abs(a[0]-b[0]),7),'normal':[round(v*a[8],5) for v in a[10]],'point':[round(v,5) for v in center]})
    return {'scene':scene.name,'evaluated':evaluated,'faces':face_count,'opposed_contacts':opposed,'candidates':findings}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',required=True);p.add_argument('--base',action='store_true');p.add_argument('--scene',action='append')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    names=args.scene or [s.name for s in bpy.data.scenes if s.name[:2] in ('01','02','03','04') and ' | ' in s.name]
    reports=[]
    for name in names:
        report=audit(bpy.data.scenes[name],not args.base);reports.append(report)
        count=collections.Counter(tuple(sorted((f['a'],f['b']))) for f in report['candidates'])
        print(json.dumps({'scene':name,'faces':report['faces'],'candidates':len(report['candidates']),'pairs':count.most_common(30)},ensure_ascii=False),flush=True)
    path=Path(args.output);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(reports,ensure_ascii=False,indent=2),encoding='utf-8')
