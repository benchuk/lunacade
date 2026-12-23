#!/usr/bin/env python3
"""
LUNACADE VRML 2.0 (.wrl) 3D Component Model Generator.

Generates detailed, dimensionally accurate VRML 2.0 models for every footprint
used on lunacade-main and lunacade-top PCBs.

Coordinate convention:
  - Input helpers accept PCB-local millimeters:
      +X = right, +Y = PCB-down, +Z = up from F.Cu surface (Z=0 sits flush on PCB)
  - Output VRML coordinates use standard KiCad 3D units:
      1 VRML unit = 0.1 inch = 2.54 mm, and VRML +Y = PCB -Y.
    So with (scale (xyz 1 1 1)) (offset (xyz 0 0 0)) (rotate (xyz 0 0 0)) in KiCad,
    every component sits flush on its exact pads with zero magic offsets.
"""

import math
import os

SCALE = 1.0 / 2.54  # mm -> KiCad VRML units (0.1 inch)
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "3d-models")

# Curated VRML materials tuned for KiCad 9 raytracer
MATERIALS = {
    "epoxy_black":  dict(diff=(0.11, 0.11, 0.12), spec=(0.22, 0.22, 0.24), shin=0.35, amb=0.25),
    "epoxy_dark":   dict(diff=(0.15, 0.15, 0.17), spec=(0.25, 0.25, 0.28), shin=0.30, amb=0.25),
    "plastic_black":dict(diff=(0.09, 0.09, 0.10), spec=(0.18, 0.18, 0.20), shin=0.25, amb=0.22),
    "plastic_ivory":dict(diff=(0.92, 0.90, 0.84), spec=(0.25, 0.25, 0.23), shin=0.25, amb=0.35),
    "plastic_white":dict(diff=(0.94, 0.94, 0.92), spec=(0.20, 0.20, 0.20), shin=0.20, amb=0.35),
    "ceramic_tan":  dict(diff=(0.68, 0.49, 0.30), spec=(0.30, 0.25, 0.20), shin=0.35, amb=0.30),
    "ferrite":      dict(diff=(0.22, 0.22, 0.24), spec=(0.15, 0.15, 0.16), shin=0.18, amb=0.25),
    "pcb_dark":     dict(diff=(0.06, 0.08, 0.09), spec=(0.18, 0.20, 0.22), shin=0.30, amb=0.25),
    "steel":        dict(diff=(0.54, 0.56, 0.60), spec=(0.88, 0.90, 0.94), shin=0.72, amb=0.26),
    "steel_brushed":dict(diff=(0.60, 0.62, 0.66), spec=(0.84, 0.86, 0.90), shin=0.62, amb=0.28),
    "silver":       dict(diff=(0.68, 0.70, 0.74), spec=(0.92, 0.94, 0.97), shin=0.78, amb=0.30),
    "gold":         dict(diff=(0.86, 0.68, 0.22), spec=(0.95, 0.82, 0.40), shin=0.72, amb=0.35),
    "copper":       dict(diff=(0.76, 0.44, 0.24), spec=(0.85, 0.58, 0.36), shin=0.60, amb=0.30),
    "marking":      dict(diff=(0.72, 0.72, 0.74), spec=(0.15, 0.15, 0.15), shin=0.10, amb=0.30),
    "laser_etch":   dict(diff=(0.45, 0.47, 0.50), spec=(0.25, 0.25, 0.28), shin=0.20, amb=0.25),
    "led_red":      dict(diff=(0.88, 0.10, 0.10), spec=(0.90, 0.50, 0.50), shin=0.80, amb=0.35, emis=(0.22, 0.02, 0.02), trans=0.32),
    "led_green":    dict(diff=(0.10, 0.82, 0.22), spec=(0.50, 0.90, 0.55), shin=0.80, amb=0.35, emis=(0.02, 0.20, 0.04), trans=0.32),
    "cavity":       dict(diff=(0.04, 0.04, 0.05), spec=(0.05, 0.05, 0.05), shin=0.05, amb=0.10),
}


class VRMLBuilder:
    def __init__(self, name: str):
        self.name = name
        self.shapes = []

    def _mat_str(self, mat_key: str) -> str:
        m = MATERIALS[mat_key]
        parts = [
            f"diffuseColor {m['diff'][0]:.3f} {m['diff'][1]:.3f} {m['diff'][2]:.3f}",
            f"specularColor {m['spec'][0]:.3f} {m['spec'][1]:.3f} {m['spec'][2]:.3f}",
            f"shininess {m['shin']:.3f}",
            f"ambientIntensity {m['amb']:.3f}",
        ]
        if "emis" in m:
            parts.append(f"emissiveColor {m['emis'][0]:.3f} {m['emis'][1]:.3f} {m['emis'][2]:.3f}")
        if "trans" in m:
            parts.append(f"transparency {m['trans']:.3f}")
        return "Appearance { material Material { " + " ".join(parts) + " } }"

    def box(self, cx: float, cy: float, z0: float, sx: float, sy: float, sz: float, mat: str):
        """Axis-aligned box centered at PCB (cx, cy), spanning Z from z0 to z0+sz (all mm)."""
        cz = z0 + sz * 0.5
        tx, ty, tz = cx * SCALE, -cy * SCALE, cz * SCALE
        bx, by, bz = sx * SCALE, sy * SCALE, sz * SCALE
        self.shapes.append(
            f"Transform {{ translation {tx:.5f} {ty:.5f} {tz:.5f} children [ "
            f"Shape {{ appearance {self._mat_str(mat)} "
            f"geometry Box {{ size {bx:.5f} {by:.5f} {bz:.5f} }} }} ] }}"
        )

    def box_bounds(self, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat: str):
        self.box((x0 + x1) * 0.5, (y0 + y1) * 0.5, z0, abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), mat)

    def _cyl_mesh(self, pts_bot, pts_top, mat: str):
        """Emit a closed smooth IndexedFaceSet cylinder from bottom & top ring points (VRML coords)."""
        n = len(pts_bot)
        # Vertices: 0..n-1 bottom ring, n..2n-1 top ring, 2n bottom center, 2n+1 top center
        bc = tuple(sum(p[k] for p in pts_bot) / n for k in range(3))
        tc = tuple(sum(p[k] for p in pts_top) / n for k in range(3))
        all_pts = list(pts_bot) + list(pts_top) + [bc, tc]
        coord_str = ", ".join(f"{p[0]:.5f} {p[1]:.5f} {p[2]:.5f}" for p in all_pts)
        faces = []
        for i in range(n):
            j = (i + 1) % n
            # Side quad
            faces.append(f"{i} {j} {n + j} {n + i} -1")
            # Bottom cap tri
            faces.append(f"{2 * n} {j} {i} -1")
            # Top cap tri
            faces.append(f"{2 * n + 1} {n + i} {n + j} -1")
        idx_str = ", ".join(faces)
        self.shapes.append(
            f"Shape {{ appearance {self._mat_str(mat)} "
            f"geometry IndexedFaceSet {{ solid FALSE creaseAngle 0.8 "
            f"coord Coordinate {{ point [ {coord_str} ] }} "
            f"coordIndex [ {idx_str} ] }} }}"
        )

    def cyl_z(self, cx: float, cy: float, z0: float, r: float, h: float, mat: str, segs: int = 24):
        """Vertical cylinder (along Z) centered at PCB (cx, cy), Z from z0 to z0+h."""
        vx, vy = cx * SCALE, -cy * SCALE
        vr = r * SCALE
        zb, zt = z0 * SCALE, (z0 + h) * SCALE
        pb, pt = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a) * vr, math.sin(a) * vr
            pb.append((vx + ca, vy + sa, zb))
            pt.append((vx + ca, vy + sa, zt))
        self._cyl_mesh(pb, pt, mat)

    def cyl_y(self, cx: float, cy: float, cz: float, r: float, length: float, mat: str, segs: int = 24):
        """Horizontal cylinder along PCB Y axis (VRML Y axis)."""
        vx, vz = cx * SCALE, cz * SCALE
        vr = r * SCALE
        yb = -(cy - length * 0.5) * SCALE
        yt = -(cy + length * 0.5) * SCALE
        pb, pt = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a) * vr, math.sin(a) * vr
            pb.append((vx + ca, yb, vz + sa))
            pt.append((vx + ca, yt, vz + sa))
        self._cyl_mesh(pb, pt, mat)

    def cyl_x(self, cx: float, cy: float, cz: float, r: float, length: float, mat: str, segs: int = 24):
        """Horizontal cylinder along PCB X axis."""
        vy, vz = -cy * SCALE, cz * SCALE
        vr = r * SCALE
        xb = (cx - length * 0.5) * SCALE
        xt = (cx + length * 0.5) * SCALE
        pb, pt = [], []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ca, sa = math.cos(a) * vr, math.sin(a) * vr
            pb.append((xb, vy + ca, vz + sa))
            pt.append((xt, vy + ca, vz + sa))
        self._cyl_mesh(pb, pt, mat)

    def gull_wing_x(self, x_body: float, x_pad: float, y: float, z_top: float, width: float, thick: float = 0.14, mat: str = "silver"):
        """Realistic 3-segment gull-wing lead extending along X from x_body to x_pad."""
        sign = 1.0 if x_pad > x_body else -1.0
        dist = abs(x_pad - x_body)
        knee = x_body + sign * dist * 0.38
        foot_start = x_body + sign * dist * 0.50
        foot_end = x_pad + sign * 0.22
        # Horizontal shoulder from body to knee
        self.box_bounds(x_body, knee, y - width * 0.5, y + width * 0.5, z_top - thick, z_top, mat)
        # Vertical/stepped leg from knee down to foot
        self.box_bounds(knee, foot_start, y - width * 0.5, y + width * 0.5, 0.0, z_top, mat)
        # Flat solder foot on pad
        self.box_bounds(foot_start, foot_end, y - width * 0.5, y + width * 0.5, 0.0, thick, mat)

    def gull_wing_y(self, x: float, y_body: float, y_pad: float, z_top: float, width: float, thick: float = 0.14, mat: str = "silver"):
        """Realistic 3-segment gull-wing lead extending along Y from y_body to y_pad."""
        sign = 1.0 if y_pad > y_body else -1.0
        dist = abs(y_pad - y_body)
        knee = y_body + sign * dist * 0.38
        foot_start = y_body + sign * dist * 0.50
        foot_end = y_pad + sign * 0.20
        self.box_bounds(x - width * 0.5, x + width * 0.5, y_body, knee, z_top - thick, z_top, mat)
        self.box_bounds(x - width * 0.5, x + width * 0.5, knee, foot_start, 0.0, z_top, mat)
        self.box_bounds(x - width * 0.5, x + width * 0.5, foot_start, foot_end, 0.0, thick, mat)

    def write(self, filename: str):
        os.makedirs(OUT_DIR, exist_ok=True)
        path = os.path.join(OUT_DIR, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"#VRML V2.0 utf8\n# LUNACADE 3D Model: {self.name}\n")
            for s in self.shapes:
                f.write(s + "\n")
        return path


# ---------------------------------------------------------------------------
# 1. ESP32-S3-WROOM-1 (18 x 25.5 x 3.1 mm)
#    Pads: Left X=-9 (Y=-7.8..+8.71), Bottom Y=+10 (X=-7..+6.97), Right X=+9
#    Antenna is at PCB -Y (Y=-14.7..-8.5)
# ---------------------------------------------------------------------------
def build_esp32_s3():
    b = VRMLBuilder("ESP32-S3-WROOM-1")
    # Carrier PCB (18.0 x 25.5 x 0.80 mm)
    b.box_bounds(-9.0, 9.0, -14.7, 10.8, 0.0, 0.80, "pcb_dark")
    # Brushed nickel/steel RF shield can
    b.box_bounds(-8.1, 8.1, -8.1, 9.3, 0.80, 3.05, "steel_brushed")
    # Subtle raised top step on RF shield + laser-etched label band
    b.box_bounds(-7.7, 7.7, -7.7, 8.9, 3.05, 3.12, "steel")
    b.box_bounds(-5.5, 5.5, -2.5, 2.5, 3.12, 3.15, "laser_etch")
    b.box_bounds(-4.2, 4.2, 4.0, 5.2, 3.12, 3.15, "laser_etch")
    # Pin-1 dot on shield corner
    b.cyl_z(-6.6, -6.6, 3.12, 0.45, 0.04, "laser_etch")

    # Gold PCB meander WiFi antenna traces on exposed top section (Y: -14.3 .. -8.6)
    z0, z1 = 0.80, 0.88
    # Feed stub & meander bars
    b.box_bounds(-6.5, -5.8, -13.6, -8.6, z0, z1, "gold")
    b.box_bounds(-6.5, 6.5, -13.6, -12.9, z0, z1, "gold")
    b.box_bounds(5.8, 6.5, -13.6, -10.8, z0, z1, "gold")
    b.box_bounds(1.5, 6.5, -11.5, -10.8, z0, z1, "gold")
    b.box_bounds(1.5, 2.2, -11.5, -9.2, z0, z1, "gold")
    b.box_bounds(-3.0, 2.2, -9.9, -9.2, z0, z1, "gold")
    b.box_bounds(-3.0, -2.3, -12.0, -9.2, z0, z1, "gold")
    # Ground reference strip at base of antenna
    b.box_bounds(-8.4, 8.4, -8.5, -8.2, z0, z1, "copper")

    # Castellated pads along Left, Right, and Bottom edges
    for i in range(14):
        y = -7.8 + i * 1.27
        b.box(-9.05, y, 0.0, 0.55, 0.72, 0.82, "gold")
        b.box(9.05, y, 0.0, 0.55, 0.72, 0.82, "gold")
    for i in range(12):
        x = -7.0 + i * 1.27
        b.box(x, 10.65, 0.0, 0.72, 0.55, 0.82, "gold")

    b.write("ESP32-S3-WROOM-1.wrl")


# ---------------------------------------------------------------------------
# 2. USB-C Receptacle (TYPE-C-31-M-12)
#    Pads: 8 pins X=-3.5..+3.5 at Y=0. Port opens toward +Y (bottom edge Y=88).
# ---------------------------------------------------------------------------
def build_usb_c():
    b = VRMLBuilder("USB_C_Receptacle")
    y0, y1 = -1.9, 4.9  # 6.8 mm deep
    r_side = 1.58       # 3.16 mm tall stadium profile
    w_flat = 5.78       # total width = 5.78 + 2*1.58 = 8.94 mm

    # Rounded stainless steel outer shell (flat core + 2 side cylinders)
    b.box_bounds(-w_flat * 0.5, w_flat * 0.5, y0, y1, 0.0, r_side * 2, "steel")
    b.cyl_y(-w_flat * 0.5, (y0 + y1) * 0.5, r_side, r_side, y1 - y0, "steel")
    b.cyl_y(w_flat * 0.5, (y0 + y1) * 0.5, r_side, r_side, y1 - y0, "steel")

    # Dark recessed cavity at front (+Y) opening
    b.box_bounds(-3.3, 3.3, y1 - 3.6, y1 + 0.04, 0.42, 2.74, "cavity")
    b.cyl_y(-3.3, y1 - 1.78, r_side, 1.16, 3.64, "cavity")
    b.cyl_y(3.3, y1 - 1.78, r_side, 1.16, 3.64, "cavity")

    # Centered black plastic tongue with gold contacts inside cavity
    b.box_bounds(-3.2, 3.2, y1 - 3.5, y1 - 0.5, 1.26, 1.90, "plastic_black")
    for i in range(8):
        px = -2.45 + i * 0.70
        b.box(px, y1 - 1.9, 1.90, 0.28, 2.4, 0.06, "gold")

    # Rear black insulator block
    b.box_bounds(-4.0, 4.0, y0 - 0.3, y0 + 0.5, 0.15, 2.6, "plastic_black")

    # 8 rear SMT silver pins onto exact pads at Y=0 (extending slightly back to pads)
    for i in range(8):
        px = -3.5 + i * 1.0
        b.box(px, 0.0, 0.0, 0.38, 1.4, 0.18, "silver")

    # 4 side shield retention tabs
    for sx in (-4.55, 4.55):
        for sy in (-0.8, 2.8):
            b.box(sx, sy, -0.4, 0.35, 1.1, 1.6, "steel")

    b.write("USB_C_Receptacle.wrl")


# ---------------------------------------------------------------------------
# 3. MicroSD TF-01A Push-Push Cage
#    Pads: 9 pads X=-4.4..+4.4 at Y=0.
#    Cage sits at X:-6.8..+6.8, Y:-10.2..+1.2 (clear of all neighbors).
# ---------------------------------------------------------------------------
def build_microsd():
    b = VRMLBuilder("MicroSD_TF01A")
    # Dark plastic inner base
    b.box_bounds(-6.6, 6.6, -10.0, 0.9, 0.0, 1.60, "plastic_black")
    # Stainless steel outer shell (top & side walls)
    b.box_bounds(-6.9, 6.9, -10.2, 1.1, 1.55, 1.90, "steel_brushed")
    b.box_bounds(-6.9, -6.5, -10.2, 1.1, 0.0, 1.90, "steel")
    b.box_bounds(6.5, 6.9, -10.2, 1.1, 0.0, 1.90, "steel")
    # Stamped spring/detent accents on top cover
    b.box_bounds(-4.5, -2.0, -7.2, -3.5, 1.90, 1.98, "steel")
    b.box_bounds(2.0, 4.5, -7.2, -3.5, 1.90, 1.98, "steel")
    b.box_bounds(-1.4, 1.4, -8.5, -6.0, 1.90, 1.96, "laser_etch")
    # Card slot opening cavity on the -Y side (card inserts cleanly)
    b.box_bounds(-5.6, 5.6, -10.28, -9.2, 0.25, 1.45, "cavity")
    # 9 silver gull-wing pins on exact pads at Y=0
    for i in range(9):
        px = -4.4 + i * 1.1
        b.gull_wing_y(px, -0.5, 0.0, 0.45, 0.42, 0.14, "silver")
    # 4 corner metal hold-down feet
    for sx in (-6.95, 6.95):
        for sy in (-9.4, 0.4):
            b.box(sx, sy, 0.0, 0.6, 1.2, 0.22, "silver")

    b.write("MicroSD_TF01A.wrl")


# ---------------------------------------------------------------------------
# 4 & 5. FPC ZIF Connectors (24P and 40P, 0.5 mm pitch)
#        Pads along X at Y=0.
# ---------------------------------------------------------------------------
def build_fpc(pins: int, filename: str):
    b = VRMLBuilder(f"FPC_{pins}P_0.5mm")
    pitch = 0.5
    span = (pins - 1) * pitch
    w_body = span + 4.0
    # Ivory ZIF housing
    b.box_bounds(-w_body * 0.5, w_body * 0.5, -2.5, 1.7, 0.0, 1.85, "plastic_ivory")
    # Dark cable entry slot at front (-Y)
    b.box_bounds(-span * 0.5 - 0.6, span * 0.5 + 0.6, -2.56, -1.6, 0.45, 1.25, "cavity")
    # Black flip-lock actuator bar on top/back
    b.box_bounds(-span * 0.5 - 0.9, span * 0.5 + 0.9, -0.8, 1.4, 1.55, 2.15, "plastic_black")
    # Metal side retention ears
    for sx in (-w_body * 0.5 - 0.25, w_body * 0.5 + 0.25):
        b.box(sx, -0.4, 0.0, 0.55, 2.2, 0.25, "silver")
        b.box(sx, -0.4, 0.25, 0.35, 1.6, 1.2, "steel")
    # Fine silver pins on every pad
    x_start = -span * 0.5
    for i in range(pins):
        px = x_start + i * pitch
        b.box(px, 0.0, 0.0, 0.22, 1.15, 0.16, "silver")
        b.box(px, 1.6, 0.0, 0.20, 0.45, 0.40, "silver")

    b.write(filename)


# ---------------------------------------------------------------------------
# 6. JST-PH 2-Pin Vertical Shrouded Connector (2.0 mm pitch)
#    Pads: thru-hole at X=-1.0, +1.0, Y=0.
# ---------------------------------------------------------------------------
def build_jst_ph_2p():
    b = VRMLBuilder("JST_PH_2P_SMD")
    # Base floor
    b.box_bounds(-2.95, 2.95, -2.25, 2.25, 0.0, 1.2, "plastic_ivory")
    # 4 hollow shroud walls (Z: 1.2..6.0)
    b.box_bounds(-2.95, -2.25, -2.25, 2.25, 1.2, 6.0, "plastic_ivory")  # left
    b.box_bounds(2.25, 2.95, -2.25, 2.25, 1.2, 6.0, "plastic_ivory")    # right
    b.box_bounds(-2.95, 2.95, -2.25, -1.55, 1.2, 6.0, "plastic_ivory")  # back
    # Front wall with central polarization slot
    b.box_bounds(-2.95, -0.9, 1.55, 2.25, 1.2, 6.0, "plastic_ivory")
    b.box_bounds(0.9, 2.95, 1.55, 2.25, 1.2, 6.0, "plastic_ivory")
    b.box_bounds(-0.9, 0.9, 1.55, 2.25, 1.2, 2.8, "plastic_ivory")
    # 2 square vertical pins (thru-hole tail + mating pin)
    for px in (-1.0, 1.0):
        b.box(px, 0.0, -1.5, 0.50, 0.50, 6.3, "silver")

    b.write("JST_PH_2P_SMD.wrl")


# ---------------------------------------------------------------------------
# 7 & 8. Pin Headers (1x04 @ 2.54mm pitch, 1x18 @ 2.0mm pitch)
# ---------------------------------------------------------------------------
def build_pin_header(pins: int, pitch: float, filename: str):
    b = VRMLBuilder(f"PinHeader_1x{pins}")
    span = (pins - 1) * pitch
    x0 = -span * 0.5
    base_w = span + pitch
    base_d = min(2.54, pitch + 0.3)
    # Segmented black plastic insulator
    for i in range(pins):
        px = x0 + i * pitch
        b.box(px, 0.0, 0.0, pitch - 0.14, base_d, 2.54, "plastic_black")
    b.box(0.0, 0.0, 0.0, base_w - 0.2, base_d - 0.3, 2.40, "plastic_black")
    # Gold square pins
    pin_w = 0.64 if pitch >= 2.5 else 0.50
    for i in range(pins):
        px = x0 + i * pitch
        b.box(px, 0.0, -2.0, pin_w, pin_w, 10.2, "gold")

    b.write(filename)


# ---------------------------------------------------------------------------
# 9..15. ICs (TSSOP-24, TSSOP-16, QFN-16, VSON-10, ESOP-8, SOT-23-6, SOT-23-3)
# ---------------------------------------------------------------------------
def build_soic_tssop(name: str, filename: str, pins_per_side: int, pitch: float,
                     pad_x: float, body_w: float, body_l: float, body_h: float,
                     lead_w: float, z_standoff: float = 0.10):
    b = VRMLBuilder(name)
    # Main matte charcoal epoxy body + chamfered top
    b.box(0.0, 0.0, z_standoff, body_w, body_l, body_h * 0.85, "epoxy_black")
    b.box(0.0, 0.0, z_standoff + body_h * 0.85, body_w - 0.3, body_l - 0.3, body_h * 0.15, "epoxy_dark")
    # Pin-1 dot near (-X, -Y)
    b.cyl_z(-body_w * 0.5 + 0.8, -body_l * 0.5 + 0.9, z_standoff + body_h, 0.32, 0.04, "marking")
    # Subtle laser marking line
    b.box(0.0, 0.0, z_standoff + body_h, body_w * 0.45, body_l * 0.40, 0.02, "laser_etch")

    # Gull-wing leads on left and right
    y0 = -0.5 * (pins_per_side - 1) * pitch
    z_lead = z_standoff + body_h * 0.45
    for i in range(pins_per_side):
        py = y0 + i * pitch
        b.gull_wing_x(-body_w * 0.5, -pad_x, py, z_lead, lead_w, 0.14, "silver")
        b.gull_wing_x(body_w * 0.5, pad_x, py, z_lead, lead_w, 0.14, "silver")

    b.write(filename)


def build_qfn_vson(name: str, filename: str, pins_per_side: int, pitch: float,
                   pad_x: float, body_w: float, body_l: float, body_h: float, lead_w: float):
    b = VRMLBuilder(name)
    b.box(0.0, 0.0, 0.04, body_w, body_l, body_h, "epoxy_black")
    b.cyl_z(-body_w * 0.5 + 0.8, -body_l * 0.5 + 0.8, 0.04 + body_h, 0.30, 0.03, "marking")
    b.box(0.0, 0.0, 0.04 + body_h, body_w * 0.50, body_l * 0.35, 0.02, "laser_etch")
    # Wettable flank silver contacts flush on pads
    y0 = -0.5 * (pins_per_side - 1) * pitch
    for i in range(pins_per_side):
        py = y0 + i * pitch
        b.box_bounds(-pad_x - 0.35, -body_w * 0.5 + 0.15, py - lead_w * 0.5, py + lead_w * 0.5, 0.0, 0.30, "silver")
        b.box_bounds(body_w * 0.5 - 0.15, pad_x + 0.35, py - lead_w * 0.5, py + lead_w * 0.5, 0.0, 0.30, "silver")

    b.write(filename)


def build_sot23_3():
    b = VRMLBuilder("IC_SOT23_3")
    # Body centered at (0, 0), 2.9 x 1.35 x 0.95 mm
    b.box(0.0, 0.0, 0.08, 2.90, 1.35, 0.95, "epoxy_black")
    b.cyl_z(-0.95, 0.25, 1.03, 0.20, 0.03, "marking")
    # 3 gull-wing leads to exact pads: (-0.95, +1.1), (+0.95, +1.1), (0, -1.1)
    b.gull_wing_y(-0.95, 0.67, 1.1, 0.45, 0.40, 0.14, "silver")
    b.gull_wing_y(0.95, 0.67, 1.1, 0.45, 0.40, 0.14, "silver")
    b.gull_wing_y(0.0, -0.67, -1.1, 0.45, 0.40, 0.14, "silver")
    b.write("IC_SOT23_3.wrl")


# ---------------------------------------------------------------------------
# 16. Tactile Switch SMD (TS-1187A style, 5.1 x 5.1 mm)
#     Pads at X=-2.6, +2.6, Y=0.
# ---------------------------------------------------------------------------
def build_tact_switch():
    b = VRMLBuilder("Tact_Switch_SMD")
    # Dark thermoplastic lower housing
    b.box(0.0, 0.0, 0.0, 5.1, 5.1, 0.80, "plastic_black")
    # Brushed stainless steel top cover plate
    b.box(0.0, 0.0, 0.80, 5.15, 5.15, 0.45, "steel_brushed")
    # 4 corner black plastic boss pins peeking through metal cover
    for sx in (-1.9, 1.9):
        for sy in (-1.9, 1.9):
            b.cyl_z(sx, sy, 1.25, 0.35, 0.10, "plastic_black")
    # Round tactile plunger actuator
    b.cyl_z(0.0, 0.0, 1.25, 1.35, 0.75, "plastic_black")
    b.cyl_z(0.0, 0.0, 2.00, 1.18, 0.12, "epoxy_dark")
    # Silver gull-wing leads onto pads at X=±2.6
    b.gull_wing_x(-2.55, -2.65, 0.0, 0.45, 0.90, 0.18, "silver")
    b.gull_wing_x(2.55, 2.65, 0.0, 0.45, 0.90, 0.18, "silver")
    b.write("Tact_Switch_SMD.wrl")


# ---------------------------------------------------------------------------
# 17. Slide Switch MSK-12C02 (SPDT)
#     Pads at X=-2.0, 0, +2.0, Y=0.
# ---------------------------------------------------------------------------
def build_slide_switch():
    b = VRMLBuilder("Slide_Switch_MSK12C02")
    # Dark base + steel shell
    b.box(0.0, 0.0, 0.0, 6.7, 2.6, 0.45, "plastic_black")
    b.box(0.0, 0.0, 0.45, 6.8, 2.7, 1.05, "steel_brushed")
    # Protruding black slide actuator knob (on top/side)
    b.box(-0.7, 1.9, 0.30, 1.35, 1.6, 1.15, "plastic_black")
    # Subtle grip ridges on actuator
    b.box(-0.7, 2.72, 0.40, 0.90, 0.10, 0.95, "epoxy_dark")
    # 3 silver leads on pads
    for px in (-2.0, 0.0, 2.0):
        b.box(px, 0.0, 0.0, 0.55, 1.1, 0.20, "silver")
    b.write("Slide_Switch_MSK12C02.wrl")


# ---------------------------------------------------------------------------
# 18. Shielded Power Inductor 4020 (4.0 x 4.0 x 2.0 mm)
#     Pads at X=-1.6, +1.6, Y=0.
# ---------------------------------------------------------------------------
def build_inductor_4020():
    b = VRMLBuilder("Inductor_4020")
    # Dark ferrite square body
    b.box(0.0, 0.0, 0.06, 4.0, 4.0, 1.94, "ferrite")
    # Subtle molded core top ring
    b.cyl_z(0.0, 0.0, 2.00, 1.45, 0.05, "epoxy_dark")
    b.box(0.0, 0.0, 2.05, 1.6, 0.45, 0.02, "laser_etch")
    # Wide silver wrap-around end terminals
    b.box(-1.85, 0.0, 0.0, 0.70, 3.2, 0.45, "silver")
    b.box(1.85, 0.0, 0.0, 0.70, 3.2, 0.45, "silver")
    b.write("Inductor_4020.wrl")


# ---------------------------------------------------------------------------
# 19. Diode SMA (SS34 Schottky)
#     Pads at X=-2.0, +2.0, Y=0.
# ---------------------------------------------------------------------------
def build_diode_sma():
    b = VRMLBuilder("Diode_SMA")
    # Molded black epoxy body
    b.box(0.0, 0.0, 0.12, 4.1, 2.6, 2.05, "epoxy_black")
    # Bright silver cathode band near pad 1 (-X)
    b.box(-1.35, 0.0, 0.15, 0.48, 2.64, 2.04, "marking")
    # Silver bent leads touching pads at X=±2.0
    b.gull_wing_x(-2.0, -2.25, 0.0, 1.0, 1.45, 0.22, "silver")
    b.gull_wing_x(2.0, 2.25, 0.0, 1.0, 1.45, 0.22, "silver")
    b.write("Diode_SMA.wrl")


# ---------------------------------------------------------------------------
# 20..22. 0603 Passives & LEDs (Pads at X=-0.8, +0.8, Y=0)
# ---------------------------------------------------------------------------
def build_c_0603():
    b = VRMLBuilder("C_0603")
    b.box(0.0, 0.0, 0.02, 0.92, 0.82, 0.78, "ceramic_tan")
    b.box(-0.66, 0.0, 0.0, 0.42, 0.86, 0.82, "silver")
    b.box(0.66, 0.0, 0.0, 0.42, 0.86, 0.82, "silver")
    b.write("C_0603.wrl")


def build_r_0603():
    b = VRMLBuilder("R_0603")
    b.box(0.0, 0.0, 0.02, 0.92, 0.82, 0.36, "plastic_white")
    b.box(0.0, 0.0, 0.38, 0.90, 0.80, 0.10, "epoxy_black")
    b.box(-0.66, 0.0, 0.0, 0.42, 0.86, 0.48, "silver")
    b.box(0.66, 0.0, 0.0, 0.42, 0.86, 0.48, "silver")
    b.write("R_0603.wrl")


def build_led_0603(color_mat: str, filename: str):
    b = VRMLBuilder(filename.replace(".wrl", ""))
    b.box(0.0, 0.0, 0.0, 1.60, 0.84, 0.28, "plastic_white")
    b.box(-0.72, 0.0, 0.0, 0.30, 0.86, 0.32, "silver")
    b.box(0.72, 0.0, 0.0, 0.30, 0.86, 0.32, "silver")
    # Tiny internal gold die
    b.box(0.0, 0.0, 0.28, 0.28, 0.28, 0.12, "gold")
    # Translucent tinted lens
    b.box(0.0, 0.0, 0.28, 1.00, 0.78, 0.48, color_mat)
    b.write(filename)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    build_esp32_s3()
    build_usb_c()
    build_microsd()
    build_fpc(24, "FPC_24P_0.5mm.wrl")
    build_fpc(40, "FPC_40P_0.5mm.wrl")
    build_jst_ph_2p()
    build_pin_header(4, 2.54, "PinHeader_1x04.wrl")
    build_pin_header(18, 2.00, "PinHeader_1x18.wrl")
    build_soic_tssop("IC_TSSOP24", "IC_TSSOP24.wrl", 12, 0.95, 3.2, 4.4, 11.4, 1.05, 0.32)
    build_soic_tssop("IC_TSSOP16", "IC_TSSOP16.wrl", 8, 0.95, 3.2, 4.4, 7.6, 1.05, 0.32)
    build_qfn_vson("IC_QFN16", "IC_QFN16.wrl", 6, 0.95, 2.6, 4.5, 5.5, 0.85, 0.35)
    build_qfn_vson("IC_VSON10", "IC_VSON10.wrl", 5, 1.00, 2.5, 4.3, 4.7, 0.85, 0.35)
    build_soic_tssop("IC_ESOP8", "IC_ESOP8.wrl", 4, 1.27, 2.7, 3.9, 4.9, 1.40, 0.42, z_standoff=0.15)
    build_soic_tssop("IC_SOT23_6", "IC_SOT23_6.wrl", 3, 1.00, 1.5, 1.8, 2.9, 1.00, 0.35)
    build_sot23_3()
    build_tact_switch()
    build_slide_switch()
    build_inductor_4020()
    build_diode_sma()
    build_c_0603()
    build_r_0603()
    build_led_0603("led_red", "LED_0603_Red.wrl")
    build_led_0603("led_green", "LED_0603_Green.wrl")

    files = sorted(f for f in os.listdir(OUT_DIR) if f.endswith(".wrl"))
    print(f"Generated {len(files)} VRML 2.0 models in {OUT_DIR}:")
    for fn in files:
        sz = os.path.getsize(os.path.join(OUT_DIR, fn))
        print(f"  {fn:28s} ({sz:6d} bytes)")


if __name__ == "__main__":
    main()
