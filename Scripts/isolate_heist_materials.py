"""Localize heist materials without changing other locations or stock assets."""
import bpy,json,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
changes={}
for name,prefix in [('LOCATION | 05 Bank','Bank'),('LOCATION | 06 Train Heist','Train'),('VEHICLE | Heist sedan','Sedan')]:
    objects=set(bpy.data.collections[name].all_objects);mapping={};groups={};images={}
    def tree_copy(tree):
        for node in tree.nodes:
            if node.type=='GROUP' and node.node_tree:
                original=node.node_tree
                if original not in groups:
                    groups[original]=original.copy();groups[original].name=prefix+' | '+original.name;tree_copy(groups[original])
                node.node_tree=groups[original]
            if node.type=='TEX_IMAGE' and node.image:
                original=node.image
                if original not in images:
                    images[original]=original.copy();images[original].name=prefix+' | '+original.name
                    if original.packed_file:images[original].pack()
                node.image=images[original]
    for obj in objects:
        if not hasattr(obj.data,'materials'):continue
        for index,original in enumerate(obj.data.materials):
            if not original:continue
            shared=any(other not in objects and hasattr(other.data,'materials') and original in other.data.materials[:] for other in bpy.data.objects)
            if not shared and original not in mapping:continue
            if original not in mapping:
                material=original.copy();material.name=prefix+' | '+original.name
                if material.use_nodes:tree_copy(material.node_tree)
                mapping[original]=material
            obj.data.materials[index]=mapping[original]
    changes[name]=[m.name for m in mapping.values()]
assert bpy.context.window.scene.name=='Fashion | City'
runpy.run_path(str(ROOT/'Scripts/organize_blender_hierarchy.py'))['check']()
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
print('HEIST_MATERIALS_LOCALIZED',json.dumps(changes,ensure_ascii=False))
