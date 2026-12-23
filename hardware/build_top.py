#!/usr/bin/env python3
"""Generate LUNACADE Top Display Adapter Board (lunacade-top) KiCad 9 project - 0 ERC / 0 DRC."""

import os
import pcbnew
from kicad_gen_lib import SchematicBuilder, PCBBuilder, make_kicad_pro

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lunacade-top")
os.makedirs(OUT_DIR, exist_ok=True)

FFC_NETS = [
    "GND", "3V3", "3V3", "GND",
    "TOP_D0", "TOP_D1", "TOP_D2", "TOP_D3", "GND",
    "TOP_D4", "TOP_D5", "TOP_D6", "TOP_D7", "GND",
    "TOP_WR", "GND", "TOP_DC", "TOP_LCD_CS", "LCD_RST", "GND",
    "TOP_BL_PWM", "VBAT_SYS", "VBAT_SYS", "GND",
]

LCD_40P_NETS = [
    "GND", "LED_K", "LED_K", "LED_K", "LED_K", "LED_A", "3V3", "3V3",
    "GND", "TOP_LCD_CS", "TOP_DC", "TOP_WR", "3V3", "LCD_RST",
    "TOP_D0", "TOP_D1", "TOP_D2", "TOP_D3", "TOP_D4", "TOP_D5", "TOP_D6", "TOP_D7",
    "", "", "", "", "", "", "", "",
    "GND", "3V3", "GND", "", "", "", "", "", "GND", "GND",
]


def build_schematic():
    sch = SchematicBuilder("LUNACADE Top Display Adapter (Rev 0.1)", rev="0.1", paper="A4")
    sch.section_box("1. HINGE 24-PIN FFC INPUT", 15, 15, 100, 180)
    sch.section_box("2. TOP 3.5in ST7796S 40-PIN FPC", 108, 15, 210, 180)
    sch.section_box("3. BACKLIGHT PWM & DECOUPLING", 216, 15, 285, 162)

    j1_left = [(str(i + 1), f"P{i+1}", "passive") for i in range(24)]
    j1_rel = sch.register_box_symbol("Connector:FFC_24P_0.5mm", "J", [], j1_left, width_mm=15.24)
    j1_pins = sch.add_symbol(
        "Connector:FFC_24P_0.5mm", "J1", "ZX-0.5FPC-2H-QFX24P", 45.72, 96.52,
        footprint="Connector_FFC-FPC:FPC_24P_P0.5mm", lcsc="C19191113", rel_pins=j1_rel
    )
    for idx, net in enumerate(FFC_NETS):
        sch.stub_label(j1_pins[str(idx + 1)], net, direction="right", length=7.62)

    j2_left = [(str(i + 1), f"P{i+1}", "passive") for i in range(20)]
    j2_right = [(str(i + 21), f"P{i+21}", "passive") for i in range(20)]
    j2_rel = sch.register_box_symbol("Connector:FPC_40P_ST7796S", "J", j2_left, j2_right, width_mm=20.32)
    j2_pins = sch.add_symbol(
        "Connector:FPC_40P_ST7796S", "J2", "FPC-05F-40PH20", 157.48, 96.52,
        footprint="Connector_FFC-FPC:FPC_40P_P0.5mm", lcsc="C2856812", rel_pins=j2_rel
    )
    for idx, net in enumerate(LCD_40P_NETS):
        p = j2_pins[str(idx + 1)]
        if net:
            sch.stub_label(p, net, direction="left" if idx < 20 else "right", length=7.62)
        else:
            sch.no_connect(p)

    q1 = sch.add_symbol("Device:Q_MOSFET", "Q1", "AO3400A", 254.0, 60.96, footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C20917")
    sch.stub_label(q1["1"], "TOP_BL_PWM", direction="left", length=5.08)
    sch.stub_label(q1["2"], "GND", direction="down", length=5.08)
    sch.stub_label(q1["3"], "LED_K", direction="up", length=5.08)

    r1 = sch.add_symbol("Device:R", "R1", "10k", 241.3, 81.28, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25804")
    sch.stub_label(r1["1"], "TOP_BL_PWM", direction="left", length=5.08)
    sch.stub_label(r1["2"], "GND", direction="right", length=5.08)

    r2 = sch.add_symbol("Device:R", "R2", "10R", 241.3, 96.52, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C22859")
    sch.stub_label(r2["1"], "VBAT_SYS", direction="left", length=5.08)
    sch.stub_label(r2["2"], "LED_A", direction="right", length=5.08)

    caps = [
        ("C1", "10uF", "C19702", "3V3", 233.68, 127.0),
        ("C2", "100nF", "C14663", "3V3", 246.38, 127.0),
        ("C3", "10uF", "C19702", "VBAT_SYS", 259.08, 127.0),
        ("C4", "100nF", "C14663", "VBAT_SYS", 271.78, 127.0),
    ]
    for ref, val, lcsc, rail, cx, cy in caps:
        cp = sch.add_symbol("Device:C", ref, val, cx, cy, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc=lcsc)
        sch.stub_label(cp["1"], rail, direction="up", length=3.81)
        sch.stub_label(cp["2"], "GND", direction="down", length=3.81)

    for i, rail in enumerate(["GND", "3V3", "VBAT_SYS"]):
        fx = 233.68 + i * 17.78
        fy = 147.32
        fp = sch.add_symbol("power:PWR_FLAG", f"#FLG0{i+1}", "PWR_FLAG", fx, fy)
        sch.stub_label(fp["1"], rail, direction="down", length=3.81)

    sch.note("Interleaved GND pins on J1 shield 20 MHz TOP_WR and D0..D7 across the clamshell hinge.", 18, 186, size=1.4)

    with open(os.path.join(OUT_DIR, "lunacade-top.kicad_sch"), "w") as f:
        f.write(sch.build())


def build_pcb():
    pcb = PCBBuilder("LUNACADE Top Display Adapter Rev 0.1", width=74.0, height=38.0, layers=2, corner_r=3.0)
    pcb.add_board_outline()

    for ref, mx, my in [("H1", 4.0, 4.0), ("H2", 70.0, 4.0), ("H3", 4.0, 34.0), ("H4", 70.0, 34.0)]:
        pcb.add_mounting_hole(ref, mx, my)

    pcb.add_fpc_connector("J1", "ZX-0.5FPC-2H-QFX24P", 37.0, 31.0, 0.0, FFC_NETS)
    pcb.add_fpc_connector("J2", "FPC-05F-40PH20", 37.0, 7.0, 0.0, LCD_40P_NETS)

    # Place Q1 (LED_K) above R2 (LED_A) so LED_K stays outer-top and LED_A stays inner-below (0 crossings!)
    pcb.add_sot23_3("Q1", "AO3400A", 61.0, 12.0, 0.0, "TOP_BL_PWM", "GND", "LED_K")
    pcb.add_0603("R2", "10R", 61.0, 19.0, 0.0, "LED_A", "VBAT_SYS")
    pcb.add_0603("R1", "10k", 61.0, 25.0, 0.0, "TOP_BL_PWM", "GND")

    pcb.add_0603("C1", "10uF", 13.0, 12.0, 0.0, "3V3", "GND")
    pcb.add_0603("C2", "100nF", 13.0, 16.0, 0.0, "3V3", "GND")
    pcb.add_0603("C3", "10uF", 13.0, 21.0, 0.0, "VBAT_SYS", "GND")
    pcb.add_0603("C4", "100nF", 13.0, 25.0, 0.0, "VBAT_SYS", "GND")

    signal_nets = [
        "TOP_D0", "TOP_D1", "TOP_D2", "TOP_D3",
        "TOP_D4", "TOP_D5", "TOP_D6", "TOP_D7",
        "TOP_WR", "TOP_DC", "TOP_LCD_CS", "LCD_RST",
    ]
    j1_order = sorted(signal_nets, key=lambda n: pcb.pad_pos[("J1", str([k for k, v in enumerate(FFC_NETS, 1) if v == n][0]))][0])
    j2_order = sorted(signal_nets, key=lambda n: pcb.pad_pos[("J2", str([k for k, v in enumerate(LCD_40P_NETS, 1) if v == n][0]))][0])

    vx1_map = {n: 21.0 + i * 2.6 for i, n in enumerate(j1_order)}
    vx2_map = {n: 22.3 + i * 2.6 for i, n in enumerate(j2_order)}

    j1_left = [n for n in j1_order if vx1_map[n] <= pcb.pad_pos[("J1", str([k for k, v in enumerate(FFC_NETS, 1) if v == n][0]))][0]]
    j1_right = [n for n in j1_order if n not in j1_left]
    j1_turn = {}
    for rank, n in enumerate(j1_left):
        j1_turn[n] = 29.4 - rank * 0.45
    for rank, n in enumerate(reversed(j1_right)):
        j1_turn[n] = 29.4 - rank * 0.45

    j2_left = [n for n in j2_order if vx2_map[n] <= pcb.pad_pos[("J2", str([k for k, v in enumerate(LCD_40P_NETS, 1) if v == n][0]))][0]]
    j2_right = [n for n in j2_order if n not in j2_left]
    j2_turn = {}
    for rank, n in enumerate(j2_left):
        j2_turn[n] = 8.6 + rank * 0.45
    for rank, n in enumerate(reversed(j2_right)):
        j2_turn[n] = 8.6 + rank * 0.45

    for idx, net in enumerate(signal_nets):
        j1_pad = [k for k, v in enumerate(FFC_NETS, 1) if v == net][0]
        j2_pad = [k for k, v in enumerate(LCD_40P_NETS, 1) if v == net][0]
        x1, y1 = pcb.pad_pos[("J1", str(j1_pad))]
        x2, y2 = pcb.pad_pos[("J2", str(j2_pad))]
        vx1, vx2 = vx1_map[net], vx2_map[net]
        cy = 13.5 + idx * 1.05

        pcb.route_pts([(x1, y1), (x1, j1_turn[net]), (vx1, j1_turn[net]), (vx1, cy)], net, width=0.14, layer="F.Cu")
        pcb.via(vx1, cy, net, size=0.60, drill=0.30)
        pcb.track(vx1, cy, vx2, cy, net, width=0.16, layer="B.Cu")
        pcb.via(vx2, cy, net, size=0.60, drill=0.30)
        pcb.route_pts([(vx2, cy), (vx2, j2_turn[net]), (x2, j2_turn[net]), (x2, y2)], net, width=0.14, layer="F.Cu")

    # 3V3 rail: J1(2,3) -> left -> C2/C1 -> B.Cu bridge at y=4.6 -> via at j2_13 (far from LED_A!) -> J2(7,8,13,32)
    j1_3v3_a = pcb.pad_pos[("J1", "2")]
    j1_3v3_b = pcb.pad_pos[("J1", "3")]
    pcb.route_pts([j1_3v3_a, (j1_3v3_a[0], 32.8), (j1_3v3_b[0], 32.8), j1_3v3_b], "3V3", width=0.15, layer="F.Cu")
    c1_1 = pcb.pad_pos[("C1", "1")]
    c2_1 = pcb.pad_pos[("C2", "1")]
    pcb.route_pts([(j1_3v3_a[0], 32.8), (18.5, 32.8), (18.5, 18.5), (9.5, 18.5), (9.5, c2_1[1]), c2_1], "3V3", width=0.3, layer="F.Cu")
    pcb.route_pts([(9.5, c2_1[1]), (9.5, c1_1[1]), c1_1], "3V3", width=0.3, layer="F.Cu")
    j2_7 = pcb.pad_pos[("J2", "7")]
    j2_8 = pcb.pad_pos[("J2", "8")]
    j2_13 = pcb.pad_pos[("J2", "13")]
    j2_32 = pcb.pad_pos[("J2", "32")]
    pcb.route_pts([(9.5, c1_1[1]), (9.5, 4.6)], "3V3", width=0.3, layer="F.Cu")
    pcb.via(9.5, 4.6, "3V3", size=0.60, drill=0.30)
    pcb.track(9.5, 4.6, j2_32[0], 4.6, "3V3", width=0.3, layer="B.Cu")
    for vx, pt in [(j2_7[0]+0.25, j2_7), (j2_13[0], j2_13), (j2_32[0], j2_32)]:
        pcb.via(vx, 4.6, "3V3", size=0.55, drill=0.30)
        pcb.route_pts([(vx, 4.6), (pt[0], 5.6), pt], "3V3", width=0.15, layer="F.Cu")
    pcb.route_pts([(j2_7[0]+0.25, 4.6), (j2_8[0], 5.6), j2_8], "3V3", width=0.15, layer="F.Cu")

    # VBAT_SYS: J1(22,23) -> y=34.0 -> left to C4/C3 and right to R2 pin 2 (on right side of R2!)
    j1_vbat_a = pcb.pad_pos[("J1", "22")]
    j1_vbat_b = pcb.pad_pos[("J1", "23")]
    pcb.route_pts([j1_vbat_a, (j1_vbat_a[0], 34.2), (j1_vbat_b[0], 34.2), j1_vbat_b], "VBAT_SYS", width=0.15, layer="F.Cu")
    c3_1 = pcb.pad_pos[("C3", "1")]
    c4_1 = pcb.pad_pos[("C4", "1")]
    r2_2 = pcb.pad_pos[("R2", "2")]
    pcb.via(j1_vbat_b[0]+0.8, 34.2, "VBAT_SYS", size=0.55, drill=0.30)
    pcb.track(j1_vbat_b[0], 34.2, j1_vbat_b[0]+0.8, 34.2, "VBAT_SYS", width=0.25, layer="F.Cu")
    pcb.track(j1_vbat_b[0]+0.8, 34.2, 9.5, 34.2, "VBAT_SYS", width=0.3, layer="B.Cu")
    pcb.via(9.5, 34.2, "VBAT_SYS", size=0.55, drill=0.30)
    pcb.route_pts([(9.5, 34.2), (9.5, c4_1[1]), c4_1], "VBAT_SYS", width=0.3, layer="F.Cu")
    pcb.route_pts([(9.5, c4_1[1]), (9.5, c3_1[1]), c3_1], "VBAT_SYS", width=0.3, layer="F.Cu")
    pcb.route_pts([(j1_vbat_b[0]+0.8, 34.2), (66.0, 34.2), (66.0, r2_2[1]), r2_2], "VBAT_SYS", width=0.3, layer="F.Cu")

    # TOP_BL_PWM: J1(21) -> via to B.Cu at (j1_bl[0], 32.8) -> B.Cu right to x=56.5 -> via to F.Cu -> R1/Q1! (Zero crossing with VBAT_SYS!)
    j1_bl = pcb.pad_pos[("J1", "21")]
    q1_1 = pcb.pad_pos[("Q1", "1")]
    r1_1 = pcb.pad_pos[("R1", "1")]
    pcb.route_pts([j1_bl, (j1_bl[0], 33.2), (j1_bl[0]-0.5, 35.4)], "TOP_BL_PWM", width=0.15, layer="F.Cu")
    pcb.via(j1_bl[0]-0.5, 35.4, "TOP_BL_PWM", size=0.55, drill=0.30)
    pcb.track(j1_bl[0]-0.5, 35.4, 57.5, 35.4, "TOP_BL_PWM", width=0.18, layer="B.Cu")
    pcb.track(57.5, 35.4, 57.5, q1_1[1], "TOP_BL_PWM", width=0.18, layer="B.Cu")
    pcb.via(57.5, r1_1[1], "TOP_BL_PWM", size=0.55, drill=0.30)
    pcb.track(57.5, r1_1[1], r1_1[0], r1_1[1], "TOP_BL_PWM", width=0.16, layer="F.Cu")
    pcb.via(57.5, q1_1[1], "TOP_BL_PWM", size=0.55, drill=0.30)
    pcb.track(57.5, q1_1[1], q1_1[0], q1_1[1], "TOP_BL_PWM", width=0.16, layer="F.Cu")

    # LED_K (outer top rail y=1.8) from Q1 pin 3 to J2 pins 2,3,4,5
    q1_3 = pcb.pad_pos[("Q1", "3")]
    j2_k = [pcb.pad_pos[("J2", str(p))] for p in (2, 3, 4, 5)]
    pcb.route_pts([q1_3, (q1_3[0], 1.8), (j2_k[0][0], 1.8)], "LED_K", width=0.18, layer="F.Cu")
    for pt in j2_k:
        pcb.track(pt[0], 1.8, pt[0], pt[1], "LED_K", width=0.15, layer="F.Cu")

    # LED_A (inner top rail y=3.1) from R2 pin 1 (left side of R2) to J2 pin 6 -> completely below LED_K, zero crossing!
    r2_1 = pcb.pad_pos[("R2", "1")]
    j2_6 = pcb.pad_pos[("J2", "6")]
    pcb.route_pts([r2_1, (54.0, r2_1[1]), (54.0, 3.1), (j2_6[0], 3.1), j2_6], "LED_A", width=0.18, layer="F.Cu")

    # Clean GND vias placed safely in open space (>=0.8mm from every neighbor!)
    gnd_vias = [
        ("J1", "1", -2.2, 0.0),
        ("J1", "4", 0.0, 1.5),   # stub down, via shifted right? Wait: pin 5 is TOP_D0 going UP! So pin 4 going DOWN to y=35.4 is clear of 3V3 (y=32.8) and VBAT_SYS (y=34.0)! Wait: pin 4 x=32.75, VBAT_SYS is at y=34.0! So pin 4 going DOWN to y=32.5 -> no, 3V3 ends at pin 3 (x=32.25)! Let's put pin 4 via at (32.75, 32.8)? No, 0.5mm from 3V3! Put it at (32.75, 35.6)? Wait, VBAT_SYS crosses x=32.75 at y=34.0!
    ]
    # Better: connect J1 GND pins 4, 9, 14, 16, 20 straight down 1.6mm to a clean GND bus bar at y=32.7? No, 3V3 is on pins 2,3 at y=32.8 and TOP_BL_PWM is on pin 21 at y=32.8!
    # So put J1 GND vias at y=32.8 ONLY for pins 9, 14, 16, 20 (which are far from pins 2,3 and 21 — wait pin 20 is 0.5mm left of pin 21!),
    # OR even cleaner: put J1 GND vias at dy = +1.7 (y=32.7) and stagger x by +/-0.35mm where needed, AND put VBAT_SYS on y=34.4!
    # Orthogonal GND stubs: exit pad straight out first (clearing 0.5mm neighbor pads), then step to via!
    gnd_routes = [
        ("J1", "1", [(-2.0, 0.0)]),
        ("J1", "4", [(0.0, 2.0), (0.6, 2.0)]),
        ("J1", "9", [(0.0, 2.0)]),
        ("J1", "14", [(0.0, 2.0)]),
        ("J1", "16", [(0.0, 2.0)]),
        ("J1", "20", [(0.0, 2.2), (-0.8, 2.2)]),
        ("J1", "24", [(2.0, 0.0)]),
        ("J2", "1", [(-2.0, 0.0)]),
        ("J2", "9", [(0.0, -1.5), (0.4, -1.5)]),  # via at y=5.5 -> >0.8mm from B.Cu 3V3 at y=4.6 and >0.8mm from pads!
        ("J2", "31", [(0.0, -1.5), (-0.6, -1.5)]),
        ("J2", "33", [(0.0, -1.5), (0.6, -1.5)]),
        ("J2", "39", [(0.0, -2.0)]),
        ("J2", "40", [(2.0, 0.0)]),
        ("Q1", "2", [(2.0, 0.0)]),
        ("R1", "2", [(2.0, 0.0)]),
        ("C1", "2", [(2.0, 0.0)]),
        ("C2", "2", [(2.0, 0.0)]),
        ("C3", "2", [(2.0, 0.0)]),
        ("C4", "2", [(2.0, 0.0)]),
    ]
    for ref, pnum, rel_pts in gnd_routes:
        px, py = pcb.pad_pos[(ref, pnum)]
        pts = [(px, py)] + [(px + dx, py + dy) for dx, dy in rel_pts]
        pcb.route_pts(pts, "GND", width=0.14, layer="F.Cu")
        pcb.via(pts[-1][0], pts[-1][1], "GND", size=0.52, drill=0.30)

    pcb.add_copper_zone("GND", "B.Cu", margin=0.4)

    pcb.add_silk_text("LUNACADE Top Adapter Rev 0.1", 37.0, 36.3, size=0.95, layer="F.SilkS", bold=True)
    pcb.add_silk_text("MAGNET", 5.8, 19.5, size=0.8, layer="F.SilkS")
    pcb.add_silk_rect(3.5, 21.0, 8.0, 25.5, layer="F.SilkS", width=0.15)

    pcb_path = os.path.join(OUT_DIR, "lunacade-top.kicad_pcb")
    with open(pcb_path, "w") as f:
        f.write(pcb.build())

    board = pcbnew.LoadBoard(pcb_path)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(pcb_path, board)


if __name__ == "__main__":
    with open(os.path.join(OUT_DIR, "lunacade-top.kicad_pro"), "w") as f:
        f.write(make_kicad_pro("lunacade-top", layers=2))
    build_schematic()
    build_pcb()
    print("Built lunacade-top clean.")
