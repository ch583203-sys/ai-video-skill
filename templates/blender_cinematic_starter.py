"""blender_cinematic_starter.py - dark cinematic studio, 3-point lighting, orbiting camera.

Headless usage (Blender 3.6+ / 4.x):

    blender --background --python templates/blender_cinematic_starter.py -- \
        --out /tmp/render/shot --duration 5 --fps 30 --aspect 16:9 --engine eevee

Frames are written as PNG sequence to <out>0001.png ...; assemble with ffmpeg:

    ffmpeg -framerate 30 -i /tmp/render/shot%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p shot.mp4

Replace build_subject() with your own geometry/imports (GLB/FBX via bpy.ops.import_scene.*).
Everything after "--" is parsed by this script; Blender ignores it.
"""
import argparse
import math
import sys

import bpy  # only available inside Blender
from mathutils import Vector


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="/tmp/render/shot", help="Output path prefix")
    p.add_argument("--duration", type=float, default=5.0, help="Seconds")
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--aspect", choices=["16:9", "9:16"], default="16:9")
    p.add_argument("--engine", choices=["eevee", "cycles"], default="eevee")
    p.add_argument("--samples", type=int, default=64, help="Render samples")
    p.add_argument("--radius", type=float, default=7.0, help="Camera orbit radius")
    p.add_argument("--height", type=float, default=2.2, help="Camera height")
    p.add_argument("--arc", type=float, default=70.0, help="Orbit arc in degrees (keep small = cinematic)")
    return p.parse_args(argv)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def setup_render(scene, a):
    scene.render.resolution_x, scene.render.resolution_y = (1920, 1080) if a.aspect == "16:9" else (1080, 1920)
    scene.render.resolution_percentage = 100
    scene.render.fps = a.fps
    scene.frame_start = 1
    scene.frame_end = max(1, int(a.duration * a.fps))
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = a.out
    if a.engine == "cycles":
        scene.render.engine = "CYCLES"
        scene.cycles.samples = a.samples
        scene.cycles.use_denoising = True
    else:
        # Blender 4.2+ renamed the id to BLENDER_EEVEE_NEXT
        try:
            scene.render.engine = "BLENDER_EEVEE_NEXT"
        except TypeError:
            scene.render.engine = "BLENDER_EEVEE"
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = a.samples
    # Filmic/AgX gives a cinematic highlight roll-off.
    for name in ("AgX", "Filmic"):
        try:
            scene.view_settings.view_transform = name
            break
        except TypeError:
            continue
    try:
        scene.view_settings.look = "Medium High Contrast"
    except TypeError:
        pass


def build_studio(scene):
    """Dark seamless studio: floor + curved backdrop with a near-black glossy material."""
    world = bpy.data.worlds.new("StudioWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.004, 0.005, 0.008, 1)
    bg.inputs[1].default_value = 0.4
    scene.world = world

    mat = bpy.data.materials.new("StudioFloor")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.012, 0.013, 0.016, 1)
    bsdf.inputs["Roughness"].default_value = 0.22

    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.name = "Floor"
    floor.data.materials.append(mat)
    return floor


def build_subject():
    """Placeholder hero object: a polished metallic monolith. Replace with your asset."""
    mat = bpy.data.materials.new("HeroMetal")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.75, 0.78, 0.82, 1)
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 0.18

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1.25))
    hero = bpy.context.active_object
    hero.name = "Hero"
    hero.scale = (0.9, 0.9, 2.5)
    hero.data.materials.append(mat)
    bevel = hero.modifiers.new("Bevel", "BEVEL")
    bevel.width = 0.03
    bevel.segments = 4
    bpy.ops.object.shade_smooth()
    return hero


def add_light(name, kind, loc, energy, color, size=2.0, target=None):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = color
    if kind == "AREA":
        data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    if target is not None:
        con = obj.constraints.new("TRACK_TO")
        con.target = target
        con.track_axis = "TRACK_NEGATIVE_Z"
        con.up_axis = "UP_Y"
    return obj


def three_point_lighting(target):
    key = add_light("Key", "AREA", (4.5, -4.0, 5.0), 900, (1.0, 0.93, 0.85), size=3.0, target=target)
    fill = add_light("Fill", "AREA", (-5.0, -3.0, 2.5), 180, (0.55, 0.7, 1.0), size=4.0, target=target)
    rim = add_light("Rim", "AREA", (-1.5, 5.5, 4.0), 1200, (0.6, 0.8, 1.0), size=2.0, target=target)
    return key, fill, rim


def add_volumetric_haze(scene, density=0.02):
    """Subtle volumetric fog so light beams are visible (the 'cinematic air' look)."""
    bpy.ops.mesh.primitive_cube_add(size=40, location=(0, 0, 10))
    box = bpy.context.active_object
    box.name = "Haze"
    mat = bpy.data.materials.new("HazeMat")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = density
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    box.data.materials.append(mat)
    box.display_type = "WIRE"


def orbit_camera(scene, a, target):
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 50
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = target
    cam_data.dof.aperture_fstop = 2.8
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    start_deg = -a.arc / 2.0 - 90.0
    end_deg = a.arc / 2.0 - 90.0
    for frame, deg, radius in ((scene.frame_start, start_deg, a.radius * 1.12),
                               (scene.frame_end, end_deg, a.radius * 0.92)):  # slow dolly-in
        rad = math.radians(deg)
        cam.location = Vector((math.cos(rad) * radius, math.sin(rad) * radius, a.height))
        cam.keyframe_insert("location", frame=frame)

    # Ease-in-out for a smooth, non-robotic move.
    if cam.animation_data and cam.animation_data.action:
        for fc in cam.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    return cam


def main():
    a = parse_args()
    scene = reset_scene()
    setup_render(scene, a)
    build_studio(scene)
    hero = build_subject()
    three_point_lighting(hero)
    add_volumetric_haze(scene)
    orbit_camera(scene, a, hero)
    print("Rendering %d frames to %s" % (scene.frame_end, a.out))
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
