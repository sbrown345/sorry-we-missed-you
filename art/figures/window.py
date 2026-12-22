import bpy, sys, math
from mathutils import Vector, Quaternion, Euler
out=sys.argv[sys.argv.index("--")+1]
def setup():
    w=bpy.context.window_manager.windows[0]
    print("WIN", w.width, w.height)
    for a in w.screen.areas:
        if a.type=="VIEW_3D":
            sp=a.spaces[0]; r=sp.region_3d
            sp.shading.type="SOLID"; sp.shading.show_cavity=True; sp.shading.cavity_type="BOTH"; sp.shading.color_type="RANDOM"; sp.shading.show_shadows=True
            sp.overlay.show_relationship_lines=False; sp.overlay.show_extras=False; sp.overlay.show_outline_selected=False
            sp.clip_end=500; sp.lens=35
            r.view_perspective="PERSP"; eye,at=Vector((26,-17,9)),Vector((40,1,1.5))
            r.view_rotation=(at-eye).to_track_quat("-Z","Y"); r.view_location=at; r.view_distance=(at-eye).length
    return None
def shoot():
    w=bpy.context.window_manager.windows[0]
    with bpy.context.temp_override(window=w):
        bpy.ops.screen.screenshot(filepath=out)
    bpy.ops.wm.quit_blender()
    return None
bpy.context.preferences.view.show_splash=False
bpy.app.timers.register(setup, first_interval=1.5)
bpy.app.timers.register(shoot, first_interval=5)
