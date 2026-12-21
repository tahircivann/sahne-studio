"""Run in Blender 4.3 to generate a two-part assembly in four mesh formats."""
from pathlib import Path
import sys
import bpy

dest = Path(sys.argv[sys.argv.index("--")+1]).resolve()
dest.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
for name,center,size in [("Taban",(0,0,.125),(3,2,.25)),("Pim",(.5,0,.75),(.25,.25,1))]:
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    bpy.context.object.name=name
    bpy.context.object.scale=size
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=str(dest/"montaj.glb"),export_format='GLB')
bpy.ops.export_scene.gltf(filepath=str(dest/"montaj.gltf"),export_format='GLTF_SEPARATE')
bpy.ops.export_scene.fbx(filepath=str(dest/"montaj.fbx"),bake_anim=False)
bpy.ops.wm.stl_export(filepath=str(dest/"montaj.stl"))
