import bpy, sys, math
from mathutils import Vector
out, eye, at, lens, engine = sys.argv[sys.argv.index("--")+1:]
s=bpy.context.scene
v=lambda t: Vector(map(float,t.split(",")))
cam=bpy.data.cameras.new("look"); cam.lens=float(lens); cam.clip_end=500
o=bpy.data.objects.new("look",cam); s.collection.objects.link(o)
o.location=v(eye); o.rotation_euler=(v(at)-v(eye)).to_track_quat("-Z","Y").to_euler()
s.camera=o
s.render.resolution_x,s.render.resolution_y=1600,800
s.render.filepath=out; s.render.image_settings.file_format="PNG"
if engine=="clay":
    s.render.engine="BLENDER_WORKBENCH"
    d=s.display.shading; d.light="STUDIO"; d.color_type="SINGLE"; d.single_color=(.62,.62,.64); d.show_cavity=True; d.cavity_type="BOTH"; d.show_shadows=True
else:
    s.render.engine="CYCLES"; s.cycles.samples=48; s.cycles.use_denoising=True
    p=bpy.context.preferences.addons["cycles"].preferences
    for k in ("OPTIX","CUDA","HIP"):
        try: p.compute_device_type=k
        except TypeError: continue
        p.get_devices()
        if any(d.type==k for d in p.devices):
            for d in p.devices: d.use=d.type==k
            s.cycles.device="GPU"; print("GPU",k); break
bpy.ops.render.render(write_still=True)
