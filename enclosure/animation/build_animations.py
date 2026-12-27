#!/usr/bin/env python3
"""
LUNACADE Realistic Blender Product Animations Builder & Renderer.
Builds /workspace/gamepad-project/enclosure/animation/lunacade_animated.blend
from a copy of the current enclosure scene (100% 3D-printed click-detent hinge,
clean 3-game LunaOS screens) with:
  - Realistic matte 3D-printed PETG layer-line shader, glossy IPS screens,
    24-trace Kapton FFC shader, and seamless studio cyclorama + 5-light rig.
  - Dynamic flexing 24-pin FFC ribbon driven live by HingePivot rotation.
  - 3 editable Blender Scenes for clean 16:9 (1920x1080) video production:
      1. Shot01_Clamshell_Hinge    (120 frames @ 24fps = 5.0s)
      2. Shot02_Exploded_Assembly  (144 frames @ 24fps = 6.0s)
      3. Shot03_Hero_Turntable     (120 frames @ 24fps = 5.0s)
"""
import os
import sys
import math
import struct
import argparse
import bpy
import bmesh
from mathutils import Vector, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_BLEND = os.path.join(SCRIPT_DIR, "lunacade_base.blend")
ANIM_BLEND = os.path.join(SCRIPT_DIR, "lunacade_animated.blend")
FRAMES_DIR = os.path.join(SCRIPT_DIR, "frames")
STILLS_DIR = os.path.join(SCRIPT_DIR, "stills")
TEX_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "textures"))

MM = 0.001

def strip_png_metadata(path):
    if not os.path.exists(path):
        return
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return
    out = bytearray(data[:8])
    pos = 8
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos:pos + 12 + length]
        pos += 12 + length
        if ctype in (b"tEXt", b"iTXt", b"zTXt"):
            continue
        out.extend(chunk)
    with open(path, "wb") as f:
        f.write(out)

def upgrade_materials():
    """Upgrade materials for photorealistic 3D-printed product photography."""

    def add_fdm_petg_detail(mat_name, base_color, rough_min=0.38, rough_max=0.50,
                            metallic=0.03, coat=0.05, bump_strength=0.050, layer_scale=5200.0):
        mat = bpy.data.materials.get(mat_name)
        if not mat:
            return
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
            bsdf.inputs["Coat Roughness"].default_value = 0.14
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.48

        tex_coord = nt.nodes.new("ShaderNodeTexCoord")

        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "Z"
        wave.wave_profile = "SIN"
        wave.inputs["Scale"].default_value = layer_scale
        wave.inputs["Distortion"].default_value = 0.35
        wave.inputs["Detail"].default_value = 1.5
        wave.inputs["Detail Scale"].default_value = 1.0

        noise_fine = nt.nodes.new("ShaderNodeTexNoise")
        noise_fine.inputs["Scale"].default_value = 650.0
        noise_fine.inputs["Detail"].default_value = 2.0
        noise_fine.inputs["Roughness"].default_value = 0.62

        noise_rough = nt.nodes.new("ShaderNodeTexNoise")
        noise_rough.inputs["Scale"].default_value = 140.0
        noise_rough.inputs["Detail"].default_value = 2.0
        noise_rough.inputs["Roughness"].default_value = 0.55

        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.inputs["From Min"].default_value = 0.25
        map_r.inputs["From Max"].default_value = 0.75
        map_r.inputs["To Min"].default_value = rough_min
        map_r.inputs["To Max"].default_value = rough_max

        mix_bump = nt.nodes.new("ShaderNodeMix")
        mix_bump.data_type = "FLOAT"
        mix_bump.inputs["Factor"].default_value = 0.30

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.00018

        nt.links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])
        nt.links.new(tex_coord.outputs["Object"], noise_fine.inputs["Vector"])
        nt.links.new(tex_coord.outputs["Object"], noise_rough.inputs["Vector"])
        nt.links.new(noise_rough.outputs["Fac"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

        nt.links.new(wave.outputs["Fac"], mix_bump.inputs["A"])
        nt.links.new(noise_fine.outputs["Fac"], mix_bump.inputs["B"])
        nt.links.new(mix_bump.outputs["Result"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    add_fdm_petg_detail("ShellNavy", (0.015, 0.025, 0.068), rough_min=0.38, rough_max=0.49,
                        metallic=0.03, coat=0.05, bump_strength=0.052, layer_scale=5200.0)
    add_fdm_petg_detail("ShellNavyDark", (0.009, 0.014, 0.042), rough_min=0.42, rough_max=0.52,
                        metallic=0.03, coat=0.04, bump_strength=0.055, layer_scale=5200.0)
    add_fdm_petg_detail("ShoulderSlate", (0.038, 0.050, 0.098), rough_min=0.34, rough_max=0.44,
                        metallic=0.08, coat=0.07, bump_strength=0.045, layer_scale=5200.0)
    add_fdm_petg_detail("ButtonCharcoal", (0.022, 0.027, 0.042), rough_min=0.28, rough_max=0.36,
                        metallic=0.04, coat=0.14, bump_strength=0.030, layer_scale=6000.0)
    add_fdm_petg_detail("RubberStick", (0.018, 0.020, 0.025), rough_min=0.66, rough_max=0.78,
                        metallic=0.0, coat=0.0, bump_strength=0.045, layer_scale=1200.0)

    bezel = bpy.data.materials.get("BezelBlack")
    if bezel:
        bsdf = bezel.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (0.009, 0.011, 0.018, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.14
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.70
                bsdf.inputs["Coat Roughness"].default_value = 0.05

    for mname, fname, emit in [
        ("ScreenTop", "screen_top_game.png", 1.35),
        ("ScreenBottom", "screen_bottom_os.png", 1.25),
    ]:
        mat = bpy.data.materials.get(mname)
        if not mat:
            continue
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
        if tex:
            img_path = os.path.join(TEX_DIR, fname)
            if os.path.exists(img_path):
                img = bpy.data.images.load(img_path, check_existing=True)
                img.pack()
                tex.image = img
        if bsdf:
            bsdf.inputs["Roughness"].default_value = 0.18
            if "Specular IOR Level" in bsdf.inputs:
                bsdf.inputs["Specular IOR Level"].default_value = 0.14
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.08
                bsdf.inputs["Coat Roughness"].default_value = 0.10
            bsdf.inputs["Emission Strength"].default_value = emit

    lid_decal = bpy.data.materials.get("LidDecal")
    if lid_decal and lid_decal.use_nodes:
        decal_path = os.path.join(TEX_DIR, "lid_logo_decal.png")
        for n in lid_decal.node_tree.nodes:
            if n.type == "TEX_IMAGE" and os.path.exists(decal_path):
                img = bpy.data.images.load(decal_path, check_existing=True)
                img.pack()
                n.image = img

    kapton = bpy.data.materials.get("KaptonAmber")
    if kapton:
        kapton.use_nodes = True
        nt = kapton.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.16
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.65
            bsdf.inputs["Coat Roughness"].default_value = 0.06

        tc = nt.nodes.new("ShaderNodeTexCoord")
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "X"
        wave.wave_profile = "SIN"
        wave.inputs["Scale"].default_value = 2000.0
        wave.inputs["Distortion"].default_value = 0.0

        mix_col = nt.nodes.new("ShaderNodeMix")
        mix_col.data_type = "RGBA"
        mix_col.inputs["A"].default_value = (0.62, 0.22, 0.012, 1.0)
        mix_col.inputs["B"].default_value = (0.92, 0.52, 0.10, 1.0)

        map_met = nt.nodes.new("ShaderNodeMapRange")
        map_met.inputs["To Min"].default_value = 0.15
        map_met.inputs["To Max"].default_value = 0.80

        nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
        nt.links.new(wave.outputs["Fac"], mix_col.inputs["Factor"])
        nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
        nt.links.new(wave.outputs["Fac"], map_met.inputs["Value"])
        nt.links.new(map_met.outputs["Result"], bsdf.inputs["Metallic"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    for mname, em_str in [
        ("AccentCyan", 1.35),
        ("AccentViolet", 1.15),
        ("AccentMagenta", 1.15),
        ("AccentMint", 1.15),
    ]:
        mat = bpy.data.materials.get(mname)
        if mat and mat.use_nodes:
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Emission Strength"].default_value = em_str
                bsdf.inputs["Roughness"].default_value = 0.18

def compute_ffc_yz_points(open_deg, n_arc=22):
    hy, hz = 45.5, 17.5
    r = 2.85
    theta = math.radians(-open_deg)
    dy0, dz0 = 38.0 - hy, 21.8 - hz
    ty = hy + dy0 * math.cos(theta) - dz0 * math.sin(theta)
    tz = hz + dy0 * math.sin(theta) + dz0 * math.cos(theta)

    pts = [(37.0, 11.4), (40.2, 11.6), (43.0, 12.6)]
    ang_start = -math.pi * 0.55
    ang_to_top = math.atan2(tz - hz, ty - hy)
    ang_end = max(-0.05, min(math.pi * 0.55, ang_to_top - 0.55))
    for i in range(n_arc):
        t = i / (n_arc - 1)
        a = ang_start + (ang_end - ang_start) * t
        pts.append((hy + r * math.cos(a), hz + r * math.sin(a)))
    ey, ez = pts[-1]
    pts.append((ey * 0.45 + ty * 0.55, ez * 0.45 + tz * 0.55))
    pts.append((ty, tz))
    return pts

def rebuild_flexing_ffc(hinge_pivot):
    old = bpy.data.objects.get("ffc_24pin_ribbon")
    if not old:
        return None
    col = old.users_collection[0]
    mat = bpy.data.materials.get("KaptonAmber")
    bpy.data.objects.remove(old, do_unlink=True)

    hw = 6.25 * MM
    thick = 0.22 * MM

    def pts_to_verts(pts_yz):
        verts = []
        n = len(pts_yz)
        for i, (py, pz) in enumerate(pts_yz):
            if i == 0:
                ty, tz = pts_yz[1][0] - py, pts_yz[1][1] - pz
            elif i == n - 1:
                ty, tz = py - pts_yz[-2][0], pz - pts_yz[-2][1]
            else:
                ty, tz = pts_yz[i + 1][0] - pts_yz[i - 1][0], pts_yz[i + 1][1] - pts_yz[i - 1][1]
            tl = math.hypot(ty, tz) or 1.0
            ny, nz = -tz / tl, ty / tl
            y0, z0 = py * MM, pz * MM
            y1, z1 = y0 + ny * thick, z0 + nz * thick
            verts.extend([
                Vector((-hw, y0, z0)),
                Vector(( hw, y0, z0)),
                Vector(( hw, y1, z1)),
                Vector((-hw, y1, z1)),
            ])
        return verts

    base_pts = compute_ffc_yz_points(0.0)
    base_verts = pts_to_verts(base_pts)

    mesh = bpy.data.meshes.new("ffc_24pin_ribbon")
    obj = bpy.data.objects.new("ffc_24pin_ribbon", mesh)
    bm = bmesh.new()
    bm_verts = [bm.verts.new(v) for v in base_verts]
    n_rings = len(base_pts)
    for i in range(n_rings - 1):
        a = bm_verts[i * 4:(i + 1) * 4]
        b = bm_verts[(i + 1) * 4:(i + 2) * 4]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([a[k], a[kn], b[kn], b[k]])
    bm.faces.new(list(reversed(bm_verts[0:4])))
    bm.faces.new(bm_verts[(n_rings - 1) * 4:n_rings * 4])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    if mat:
        obj.data.materials.append(mat)
    col.objects.link(obj)

    obj.shape_key_add(name="Basis", from_mix=False)
    for ang in (45.0, 90.0, 130.0):
        sk = obj.shape_key_add(name=f"Open_{int(ang):03d}", from_mix=False)
        verts = pts_to_verts(compute_ffc_yz_points(ang))
        for idx, co in enumerate(verts):
            sk.data[idx].co = co

    driver_exprs = {
        "Open_045": "max(0.0, min(1.0, (-degrees(rx)) / 45.0)) if (-degrees(rx)) <= 45.0 else max(0.0, 1.0 - ((-degrees(rx)) - 45.0) / 45.0)",
        "Open_090": "max(0.0, min(1.0, ((-degrees(rx)) - 45.0) / 45.0)) if (-degrees(rx)) <= 90.0 else max(0.0, 1.0 - ((-degrees(rx)) - 90.0) / 40.0)",
        "Open_130": "max(0.0, min(1.0, ((-degrees(rx)) - 90.0) / 40.0))",
    }
    for sk_name, expr in driver_exprs.items():
        sk = mesh.shape_keys.key_blocks[sk_name]
        fc = sk.driver_add("value")
        drv = fc.driver
        drv.type = "SCRIPTED"
        var = drv.variables.new()
        var.name = "rx"
        var.type = "TRANSFORMS"
        t = var.targets[0]
        t.id = hinge_pivot
        t.transform_type = "ROT_X"
        t.transform_space = "LOCAL_SPACE"
        drv.expression = expr

    return obj

def build_studio_environment(scene):
    col = bpy.data.collections.get("Studio") or scene.collection
    for o in list(col.objects):
        if o.type in ("LIGHT",) or o.name in ("StudioFloor", "StudioCyclorama", "CamTarget"):
            bpy.data.objects.remove(o, do_unlink=True)

    mesh = bpy.data.meshes.new("StudioCyclorama")
    cyc = bpy.data.objects.new("StudioCyclorama", mesh)
    bm = bmesh.new()
    rings_r_z = [
        (0.0, -0.0002), (0.18, -0.0002), (0.45, -0.0002),
        (0.65, 0.005), (0.85, 0.035), (1.05, 0.110),
        (1.25, 0.250), (1.45, 0.480), (1.65, 0.820),
    ]
    segs = 64
    center_v = bm.verts.new((0.0, 0.0, -0.0002))
    ring_verts = []
    for r, z in rings_r_z[1:]:
        rv = [bm.verts.new((r * math.cos(2.0 * math.pi * i / segs),
                            r * math.sin(2.0 * math.pi * i / segs), z)) for i in range(segs)]
        ring_verts.append(rv)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new([center_v, ring_verts[0][i], ring_verts[0][j]])
    for ri in range(len(ring_verts) - 1):
        r0, r1 = ring_verts[ri], ring_verts[ri + 1]
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new([r0[i], r1[i], r1[j], r0[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    col.objects.link(cyc)

    cmat = bpy.data.materials.new("StudioCycloramaMat")
    cmat.use_nodes = True
    nt = cmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.011, 0.015, 0.026, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.34
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.40
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    cyc.data.materials.append(cmat)

    world = scene.world or bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.010, 0.014, 0.028, 1.0)
        bg.inputs["Strength"].default_value = 0.22

    def add_area(name, loc, target, energy, size_x, size_y=None, color=(1, 1, 1)):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        if size_y is not None:
            ldata.shape = "RECTANGLE"
            ldata.size = size_x
            ldata.size_y = size_y
        else:
            ldata.shape = "DISK"
            ldata.size = size_x
        ldata.color = color
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        lobj.location = loc
        lobj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lobj.visible_camera = False
        col.objects.link(lobj)
        return lobj

    add_area("KeySoftbox", (0.52, -0.32, 0.34), (0.0, 0.0, 0.025), 13.0, 0.50, 0.36, (1.0, 0.96, 0.92))
    add_area("FillCool",   (-0.55, -0.28, 0.28), (0.0, 0.0, 0.025), 7.0,  0.54, 0.42, (0.74, 0.88, 1.0))
    add_area("RimCyan",    (-0.24, 0.54, 0.30),  (0.0, 0.02, 0.04), 12.0, 0.40, 0.20, (0.38, 0.90, 1.0))
    add_area("RimViolet",  (0.38, 0.48, 0.24),   (0.0, 0.02, 0.03), 7.5,  0.36, 0.20, (0.78, 0.42, 1.0))

    cam_target = bpy.data.objects.new("CamTarget", None)
    cam_target.location = (0.0, 0.010, 0.038)
    col.objects.link(cam_target)

    cam = bpy.data.objects.get("StudioCam")
    if not cam:
        cam_data = bpy.data.cameras.new("StudioCam")
        cam = bpy.data.objects.new("StudioCam", cam_data)
        col.objects.link(cam)
    cam.data.lens = 54.0
    cam.data.clip_start = 0.004
    cam.data.clip_end = 10.0
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = cam_target
    cam.data.dof.aperture_fstop = 8.0

    for c in list(cam.constraints):
        cam.constraints.remove(c)
    tt = cam.constraints.new(type="TRACK_TO")
    tt.target = cam_target
    tt.track_axis = "TRACK_NEGATIVE_Z"
    tt.up_axis = "UP_Y"

    scene.camera = cam
    return cam, cam_target, cyc

def configure_render(scene, width=1920, height=1080, samples=36):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.028
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.sample_clamp_indirect = 8.0
    scene.cycles.use_animated_seed = True
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15
    vts = [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
    scene.view_settings.view_transform = "AgX" if "AgX" in vts else "Filmic"
    scene.view_settings.exposure = -0.10

def set_bezier_fcurves(obj):
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fc in obj.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"

def setup_shot1_hinge(scene):
    scene.name = "Shot01_Clamshell_Hinge"
    scene.frame_start = 1
    scene.frame_end = 120
    scene.frame_set(1)

    hinge = scene.objects.get("HingePivot")
    cam = scene.objects.get("StudioCam")
    tgt = scene.objects.get("CamTarget")
    cam.data.lens = 52.0
    cam.data.dof.aperture_fstop = 11.0

    lid_keys = [
        (1,   0.0),
        (10,  0.0),
        (46,  131.5),
        (51,  130.0),
        (74,  130.0),
        (108, -0.6),
        (112, 0.0),
        (120, 0.0),
    ]
    for f, deg in lid_keys:
        hinge.rotation_euler = Euler((math.radians(-deg), 0.0, 0.0), "XYZ")
        hinge.keyframe_insert(data_path="rotation_euler", frame=f)
    set_bezier_fcurves(hinge)

    cam_keys = [
        (1,   (0.160, -0.235, 0.150), (0.0, 0.005, 0.016)),
        (12,  (0.165, -0.245, 0.155), (0.0, 0.006, 0.020)),
        (30,  (0.175, -0.290, 0.180), (0.0, 0.012, 0.044)),
        (52,  (0.170, -0.300, 0.182), (0.0, 0.014, 0.046)),
        (74,  (0.132, -0.312, 0.176), (0.0, 0.014, 0.046)),
        (94,  (0.168, -0.285, 0.175), (0.0, 0.010, 0.036)),
        (112, (0.160, -0.235, 0.150), (0.0, 0.005, 0.016)),
        (120, (0.160, -0.235, 0.150), (0.0, 0.005, 0.016)),
    ]
    for f, cloc, tloc in cam_keys:
        cam.location = Vector(cloc)
        cam.keyframe_insert(data_path="location", frame=f)
        tgt.location = Vector(tloc)
        tgt.keyframe_insert(data_path="location", frame=f)
    set_bezier_fcurves(cam)
    set_bezier_fcurves(tgt)

def setup_shot2_exploded(base_scene):
    bpy.context.window.scene = base_scene
    bpy.ops.scene.new(type="FULL_COPY")
    scene = bpy.context.window.scene
    scene.name = "Shot02_Exploded_Assembly"
    scene.frame_start = 1
    scene.frame_end = 144
    scene.frame_set(1)

    for o in scene.objects:
        if o.animation_data:
            o.animation_data_clear()

    hinge = next((o for o in scene.objects if o.name.startswith("HingePivot")), None)
    if hinge:
        hinge.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()

    for o in scene.objects:
        if o.parent == hinge:
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw

    ffc = next((o for o in scene.objects if o.name.startswith("ffc_24pin_ribbon")), None)
    if ffc and ffc.data.shape_keys and ffc.data.shape_keys.animation_data:
        ffc.data.shape_keys.animation_data_clear()

    cyc = next((o for o in scene.objects if o.name.startswith("StudioCyclorama")), None)
    if cyc:
        cyc.location.z = -0.068

    def layer_offset_mm(name):
        base = name.split(".")[0]
        if base == "lunacade-bottom-cover":
            return (0.0, 0.0, -44.0)
        if base in ("lipo_3000mah", "lipo_kapton", "wire_red", "wire_blk", "speaker_8ohm", "speaker_mag"):
            return (0.0, 0.0, -26.0)
        if base == "lunacade-bottom-shell":
            return (0.0, 0.0, -8.0)
        if (base == "main_pcb" or base.startswith("pcb_pad_") or base.startswith("esp32_")
                or base.startswith("U") or base.startswith("L1_") or base.startswith("J")
                or base.startswith("sw_") or base.startswith("stick_mod_")):
            return (0.0, 0.0, 10.0)
        if base == "ffc_24pin_ribbon":
            return (0.0, 0.0, 24.0)
        if base == "hinge_pin_L":
            return (-24.0, 0.0, 24.0)
        if base == "hinge_pin_R":
            return (24.0, 0.0, 24.0)
        if base in ("bot_lcd_frame", "bot_lcd_glass", "bot_lcd_active"):
            return (0.0, 0.0, 34.0)
        if base.startswith("btn_") or base.startswith("stick_cap_") or base.startswith("stick_collar_"):
            return (0.0, 0.0, 48.0)
        if base == "lunacade-top-bezel":
            return (0.0, 0.0, 70.0)
        if base in ("top_lcd_frame", "top_lcd_glass", "top_lcd_active"):
            return (0.0, 0.0, 88.0)
        if (base == "top_adapter_pcb" or base.startswith("top_pad_")
                or base in ("top_J1_FFC24", "top_J2_FPC40")):
            return (0.0, 0.0, 108.0)
        if base in ("lunacade-top-lid-outer", "lid_logo_decal"):
            return (0.0, 0.0, 132.0)
        return None

    for o in scene.objects:
        if o.type != "MESH" or o.name.startswith("StudioCyclorama"):
            continue
        off = layer_offset_mm(o.name)
        if off is None:
            continue
        base_loc = o.location.copy()
        exp_loc = base_loc + Vector((off[0] * MM, off[1] * MM, off[2] * MM))
        base_name = o.name.split(".")[0]

        if base_name in ("hinge_pin_L", "hinge_pin_R"):
            mid_out = base_loc + Vector((off[0] * MM, 0.0, 0.0))
            keys = [
                (1,   base_loc),
                (10,  base_loc),
                (26,  mid_out),
                (56,  exp_loc),
                (88,  exp_loc),
                (118, mid_out),
                (136, base_loc),
                (144, base_loc),
            ]
        else:
            keys = [
                (1,   base_loc),
                (14,  base_loc),
                (56,  exp_loc),
                (88,  exp_loc),
                (130, base_loc),
                (144, base_loc),
            ]
        for f, loc in keys:
            o.location = loc
            o.keyframe_insert(data_path="location", frame=f)
        set_bezier_fcurves(o)

    cam = next((o for o in scene.objects if o.type == "CAMERA"), None)
    tgt = next((o for o in scene.objects if o.name.startswith("CamTarget")), None)
    cam.data.lens = 46.0
    cam.data.dof.aperture_fstop = 11.0

    cam_keys = [
        (1,   (0.155, -0.220, 0.145), (0.0, 0.0, 0.015)),
        (14,  (0.160, -0.230, 0.148), (0.0, 0.0, 0.016)),
        (56,  (0.370, -0.460, 0.260), (0.0, 0.0, 0.044)),
        (72,  (0.285, -0.505, 0.250), (0.0, 0.0, 0.044)),
        (88,  (0.370, -0.460, 0.260), (0.0, 0.0, 0.044)),
        (132, (0.155, -0.220, 0.145), (0.0, 0.0, 0.015)),
        (144, (0.155, -0.220, 0.145), (0.0, 0.0, 0.015)),
    ]
    for f, cloc, tloc in cam_keys:
        cam.location = Vector(cloc)
        cam.keyframe_insert(data_path="location", frame=f)
        tgt.location = Vector(tloc)
        tgt.keyframe_insert(data_path="location", frame=f)
    set_bezier_fcurves(cam)
    set_bezier_fcurves(tgt)
    return scene

def setup_shot3_turntable(base_scene):
    bpy.context.window.scene = base_scene
    bpy.ops.scene.new(type="FULL_COPY")
    scene = bpy.context.window.scene
    scene.name = "Shot03_Hero_Turntable"
    scene.frame_start = 1
    scene.frame_end = 120
    scene.frame_set(1)

    for o in scene.objects:
        if o.animation_data:
            o.animation_data_clear()

    hinge = next((o for o in scene.objects if o.name.startswith("HingePivot")), None)
    if hinge:
        hinge.rotation_euler = Euler((math.radians(-130.0), 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()

    cam = next((o for o in scene.objects if o.type == "CAMERA"), None)
    tgt = next((o for o in scene.objects if o.name.startswith("CamTarget")), None)
    cam.data.lens = 50.0
    cam.data.dof.aperture_fstop = 11.0
    tgt.location = Vector((0.0, 0.032, 0.046))

    radius = 0.385
    start_az = math.radians(-58.0)
    n_steps = 24
    for i in range(n_steps + 1):
        f = 1 + int(round(120 * (i / n_steps)))
        t = i / n_steps
        az = start_az + 2.0 * math.pi * t
        z = 0.175 + 0.024 * math.cos(2.0 * math.pi * t)
        x = radius * math.cos(az)
        y = 0.032 + radius * math.sin(az)
        cam.location = Vector((x, y, z))
        cam.keyframe_insert(data_path="location", frame=f)

    if cam.animation_data and cam.animation_data.action:
        for fc in cam.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO"
                kp.handle_right_type = "AUTO"
    return scene

def build_master_blend():
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    base_scene = bpy.context.scene
    upgrade_materials()
    hinge = bpy.data.objects.get("HingePivot")
    if hinge:
        hinge.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.view_layer.update()
    rebuild_flexing_ffc(hinge)
    build_studio_environment(base_scene)
    configure_render(base_scene, width=1920, height=1080, samples=36)
    setup_shot1_hinge(base_scene)
    s2 = setup_shot2_exploded(base_scene)
    s3 = setup_shot3_turntable(base_scene)
    for sc in (base_scene, s2, s3):
        configure_render(sc, width=1920, height=1080, samples=36)
    bpy.context.window.scene = base_scene
    base_scene.frame_set(51)
    bpy.ops.wm.save_as_mainfile(filepath=ANIM_BLEND)
    print(f"Saved master animated Blender scene: {ANIM_BLEND}")

def render_previews():
    bpy.ops.wm.open_mainfile(filepath=ANIM_BLEND)
    prev_dir = os.path.join(SCRIPT_DIR, "previews")
    os.makedirs(prev_dir, exist_ok=True)
    checks = [
        ("Shot01_Clamshell_Hinge",   1,  "prev_s1_f001_closed.png"),
        ("Shot01_Clamshell_Hinge",   28, "prev_s1_f028_midopen.png"),
        ("Shot01_Clamshell_Hinge",   55, "prev_s1_f055_open130.png"),
        ("Shot02_Exploded_Assembly", 72, "prev_s2_f072_exploded.png"),
        ("Shot03_Hero_Turntable",    60, "prev_s3_f060_rear_hinge.png"),
    ]
    for sc_name, frame, fn in checks:
        sc = bpy.data.scenes[sc_name]
        bpy.context.window.scene = sc
        configure_render(sc, width=1280, height=720, samples=32)
        sc.frame_set(frame)
        bpy.context.view_layer.update()
        out_path = os.path.join(prev_dir, fn)
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        strip_png_metadata(out_path)
        print(f"Preview rendered: {out_path}")

def render_stills():
    bpy.ops.wm.open_mainfile(filepath=ANIM_BLEND)
    os.makedirs(STILLS_DIR, exist_ok=True)

    sc1 = bpy.data.scenes["Shot01_Clamshell_Hinge"]
    bpy.context.window.scene = sc1
    configure_render(sc1, width=1920, height=1080, samples=96)
    sc1.frame_set(58)
    bpy.context.view_layer.update()
    p1 = os.path.join(STILLS_DIR, "still_01_hero_open.png")
    sc1.render.filepath = p1
    bpy.ops.render.render(write_still=True)
    strip_png_metadata(p1)

    sc1.frame_set(1)
    bpy.context.view_layer.update()
    p4 = os.path.join(STILLS_DIR, "still_04_closed_clamshell.png")
    sc1.render.filepath = p4
    bpy.ops.render.render(write_still=True)
    strip_png_metadata(p4)

    sc2 = bpy.data.scenes["Shot02_Exploded_Assembly"]
    bpy.context.window.scene = sc2
    configure_render(sc2, width=1920, height=1080, samples=96)
    sc2.frame_set(72)
    bpy.context.view_layer.update()
    p3 = os.path.join(STILLS_DIR, "still_03_exploded_assembly.png")
    sc2.render.filepath = p3
    bpy.ops.render.render(write_still=True)
    strip_png_metadata(p3)

    sc3 = bpy.data.scenes["Shot03_Hero_Turntable"]
    bpy.context.window.scene = sc3
    configure_render(sc3, width=1920, height=1080, samples=96)
    cam = next((o for o in sc3.objects if o.type == "CAMERA"), None)
    tgt = next((o for o in sc3.objects if o.name.startswith("CamTarget")), None)
    if cam.animation_data:
        cam.animation_data_clear()
    tgt.location = Vector((0.0, 0.044, 0.018))
    cam.location = Vector((0.058, -0.082, 0.086))
    cam.data.lens = 68.0
    cam.data.dof.aperture_fstop = 8.0
    bpy.context.view_layer.update()
    p2 = os.path.join(STILLS_DIR, "still_02_hinge_ffc_closeup.png")
    sc3.render.filepath = p2
    bpy.ops.render.render(write_still=True)
    strip_png_metadata(p2)
    print("All 4 high-res stills rendered!")

def render_shot(shot_num, samples=24, width=1280, height=720, step=1):
    bpy.ops.wm.open_mainfile(filepath=ANIM_BLEND)
    shot_map = {
        1: ("Shot01_Clamshell_Hinge",   "shot01_hinge"),
        2: ("Shot02_Exploded_Assembly", "shot02_exploded"),
        3: ("Shot03_Hero_Turntable",    "shot03_turntable"),
    }
    sc_name, folder = shot_map[shot_num]
    sc = bpy.data.scenes[sc_name]
    bpy.context.window.scene = sc
    configure_render(sc, width=width, height=height, samples=samples)
    sc.cycles.adaptive_threshold = 0.045
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 1
    sc.cycles.glossy_bounces = 2
    sc.cycles.transparent_max_bounces = 3
    sc.render.use_persistent_data = True
    out_dir = os.path.join(FRAMES_DIR, folder)
    os.makedirs(out_dir, exist_ok=True)
    for f in range(sc.frame_start, sc.frame_end + 1, step):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        fp = os.path.join(out_dir, f"frame_{f:04d}.png")
        sc.render.filepath = fp
        bpy.ops.render.render(write_still=True)
    print(f"Rendered shot {shot_num} ({sc.frame_start}..{sc.frame_end}) to {out_dir}")

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["build", "preview", "stills", "render"], default="preview")
    ap.add_argument("--shot", type=int, choices=[1, 2, 3], default=1)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--step", type=int, default=1)
    args = ap.parse_args(argv)

    if args.mode in ("build", "preview"):
        build_master_blend()
    if args.mode == "preview":
        render_previews()
    elif args.mode == "stills":
        render_stills()
    elif args.mode == "render":
        render_shot(args.shot, samples=args.samples, step=args.step)

if __name__ == "__main__":
    main()
