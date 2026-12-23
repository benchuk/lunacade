#!/usr/bin/env python3
"""
LUNACADE 3D Clamshell Enclosure, Internal Hardware, STL Exporter & Photorealistic Cycles Renderer.
Run via: blender --background --python enclosure/build_blender_scene.py
"""
import os
import sys
import math
import struct
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(BASE_DIR, "stl")
RENDER_DIR = os.path.join(BASE_DIR, "renders")
TEX_DIR = os.path.join(BASE_DIR, "textures")
BLEND_PATH = os.path.join(BASE_DIR, "lunacade.blend")

os.makedirs(STL_DIR, exist_ok=True)
os.makedirs(RENDER_DIR, exist_ok=True)

MM = 0.001  # 1 mm = 0.001 m in Blender world space

# =============================================================================
# UTILITY HELPERS
# =============================================================================
def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col

def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

def set_smooth(obj, angle_deg=30.0):
    mesh = obj.data
    if not hasattr(mesh, "polygons"):
        return
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    es = obj.modifiers.new(name="EdgeSplit", type='EDGE_SPLIT')
    es.split_angle = math.radians(angle_deg)
    es.use_edge_angle = True

def set_flat(obj):
    mesh = obj.data
    if not hasattr(mesh, "polygons"):
        return
    mesh.polygons.foreach_set("use_smooth", [False] * len(mesh.polygons))
    mesh.update()

def rounded_rect_pts(w, h, r, segs=8):
    """Return 2D CCW points for a rounded rectangle centered at (0, 0) in mm."""
    r = min(r, w * 0.49, h * 0.49)
    hw, hh = w * 0.5, h * 0.5
    corners = [
        (hw - r, hh - r, 0.0, math.pi * 0.5),
        (-hw + r, hh - r, math.pi * 0.5, math.pi),
        (-hw + r, -hh + r, math.pi, math.pi * 1.5),
        (hw - r, -hh + r, math.pi * 1.5, math.pi * 2.0),
    ]
    pts = []
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def make_rounded_prism(name, w, h, thickness, corner_r, z0=0.0, cx=0.0, cy=0.0, bevel=0.0, segs=8, col=None):
    """Create a watertight rounded-rectangle prism in mm (scaled to meters)."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bm = bmesh.new()

    pts = rounded_rect_pts(w, h, corner_r, segs=segs)
    bot_verts = [bm.verts.new(((cx + x) * MM, (cy + y) * MM, z0 * MM)) for x, y in pts]
    top_verts = [bm.verts.new(((cx + x) * MM, (cy + y) * MM, (z0 + thickness) * MM)) for x, y in pts]

    bm.faces.new(list(reversed(bot_verts)))
    bm.faces.new(top_verts)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot_verts[i], bot_verts[j], top_verts[j], top_verts[i]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    if bevel > 0.0:
        # Bevel only top and bottom perimeter edges
        z_bot = z0 * MM
        z_top = (z0 + thickness) * MM
        eps = 0.05 * MM
        bevel_edges = [
            e for e in bm.edges
            if (abs(e.verts[0].co.z - z_bot) < eps and abs(e.verts[1].co.z - z_bot) < eps)
            or (abs(e.verts[0].co.z - z_top) < eps and abs(e.verts[1].co.z - z_top) < eps)
        ]
        if bevel_edges:
            bmesh.ops.bevel(
                bm,
                geom=bevel_edges,
                offset=bevel * MM,
                segments=3,
                profile=0.5,
                affect='EDGES',
                clamp_overlap=True,
            )

    bm.to_mesh(mesh)
    bm.free()
    if col is not None:
        link_obj(obj, col)
    else:
        bpy.context.scene.collection.objects.link(obj)
    return obj

def make_box(name, w, d, h, cx=0.0, cy=0.0, z0=0.0, bevel=0.0, col=None):
    return make_rounded_prism(name, w, d, h, corner_r=min(w, d) * 0.04, z0=z0, cx=cx, cy=cy, bevel=bevel, segs=2, col=col)

def make_cylinder(name, radius, height, cx=0.0, cy=0.0, z0=0.0, segs=32, axis='Z', col=None):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius * MM,
        radius2=radius * MM,
        depth=height * MM,
    )
    if axis == 'X':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2.0, 3, 'Y'))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(cx * MM, cy * MM, z0 * MM))
    elif axis == 'Y':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2.0, 3, 'X'))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(cx * MM, cy * MM, z0 * MM))
    else:
        bmesh.ops.translate(bm, verts=bm.verts, vec=(cx * MM, cy * MM, (z0 + height * 0.5) * MM))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    if col is not None:
        link_obj(obj, col)
    else:
        bpy.context.scene.collection.objects.link(obj)
    return obj

def make_tapered_cylinder(name, r1, r2, height, cx=0.0, cy=0.0, z0=0.0, segs=32, axis='X', col=None):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=r1 * MM,
        radius2=r2 * MM,
        depth=height * MM,
    )
    if axis == 'X':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2.0, 3, 'Y'))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(cx * MM, cy * MM, z0 * MM))
    elif axis == 'Y':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2.0, 3, 'X'))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(cx * MM, cy * MM, z0 * MM))
    else:
        bmesh.ops.translate(bm, verts=bm.verts, vec=(cx * MM, cy * MM, (z0 + height * 0.5) * MM))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    if col is not None:
        link_obj(obj, col)
    else:
        bpy.context.scene.collection.objects.link(obj)
    return obj

def bool_op(target, cutter, operation='DIFFERENCE', delete_cutter=True):
    mod = target.modifiers.new(name=f"Bool_{cutter.name}", type='BOOLEAN')
    mod.operation = operation
    mod.solver = 'EXACT'
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if delete_cutter:
        bpy.data.objects.remove(cutter, do_unlink=True)

def join_objects(objs, new_name, col):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    res = bpy.context.view_layer.objects.active
    res.name = new_name
    link_obj(res, col)
    return res

def assign_mat(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)

# =============================================================================
# MATERIALS (LUNACADE BRAND PALETTE)
# =============================================================================
def create_materials():
    mats = {}

    def principled(name, color, roughness=0.45, metallic=0.0, coat=0.0, emission=None, emission_strength=0.0, alpha=1.0, transmission=0.0):
        m = bpy.data.materials.new(name=name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = coat
            bsdf.inputs["Coat Roughness"].default_value = 0.08
        if emission is not None and emission_strength > 0:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        if alpha < 1.0:
            bsdf.inputs["Alpha"].default_value = alpha
        if transmission > 0.0 and "Transmission Weight" in bsdf.inputs:
            bsdf.inputs["Transmission Weight"].default_value = transmission
        mats[name] = m
        return m

    # Deep Midnight Navy soft-touch 3D-printed shell (#0F1733 -> linear)
    principled("ShellNavy", (0.014, 0.024, 0.072), roughness=0.42, metallic=0.04, coat=0.08)
    principled("ShellNavyDark", (0.008, 0.013, 0.042), roughness=0.46, metallic=0.04, coat=0.06)
    principled("BezelBlack", (0.012, 0.014, 0.022), roughness=0.18, metallic=0.0, coat=0.65)
    principled("ButtonCharcoal", (0.028, 0.034, 0.052), roughness=0.34, metallic=0.05, coat=0.15)
    principled("RubberStick", (0.022, 0.024, 0.030), roughness=0.68, metallic=0.0)
    principled("ShoulderSlate", (0.045, 0.058, 0.115), roughness=0.38, metallic=0.12, coat=0.10)

    # Brand Accent Colors (Cyan #3DF5FF, Violet #8B5CF6, Magenta #EC4899, Mint #34D399)
    principled("AccentCyan", (0.04, 0.85, 1.0), roughness=0.22, emission=(0.05, 0.90, 1.0), emission_strength=1.2)
    principled("AccentViolet", (0.28, 0.10, 0.92), roughness=0.25, emission=(0.35, 0.14, 1.0), emission_strength=1.0)
    principled("AccentMagenta", (0.86, 0.07, 0.34), roughness=0.25, emission=(0.95, 0.08, 0.38), emission_strength=1.0)
    principled("AccentMint", (0.04, 0.72, 0.38), roughness=0.25, emission=(0.05, 0.82, 0.45), emission_strength=1.0)

    # Hardware / Internal Materials
    principled("PCBGreen", (0.012, 0.115, 0.055), roughness=0.32, metallic=0.05, coat=0.35)
    principled("PCBDark", (0.015, 0.022, 0.035), roughness=0.30, metallic=0.08, coat=0.40)
    principled("MetalShield", (0.68, 0.71, 0.75), roughness=0.22, metallic=0.95)
    principled("MetalDark", (0.18, 0.20, 0.23), roughness=0.30, metallic=0.88)
    principled("CopperGold", (0.82, 0.58, 0.18), roughness=0.24, metallic=0.95)
    principled("ICBlack", (0.025, 0.025, 0.028), roughness=0.45, metallic=0.05)
    principled("LiPoSilver", (0.62, 0.65, 0.69), roughness=0.28, metallic=0.85)
    principled("KaptonAmber", (0.78, 0.34, 0.02), roughness=0.24, metallic=0.15, coat=0.35)
    principled("WireRed", (0.65, 0.03, 0.03), roughness=0.45)
    principled("WireBlack", (0.02, 0.02, 0.02), roughness=0.45)
    principled("LCDFrame", (0.55, 0.57, 0.60), roughness=0.35, metallic=0.75)

    # Ghosted Translucent Shell for Cutaway View
    ghost = bpy.data.materials.new(name="ShellGhost")
    ghost.use_nodes = True
    nt = ghost.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.inputs["Color"].default_value = (0.75, 0.85, 1.0, 1.0)
    glossy = nt.nodes.new("ShaderNodeBsdfPrincipled")
    glossy.inputs["Base Color"].default_value = (0.06, 0.14, 0.32, 1.0)
    glossy.inputs["Roughness"].default_value = 0.15
    glossy.inputs["Emission Color"].default_value = (0.08, 0.45, 0.75, 1.0)
    glossy.inputs["Emission Strength"].default_value = 0.35
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.25
    math_n = nt.nodes.new("ShaderNodeMath")
    math_n.operation = 'MULTIPLY_ADD'
    math_n.inputs[1].default_value = 0.48
    math_n.inputs[2].default_value = 0.05
    nt.links.new(lw.outputs["Facing"], math_n.inputs[0])
    nt.links.new(math_n.outputs[0], mix.inputs["Fac"])
    nt.links.new(transp.outputs[0], mix.inputs[1])
    nt.links.new(glossy.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    mats["ShellGhost"] = ghost

    # Emissive Screen Textures
    def image_screen_mat(name, img_path, emit_strength=2.2):
        m = bpy.data.materials.new(name=name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(img_path)
        tex.extension = 'CLIP'
        bsdf.inputs["Roughness"].default_value = 0.22
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.15
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.12
            bsdf.inputs["Coat Roughness"].default_value = 0.15
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit_strength
        mats[name] = m
        return m

    image_screen_mat("ScreenTop", os.path.join(TEX_DIR, "screen_top_game.png"), emit_strength=1.15)
    image_screen_mat("ScreenBottom", os.path.join(TEX_DIR, "screen_bottom_os.png"), emit_strength=1.05)

    # Outer Lid Decal Material (transparent PNG logo directly over navy lid!)
    m_lid = bpy.data.materials.new(name="LidDecal")
    m_lid.use_nodes = True
    nt = m_lid.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(TEX_DIR, "lid_logo_decal.png"))
    bsdf.inputs["Roughness"].default_value = 0.25
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Emission Strength"].default_value = 0.35
    mats["LidDecal"] = m_lid

    return mats

def make_textured_quad(name, w, h, cx, cy, z, mat, flip_y=False, flip_x=False, col=None):
    """Create a UV-mapped flat display quad facing +Z."""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bm = bmesh.new()
    hw, hh = w * 0.5 * MM, h * 0.5 * MM
    v0 = bm.verts.new((cx * MM - hw, cy * MM - hh, z * MM))
    v1 = bm.verts.new((cx * MM + hw, cy * MM - hh, z * MM))
    v2 = bm.verts.new((cx * MM + hw, cy * MM + hh, z * MM))
    v3 = bm.verts.new((cx * MM - hw, cy * MM + hh, z * MM))
    f = bm.faces.new([v0, v1, v2, v3])
    uv_layer = bm.loops.layers.uv.new("UVMap")
    u0, u1 = (1.0, 0.0) if flip_x else (0.0, 1.0)
    vv0, vv1 = (1.0, 0.0) if flip_y else (0.0, 1.0)
    uvs = [(u0, vv0), (u1, vv0), (u1, vv1), (u0, vv1)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()
    assign_mat(obj, mat)
    if col is not None:
        link_obj(obj, col)
    return obj

# =============================================================================
# BUILD 3D-PRINTABLE ENCLOSURE SHELLS & CONTROLS
# =============================================================================
def build_bottom_shell(col, mats):
    """
    Main bottom shell: 150 x 94 x 15 mm (Z = 2.0 .. 17.0 mm; bottom cover fills Z = 0..2.0 mm).
    Matches 144 x 88 mm Main PCB, 6x M2 holes, 3.2" display, D-Pad, ABXY, dual sticks, Start/Select/Home, USB-C, microSD, hinge knuckles.
    """
    shell = make_rounded_prism("lunacade-bottom-shell", 150.0, 94.0, 15.0, corner_r=9.0, z0=2.0, bevel=1.4, segs=10, col=col)

    # Internal PCB/battery cavity (145.6 x 89.6 mm, leaving 2.2 mm walls and 2.0 mm top deck)
    cav = make_rounded_prism("cut_cav", 145.6, 89.6, 13.5, corner_r=7.0, z0=1.5, segs=8, col=col)
    bool_op(shell, cav, 'DIFFERENCE')

    # Bottom 3.2" LCD active window cutout (67.0 x 50.5 mm centered at 0, -2)
    lcd_win = make_rounded_prism("cut_lcd", 67.0, 50.5, 5.0, corner_r=1.5, z0=14.0, cx=0.0, cy=-2.0, segs=4, col=col)
    bool_op(shell, lcd_win, 'DIFFERENCE')

    # D-Pad cross cutout at (-54, +16)
    dp_h = make_rounded_prism("cut_dph", 23.4, 8.6, 5.0, corner_r=1.4, z0=14.0, cx=-54.0, cy=16.0, segs=4, col=col)
    dp_v = make_rounded_prism("cut_dpv", 8.6, 23.4, 5.0, corner_r=1.4, z0=14.0, cx=-54.0, cy=16.0, segs=4, col=col)
    bool_op(shell, dp_h, 'DIFFERENCE')
    bool_op(shell, dp_v, 'DIFFERENCE')

    # ABXY button holes at (+54, +24), (+54, +8), (+46, +16), (+62, +16)
    for bx, by in [(54.0, 24.0), (54.0, 8.0), (46.0, 16.0), (62.0, 16.0)]:
        bh = make_cylinder(f"cut_abxy_{bx}_{by}", 4.5, 5.0, cx=bx, cy=by, z0=14.0, segs=24, col=col)
        bool_op(shell, bh, 'DIFFERENCE')

    # Dual Thumbstick circular wells at (-54, -12) and (+54, -12)
    for sx in (-54.0, 54.0):
        sw = make_cylinder(f"cut_stick_{sx}", 9.6, 5.0, cx=sx, cy=-12.0, z0=14.0, segs=32, col=col)
        bool_op(shell, sw, 'DIFFERENCE')

    # System buttons (Start -28, Home -14, Select +14 at Y = -34)
    for bx, bw in [(-28.0, 8.4), (14.0, 8.4)]:
        bc = make_rounded_prism(f"cut_sys_{bx}", bw, 3.6, 5.0, corner_r=1.6, z0=14.0, cx=bx, cy=-34.0, segs=4, col=col)
        bool_op(shell, bc, 'DIFFERENCE')
    bh_home = make_cylinder("cut_home", 2.8, 5.0, cx=-14.0, cy=-34.0, z0=14.0, segs=20, col=col)
    bool_op(shell, bh_home, 'DIFFERENCE')

    # USB-C front cutout at (0, -47, Z=10.5..14.3)
    usbc_cut = make_rounded_prism("cut_usbc", 10.2, 6.0, 4.0, corner_r=1.6, z0=10.2, cx=0.0, cy=-46.5, segs=4, col=col)
    bool_op(shell, usbc_cut, 'DIFFERENCE')

    # microSD slot on right edge at (+75, -28, Z=10.8..13.2)
    sd_cut = make_box("cut_sd", 6.0, 14.5, 2.6, cx=74.5, cy=-28.0, z0=10.8, col=col)
    bool_op(shell, sd_cut, 'DIFFERENCE')

    # Power slide switch cutout on left edge at (-75, -30, Z=10.6..13.4)
    pwr_cut = make_box("cut_pwr", 6.0, 8.5, 3.0, cx=-74.5, cy=-30.0, z0=10.6, col=col)
    bool_op(shell, pwr_cut, 'DIFFERENCE')

    # L & R Shoulder trigger pockets along rear-top corners
    for sx in (-51.0, 51.0):
        sh_cut = make_rounded_prism(f"cut_sh_{sx}", 34.0, 8.0, 6.5, corner_r=2.0, z0=11.0, cx=sx, cy=45.5, segs=4, col=col)
        bool_op(shell, sh_cut, 'DIFFERENCE')

    # Center hinge clearance slot on rear edge (for top lid center knuckle X in [-18.2, +18.2])
    hinge_slot = make_box("cut_hinge_mid", 36.4, 12.0, 8.0, cx=0.0, cy=45.5, z0=11.5, col=col)
    bool_op(shell, hinge_slot, 'DIFFERENCE')

    # Speaker grille slots on front-right top deck (5 sleek parallel pill slots)
    for i in range(5):
        sg = make_rounded_prism(f"cut_spk_{i}", 1.4, 7.5, 5.0, corner_r=0.6, z0=14.0, cx=34.0 + i * 3.0, cy=-34.0, segs=4, col=col)
        bool_op(shell, sg, 'DIFFERENCE')

    # Add 3D-printed snap-in hinge knuckles (left X in [-30.0, -18.25], right X in [+18.25, +30.0], Y=45.5, Z=17.5, R=5.4mm)
    # Keyed anti-rotation through-bore (R=3.20mm with dual flats at Z=17.5+-2.60mm -> 0.20mm radial clearance over pin)
    # plus outer flush counterbore recess (R=4.40mm, 1.5mm deep) so the snap-in pin cap sits 100% flush.
    for side, sign, kx in [("L", -1.0, -24.125), ("R", 1.0, 24.125)]:
        k = make_cylinder(f"knuckle_{side}", 5.4, 11.75, cx=kx, cy=45.5, z0=17.5, segs=32, axis='X', col=col)
        bore = make_cylinder(f"knuckle_bore_{side}", 3.20, 14.0, cx=kx, cy=45.5, z0=17.5, segs=28, axis='X', col=col)
        flat_key = make_box(f"knuckle_key_{side}", 15.0, 8.0, 5.20, cx=kx, cy=45.5, z0=17.5 - 2.60, col=col)
        bool_op(bore, flat_key, 'INTERSECT')
        bool_op(k, bore, 'DIFFERENCE')
        cbore = make_cylinder(f"knuckle_cbore_{side}", 4.40, 2.0, cx=sign * 29.5, cy=45.5, z0=17.5, segs=28, axis='X', col=col)
        bool_op(k, cbore, 'DIFFERENCE')
        bool_op(shell, k, 'UNION')

    # Add 6 internal M2 PCB standoffs (Z = 10.4..15.0 mm hanging from top deck down to PCB top!)
    for idx, (hx, hy) in enumerate([(-67, 39), (67, 39), (-67, -39), (67, -39), (-20, -39), (20, -39)]):
        boss = make_cylinder(f"boss_{idx}", 2.6, 5.2, cx=hx, cy=hy, z0=10.4, segs=18, col=col)
        hole = make_cylinder(f"bh_{idx}", 1.05, 6.0, cx=hx, cy=hy, z0=10.0, segs=14, col=col)
        bool_op(boss, hole, 'DIFFERENCE')
        bool_op(shell, boss, 'UNION')

    assign_mat(shell, mats["ShellNavy"])
    set_smooth(shell)
    return shell

def build_bottom_cover(col, mats):
    """Removable bottom/battery cover plate: 150 x 94 x 2.0 mm (Z = 0..2.0 mm) with inner lip and 6x M2 countersunk holes."""
    plate = make_rounded_prism("lunacade-bottom-cover", 150.0, 94.0, 2.0, corner_r=9.0, z0=0.0, bevel=0.8, segs=10, col=col)
    # Alignment inner lip (145.0 x 89.0 x 1.2 mm)
    lip_outer = make_rounded_prism("lip_o", 145.0, 89.0, 1.2, corner_r=6.8, z0=2.0, segs=8, col=col)
    lip_inner = make_rounded_prism("lip_i", 141.0, 85.0, 2.0, corner_r=5.5, z0=1.6, segs=8, col=col)
    bool_op(lip_outer, lip_inner, 'DIFFERENCE')
    bool_op(plate, lip_outer, 'UNION')

    # 6x M2 screw holes matching PCB H1..H6
    for idx, (hx, hy) in enumerate([(-67, 39), (67, 39), (-67, -39), (67, -39), (-20, -39), (20, -39)]):
        sh = make_cylinder(f"cov_h_{idx}", 1.15, 4.0, cx=hx, cy=hy, z0=-0.5, segs=16, col=col)
        bool_op(plate, sh, 'DIFFERENCE')

    assign_mat(plate, mats["ShellNavyDark"])
    set_smooth(plate)
    return plate

def build_top_lid_outer(col, mats):
    """
    Top outer lid shell (in closed orientation: Z = 19.0 .. 26.5 mm, 150 x 94 x 7.5 mm)
    with central hollow hinge knuckle (X in [-17.8, +17.8], Y=45.5, Z=17.5).
    """
    lid = make_rounded_prism("lunacade-top-lid-outer", 150.0, 94.0, 7.5, corner_r=9.0, z0=19.0, bevel=1.8, segs=10, col=col)
    # Hollow inner cavity for 3.5" display + top adapter PCB (145.2 x 89.2 x 5.7 mm)
    cav = make_rounded_prism("cut_lid_cav", 145.2, 89.2, 6.0, corner_r=7.0, z0=18.5, segs=8, col=col)
    bool_op(lid, cav, 'DIFFERENCE')

    # Central hollow hinge barrel knuckle (X in [-18.0, +18.0], Y=45.5, Z=17.5, Ø10.8mm outer)
    # - Central FFC rolling C-loop chamber: X in [-12.6, +12.6], Ø7.2mm inner (R=3.60mm)
    # - Left/right detent bearing bores: X in [+-12.6, +-18.0], Ø6.4mm (R=3.20mm, 0.20mm clearance)
    # - Integrated radial click-detent grooves at 0° (closed) and 130° (open)
    knuck = make_cylinder("top_knuck", 5.4, 36.0, cx=0.0, cy=45.5, z0=17.5, segs=32, axis='X', col=col)
    bore_ends = make_cylinder("top_knuck_bore_ends", 3.20, 37.6, cx=0.0, cy=45.5, z0=17.5, segs=28, axis='X', col=col)
    bool_op(knuck, bore_ends, 'DIFFERENCE')
    bore_ffc = make_cylinder("top_knuck_bore_ffc", 3.60, 25.2, cx=0.0, cy=45.5, z0=17.5, segs=28, axis='X', col=col)
    bool_op(knuck, bore_ffc, 'DIFFERENCE')
    for side, sx in [("L", -15.4), ("R", 15.4)]:
        for deg in (0.0, 180.0, 130.0, 310.0):
            rad = math.radians(deg)
            gy = 45.5 - 3.20 * math.sin(rad)
            gz = 17.5 + 3.20 * math.cos(rad)
            grv = make_cylinder(f"detent_grv_{side}_{int(deg)}", 0.60, 6.2, cx=sx, cy=gy, z0=gz, segs=16, axis='X', col=col)
            bool_op(knuck, grv, 'DIFFERENCE')
    bool_op(lid, knuck, 'UNION')

    # 4x M2 standoffs for Top Adapter PCB (74 x 38 mm, holes at +-33, Y=+16 +- 15)
    for idx, (hx, hy) in enumerate([(-33, 31), (33, 31), (-33, 1), (33, 1)]):
        b = make_cylinder(f"top_boss_{idx}", 2.3, 2.2, cx=hx, cy=hy, z0=22.6, segs=16, col=col)
        bool_op(lid, b, 'UNION')

    assign_mat(lid, mats["ShellNavy"])
    set_smooth(lid)
    return lid

def build_top_bezel(col, mats):
    """Snap-fit top inner bezel framing the 3.5" 480x320 IPS screen (closed Z = 17.0 .. 19.2 mm)."""
    bezel = make_rounded_prism("lunacade-top-bezel", 148.0, 92.0, 2.2, corner_r=8.2, z0=17.0, bevel=0.5, segs=10, col=col)
    # 3.5" display window cutout (75.0 x 50.5 mm centered at 0, -1)
    win = make_rounded_prism("cut_top_win", 75.0, 50.5, 4.0, corner_r=1.8, z0=16.0, cx=0.0, cy=-1.0, segs=4, col=col)
    bool_op(bezel, win, 'DIFFERENCE')
    assign_mat(bezel, mats["BezelBlack"])
    set_smooth(bezel)
    return bezel

def build_controls(col, mats):
    """
    Build all tactile buttons (D-Pad, ABXY, Start/Select/Home, L/R shoulders) and dual PSP-style thumbstick caps.
    Returns (button_objs_for_stl, stick_cap_objs_for_stl, all_control_objs).
    """
    btn_objs = []
    cap_objs = []

    # 1) D-Pad cross at (-54, +16, Z = 15.6 .. 19.2 mm)
    dp_h = make_rounded_prism("dpad_h", 21.6, 7.2, 3.6, corner_r=1.4, z0=15.6, cx=-54.0, cy=16.0, bevel=0.6, segs=4, col=col)
    dp_v = make_rounded_prism("dpad_v", 7.2, 21.6, 3.6, corner_r=1.4, z0=15.6, cx=-54.0, cy=16.0, bevel=0.6, segs=4, col=col)
    bool_op(dp_h, dp_v, 'UNION')
    # Subtle concave center dimple
    dimple = bpy.data.objects.new("dp_dimp", bpy.data.meshes.new("dp_dimp"))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=4.2 * MM)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(-54.0 * MM, 16.0 * MM, 22.8 * MM))
    bm.to_mesh(dimple.data); bm.free()
    link_obj(dimple, col)
    bool_op(dp_h, dimple, 'DIFFERENCE')
    dp_h.name = "btn_dpad"
    assign_mat(dp_h, mats["ButtonCharcoal"])
    set_smooth(dp_h)
    btn_objs.append(dp_h)

    # 2) ABXY Buttons (domed cylindrical caps + accent rings)
    abxy_spec = [
        ("btn_X", 54.0, 24.0, "AccentViolet"),
        ("btn_B", 54.0, 8.0, "AccentMagenta"),
        ("btn_Y", 46.0, 16.0, "AccentCyan"),
        ("btn_A", 62.0, 16.0, "AccentMint"),
    ]
    accent_rings = []
    for name, bx, by, mat_key in abxy_spec:
        b = make_cylinder(name, 4.0, 3.6, cx=bx, cy=by, z0=15.5, segs=28, col=col)
        # Bevel top edge of button
        bm = bmesh.new()
        bm.from_mesh(b.data)
        top_e = [e for e in bm.edges if e.verts[0].co.z > 18.8 * MM and e.verts[1].co.z > 18.8 * MM]
        if top_e:
            bmesh.ops.bevel(bm, geom=top_e, offset=0.8 * MM, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
        bm.to_mesh(b.data); bm.free()
        assign_mat(b, mats["ButtonCharcoal"])
        set_smooth(b)
        btn_objs.append(b)

        # Glowing accent inlay ring on top of each ABXY button
        ring = make_cylinder(f"{name}_ring", 2.6, 0.35, cx=bx, cy=by, z0=18.95, segs=24, col=col)
        ring_in = make_cylinder(f"{name}_ring_in", 1.7, 0.8, cx=bx, cy=by, z0=18.8, segs=20, col=col)
        bool_op(ring, ring_in, 'DIFFERENCE')
        assign_mat(ring, mats[mat_key])
        set_smooth(ring)
        accent_rings.append(ring)

    # 3) System buttons: START (-28), HOME (-14), SELECT (+14) at Y = -34
    for name, bx in [("btn_start", -28.0), ("btn_select", 14.0)]:
        sb = make_rounded_prism(name, 7.6, 2.9, 2.8, corner_r=1.3, z0=15.4, cx=bx, cy=-34.0, bevel=0.45, segs=4, col=col)
        assign_mat(sb, mats["ButtonCharcoal"])
        set_smooth(sb)
        btn_objs.append(sb)
    home_b = make_cylinder("btn_home", 2.3, 2.8, cx=-14.0, cy=-34.0, z0=15.4, segs=24, col=col)
    assign_mat(home_b, mats["AccentCyan"])
    set_smooth(home_b)
    btn_objs.append(home_b)

    # 4) L & R Shoulder Triggers flanking the hinge
    for name, sx in [("btn_L", -51.0), ("btn_R", 51.0)]:
        tr = make_rounded_prism(name, 32.0, 6.6, 5.2, corner_r=2.2, z0=11.6, cx=sx, cy=45.6, bevel=0.9, segs=6, col=col)
        assign_mat(tr, mats["ShoulderSlate"])
        set_smooth(tr)
        btn_objs.append(tr)

    # 5) Dual PSP-style Low-Profile Analog Thumbstick Caps at (-54, -12) and (+54, -12)
    stick_collars = []
    for side, sx, mat_key in [("L", -54.0, "AccentCyan"), ("R", 54.0, "AccentMagenta")]:
        cap = make_cylinder(f"stick_cap_{side}", 7.6, 2.4, cx=sx, cy=-12.0, z0=17.0, segs=36, col=col)
        stem = make_cylinder(f"stick_stem_{side}", 2.8, 3.8, cx=sx, cy=-12.0, z0=13.5, segs=20, col=col)
        bool_op(cap, stem, 'UNION')
        # Concave thumb dish on top
        dish = bpy.data.objects.new(f"dish_{side}", bpy.data.meshes.new(f"dish_{side}"))
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=14.0 * MM)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(sx * MM, -12.0 * MM, 32.6 * MM))
        bm.to_mesh(dish.data); bm.free()
        link_obj(dish, col)
        bool_op(cap, dish, 'DIFFERENCE')
        assign_mat(cap, mats["RubberStick"])
        set_smooth(cap)
        cap_objs.append(cap)

        # Subtle glowing neon accent collar inside the thumbstick well
        collar = make_cylinder(f"stick_collar_{side}", 9.2, 0.5, cx=sx, cy=-12.0, z0=16.55, segs=32, col=col)
        c_in = make_cylinder(f"stick_collar_in_{side}", 8.3, 1.0, cx=sx, cy=-12.0, z0=16.3, segs=32, col=col)
        bool_op(collar, c_in, 'DIFFERENCE')
        assign_mat(collar, mats[mat_key])
        set_smooth(collar)
        stick_collars.append(collar)

    return btn_objs, cap_objs, btn_objs + cap_objs + accent_rings + stick_collars

# =============================================================================
# BUILD INTERNAL HARDWARE (PCBs, ESP32-S3, LiPo, SPEAKER, SCREENS, FFC HINGE)
# =============================================================================
def build_hinge_pins(col, mats):
    """
    Pair of 3D-printed snap-in compliant click-detent split axle pins (exported as lunacade-hinge-pins.stl).
    - Flush outer cap (Ø8.4mm x 1.4mm) seats cleanly inside the bottom knuckle counterbore
    - Dual-flat anti-rotation shank (Ø6.0mm, 4.8mm across flats) keys into bottom knuckle (0.20mm clearance)
    - Compliant PETG split-fork head with radial click-detent cam lobes (0° closed / 130° open)
    - Chamfered barbed snap-fit retention clip locks behind the internal Ø7.2mm FFC chamber step
    """
    pins = []
    for side, sign in [("L", -1.0), ("R", 1.0)]:
        # Main Ø6.0mm axle shaft (X = +-29.0 .. +-12.4, length 16.6mm)
        pin = make_cylinder(f"hinge_pin_{side}", 3.00, 16.6, cx=sign * 20.7, cy=45.5, z0=17.5, segs=28, axis='X', col=col)

        # Dual anti-rotation flats on the bottom-knuckle shank (X = +-28.9 .. +-18.25)
        for z_sign in (-1.0, 1.0):
            flat_cut = make_box(
                f"pin_flat_{side}_{int(z_sign)}",
                10.8, 7.0, 2.0,
                cx=sign * 23.6, cy=45.5,
                z0=(17.5 + 2.40) if z_sign > 0 else (17.5 - 2.40 - 2.0),
                col=col,
            )
            bool_op(pin, flat_cut, 'DIFFERENCE')

        # Flush outer cap (X = +-30.0 .. +-28.6, length 1.4mm, subtle 0.25mm outer chamfer)
        r_neg, r_pos = (3.95, 4.20) if sign < 0 else (4.20, 3.95)
        cap = make_tapered_cylinder(f"pin_cap_{side}", r_neg, r_pos, 1.4, cx=sign * 29.3, cy=45.5, z0=17.5, segs=28, axis='X', col=col)
        bool_op(pin, cap, 'UNION')

        # Radial click-detent cam lobes on upper & lower compliant prongs (X = +-17.3 .. +-13.1)
        for z_sign in (-1.0, 1.0):
            lobe = make_cylinder(
                f"pin_lobe_{side}_{int(z_sign)}",
                0.52, 4.2,
                cx=sign * 15.2, cy=45.5, z0=17.5 + z_sign * 2.96,
                segs=16, axis='X', col=col,
            )
            bool_op(pin, lobe, 'UNION')

        # Barbed snap-fit retention clip at inner tip (X = +-12.6 .. +-11.4, tapering from R=3.50mm barb to R=2.65mm nose)
        rn_neg, rn_pos = (3.50, 2.65) if sign < 0 else (2.65, 3.50)
        barb = make_tapered_cylinder(f"pin_barb_{side}", rn_neg, rn_pos, 1.2, cx=sign * 12.0, cy=45.5, z0=17.5, segs=28, axis='X', col=col)
        bool_op(pin, barb, 'UNION')

        # Compliant PETG split-fork spring slot (1.20mm gap + stress-relief hole at X = +-20.5)
        slot = make_box(f"pin_slot_{side}", 9.6, 10.0, 1.20, cx=sign * 15.7, cy=45.5, z0=17.5 - 0.60, col=col)
        bool_op(pin, slot, 'DIFFERENCE')
        relief = make_cylinder(f"pin_relief_{side}", 0.75, 10.0, cx=sign * 20.5, cy=45.5, z0=17.5, segs=18, axis='Y', col=col)
        bool_op(pin, relief, 'DIFFERENCE')

        assign_mat(pin, mats["ShoulderSlate"])
        set_smooth(pin)
        pins.append(pin)
    return pins

def build_main_pcb_assembly(col, mats):
    """Main PCB (144 x 88 x 1.6 mm at Z=8.8..10.4 mm) with ESP32-S3, ICs, USB-C, microSD, switches, and joystick modules."""
    objs = []
    pcb = make_rounded_prism("main_pcb", 144.0, 88.0, 1.6, corner_r=6.0, z0=8.8, segs=8, col=col)
    assign_mat(pcb, mats["PCBGreen"])
    objs.append(pcb)

    # 6x M2 gold mounting rings
    for i, (hx, hy) in enumerate([(-67, 39), (67, 39), (-67, -39), (67, -39), (-20, -39), (20, -39)]):
        pad = make_cylinder(f"pcb_pad_{i}", 2.2, 1.7, cx=hx, cy=hy, z0=8.75, segs=18, col=col)
        assign_mat(pad, mats["CopperGold"])
        objs.append(pad)

    # ESP32-S3-WROOM-1-N16R8 at (kx=100, ky=26 -> X=+28, Y=+18)
    s3_sub = make_box("esp32_pcb", 18.0, 25.5, 0.8, cx=28.0, cy=20.5, z0=10.4, col=col)
    assign_mat(s3_sub, mats["PCBDark"])
    objs.append(s3_sub)
    s3_can = make_box("esp32_shield", 16.5, 18.0, 2.4, cx=28.0, cy=17.5, z0=11.2, bevel=0.3, col=col)
    assign_mat(s3_can, mats["MetalShield"])
    objs.append(s3_can)

    # Key ICs (PCA9555, TSC2007, MAX98357A, TP4056, TPS63020, 1.5uH Inductor)
    ics = [
        ("U2_PCA9555", -24.0, 14.0, 7.8, 4.4, 1.2, "ICBlack"),
        ("U3_TSC2007", -24.0, -6.0, 5.0, 4.4, 1.2, "ICBlack"),
        ("U4_MAX98357", 28.0, -8.0, 3.2, 3.2, 1.0, "ICBlack"),
        ("U5_TP4056", -18.0, -22.0, 5.0, 4.0, 1.4, "ICBlack"),
        ("U6_TPS63020", 16.0, -22.0, 3.2, 3.2, 1.0, "ICBlack"),
        ("L1_1u5H", 26.0, -22.0, 4.2, 4.2, 2.0, "MetalDark"),
        ("J3_FFC24", 0.0, 37.0, 14.5, 4.2, 1.8, "ButtonCharcoal"),
    ]
    for name, ix, iy, iw, idp, ih, mkey in ics:
        ic = make_box(name, iw, idp, ih, cx=ix, cy=iy, z0=10.4, bevel=0.15, col=col)
        assign_mat(ic, mats[mkey])
        objs.append(ic)

    # USB-C metal shell at (0, -40.5, Z=10.4..13.6)
    usbc = make_rounded_prism("J1_USBC", 9.0, 7.4, 3.2, corner_r=1.2, z0=10.4, cx=0.0, cy=-40.8, segs=4, col=col)
    assign_mat(usbc, mats["MetalShield"])
    objs.append(usbc)

    # microSD metal slot at (+60, -28, Z=10.4..12.6)
    sd = make_box("J2_microSD", 14.5, 14.0, 2.0, cx=64.0, cy=-28.0, z0=10.4, bevel=0.2, col=col)
    assign_mat(sd, mats["MetalShield"])
    objs.append(sd)

    # Tactile switches on PCB
    sw_coords = [
        (-54, 24), (-54, 8), (-62, 16), (-46, 16),
        (54, 24), (54, 8), (46, 16), (62, 16),
        (-54, 38), (54, 38), (-28, -34), (-14, -34), (14, -34),
    ]
    for idx, (sx, sy) in enumerate(sw_coords):
        sw = make_box(f"sw_{idx}", 5.0, 5.0, 1.5, cx=sx, cy=sy, z0=10.4, col=col)
        assign_mat(sw, mats["MetalShield"])
        objs.append(sw)

    # Dual Analog Stick Modules under thumbsticks at (-54, -12) and (+54, -12)
    for side, sx in [("L", -54.0), ("R", 54.0)]:
        mod = make_box(f"stick_mod_{side}", 16.0, 16.0, 4.2, cx=sx, cy=-12.0, z0=10.4, bevel=0.3, col=col)
        assign_mat(mod, mats["MetalDark"])
        objs.append(mod)

    return objs

def build_battery_and_speaker(col, mats):
    """3000 mAh LiPo pouch (80 x 50 x 6.0 mm at Z=2.3..8.3) + 8-ohm oval speaker (28 x 16 x 4.5 mm)."""
    objs = []
    # LiPo pouch
    batt = make_rounded_prism("lipo_3000mah", 80.0, 50.0, 5.8, corner_r=2.5, z0=2.3, cx=-8.0, cy=-2.0, bevel=0.8, segs=6, col=col)
    assign_mat(batt, mats["LiPoSilver"])
    set_smooth(batt)
    objs.append(batt)

    # Yellow Kapton protection tape strip on LiPo edge
    tape = make_box("lipo_kapton", 80.4, 8.0, 6.0, cx=-8.0, cy=-24.0, z0=2.2, bevel=0.2, col=col)
    assign_mat(tape, mats["KaptonAmber"])
    objs.append(tape)

    # Red & black JST leads
    w_red = make_cylinder("wire_red", 0.7, 20.0, cx=-38.0, cy=-34.0, z0=5.2, segs=12, axis='Y', col=col)
    w_blk = make_cylinder("wire_blk", 0.7, 20.0, cx=-41.0, cy=-34.0, z0=5.2, segs=12, axis='Y', col=col)
    assign_mat(w_red, mats["WireRed"])
    assign_mat(w_blk, mats["WireBlack"])
    objs.extend([w_red, w_blk])

    # 8-ohm 1W Speaker at (+44, -26, Z=2.4..6.8)
    spk = make_rounded_prism("speaker_8ohm", 28.0, 16.0, 4.4, corner_r=4.0, z0=2.4, cx=44.0, cy=-26.0, bevel=0.5, segs=8, col=col)
    assign_mat(spk, mats["ICBlack"])
    set_smooth(spk)
    objs.append(spk)
    mag = make_cylinder("speaker_mag", 5.5, 1.2, cx=44.0, cy=-26.0, z0=6.8, segs=24, col=col)
    assign_mat(mag, mats["MetalShield"])
    objs.append(mag)

    return objs

def build_bottom_display(col, mats):
    """3.2" 320x240 IPS Display module (77 x 56 x 3.2 mm at Z=13.5..16.7 mm, centered at 0, -2)."""
    objs = []
    frame = make_rounded_prism("bot_lcd_frame", 77.0, 56.0, 2.8, corner_r=1.5, z0=13.5, cx=0.0, cy=-2.0, bevel=0.2, segs=4, col=col)
    assign_mat(frame, mats["LCDFrame"])
    objs.append(frame)

    glass = make_rounded_prism("bot_lcd_glass", 73.0, 53.0, 0.5, corner_r=1.2, z0=16.3, cx=0.0, cy=-2.0, segs=4, col=col)
    assign_mat(glass, mats["BezelBlack"])
    objs.append(glass)

    panel = make_textured_quad("bot_lcd_active", 65.5, 49.0, 0.0, -2.0, 16.86, mats["ScreenBottom"], col=col)
    objs.append(panel)
    return objs

def build_hinge_internals(col, mats):
    """24-pin 0.5mm FFC Kapton rolling C-loop routed through the hollow Ø7.2mm printed hinge barrel."""
    objs = []

    # 24-pin FFC ribbon rolling loop (12.5 mm wide, curving around hinge axis Y=45.5, Z=17.5)
    mesh = bpy.data.meshes.new("ffc_24pin_ribbon")
    obj = bpy.data.objects.new("ffc_24pin_ribbon", mesh)
    bm = bmesh.new()
    hw = 6.25 * MM
    # Build smooth curved ribbon profile from Main PCB J3 (Y=37, Z=11.5) around hinge barrel (Y=45.5, Z=17.5, R=2.8)
    pts_yz = []
    pts_yz.append((37.0, 11.4))
    pts_yz.append((42.5, 11.8))
    for i in range(19):
        ang = -math.pi * 0.5 + math.pi * (i / 18.0)
        py = 45.5 + 3.0 * math.cos(ang)
        pz = 17.5 + 3.0 * math.sin(ang)
        pts_yz.append((py, pz))
    pts_yz.append((38.0, 21.8))

    thick = 0.25 * MM
    rings = []
    for py, pz in pts_yz:
        v0 = bm.verts.new((-hw, py * MM, pz * MM))
        v1 = bm.verts.new((hw, py * MM, pz * MM))
        v2 = bm.verts.new((hw, py * MM, pz * MM + thick))
        v3 = bm.verts.new((-hw, py * MM, pz * MM + thick))
        rings.append((v0, v1, v2, v3))
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new([a[k], a[kn], b[kn], b[k]])
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh); bm.free()
    assign_mat(obj, mats["KaptonAmber"])
    set_smooth(obj)
    link_obj(obj, col)
    objs.append(obj)
    return objs

def build_top_internals(col, mats):
    """
    Inside Top Lid (closed orientation Z = 17.0..26.5 mm):
    - Top 3.5" 480x320 IPS Display (facing -Z when closed, so visible when lid opens!)
    - Top Adapter PCB (74 x 38 x 1.6 mm behind display at Z=22.6..24.2 mm)
    - Outer Lid LUNACADE Logo Decal (on outer top face Z=26.52 mm)
    """
    disp_objs = []
    pcb_objs = []
    decal_objs = []

    # Top 3.5" IPS Display Module (85 x 56 x 3.0 mm, Z = 19.0 .. 22.0 mm, centered at 0, -1)
    frame = make_rounded_prism("top_lcd_frame", 85.0, 56.0, 2.8, corner_r=1.5, z0=19.2, cx=0.0, cy=-1.0, bevel=0.2, segs=4, col=col)
    assign_mat(frame, mats["LCDFrame"])
    disp_objs.append(frame)

    glass = make_rounded_prism("top_lcd_glass", 81.0, 53.0, 0.5, corner_r=1.2, z0=18.8, cx=0.0, cy=-1.0, segs=4, col=col)
    assign_mat(glass, mats["BezelBlack"])
    disp_objs.append(glass)

    # Active display quad facing -Z (downward when closed -> faces user upright when lid opens >90 deg!)
    panel = make_textured_quad("top_lcd_active", 73.4, 49.0, 0.0, -1.0, 18.74, mats["ScreenTop"], flip_y=True, flip_x=False, col=col)
    # Flip face normal to -Z
    bm = bmesh.new()
    bm.from_mesh(panel.data)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(panel.data); bm.free()
    disp_objs.append(panel)

    # Top Adapter PCB (74 x 38 x 1.6 mm at Z=22.4..24.0 mm, centered at 0, +16 near hinge)
    tpcb = make_rounded_prism("top_adapter_pcb", 74.0, 38.0, 1.6, corner_r=3.0, z0=22.4, cx=0.0, cy=16.0, segs=6, col=col)
    assign_mat(tpcb, mats["PCBGreen"])
    pcb_objs.append(tpcb)

    for i, (hx, hy) in enumerate([(-33, 31), (33, 31), (-33, 1), (33, 1)]):
        p = make_cylinder(f"top_pad_{i}", 2.0, 1.7, cx=hx, cy=hy, z0=22.35, segs=16, col=col)
        assign_mat(p, mats["CopperGold"])
        pcb_objs.append(p)

    j1 = make_box("top_J1_FFC24", 14.5, 4.2, 1.8, cx=0.0, cy=29.0, z0=20.6, col=col)
    j2 = make_box("top_J2_FPC40", 22.5, 4.2, 1.8, cx=0.0, cy=5.0, z0=20.6, col=col)
    assign_mat(j1, mats["ButtonCharcoal"])
    assign_mat(j2, mats["ButtonCharcoal"])
    pcb_objs.extend([j1, j2])

    # Outer Lid LUNACADE Logo Decal on outer top surface (Z = 26.53 mm, facing +Z)
    decal = make_textured_quad("lid_logo_decal", 118.0, 74.0, 0.0, 0.0, 26.53, mats["LidDecal"], col=col)
    decal_objs.append(decal)

    return disp_objs, pcb_objs, decal_objs

# =============================================================================
# STL EXPORT & MANIFOLD / BOUNDING-BOX VERIFICATION
# =============================================================================
def export_stl(objs, filename):
    path = os.path.join(STL_DIR, filename)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.wm.stl_export(
        filepath=path,
        export_selected_objects=True,
        global_scale=1000.0,  # meters -> exact millimeters!
        ascii_format=False,
    )
    # Parse binary STL header & vertex bounds to verify exact mm dimensions
    with open(path, "rb") as f:
        f.read(80)
        tri_count = struct.unpack("<I", f.read(4))[0]
        mins = [1e9, 1e9, 1e9]
        maxs = [-1e9, -1e9, -1e9]
        for _ in range(tri_count):
            data = struct.unpack("<12fH", f.read(50))
            for k in range(3):
                vx, vy, vz = data[3 + k*3], data[4 + k*3], data[5 + k*3]
                mins[0] = min(mins[0], vx); maxs[0] = max(maxs[0], vx)
                mins[1] = min(mins[1], vy); maxs[1] = max(maxs[1], vy)
                mins[2] = min(mins[2], vz); maxs[2] = max(maxs[2], vz)
    # Verify watertightness (0 non-manifold & 0 wire edges) on source Blender meshes
    non_manifold_total = 0
    for o in objs:
        bm_chk = bmesh.new()
        bm_chk.from_mesh(o.data)
        non_manifold_total += sum(1 for e in bm_chk.edges if (not e.is_manifold) or e.is_wire)
        bm_chk.free()
    dims = (maxs[0] - mins[0], maxs[1] - mins[1], maxs[2] - mins[2])
    wt_status = "WATERTIGHT" if non_manifold_total == 0 else f"NON-MANIFOLD({non_manifold_total})"
    print(f"STL {filename}: {tri_count} tris, size = {dims[0]:.2f} x {dims[1]:.2f} x {dims[2]:.2f} mm [{wt_status}]")
    return path, tri_count, dims, non_manifold_total


def strip_png_metadata(path):
    """Remove all tEXt / zTXt / iTXt metadata chunks from a PNG so zero local paths leak."""
    with open(path, "rb") as f:
        data = f.read()
    sig = data[:8]
    assert sig == b"\x89PNG\r\n\x1a\n", f"Not a PNG: {path}"
    out = bytearray(sig)
    pos = 8
    removed = 0
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk_end = pos + 12 + length
        if ctype in (b"tEXt", b"zTXt", b"iTXt"):
            removed += 1
        else:
            out.extend(data[pos:chunk_end])
        pos = chunk_end
    with open(path, "wb") as f:
        f.write(out)
    print(f"Stripped {removed} text metadata chunk(s) from {os.path.basename(path)}")

# =============================================================================
# STUDIO LIGHTING, BACKDROP & CAMERA RIG
# =============================================================================
def setup_studio(col):
    # Subtle reflective studio floor plane at Z = 0
    bpy.ops.mesh.primitive_plane_add(size=2.0, location=(0, 0, -0.0002))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    link_obj(floor, col)
    fmat = bpy.data.materials.new("StudioFloorMat")
    fmat.use_nodes = True
    bsdf = fmat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.010, 0.013, 0.026, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.44
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.04
    assign_mat(floor, fmat)

    # Dark studio world with gentle ambient fill
    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.014, 0.019, 0.038, 1.0)
    bg.inputs["Strength"].default_value = 0.30

    def add_area(name, loc, target, energy, size, color=(1, 1, 1)):
        ldata = bpy.data.lights.new(name=name, type='AREA')
        ldata.energy = energy
        ldata.size = size
        ldata.color = color
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        lobj.location = loc
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        lobj.visible_camera = False
        link_obj(lobj, col)
        return lobj

    # Balanced 3-point product studio lighting (angled away from screen specular reflection!)
    add_area("KeySoftbox", (0.48, -0.28, 0.36), (0, 0, 0.02), energy=14.0, size=0.45, color=(1.0, 0.97, 0.94))
    add_area("FillCool", (-0.52, -0.24, 0.28), (0, 0, 0.02), energy=7.0, size=0.50, color=(0.72, 0.88, 1.0))
    add_area("RimCyan", (-0.22, 0.52, 0.28), (0, 0.02, 0.04), energy=12.0, size=0.35, color=(0.40, 0.90, 1.0))
    add_area("RimMagenta", (0.38, 0.44, 0.22), (0, 0.02, 0.03), energy=6.5, size=0.30, color=(0.95, 0.45, 0.85))

    # Camera
    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 58.0
    cam_data.clip_start = 0.005
    cam_data.clip_end = 10.0
    cam = bpy.data.objects.new("StudioCam", cam_data)
    link_obj(cam, col)
    bpy.context.scene.camera = cam

    # Cycles CPU + Denoiser settings
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 96
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transparent_max_bounces = 8
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1066
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
    scene.view_settings.exposure = -0.15

    return cam, floor, bg

def aim_camera(cam, loc, target, lens=58.0):
    cam.data.lens = lens
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

# =============================================================================
# MAIN ASSEMBLY & RENDER PIPELINE
# =============================================================================
def main():
    clear_scene()
    mats = create_materials()

    col_encl = get_or_create_collection("Enclosure")
    col_hw = get_or_create_collection("InternalHardware")
    col_studio = get_or_create_collection("Studio")

    # Build printable enclosure parts (closed reference pose)
    bottom_shell = build_bottom_shell(col_encl, mats)
    bottom_cover = build_bottom_cover(col_encl, mats)
    top_lid = build_top_lid_outer(col_encl, mats)
    top_bezel = build_top_bezel(col_encl, mats)
    btn_objs, cap_objs, all_ctrl_objs = build_controls(col_encl, mats)
    hinge_pin_objs = build_hinge_pins(col_encl, mats)

    # Build internal hardware
    pcb_objs = build_main_pcb_assembly(col_hw, mats)
    batt_objs = build_battery_and_speaker(col_hw, mats)
    bot_disp_objs = build_bottom_display(col_hw, mats)
    hinge_objs = build_hinge_internals(col_hw, mats)
    top_disp_objs, top_pcb_objs, lid_decal_objs = build_top_internals(col_hw, mats)

    # -------------------------------------------------------------------------
    # EXPORT 7 CLEAN WATERTIGHT 3D-PRINTABLE STLs (in exact mm!)
    # -------------------------------------------------------------------------
    print("=== EXPORTING STLs ===")
    export_stl([bottom_shell], "lunacade-bottom-shell.stl")
    export_stl([bottom_cover], "lunacade-bottom-cover.stl")
    export_stl([top_lid], "lunacade-top-lid-outer.stl")
    export_stl([top_bezel], "lunacade-top-bezel.stl")
    export_stl(btn_objs, "lunacade-buttons-set.stl")
    export_stl(cap_objs, "lunacade-thumbstick-caps.stl")
    export_stl(hinge_pin_objs, "lunacade-hinge-pins.stl")

    # -------------------------------------------------------------------------
    # PARENT TOP LID ASSEMBLY TO HINGE PIVOT EMPTY AT (0, 45.5mm, 17.5mm)
    # -------------------------------------------------------------------------
    hinge_pivot = bpy.data.objects.new("HingePivot", None)
    hinge_pivot.location = (0.0, 45.5 * MM, 17.5 * MM)
    link_obj(hinge_pivot, col_encl)
    bpy.context.view_layer.update()  # CRITICAL: update hinge_pivot.matrix_world before computing parent inverse!

    top_group = [top_lid, top_bezel] + top_disp_objs + top_pcb_objs + lid_decal_objs
    for o in top_group:
        o.parent = hinge_pivot
        o.matrix_parent_inverse = hinge_pivot.matrix_world.inverted()

    # Save master .blend file (open at 130 deg default)
    hinge_pivot.rotation_euler = Euler((math.radians(-130.0), 0.0, 0.0), 'XYZ')
    bpy.context.view_layer.update()

    cam, floor, world_bg = setup_studio(col_studio)

    # Save .blend before rendering
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print(f"Saved Blender scene: {BLEND_PATH}")

    # -------------------------------------------------------------------------
    # RENDER 1: HERO OPEN 3/4 PRODUCT SHOT (130 deg open)
    # -------------------------------------------------------------------------
    hinge_pivot.rotation_euler = Euler((math.radians(-130.0), 0.0, 0.0), 'XYZ')
    bpy.context.view_layer.update()
    aim_camera(cam, loc=(0.150, -0.265, 0.168), target=(0.0, 0.010, 0.045), lens=54.0)
    bpy.context.scene.render.filepath = os.path.join(RENDER_DIR, "01_hero_open_3quarter.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered 01_hero_open_3quarter.png")

    # -------------------------------------------------------------------------
    # RENDER 2: CLOSED CLAMSHELL VIEW (0 deg closed, showing outer lid logo & ports)
    # -------------------------------------------------------------------------
    hinge_pivot.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')
    bpy.context.view_layer.update()
    aim_camera(cam, loc=(0.130, -0.185, 0.155), target=(0.0, 0.0, 0.013), lens=56.0)
    bpy.context.scene.render.filepath = os.path.join(RENDER_DIR, "02_closed_clamshell.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered 02_closed_clamshell.png")

    # -------------------------------------------------------------------------
    # RENDER 4 (done before exploding so positions are exact!): CUTAWAY INTERNALS
    # -------------------------------------------------------------------------
    hinge_pivot.rotation_euler = Euler((math.radians(-125.0), 0.0, 0.0), 'XYZ')
    bpy.context.view_layer.update()
    shell_mats_backup = {}
    for s in [bottom_shell, bottom_cover, top_lid, top_bezel]:
        shell_mats_backup[s] = s.data.materials[0]
        assign_mat(s, mats["ShellGhost"])
    for d in lid_decal_objs:
        d.hide_render = True
    aim_camera(cam, loc=(-0.155, -0.265, 0.172), target=(0.0, 0.010, 0.045), lens=54.0)
    bpy.context.scene.render.filepath = os.path.join(RENDER_DIR, "04_cutaway_internals.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered 04_cutaway_internals.png")

    # Restore solid shell materials
    for s, m in shell_mats_backup.items():
        assign_mat(s, m)
    for d in lid_decal_objs:
        d.hide_render = False

    # -------------------------------------------------------------------------
    # RENDER 3: EXPLODED ASSEMBLY VIEW (10 clean vertical layers!)
    # -------------------------------------------------------------------------
    hinge_pivot.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')
    bpy.context.view_layer.update()
    # Unparent top group cleanly keeping world transform for vertical explosion
    for o in top_group:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw

    # Clean studio background for exploded technical illustration
    world_bg.inputs["Color"].default_value = (0.022, 0.030, 0.058, 1.0)
    world_bg.inputs["Strength"].default_value = 0.45
    floor.location.z = -0.058

    def shift_z(objs, dz_mm):
        for o in objs:
            o.location.z += dz_mm * MM

    shift_z([bottom_cover], -44.0)
    shift_z(batt_objs, -26.0)
    shift_z([bottom_shell], -8.0)
    shift_z(pcb_objs, +10.0)
    shift_z(hinge_objs, +24.0)
    shift_z(hinge_pin_objs, +24.0)
    hinge_pin_objs[0].location.x -= 16.0 * MM
    hinge_pin_objs[1].location.x += 16.0 * MM
    shift_z(bot_disp_objs, +32.0)
    shift_z(all_ctrl_objs, +44.0)
    shift_z([top_bezel], +66.0)
    shift_z(top_disp_objs, +84.0)
    shift_z(top_pcb_objs, +104.0)
    shift_z([top_lid] + lid_decal_objs, +132.0)

    bpy.context.view_layer.update()
    aim_camera(cam, loc=(0.375, -0.465, 0.280), target=(0.0, 0.0, 0.052), lens=45.0)
    bpy.context.scene.render.filepath = os.path.join(RENDER_DIR, "03_exploded_assembly.png")
    bpy.ops.render.render(write_still=True)
    print("Rendered 03_exploded_assembly.png")

    for fn in [
        "01_hero_open_3quarter.png",
        "02_closed_clamshell.png",
        "03_exploded_assembly.png",
        "04_cutaway_internals.png",
    ]:
        strip_png_metadata(os.path.join(RENDER_DIR, fn))

    print("ALL DONE!")

if __name__ == "__main__":
    main()
