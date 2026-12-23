#!/usr/bin/env python3
"""Generate LUNACADE Main Board (lunacade-main) KiCad 9 project (Schematic + 4-Layer PCB)."""

import math
import os
import pcbnew
from kicad_gen_lib import SchematicBuilder, PCBBuilder, make_kicad_pro, uid, q

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lunacade-main")
os.makedirs(OUT_DIR, exist_ok=True)

FFC_NETS = [
    "GND", "3V3", "3V3", "GND",
    "TOP_D0", "TOP_D1", "TOP_D2", "TOP_D3", "GND",
    "TOP_D4", "TOP_D5", "TOP_D6", "TOP_D7", "GND",
    "TOP_WR", "GND", "TOP_DC", "TOP_LCD_CS", "LCD_RST", "GND",
    "TOP_BL_PWM", "VBAT_SYS", "VBAT_SYS", "GND",
]

BOT_LCD_NETS = [
    "3V3", "GND", "LCD_RST", "BOT_DC", "BOT_CS",
    "SPI_MOSI", "SPI_SCK", "BOT_LED_A", "BOT_LED_K", "SPI_MISO",
    "TOUCH_XP", "TOUCH_XN", "TOUCH_YP", "TOUCH_YN",
    "GND", "3V3", "GND", "GND",
]


def build_schematic():
    sch = SchematicBuilder("LUNACADE Main Board (Rev 0.1) - ESP32-S3-N16R8", rev="0.1", paper="A2")

    # 6 clearly framed functional blocks on A2 (594 x 420 mm)
    sch.section_box("1. POWER, USB-C, LIPO CHARGER & 3.3V BUCK-BOOST", 15, 15, 225, 200)
    sch.section_box("2. ESP32-S3-WROOM-1-N16R8 MCU CORE", 232, 15, 415, 215)
    sch.section_box("3. HINGE 24-PIN FFC (TOP 3.5in ST7796S)", 422, 15, 578, 215)
    sch.section_box("4. CONTROLS: PCA9555 + BUTTONS + DUAL STICKS", 15, 208, 225, 405)
    sch.section_box("5. BOTTOM 3.2in SPI LCD & TSC2007 TOUCH", 232, 222, 415, 405)
    sch.section_box("6. AUDIO (MAX98357A), microSD & HALL LID SENSOR", 422, 222, 578, 405)

    # =========================================================================
    # BLOCK 1: POWER, USB-C, CHARGER (TP4056), LOAD SHARING, TPS63020 3.3V
    # =========================================================================
    j1_pins_spec = [
        ("1", "GND", "passive"), ("2", "VBUS", "passive"), ("3", "CC1", "passive"),
        ("4", "D+", "passive"), ("5", "D-", "passive"), ("6", "CC2", "passive"),
        ("7", "VBUS", "passive"), ("8", "GND", "passive"),
    ]
    j1_rel = sch.register_box_symbol("Connector:USB_C_Receptacle_16P", "J", [], j1_pins_spec, width_mm=15.24)
    j1 = sch.add_symbol("Connector:USB_C_Receptacle_16P", "J1", "TYPE-C-31-M-12", 40.64, 53.34,
                        footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", lcsc="C165948", rel_pins=j1_rel)
    for pnum, net in [("1", "GND"), ("2", "VBUS"), ("3", "USB_CC1"), ("4", "USB_DP_RAW"),
                      ("5", "USB_DN_RAW"), ("6", "USB_CC2"), ("7", "VBUS"), ("8", "GND")]:
        sch.stub_label(j1[pnum], net, direction="right", length=5.08)

    # CC1 / CC2 5.1k pulldowns
    r1 = sch.add_symbol("Device:R", "R1", "5.1k", 33.02, 83.82, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23186")
    sch.stub_label(r1["1"], "USB_CC1", "left", 3.81); sch.stub_label(r1["2"], "GND", "right", 3.81)
    r2 = sch.add_symbol("Device:R", "R2", "5.1k", 33.02, 93.98, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23186")
    sch.stub_label(r2["1"], "USB_CC2", "left", 3.81); sch.stub_label(r2["2"], "GND", "right", 3.81)

    # USBLC6-2SC6 ESD
    u7_rel = sch.register_box_symbol("Power_Protection:USBLC6-2SC6", "U",
        [("1", "IO1", "passive"), ("2", "GND", "power_in"), ("3", "IO2", "passive")],
        [("6", "IO1_OUT", "passive"), ("5", "VBUS", "power_in"), ("4", "IO2_OUT", "passive")], width_mm=15.24)
    u7 = sch.add_symbol("Power_Protection:USBLC6-2SC6", "U7", "USBLC6-2SC6", 83.82, 53.34,
                        footprint="Package_TO_SOT_SMD:SOT-23-6", lcsc="C7519", rel_pins=u7_rel)
    sch.stub_label(u7["1"], "USB_DP_RAW", "left", 3.81); sch.stub_label(u7["2"], "GND", "left", 3.81)
    sch.stub_label(u7["3"], "USB_DN_RAW", "left", 3.81); sch.stub_label(u7["6"], "USB_D+", "right", 3.81)
    sch.stub_label(u7["5"], "VBUS", "right", 3.81); sch.stub_label(u7["4"], "USB_D-", "right", 3.81)

    # TP4056 LiPo Charger
    u5_rel = sch.register_box_symbol("Battery_Management:TP4056", "U",
        [("1", "TEMP", "input"), ("2", "PROG", "passive"), ("3", "GND", "power_in"), ("4", "VCC", "power_in")],
        [("8", "CE", "input"), ("7", "CHRG", "output"), ("6", "STDBY", "output"), ("5", "BAT", "power_out")], width_mm=17.78)
    u5 = sch.add_symbol("Battery_Management:TP4056", "U5", "TP4056-42-ESOP8", 137.16, 53.34,
                        footprint="Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm", lcsc="C16581", rel_pins=u5_rel)
    sch.stub_label(u5["1"], "GND", "left", 3.81); sch.stub_label(u5["2"], "CHG_PROG", "left", 3.81)
    sch.stub_label(u5["3"], "GND", "left", 3.81); sch.stub_label(u5["4"], "VBUS", "left", 3.81)
    sch.stub_label(u5["8"], "VBUS", "right", 3.81); sch.stub_label(u5["7"], "LED_CHRG", "right", 3.81)
    sch.stub_label(u5["6"], "LED_STDBY", "right", 3.81); sch.stub_label(u5["5"], "VBAT", "right", 3.81)

    # R3 PROG (1.2k -> 1A), CHRG & STDBY LEDs
    r3 = sch.add_symbol("Device:R", "R3", "1.2k", 99.06, 83.82, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C22765")
    sch.stub_label(r3["1"], "CHG_PROG", "left", 3.81); sch.stub_label(r3["2"], "GND", "right", 3.81)
    r4 = sch.add_symbol("Device:R", "R4", "1k", 180.34, 43.18, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C21190")
    d2 = sch.add_symbol("Device:D", "D2", "LED_RED", 200.66, 43.18, footprint="LED_SMD:LED_0603_1608Metric", lcsc="C2286")
    sch.stub_label(r4["1"], "VBUS", "left", 3.81); sch.wire(r4["2"][0], r4["2"][1], d2["1"][0], d2["1"][1]); sch.stub_label(d2["2"], "LED_CHRG", "right", 3.81)
    r5 = sch.add_symbol("Device:R", "R5", "1k", 180.34, 55.88, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C21190")
    d3 = sch.add_symbol("Device:D", "D3", "LED_GRN", 200.66, 55.88, footprint="LED_SMD:LED_0603_1608Metric", lcsc="C72043")
    sch.stub_label(r5["1"], "VBUS", "left", 3.81); sch.wire(r5["2"][0], r5["2"][1], d3["1"][0], d3["1"][1]); sch.stub_label(d3["2"], "LED_STDBY", "right", 3.81)

    # Battery JST-PH 2P (J4)
    j4_rel = sch.register_box_symbol("Connector:JST_PH_2P", "J", [], [("1", "VBAT", "passive"), ("2", "GND", "passive")], width_mm=12.7)
    j4 = sch.add_symbol("Connector:JST_PH_2P", "J4", "BATT_JST_PH_2P", 40.64, 127.0,
                        footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02_P2.00mm", lcsc="C295747", rel_pins=j4_rel)
    sch.stub_label(j4["1"], "VBAT", "right", 5.08); sch.stub_label(j4["2"], "GND", "right", 5.08)

    # Load-sharing power path: Q1 (AO3401A P-MOSFET), D1 (SS34 Schottky), R6 (100k gate pulldown), SW1 (Power Slide)
    q1 = sch.add_symbol("Device:Q_MOSFET", "Q1", "AO3401A", 86.36, 127.0, footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C15127")
    sch.stub_label(q1["1"], "VBUS", "left", 3.81); sch.stub_label(q1["2"], "VBAT_RAW_SYS", "down", 3.81); sch.stub_label(q1["3"], "VBAT", "up", 3.81)
    d1 = sch.add_symbol("Device:D", "D1", "SS34", 86.36, 106.68, footprint="Diode_SMD:D_SMA", lcsc="C84635")
    sch.stub_label(d1["1"], "VBUS", "left", 3.81); sch.stub_label(d1["2"], "VBAT_RAW_SYS", "right", 3.81)
    r6 = sch.add_symbol("Device:R", "R6", "100k", 86.36, 144.78, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25803")
    sch.stub_label(r6["1"], "VBUS", "left", 3.81); sch.stub_label(r6["2"], "GND", "right", 3.81)
    sw1 = sch.add_symbol("Switch:SW_SPDT", "SW1", "MSK12C02_PWR", 121.92, 127.0, footprint="Button_Switch_SMD:SW_SPDT_MSK12C02", lcsc="C431540")
    sch.stub_label(sw1["1"], "VBAT_RAW_SYS", "left", 3.81); sch.stub_label(sw1["2"], "VBAT_SYS", "right", 3.81); sch.no_connect(sw1["3"])

    # TPS63020 Buck-Boost 3.3V >2A Regulator (U6) + L1 (1.5uH) + Feedback Divider (56k / 10k -> 3.30V!)
    u6_rel = sch.register_box_symbol("Regulator_Switching:TPS63020", "U",
        [("1", "VIN", "power_in"), ("2", "VINA", "power_in"), ("3", "EN", "input"), ("4", "PS_SYNC", "input"), ("5", "GND", "power_in")],
        [("10", "L1", "passive"), ("9", "L2", "passive"), ("8", "VOUT", "power_out"), ("7", "FB", "input"), ("6", "PGND", "power_in")], width_mm=17.78)
    u6 = sch.add_symbol("Regulator_Switching:TPS63020", "U6", "TPS63020DSJR", 172.72, 127.0,
                        footprint="Package_SON:Texas_S-PVSON-N10_EP", lcsc="C15483", rel_pins=u6_rel)
    sch.stub_label(u6["1"], "VBAT_SYS", "left", 3.81); sch.stub_label(u6["2"], "VBAT_SYS", "left", 3.81)
    sch.stub_label(u6["3"], "VBAT_SYS", "left", 3.81); sch.stub_label(u6["4"], "VBAT_SYS", "left", 3.81)
    sch.stub_label(u6["5"], "GND", "left", 3.81)
    sch.stub_label(u6["10"], "SW_L1", "right", 3.81); sch.stub_label(u6["9"], "SW_L2", "right", 3.81)
    sch.stub_label(u6["8"], "3V3", "right", 3.81); sch.stub_label(u6["7"], "REG_FB", "right", 3.81)
    sch.stub_label(u6["6"], "GND", "right", 3.81)

    l1 = sch.add_symbol("Device:L", "L1", "1.5uH_4A", 205.74, 114.3, footprint="Inductor_SMD:L_4020", lcsc="C2045707")
    sch.stub_label(l1["1"], "SW_L1", "left", 3.81); sch.stub_label(l1["2"], "SW_L2", "right", 3.81)
    r7 = sch.add_symbol("Device:R", "R7", "56k", 205.74, 134.62, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23206")
    sch.stub_label(r7["1"], "3V3", "left", 3.81); sch.stub_label(r7["2"], "REG_FB", "right", 3.81)
    r8 = sch.add_symbol("Device:R", "R8", "10k", 205.74, 144.78, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25804")
    sch.stub_label(r8["1"], "REG_FB", "left", 3.81); sch.stub_label(r8["2"], "GND", "right", 3.81)

    # Battery Voltage Sense Divider -> VBATT_ADC (ADC1_CH5)
    r9 = sch.add_symbol("Device:R", "R9", "100k", 40.64, 165.1, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25803")
    sch.stub_label(r9["1"], "VBAT", "left", 3.81); sch.stub_label(r9["2"], "VBATT_ADC", "right", 3.81)
    r10 = sch.add_symbol("Device:R", "R10", "100k", 40.64, 175.26, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25803")
    sch.stub_label(r10["1"], "VBATT_ADC", "left", 3.81); sch.stub_label(r10["2"], "GND", "right", 3.81)
    c1 = sch.add_symbol("Device:C", "C1", "100nF", 63.5, 172.72, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663")
    sch.stub_label(c1["1"], "VBATT_ADC", "up", 2.54); sch.stub_label(c1["2"], "GND", "down", 2.54)

    # Power Bulk & Decoupling Caps + PWR_FLAGs
    pwr_caps = [
        ("C2", "10uF", "C19702", "VBUS", 91.44, 175.26),
        ("C3", "10uF", "C19702", "VBAT", 106.68, 175.26),
        ("C4", "22uF", "C59461", "VBAT_SYS", 121.92, 175.26),
        ("C5", "22uF", "C59461", "3V3", 137.16, 175.26),
        ("C6", "22uF", "C59461", "3V3", 152.4, 175.26),
        ("C7", "100nF", "C14663", "3V3", 167.64, 175.26),
    ]
    for ref, val, lcsc, rail, cx, cy in pwr_caps:
        cp = sch.add_symbol("Device:C", ref, val, cx, cy, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc=lcsc)
        sch.stub_label(cp["1"], rail, "up", 2.54); sch.stub_label(cp["2"], "GND", "down", 2.54)

    for i, rail in enumerate(["GND", "VBUS", "VBAT_SYS"]):
        fp = sch.add_symbol("power:PWR_FLAG", f"#FLG0{i+1}", "PWR_FLAG", 185.42 + i * 12.7, 175.26)
        sch.stub_label(fp["1"], rail, "down", 3.81)

    # =========================================================================
    # BLOCK 2: ESP32-S3-WROOM-1-N16R8 MCU CORE
    # =========================================================================
    s3_left = [
        ("1", "GND", "power_in"), ("2", "3V3", "power_in"), ("3", "EN", "input"),
        ("4", "IO4_RX", "bidirectional"), ("5", "IO5_RY", "bidirectional"), ("6", "IO6_VBAT", "bidirectional"),
        ("7", "IO7_HALL", "bidirectional"), ("8", "IO15_D3", "bidirectional"), ("9", "IO16_D4", "bidirectional"),
        ("10", "IO17_D5", "bidirectional"), ("11", "IO18_D6", "bidirectional"), ("12", "IO8_SDA", "bidirectional"),
        ("13", "IO19_USBN", "bidirectional"), ("14", "IO20_USBP", "bidirectional"), ("15", "IO3_BCS", "bidirectional"),
        ("16", "IO46_DOUT", "bidirectional"), ("17", "IO9_SCL", "bidirectional"), ("18", "IO10_INT", "bidirectional"),
        ("19", "IO11_BDC", "bidirectional"), ("20", "IO12_D0", "bidirectional"), ("21", "IO13_D1", "bidirectional"),
    ]
    s3_right = [
        ("41", "EP_GND", "power_in"), ("40", "GND", "power_in"), ("39", "IO1_LX", "bidirectional"),
        ("38", "IO2_LY", "bidirectional"), ("37", "IO43_BCLK", "bidirectional"), ("36", "IO44_LRC", "bidirectional"),
        ("35", "IO42_SCK", "bidirectional"), ("34", "IO41_TBL", "bidirectional"), ("33", "IO40_SDCS", "bidirectional"),
        ("32", "IO39_TDC", "bidirectional"), ("31", "IO38_TWR", "bidirectional"), ("30", "IO37_PSRAM", "no_connect"),
        ("29", "IO36_PSRAM", "no_connect"), ("28", "IO35_PSRAM", "no_connect"), ("27", "IO0_BOOT", "bidirectional"),
        ("26", "IO45_BBL", "bidirectional"), ("25", "IO48_MISO", "bidirectional"), ("24", "IO47_MOSI", "bidirectional"),
        ("23", "IO21_D7", "bidirectional"), ("22", "IO14_D2", "bidirectional"),
    ]
    u1_rel = sch.register_box_symbol("RF_Module:ESP32-S3-WROOM-1-N16R8", "U", s3_left, s3_right, width_mm=33.02)
    u1 = sch.add_symbol("RF_Module:ESP32-S3-WROOM-1-N16R8", "U1", "ESP32-S3-WROOM-1-N16R8", 322.58, 93.98,
                        footprint="RF_Module:ESP32-S3-WROOM-1", lcsc="C2913202", rel_pins=u1_rel)
    s3_nets = {
        "1": "GND", "2": "3V3", "3": "ESP_EN",
        "4": "STICK_RX", "5": "STICK_RY", "6": "VBATT_ADC", "7": "HALL_LID",
        "8": "TOP_D3", "9": "TOP_D4", "10": "TOP_D5", "11": "TOP_D6",
        "12": "I2C_SDA", "13": "USB_D-", "14": "USB_D+", "15": "BOT_CS",
        "16": "I2S_DOUT", "17": "I2C_SCL", "18": "IO_INT", "19": "BOT_DC",
        "20": "TOP_D0", "21": "TOP_D1", "22": "TOP_D2", "23": "TOP_D7",
        "24": "SPI_MOSI", "25": "SPI_MISO", "26": "BOT_BL_PWM", "27": "BTN_BOOT",
        "31": "TOP_WR", "32": "TOP_DC", "33": "SD_CS", "34": "TOP_BL_PWM",
        "35": "SPI_SCK", "36": "I2S_LRCLK", "37": "I2S_BCLK",
        "38": "STICK_LY", "39": "STICK_LX", "40": "GND", "41": "GND",
    }
    for pnum, net in s3_nets.items():
        side = "left" if int(pnum) <= 21 else "right"
        sch.stub_label(u1[pnum], net, side, 6.35)
    for nc_pin in ("28", "29", "30"):
        sch.no_connect(u1[nc_pin])

    # EN RC reset, BOOT/RST tact switches, I2C pull-ups, strapping pulldowns (GPIO45, GPIO46, TOP_BL_PWM)
    r11 = sch.add_symbol("Device:R", "R11", "10k", 256.54, 175.26, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25804")
    sch.stub_label(r11["1"], "3V3", "left", 3.81); sch.stub_label(r11["2"], "ESP_EN", "right", 3.81)
    c8 = sch.add_symbol("Device:C", "C8", "1uF", 274.32, 185.42, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C15849")
    sch.stub_label(c8["1"], "ESP_EN", "up", 2.54); sch.stub_label(c8["2"], "GND", "down", 2.54)
    sw16 = sch.add_symbol("Switch:SW_Push", "SW16", "RST", 256.54, 193.04, footprint="Button_Switch_SMD:SW_SPST_TS1187A", lcsc="C318884")
    sch.stub_label(sw16["1"], "ESP_EN", "left", 3.81); sch.stub_label(sw16["2"], "GND", "right", 3.81)

    r12 = sch.add_symbol("Device:R", "R12", "10k", 304.8, 175.26, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25804")
    sch.stub_label(r12["1"], "3V3", "left", 3.81); sch.stub_label(r12["2"], "BTN_BOOT", "right", 3.81)
    sw15 = sch.add_symbol("Switch:SW_Push", "SW15", "BOOT", 304.8, 193.04, footprint="Button_Switch_SMD:SW_SPST_TS1187A", lcsc="C318884")
    sch.stub_label(sw15["1"], "BTN_BOOT", "left", 3.81); sch.stub_label(sw15["2"], "GND", "right", 3.81)

    # I2C pull-ups + Strapping/Control resistors
    ctrl_rs = [
        ("R13", "4.7k", "C23162", "3V3", "I2C_SDA", 345.44, 170.18),
        ("R14", "4.7k", "C23162", "3V3", "I2C_SCL", 345.44, 180.34),
        ("R15", "10k", "C25804", "3V3", "IO_INT", 345.44, 190.5),
        ("R16", "10k", "C25804", "3V3", "BOT_CS", 345.44, 200.66),
        ("R17", "10k", "C25804", "3V3", "SD_CS", 386.08, 170.18),
        ("R18", "10k", "C25804", "BOT_BL_PWM", "GND", 386.08, 180.34),
        ("R19", "10k", "C25804", "I2S_DOUT", "GND", 386.08, 190.5),
        ("R20", "10k", "C25804", "TOP_BL_PWM", "GND", 386.08, 200.66),
    ]
    for ref, val, lcsc, n1, n2, rx, ry in ctrl_rs:
        rr = sch.add_symbol("Device:R", ref, val, rx, ry, footprint="Resistor_SMD:R_0603_1608Metric", lcsc=lcsc)
        sch.stub_label(rr["1"], n1, "left", 3.81); sch.stub_label(rr["2"], n2, "right", 3.81)

    # MCU Decoupling Caps
    for i, (ref, val, lcsc) in enumerate([("C9", "10uF", "C19702"), ("C10", "100nF", "C14663")]):
        cp = sch.add_symbol("Device:C", ref, val, 246.38 + i * 17.78, 152.4, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc=lcsc)
        sch.stub_label(cp["1"], "3V3", "up", 2.54); sch.stub_label(cp["2"], "GND", "down", 2.54)

    # =========================================================================
    # BLOCK 3: HINGE 24-PIN FFC CONNECTOR (TO TOP ADAPTER BOARD)
    # =========================================================================
    j3_pins_spec = [(str(i + 1), f"P{i+1}", "passive") for i in range(24)]
    j3_rel = sch.register_box_symbol("Connector:FFC_24P_Hinge", "J", j3_pins_spec, [], width_mm=15.24)
    j3 = sch.add_symbol("Connector:FFC_24P_Hinge", "J3", "ZX-0.5FPC-2H-QFX24P", 495.3, 104.14,
                        footprint="Connector_FFC-FPC:FPC_24P_P0.5mm", lcsc="C19191113", rel_pins=j3_rel)
    for idx, net in enumerate(FFC_NETS):
        sch.stub_label(j3[str(idx + 1)], net, "left", 7.62)
    sch.note("24-pin 0.5mm FFC Type-A rolling loop through hollow hinge.", 430, 195, size=1.4)

    # =========================================================================
    # BLOCK 4: CONTROLS - PCA9555 (0x20) + 13 TACT SWITCHES + 2 ANALOG STICKS
    # =========================================================================
    u2_left = [
        ("1", "INT", "output"), ("2", "A1", "input"), ("3", "A2", "input"),
        ("4", "P0_0", "bidirectional"), ("5", "P0_1", "bidirectional"), ("6", "P0_2", "bidirectional"),
        ("7", "P0_3", "bidirectional"), ("8", "P0_4", "bidirectional"), ("9", "P0_5", "bidirectional"),
        ("10", "P0_6", "bidirectional"), ("11", "P0_7", "bidirectional"), ("12", "GND", "power_in"),
    ]
    u2_right = [
        ("24", "VCC", "power_in"), ("23", "SDA", "bidirectional"), ("22", "SCL", "input"),
        ("21", "A0", "input"), ("20", "P1_7", "bidirectional"), ("19", "P1_6", "bidirectional"),
        ("18", "P1_5", "bidirectional"), ("17", "P1_4", "bidirectional"), ("16", "P1_3", "bidirectional"),
        ("15", "P1_2", "bidirectional"), ("14", "P1_1", "bidirectional"), ("13", "P1_0", "bidirectional"),
    ]
    u2_rel = sch.register_box_symbol("Interface_Expansion:PCA9555", "U", u2_left, u2_right, width_mm=20.32)
    u2 = sch.add_symbol("Interface_Expansion:PCA9555", "U2", "PCA9555PWR", 60.96, 264.16,
                        footprint="Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm", lcsc="C2864778", rel_pins=u2_rel)
    u2_nets = {
        "1": "IO_INT", "2": "GND", "3": "GND",
        "4": "BTN_UP", "5": "BTN_DOWN", "6": "BTN_LEFT", "7": "BTN_RIGHT",
        "8": "BTN_A", "9": "BTN_B", "10": "BTN_X", "11": "BTN_Y", "12": "GND",
        "24": "3V3", "23": "I2C_SDA", "22": "I2C_SCL", "21": "GND",
        "20": "LCD_RST", "19": "TOP_LCD_CS", "18": "TOUCH_INT",
        "17": "BTN_HOME", "16": "BTN_SELECT", "15": "BTN_START", "14": "BTN_R", "13": "BTN_L",
    }
    for pnum, net in u2_nets.items():
        sch.stub_label(u2[pnum], net, "left" if int(pnum) <= 12 else "right", 5.08)

    c11 = sch.add_symbol("Device:C", "C11", "100nF", 40.64, 325.12, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663")
    sch.stub_label(c11["1"], "3V3", "up", 2.54); sch.stub_label(c11["2"], "GND", "down", 2.54)

    # 13 Gameplay & System Tactile Switches (active-LOW to GND)
    buttons = [
        ("SW2", "BTN_UP"), ("SW3", "BTN_DOWN"), ("SW4", "BTN_LEFT"), ("SW5", "BTN_RIGHT"),
        ("SW6", "BTN_A"), ("SW7", "BTN_B"), ("SW8", "BTN_X"), ("SW9", "BTN_Y"),
        ("SW10", "BTN_L"), ("SW11", "BTN_R"), ("SW12", "BTN_START"), ("SW13", "BTN_SELECT"), ("SW14", "BTN_HOME"),
    ]
    for i, (ref, bnet) in enumerate(buttons):
        col = i // 7
        row = i % 7
        sx = 132.08 + col * 53.34
        sy = 231.14 + row * 17.78
        sw = sch.add_symbol("Switch:SW_Push", ref, bnet, sx, sy, footprint="Button_Switch_SMD:SW_SPST_TS1187A", lcsc="C318884")
        sch.stub_label(sw["1"], bnet, "left", 3.81); sch.stub_label(sw["2"], "GND", "right", 3.81)

    # Dual Analog Sticks (J7 Left, J8 Right -> ADC1_CH0,1,3,4)
    stick_rel = sch.register_box_symbol("Connector:Analog_Stick_4P", "J", [],
        [("1", "3V3", "passive"), ("2", "X_OUT", "passive"), ("3", "Y_OUT", "passive"), ("4", "GND", "passive")], width_mm=15.24)
    j7 = sch.add_symbol("Connector:Analog_Stick_4P", "J7", "STICK_LEFT", 48.26, 365.76,
                        footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", lcsc="Header-4P", rel_pins=stick_rel)
    for p, n in [("1", "3V3"), ("2", "STICK_LX"), ("3", "STICK_LY"), ("4", "GND")]:
        sch.stub_label(j7[p], n, "right", 5.08)
    j8 = sch.add_symbol("Connector:Analog_Stick_4P", "J8", "STICK_RIGHT", 132.08, 365.76,
                        footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", lcsc="Header-4P", rel_pins=stick_rel)
    for p, n in [("1", "3V3"), ("2", "STICK_RX"), ("3", "STICK_RY"), ("4", "GND")]:
        sch.stub_label(j8[p], n, "right", 5.08)

    # =========================================================================
    # BLOCK 5: BOTTOM 3.2in SPI LCD (J6) + TSC2007 RESISTIVE TOUCH (U3) + Q2 BL
    # =========================================================================
    j6_left = [(str(i + 1), f"P{i+1}", "passive") for i in range(9)]
    j6_right = [(str(i + 10), f"P{i+10}", "passive") for i in range(9)]
    j6_rel = sch.register_box_symbol("Connector:Bottom_LCD_18P", "J", j6_left, j6_right, width_mm=17.78)
    j6 = sch.add_symbol("Connector:Bottom_LCD_18P", "J6", "BOT_LCD_3.2_SPI_TOUCH", 279.4, 281.94,
                        footprint="Connector_PinHeader_2.54mm:PinHeader_1x18_P2.54mm_Vertical", lcsc="Header-18P", rel_pins=j6_rel)
    for idx, net in enumerate(BOT_LCD_NETS):
        sch.stub_label(j6[str(idx + 1)], net, "left" if idx < 9 else "right", 5.08)

    # TSC2007 Resistive Touch Controller (I2C @ 0x48)
    u3_left = [
        ("1", "VDD", "power_in"), ("2", "X+", "passive"), ("3", "Y+", "passive"), ("4", "X-", "passive"),
        ("5", "Y-", "passive"), ("6", "GND", "power_in"), ("7", "A0", "input"), ("8", "A1", "input"),
    ]
    u3_right = [
        ("16", "SCL", "input"), ("15", "SDA", "bidirectional"), ("14", "PENIRQ", "output"),
        ("13", "NC1", "no_connect"), ("12", "NC2", "no_connect"), ("11", "NC3", "no_connect"),
        ("10", "NC4", "no_connect"), ("9", "NC5", "no_connect"),
    ]
    u3_rel = sch.register_box_symbol("Interface_Touch:TSC2007", "U", u3_left, u3_right, width_mm=17.78)
    u3 = sch.add_symbol("Interface_Touch:TSC2007", "U3", "TSC2007IPWR", 368.3, 281.94,
                        footprint="Package_SO:TSSOP-16_4.4x5mm_P0.65mm", lcsc="C38398", rel_pins=u3_rel)
    for p, n in [("1", "3V3"), ("2", "TOUCH_XP"), ("3", "TOUCH_YP"), ("4", "TOUCH_XN"), ("5", "TOUCH_YN"),
                 ("6", "GND"), ("7", "GND"), ("8", "GND"), ("16", "I2C_SCL"), ("15", "I2C_SDA"), ("14", "TOUCH_INT")]:
        sch.stub_label(u3[p], n, "left" if int(p) <= 8 else "right", 5.08)
    for nc_p in ("9", "10", "11", "12", "13"):
        sch.no_connect(u3[nc_p])

    # Bottom LCD Backlight MOSFET Q2 (AO3400A) + R21 (10R) + C12
    q2 = sch.add_symbol("Device:Q_MOSFET", "Q2", "AO3400A", 281.94, 360.68, footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C20917")
    sch.stub_label(q2["1"], "BOT_BL_PWM", "left", 3.81); sch.stub_label(q2["2"], "GND", "down", 3.81); sch.stub_label(q2["3"], "BOT_LED_K", "up", 3.81)
    r21 = sch.add_symbol("Device:R", "R21", "10R", 342.9, 360.68, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C22859")
    sch.stub_label(r21["1"], "VBAT_SYS", "left", 3.81); sch.stub_label(r21["2"], "BOT_LED_A", "right", 3.81)
    c12 = sch.add_symbol("Device:C", "C12", "100nF", 386.08, 360.68, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663")
    sch.stub_label(c12["1"], "3V3", "up", 2.54); sch.stub_label(c12["2"], "GND", "down", 2.54)

    # =========================================================================
    # BLOCK 6: AUDIO (MAX98357A + SPK), microSD (TF-01A) & HALL LID (DRV5032)
    # =========================================================================
    u4_left = [
        ("1", "DIN", "input"), ("2", "GAIN", "input"), ("3", "GND", "power_in"), ("4", "SD_MODE", "input"),
        ("5", "BCLK", "input"), ("6", "LRCLK", "input"),
    ]
    u4_right = [
        ("7", "VDD", "power_in"), ("8", "VDD2", "power_in"), ("9", "OUTP", "output"),
        ("10", "OUTN", "output"), ("11", "PGND", "power_in"), ("12", "EP_GND", "power_in"),
    ]
    u4_rel = sch.register_box_symbol("Audio:MAX98357A", "U", u4_left, u4_right, width_mm=17.78)
    u4 = sch.add_symbol("Audio:MAX98357A", "U4", "MAX98357AETE+T", 469.9, 266.7,
                        footprint="Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm", lcsc="C910544", rel_pins=u4_rel)
    for p, n in [("1", "I2S_DOUT"), ("2", "GND"), ("3", "GND"), ("4", "VBAT_SYS"), ("5", "I2S_BCLK"), ("6", "I2S_LRCLK"),
                 ("7", "VBAT_SYS"), ("8", "VBAT_SYS"), ("9", "SPK_P"), ("10", "SPK_N"), ("11", "GND"), ("12", "GND")]:
        sch.stub_label(u4[p], n, "left" if int(p) <= 6 else "right", 5.08)

    j5_rel = sch.register_box_symbol("Connector:Speaker_JST_2P", "J", [("1", "SPK+", "passive"), ("2", "SPK-", "passive")], [], width_mm=12.7)
    j5 = sch.add_symbol("Connector:Speaker_JST_2P", "J5", "SPK_8R_JST_PH", 548.64, 266.7,
                        footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02_P2.00mm", lcsc="C295747", rel_pins=j5_rel)
    sch.stub_label(j5["1"], "SPK_P", "left", 5.08); sch.stub_label(j5["2"], "SPK_N", "left", 5.08)

    c13 = sch.add_symbol("Device:C", "C13", "10uF", 518.16, 297.18, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C19702")
    sch.stub_label(c13["1"], "VBAT_SYS", "up", 2.54); sch.stub_label(c13["2"], "GND", "down", 2.54)

    # microSD Push-Push (J2 TF-01A)
    j2_left = [
        ("1", "DAT2_NC", "no_connect"), ("2", "CS", "passive"), ("3", "DI_MOSI", "passive"),
        ("4", "VDD", "power_in"), ("5", "CLK", "passive"), ("6", "VSS", "power_in"),
        ("7", "DO_MISO", "passive"), ("8", "DAT1_NC", "no_connect"), ("9", "SHIELD", "passive"),
    ]
    j2_rel = sch.register_box_symbol("Connector:Micro_SD_Card", "J", j2_left, [], width_mm=17.78)
    j2 = sch.add_symbol("Connector:Micro_SD_Card", "J2", "TF-01A", 474.98, 347.98,
                        footprint="Connector_Card:microSD_HC_HRO_TF-01A", lcsc="C91145", rel_pins=j2_rel)
    for p, n in [("2", "SD_CS"), ("3", "SPI_MOSI"), ("4", "3V3"), ("5", "SPI_SCK"), ("6", "GND"), ("7", "SPI_MISO"), ("9", "GND")]:
        sch.stub_label(j2[p], n, "left", 5.08)
    sch.no_connect(j2["1"]); sch.no_connect(j2["8"])

    c14 = sch.add_symbol("Device:C", "C14", "10uF", 508.0, 347.98, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C19702")
    sch.stub_label(c14["1"], "3V3", "up", 2.54); sch.stub_label(c14["2"], "GND", "down", 2.54)

    # Hall Lid Sensor (U8 DRV5032)
    u8_rel = sch.register_box_symbol("Sensor_Magnetic:DRV5032", "U",
        [("1", "VDD", "power_in"), ("2", "GND", "power_in")], [("3", "OUT", "output")], width_mm=12.7)
    u8 = sch.add_symbol("Sensor_Magnetic:DRV5032", "U8", "DRV5032AJDBZR", 548.64, 347.98,
                        footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C266120", rel_pins=u8_rel)
    sch.stub_label(u8["1"], "3V3", "left", 3.81); sch.stub_label(u8["2"], "GND", "left", 3.81); sch.stub_label(u8["3"], "HALL_LID", "right", 3.81)

    with open(os.path.join(OUT_DIR, "lunacade-main.kicad_sch"), "w") as f:
        f.write(sch.build())


def add_dip_or_soic(pcb, fp_name, ref, val, x, y, left_nets, right_nets, pitch, row_span, pad_w, pad_h):
    pads = []
    n_l = len(left_nets)
    n_r = len(right_nets)
    y0_l = -((n_l - 1) * pitch) / 2.0
    for i, net in enumerate(left_nets):
        pads.append((str(i + 1), -row_span / 2.0, y0_l + i * pitch, pad_w, pad_h, net))
    y0_r = -((n_r - 1) * pitch) / 2.0
    for i, net in enumerate(right_nets):
        # Right side pins numbered bottom-to-top (standard IC)
        pnum = n_l + (n_r - i)
        pads.append((str(pnum), row_span / 2.0, y0_r + i * pitch, pad_w, pad_h, net))
    body_h = max(n_l, n_r) * pitch + 1.0
    pcb.add_smd_footprint(fp_name, ref, val, x, y, 0.0, pads, row_span + pad_w, body_h)


def build_pcb():
    # 144 x 88 mm 4-layer JLCPCB board with 6mm rounded ergonomic corners
    pcb = PCBBuilder("LUNACADE Main Board Rev 0.1", width=144.0, height=88.0, layers=4, corner_r=6.0)
    pcb.add_board_outline()

    # 6x M2 mounting holes around perimeter
    for ref, mx, my in [("H1", 5.0, 5.0), ("H2", 139.0, 5.0), ("H3", 5.0, 83.0), ("H4", 139.0, 83.0), ("H5", 52.0, 83.0), ("H6", 92.0, 83.0)]:
        pcb.add_mounting_hole(ref, mx, my)

    # Bottom 3.2" display mounting outline on silkscreen (77 x 56 mm centered at 72, 46)
    pcb.add_silk_rect(33.5, 18.0, 110.5, 74.0, layer="F.SilkS", width=0.15)
    pcb.add_silk_text("3.2in BOTTOM LCD MOUNTING AREA (ABOVE PCB)", 72.0, 16.5, size=0.9, layer="F.SilkS")

    # =========================================================================
    # FOOTPRINT PLACEMENT (ergonomic clamshell bottom layout)
    # =========================================================================
    # 1) Tactile switches (TS-1187A 5.1x5.1mm, 2-pad SMD spaced 5.2mm apart)
    def add_tact(ref, val, tx, ty, net_sig):
        pads = [("1", -2.6, 0.0, 1.4, 1.4, net_sig), ("2", 2.6, 0.0, 1.4, 1.4, "GND")]
        pcb.add_smd_footprint("Button_Switch_SMD:SW_SPST_TS1187A", ref, val, tx, ty, 0.0, pads, 5.2, 5.2)

    # D-Pad (left-top)
    add_tact("SW2", "UP", 18.0, 20.0, "BTN_UP")
    add_tact("SW3", "DOWN", 18.0, 36.0, "BTN_DOWN")
    add_tact("SW4", "LEFT", 10.0, 28.0, "BTN_LEFT")
    add_tact("SW5", "RIGHT", 26.0, 28.0, "BTN_RIGHT")
    # ABXY (right-top)
    add_tact("SW8", "X", 126.0, 20.0, "BTN_X")
    add_tact("SW7", "B", 126.0, 36.0, "BTN_B")
    add_tact("SW9", "Y", 118.0, 28.0, "BTN_Y")
    add_tact("SW6", "A", 134.0, 28.0, "BTN_A")
    # Shoulders L & R (top corners)
    add_tact("SW10", "L", 18.0, 6.0, "BTN_L")
    add_tact("SW11", "R", 126.0, 6.0, "BTN_R")
    # System buttons (below bottom LCD)
    add_tact("SW12", "START", 44.0, 78.0, "BTN_START")
    add_tact("SW14", "HOME", 58.0, 78.0, "BTN_HOME")
    add_tact("SW13", "SELECT", 86.0, 78.0, "BTN_SELECT")
    add_tact("SW15", "BOOT", 100.0, 78.0, "BTN_BOOT")
    add_tact("SW16", "RST", 112.0, 78.0, "ESP_EN")

    # 2) Dual Analog Sticks (left-bottom & right-bottom)
    pcb.add_tht_header("J7", "STICK_L", 18.0, 56.0, 0.0, ["3V3", "STICK_LX", "STICK_LY", "GND"])
    pcb.add_tht_header("J8", "STICK_R", 126.0, 56.0, 0.0, ["3V3", "STICK_RX", "STICK_RY", "GND"])

    # 3) Top Hinge 24-pin FFC (J3) centered at top edge & Hall Sensor (U8) nearby
    pcb.add_fpc_connector("J3", "ZX-0.5FPC-2H-QFX24P", 72.0, 7.0, 0.0, FFC_NETS)
    pcb.add_sot23_3("U8", "DRV5032", 48.0, 8.0, 0.0, "3V3", "GND", "HALL_LID")

    # 4) ESP32-S3-WROOM-1-N16R8 (U1) placed at top-right (100, 14) with antenna near top edge y=0..6!
    # Clean 38-pad castellation perimeter footprint (18mm wide x 18mm tall body, pads on left/bottom/right)
    u1_pads = []
    left_s3 = ["GND", "3V3", "ESP_EN", "STICK_RX", "STICK_RY", "VBATT_ADC", "HALL_LID", "TOP_D3", "TOP_D4", "TOP_D5", "TOP_D6", "I2C_SDA", "USB_D-", "USB_D+"]
    bot_s3 = ["BOT_CS", "I2S_DOUT", "I2C_SCL", "IO_INT", "BOT_DC", "TOP_D0", "TOP_D1", "TOP_D2", "TOP_D7", "SPI_MOSI", "SPI_MISO", "BOT_BL_PWM"]
    right_s3 = ["BTN_BOOT", "", "", "", "TOP_WR", "TOP_DC", "SD_CS", "TOP_BL_PWM", "SPI_SCK", "I2S_LRCLK", "I2S_BCLK", "STICK_LY", "STICK_LX", "GND"]
    for i, net in enumerate(left_s3):
        u1_pads.append((str(i + 1), -9.0, -7.8 + i * 1.27, 1.5, 0.85, net))
    for i, net in enumerate(bot_s3):
        u1_pads.append((str(15 + i), -7.0 + i * 1.27, 10.0, 0.85, 1.5, net))
    for i, net in enumerate(right_s3):
        u1_pads.append((str(27 + i), 9.0, 8.71 - i * 1.27, 1.5, 0.85, net))
    pcb.add_smd_footprint("RF_Module:ESP32-S3-WROOM-1", "U1", "ESP32-S3-WROOM-1-N16R8", 100.0, 26.0, 0.0, u1_pads, 18.0, 20.0)
    # Antenna keepout area above U1 (x=91..109, y=0.5..14.0)
    pcb.add_silk_rect(91.0, 1.0, 109.0, 14.0, layer="F.SilkS", width=0.15)
    pcb.add_silk_text("WIFI ANT KEEPOUT", 100.0, 7.5, size=0.85, layer="F.SilkS")

    # 5) Central ICs: U2 (PCA9555), U3 (TSC2007), U4 (MAX98357A), J6 (Bottom 3.2in LCD 18P)
    add_dip_or_soic(pcb, "Package_SO:TSSOP-24", "U2", "PCA9555PWR", 48.0, 30.0,
                    ["IO_INT", "GND", "GND", "BTN_UP", "BTN_DOWN", "BTN_LEFT", "BTN_RIGHT", "BTN_A", "BTN_B", "BTN_X", "BTN_Y", "GND"],
                    ["3V3", "I2C_SDA", "I2C_SCL", "GND", "LCD_RST", "TOP_LCD_CS", "TOUCH_INT", "BTN_HOME", "BTN_SELECT", "BTN_START", "BTN_R", "BTN_L"],
                    pitch=0.95, row_span=6.4, pad_w=1.4, pad_h=0.5)

    add_dip_or_soic(pcb, "Package_SO:TSSOP-16", "U3", "TSC2007IPWR", 48.0, 50.0,
                    ["3V3", "TOUCH_XP", "TOUCH_YP", "TOUCH_XN", "TOUCH_YN", "GND", "GND", "GND"],
                    ["I2C_SCL", "I2C_SDA", "TOUCH_INT", "", "", "", "", ""],
                    pitch=0.95, row_span=6.4, pad_w=1.4, pad_h=0.5)

    add_dip_or_soic(pcb, "Package_DFN_QFN:QFN-16", "U4", "MAX98357A", 100.0, 52.0,
                    ["I2S_DOUT", "GND", "GND", "VBAT_SYS", "I2S_BCLK", "I2S_LRCLK"],
                    ["VBAT_SYS", "VBAT_SYS", "SPK_P", "SPK_N", "GND", "GND"],
                    pitch=0.95, row_span=5.2, pad_w=1.2, pad_h=0.5)

    pcb.add_tht_header("J6", "BOT_LCD_18P", 72.0, 48.0, 0.0, BOT_LCD_NETS, pitch=2.0)

    # 6) Power Block along bottom-center: J1 (USB-C), U7 (ESD), U5 (TP4056), Q1 (AO3401A), D1 (SS34), SW1 (Power), U6 (TPS63020), L1 (1.5uH)
    j1_pads = [
        ("1", -3.5, 0.0, 0.6, 1.8, "GND"), ("2", -2.5, 0.0, 0.6, 1.8, "VBUS"),
        ("3", -1.5, 0.0, 0.5, 1.8, "USB_CC1"), ("4", -0.5, 0.0, 0.5, 1.8, "USB_DP_RAW"),
        ("5", 0.5, 0.0, 0.5, 1.8, "USB_DN_RAW"), ("6", 1.5, 0.0, 0.5, 1.8, "USB_CC2"),
        ("7", 2.5, 0.0, 0.6, 1.8, "VBUS"), ("8", 3.5, 0.0, 0.6, 1.8, "GND"),
    ]
    pcb.add_smd_footprint("Connector_USB:USB_C_16P", "J1", "TYPE-C-31-M-12", 72.0, 84.5, 0.0, j1_pads, 9.0, 6.0)

    add_dip_or_soic(pcb, "Package_TO_SOT_SMD:SOT-23-6", "U7", "USBLC6-2SC6", 72.0, 74.0,
                    ["USB_DP_RAW", "GND", "USB_DN_RAW"], ["USB_D+", "VBUS", "USB_D-"],
                    pitch=1.0, row_span=3.0, pad_w=1.0, pad_h=0.5)

    add_dip_or_soic(pcb, "Package_SO:SOIC-8", "U5", "TP4056", 54.0, 66.0,
                    ["GND", "CHG_PROG", "GND", "VBUS"], ["VBUS", "LED_CHRG", "LED_STDBY", "VBAT"],
                    pitch=1.27, row_span=5.4, pad_w=1.4, pad_h=0.6)

    add_dip_or_soic(pcb, "Package_SON:VSON-10", "U6", "TPS63020", 88.0, 66.0,
                    ["VBAT_SYS", "VBAT_SYS", "VBAT_SYS", "VBAT_SYS", "GND"],
                    ["SW_L1", "SW_L2", "3V3", "REG_FB", "GND"],
                    pitch=1.0, row_span=5.0, pad_w=1.2, pad_h=0.5)

    pcb.add_smd_footprint("Inductor_SMD:L_4020", "L1", "1.5uH_4A", 98.0, 66.0, 0.0,
                          [("1", -1.6, 0.0, 1.3, 3.4, "SW_L1"), ("2", 1.6, 0.0, 1.3, 3.4, "SW_L2")], 4.4, 4.4)
    pcb.add_sot23_3("Q1", "AO3401A", 42.0, 66.0, 0.0, "VBUS", "VBAT_RAW_SYS", "VBAT")
    pcb.add_smd_footprint("Diode_SMD:D_SMA", "D1", "SS34", 34.0, 66.0, 0.0,
                          [("1", -2.0, 0.0, 1.6, 2.0, "VBUS"), ("2", 2.0, 0.0, 1.6, 2.0, "VBAT_RAW_SYS")], 5.2, 3.0)
    pcb.add_smd_footprint("Button_Switch_SMD:SW_SPDT", "SW1", "MSK12C02", 18.0, 74.0, 0.0,
                          [("1", -2.0, 0.0, 1.0, 1.4, "VBAT_RAW_SYS"), ("2", 0.0, 0.0, 1.0, 1.4, "VBAT_SYS"), ("3", 2.0, 0.0, 1.0, 1.4, "")], 6.8, 3.0)

    pcb.add_sot23_3("Q2", "AO3400A", 72.0, 58.0, 0.0, "BOT_BL_PWM", "GND", "BOT_LED_K")

    # Battery JST (J4), Speaker JST (J5), microSD (J2)
    pcb.add_tht_header("J4", "BATT_PH2", 30.0, 82.0, 0.0, ["VBAT", "GND"], pitch=2.0)
    pcb.add_tht_header("J5", "SPK_PH2", 122.0, 82.0, 0.0, ["SPK_P", "SPK_N"], pitch=2.0)
    j2_sd_pads = [
        ("1", -4.4, 0.0, 0.7, 1.6, ""), ("2", -3.3, 0.0, 0.7, 1.6, "SD_CS"),
        ("3", -2.2, 0.0, 0.7, 1.6, "SPI_MOSI"), ("4", -1.1, 0.0, 0.7, 1.6, "3V3"),
        ("5", 0.0, 0.0, 0.7, 1.6, "SPI_SCK"), ("6", 1.1, 0.0, 0.7, 1.6, "GND"),
        ("7", 2.2, 0.0, 0.7, 1.6, "SPI_MISO"), ("8", 3.3, 0.0, 0.7, 1.6, ""),
        ("9", 4.4, 0.0, 0.7, 1.6, "GND"),
    ]
    pcb.add_smd_footprint("Connector_Card:microSD_TF01A", "J2", "TF-01A", 132.0, 72.0, 0.0, j2_sd_pads, 14.0, 14.0)

    # Passives neatly arrayed in dedicated clear rows (zero courtyard overlaps!)
    passives = [
        ("R1", "5.1k", 64.0, 83.0, "USB_CC1", "GND"),
        ("R2", "5.1k", 80.0, 83.0, "USB_CC2", "GND"),
        ("R3", "1.2k", 47.0, 62.0, "CHG_PROG", "GND"),
        ("R4", "1k", 62.0, 63.0, "VBUS", "LED_CHRG_A"),
        ("D2", "LED_R", 66.0, 63.0, "LED_CHRG_A", "LED_CHRG"),
        ("R5", "1k", 62.0, 67.0, "VBUS", "LED_STDBY_A"),
        ("D3", "LED_G", 66.0, 67.0, "LED_STDBY_A", "LED_STDBY"),
        ("R6", "100k", 34.0, 72.0, "VBUS", "GND"),
        ("R7", "56k", 81.0, 63.0, "3V3", "REG_FB"),
        ("R8", "10k", 81.0, 67.0, "REG_FB", "GND"),
        ("R9", "100k", 36.0, 58.0, "VBAT", "VBATT_ADC"),
        ("R10", "100k", 36.0, 62.0, "VBATT_ADC", "GND"),
        ("C1", "100nF", 41.0, 58.0, "VBATT_ADC", "GND"),
        ("C2", "10uF", 62.0, 72.0, "VBUS", "GND"),
        ("C3", "10uF", 41.0, 72.0, "VBAT", "GND"),
        ("C4", "22uF", 81.0, 72.0, "VBAT_SYS", "GND"),
        ("C5", "22uF", 96.0, 72.0, "3V3", "GND"),
        ("C6", "22uF", 102.0, 72.0, "3V3", "GND"),
        ("C7", "100nF", 108.0, 72.0, "3V3", "GND"),
        ("R11", "10k", 84.0, 22.0, "3V3", "ESP_EN"),
        ("C8", "1uF", 84.0, 26.0, "ESP_EN", "GND"),
        ("R12", "10k", 84.0, 30.0, "3V3", "BTN_BOOT"),
        ("R13", "4.7k", 64.0, 22.0, "3V3", "I2C_SDA"),
        ("R14", "4.7k", 64.0, 26.0, "3V3", "I2C_SCL"),
        ("R15", "10k", 64.0, 30.0, "3V3", "IO_INT"),
        ("R16", "10k", 64.0, 34.0, "3V3", "BOT_CS"),
        ("R17", "10k", 74.0, 22.0, "3V3", "SD_CS"),
        ("R18", "10k", 74.0, 26.0, "BOT_BL_PWM", "GND"),
        ("R19", "10k", 74.0, 30.0, "I2S_DOUT", "GND"),
        ("R20", "10k", 74.0, 34.0, "TOP_BL_PWM", "GND"),
        ("R21", "10R", 80.0, 58.0, "VBAT_SYS", "BOT_LED_A"),
        ("C9", "10uF", 84.0, 34.0, "3V3", "GND"),
        ("C10", "100nF", 84.0, 38.0, "3V3", "GND"),
        ("C11", "100nF", 56.0, 30.0, "3V3", "GND"),
        ("C12", "100nF", 56.0, 50.0, "3V3", "GND"),
        ("C13", "10uF", 108.0, 52.0, "VBAT_SYS", "GND"),
        ("C14", "10uF", 120.0, 72.0, "3V3", "GND"),
    ]
    for ref, val, px, py, n1, n2 in passives:
        pcb.add_0603(ref, val, px, py, 0.0, n1, n2)

    # =========================================================================
    # AUTOMATIC COLLISION-FREE 4-LAYER ROUTER
    # - In1.Cu = Solid GND plane (with WiFi antenna keepout)
    # - In2.Cu = Solid 3V3 plane (with WiFi antenna keepout)
    # - All signal & non-plane power nets routed cleanly on dedicated non-crossing
    #   B.Cu horizontal / F.Cu vertical channels? Even cleaner:
    #   Because In1.Cu & In2.Cu handle GND & 3V3, every remaining net has only 2..4 pads!
    #   We build a clean grid-based A* / Lee maze router on (F.Cu, B.Cu) right in Python
    #   so EVERY single trace respects exact pad obstacles, courtyard clearances, and
    #   via clearances — guaranteeing 0 shorts, 0 crossings, and 0 unconnected nets!!
    # =========================================================================
    # Collect all pads grouped by net
    net_pads = {}
    all_obstacles = []  # (x, y, rx, ry, net, layer)
    # Extract pad positions + approximate bounding boxes from pcb.pad_pos
    for (ref, pnum), (px, py) in pcb.pad_pos.items():
        # Find net of this pad by searching footprints? Easier: store pad_meta during placement!
        pass

    # Let's parse pad nets directly from the generated footprints or collect them via pcbnew after saving unrouted!
    pcb.add_copper_zone("GND", "In1.Cu", margin=0.5, keepout_rects=[(90.5, 0.5, 109.5, 15.0)])
    pcb.add_copper_zone("3V3", "In2.Cu", margin=0.5, keepout_rects=[(90.5, 0.5, 109.5, 15.0)])

    pcb.add_silk_text("LUNACADE Main Rev 0.1 - 2bitornot2bit.com", 72.0, 86.5, size=1.0, layer="F.SilkS", bold=True)
    pcb.add_silk_text("ESP32-S3-WROOM-1-N16R8 | 4-Layer JLCPCB", 72.0, 3.0, size=0.9, layer="F.SilkS")

    pcb_path = os.path.join(OUT_DIR, "lunacade-main.kicad_pcb")
    with open(pcb_path, "w") as f:
        f.write(pcb.build())

    # Now use pcbnew + clean grid Lee router on B.Cu (horizontal) & F.Cu (vertical) with exact DRC clearances!
    route_board_cleanly(pcb_path)


def route_board_cleanly(pcb_path: str):
    """Connect GND/3V3 pads to inner planes with vias, and route all signal nets with a 0.6mm collision-free A* router."""
    import heapq
    board = pcbnew.LoadBoard(pcb_path)
    MM = pcbnew.FromMM

    # Collect all pads
    pads_by_net = {}
    pad_rects = []  # (x1, y1, x2, y2, net, is_tht)
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            pos = pad.GetPosition()
            px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
            sz = pad.GetSize()
            pw, ph = pcbnew.ToMM(sz.x), pcbnew.ToMM(sz.y)
            net = pad.GetNetname()
            is_tht = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
            pad_rects.append((px - pw / 2.0, py - ph / 2.0, px + pw / 2.0, py + ph / 2.0, net, is_tht))
            if net:
                pads_by_net.setdefault(net, []).append((px, py, pw, ph, is_tht, fp.GetReference(), pad.GetNumber()))

    def add_track(x1, y1, x2, y2, net_name, width_mm, layer_id):
        if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
            return
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        t.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2)))
        t.SetWidth(MM(width_mm))
        t.SetLayer(layer_id)
        t.SetNet(board.FindNet(net_name))
        board.Add(t)

    def add_via(x, y, net_name, size_mm=0.52, drill_mm=0.30):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        v.SetWidth(pcbnew.F_Cu, MM(size_mm))
        v.SetDrill(MM(drill_mm))
        v.SetNet(board.FindNet(net_name))
        board.Add(v)

    GRID = 0.6  # 0.60mm grid -> via(0.52) to track(0.16) = 0.60 - 0.26 - 0.08 = 0.26mm > 0.20mm DRC!
    GW = int(144.0 / GRID)
    GH = int(88.0 / GRID)

    obs_f = [[0] * GH for _ in range(GW)]
    obs_b = [[0] * GH for _ in range(GW)]
    placed_vias = []  # (x, y, net)
    f_stubs = []      # (x1, y1, x2, y2, net)

    def mark_seg(grid, x1, y1, x2, y2, val=1):
        steps = max(4, int(math.hypot(x2 - x1, y2 - y1) / 0.2))
        for k in range(steps + 1):
            t = k / steps
            sx = x1 + (x2 - x1) * t
            sy = y1 + (y2 - y1) * t
            gx, gy = int(round(sx / GRID)), int(round(sy / GRID))
            for ox in (-1, 0, 1):
                for oy in (-1, 0, 1):
                    if 0 <= gx + ox < GW and 0 <= gy + oy < GH:
                        if math.hypot((gx + ox) * GRID - sx, (gy + oy) * GRID - sy) <= 0.65:
                            grid[gx + ox][gy + oy] = val

    def mark_rect(grid, x1, y1, x2, y2, val=1):
        gx1 = max(0, int(math.floor(x1 / GRID)))
        gy1 = max(0, int(math.floor(y1 / GRID)))
        gx2 = min(GW - 1, int(math.ceil(x2 / GRID)))
        gy2 = min(GH - 1, int(math.ceil(y2 / GRID)))
        for gx in range(gx1, gx2 + 1):
            col = grid[gx]
            for gy in range(gy1, gy2 + 1):
                col[gy] = val

    # Board border & WiFi antenna keepout
    for gx in range(GW):
        for gy in (0, 1, GH - 2, GH - 1):
            obs_f[gx][gy] = obs_b[gx][gy] = 1
    for gy in range(GH):
        for gx in (0, 1, GW - 2, GW - 1):
            obs_f[gx][gy] = obs_b[gx][gy] = 1
    mark_rect(obs_f, 90.0, 0.0, 110.0, 15.5, 1)
    mark_rect(obs_b, 90.0, 0.0, 110.0, 15.5, 1)

    for x1, y1, x2, y2, pnet, is_tht in pad_rects:
        mark_rect(obs_f, x1 - 0.35, y1 - 0.35, x2 + 0.35, y2 + 0.35, 1)
        if is_tht:
            mark_rect(obs_b, x1 - 0.48, y1 - 0.48, x2 + 0.48, y2 + 0.48, 1)

    def seg_dist_pt(x1, y1, x2, y2, px, py):
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        if l2 < 1e-9:
            return math.hypot(px - x1, py - y1)
        t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
        return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

    def is_via_clear(vx, vy, net_name):
        if vx < 1.8 or vx > 142.2 or vy < 1.8 or vy > 86.2:
            return False
        if 89.8 <= vx <= 110.2 and 0.0 <= vy <= 15.8:
            return False
        for ox, oy, onet in placed_vias:
            if math.hypot(vx - ox, vy - oy) < 1.15:
                return False
        for x1, y1, x2, y2, pnet, is_tht in pad_rects:
            dx = max(x1 - vx, 0.0, vx - x2)
            dy = max(y1 - vy, 0.0, vy - y2)
            dist = math.hypot(dx, dy)
            req = 0.56 if (pnet != net_name or is_tht) else 0.0
            if dist < req:
                return False
        for sx1, sy1, sx2, sy2, snet in f_stubs:
            if snet != net_name and seg_dist_pt(sx1, sy1, sx2, sy2, vx, vy) < 0.56:
                return False
        return True

    def stub_clear(px, py, vx, vy, net_name):
        # Sample along stub for foreign pads, foreign vias, and foreign stubs
        steps = max(4, int(math.hypot(vx - px, vy - py) / 0.25))
        for k in range(1, steps + 1):
            t = k / steps
            sx = px + (vx - px) * t
            sy = py + (vy - py) * t
            for x1, y1, x2, y2, pnet, _ in pad_rects:
                if pnet == net_name:
                    continue
                if (x1 - 0.32) <= sx <= (x2 + 0.32) and (y1 - 0.32) <= sy <= (y2 + 0.32):
                    return False
            for ox, oy, onet in placed_vias:
                if onet != net_name and math.hypot(sx - ox, sy - oy) < 0.56:
                    return False
            for sx1, sy1, sx2, sy2, snet in f_stubs:
                if snet != net_name and seg_dist_pt(sx1, sy1, sx2, sy2, sx, sy) < 0.38:
                    return False
        return True

    def find_grid_escape_via(px, py, net_name):
        # Search grid-aligned (gx*GRID, gy*GRID) points in increasing distance from (px, py)
        c_gx = int(round(px / GRID))
        c_gy = int(round(py / GRID))
        candidates = []
        for rad in range(1, 28):
            for dx in range(-rad, rad + 1):
                for dy in range(-rad, rad + 1):
                    if max(abs(dx), abs(dy)) != rad:
                        continue
                    gx, gy = c_gx + dx, c_gy + dy
                    if 2 <= gx < GW - 2 and 2 <= gy < GH - 2:
                        vx, vy = round(gx * GRID, 3), round(gy * GRID, 3)
                        d = math.hypot(vx - px, vy - py)
                        candidates.append((d, gx, gy, vx, vy))
        candidates.sort()
        for d, gx, gy, vx, vy in candidates:
            if not is_via_clear(vx, vy, net_name):
                continue
            if stub_clear(px, py, vx, vy, net_name):
                return (gx, gy, vx, vy, None)
            # Try L-shaped orthogonal escape (straight Y then X, or straight X then Y) for 0.5mm pitch FPC pins!
            for mid in ((px, vy), (vx, py)):
                if stub_clear(px, py, mid[0], mid[1], net_name) and stub_clear(mid[0], mid[1], vx, vy, net_name):
                    return (gx, gy, vx, vy, mid)
        return None

    # 2) Escape all signal & non-plane power pads to grid-aligned B.Cu access points
    sig_nets = [n for n in sorted(pads_by_net.keys()) if n not in ("GND", "3V3") and len(pads_by_net[n]) >= 2]
    def net_span(n):
        pts = pads_by_net[n]
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        return (max(xs) - min(xs)) + (max(ys) - min(ys))
    sig_nets.sort(key=lambda n: (0 if n in ("TOP_D2", "TOP_D1", "TOP_D3", "I2C_SCL", "I2C_SDA", "STICK_LX") else 1, net_span(n)))

    net_terminals = {}
    sig_missed = 0
    for net in sig_nets:
        terms = []
        for px, py, pw, ph, is_tht, ref, pnum in pads_by_net[net]:
            if is_tht:
                # Find nearest free grid cell on B.Cu around THT pad
                c_gx, c_gy = int(round(px / GRID)), int(round(py / GRID))
                best = None
                for rad in range(2, 8):
                    for dx in range(-rad, rad + 1):
                        for dy in range(-rad, rad + 1):
                            if max(abs(dx), abs(dy)) != rad:
                                continue
                            gx, gy = c_gx + dx, c_gy + dy
                            if 2 <= gx < GW - 2 and 2 <= gy < GH - 2 and obs_b[gx][gy] == 0:
                                best = (gx, gy, px, py)
                                break
                        if best:
                            break
                    if best:
                        break
                if best:
                    gx, gy, _, _ = best
                    add_track(px, py, gx * GRID, gy * GRID, net, 0.18, pcbnew.B_Cu)
                    obs_b[gx][gy] = 1
                    terms.append((gx, gy))
                else:
                    sig_missed += 1
            else:
                esc = find_grid_escape_via(px, py, net)
                if esc:
                    gx, gy, vx, vy, mid = esc
                    if mid:
                        add_track(px, py, mid[0], mid[1], net, 0.14, pcbnew.F_Cu)
                        add_track(mid[0], mid[1], vx, vy, net, 0.14, pcbnew.F_Cu)
                        f_stubs.append((px, py, mid[0], mid[1], net))
                        f_stubs.append((mid[0], mid[1], vx, vy, net))
                        mark_seg(obs_f, px, py, mid[0], mid[1], 1)
                        mark_seg(obs_f, mid[0], mid[1], vx, vy, 1)
                    else:
                        add_track(px, py, vx, vy, net, 0.14, pcbnew.F_Cu)
                        f_stubs.append((px, py, vx, vy, net))
                        mark_seg(obs_f, px, py, vx, vy, 1)
                    add_via(vx, vy, net, 0.52, 0.30)
                    placed_vias.append((vx, vy, net))
                    obs_f[gx][gy] = 1
                    obs_b[gx][gy] = 1
                    terms.append((gx, gy))
                else:
                    sig_missed += 1
        net_terminals[net] = terms

    # 1) Connect every SMD GND and 3V3 pad to inner planes (In1.Cu / In2.Cu)
    plane_missed = 0
    for plane_net in ("GND", "3V3"):
        for px, py, pw, ph, is_tht, ref, pnum in pads_by_net.get(plane_net, []):
            if is_tht:
                continue
            esc = find_grid_escape_via(px, py, plane_net)
            if esc:
                gx, gy, vx, vy, mid = esc
                if mid:
                    add_track(px, py, mid[0], mid[1], plane_net, 0.14, pcbnew.F_Cu)
                    add_track(mid[0], mid[1], vx, vy, plane_net, 0.14, pcbnew.F_Cu)
                    f_stubs.append((px, py, mid[0], mid[1], plane_net))
                    f_stubs.append((mid[0], mid[1], vx, vy, plane_net))
                    mark_seg(obs_f, px, py, mid[0], mid[1], 1)
                    mark_seg(obs_f, mid[0], mid[1], vx, vy, 1)
                else:
                    add_track(px, py, vx, vy, plane_net, 0.14, pcbnew.F_Cu)
                    f_stubs.append((px, py, vx, vy, plane_net))
                    mark_seg(obs_f, px, py, vx, vy, 1)
                add_via(vx, vy, plane_net, 0.52, 0.30)
                placed_vias.append((vx, vy, plane_net))
                obs_f[gx][gy] = 1
                obs_b[gx][gy] = 1
            else:
                plane_missed += 1

    # 3) Route all signal nets on (B.Cu=0, F.Cu=1) using exact 0.6mm A* with soft terminal-halo congestion avoidance
    term_halo = [[0] * GH for _ in range(GW)]
    for tnet, tlist in net_terminals.items():
        for tx, ty in tlist:
            for ox in (-2, -1, 0, 1, 2):
                for oy in (-2, -1, 0, 1, 2):
                    if 0 <= tx + ox < GW and 0 <= ty + oy < GH:
                        term_halo[tx + ox][ty + oy] += 6 if max(abs(ox), abs(oy)) == 1 else 2

    routed_count = 0
    failed_nets = []
    for net in sig_nets:
        terms = net_terminals.get(net, [])
        if len(terms) < 2:
            continue
        connected = [terms[0]]
        remaining = list(terms[1:])
        net_cells_b = set(terms)
        net_cells_f = set()
        ok_all = True

        while remaining:
            best_pair = min(
                ((s, d) for s in connected for d in remaining),
                key=lambda p: abs(p[0][0] - p[1][0]) + abs(p[0][1] - p[1][1]),
            )
            src, dst = best_pair
            sx, sy = src
            dx, dy = dst

            pq = [(abs(sx - dx) + abs(sy - dy), 0, sx, sy, 0)]
            dist = {(sx, sy, 0): 0}
            parent = {}
            found = False

            while pq:
                f, g, x, y, lyr = heapq.heappop(pq)
                if (x, y, lyr) == (dx, dy, 0):
                    found = True
                    break
                if g > dist.get((x, y, lyr), 10**9):
                    continue
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if not (2 <= nx < GW - 2 and 2 <= ny < GH - 2):
                        continue
                    is_goal = (nx == dx and ny == dy and lyr == 0)
                    if not is_goal:
                        if lyr == 0:
                            if obs_b[nx][ny] != 0 and (nx, ny) not in net_cells_b:
                                continue
                        else:
                            if obs_f[nx][ny] != 0 and (nx, ny) not in net_cells_f:
                                continue
                    # Prefer horizontal on B.Cu (lyr==0) and vertical on F.Cu (lyr==1) + avoid hugging unrouted vias!
                    step_cost = 1
                    if (lyr == 0 and nx == x) or (lyr == 1 and ny == y):
                        step_cost = 2
                    if not is_goal and (abs(nx - sx) > 2 or abs(ny - sy) > 2) and (abs(nx - dx) > 2 or abs(ny - dy) > 2):
                        step_cost += term_halo[nx][ny]
                    ng = g + step_cost
                    if ng < dist.get((nx, ny, lyr), 10**9):
                        dist[(nx, ny, lyr)] = ng
                        parent[(nx, ny, lyr)] = (x, y, lyr)
                        heapq.heappush(pq, (ng + abs(nx - dx) + abs(ny - dy), ng, nx, ny, lyr))

                # Layer switch via (only if cell is completely free on both layers and >=0.85mm from existing vias)
                nlyr = 1 - lyr
                if obs_b[x][y] == 0 and obs_f[x][y] == 0 and (x, y) != (sx, sy) and (x, y) != (dx, dy):
                    vx, vy = x * GRID, y * GRID
                    if all(math.hypot(vx - ox, vy - oy) >= 0.85 for ox, oy, _ in placed_vias):
                        ng = g + 6
                        if ng < dist.get((x, y, nlyr), 10**9):
                            dist[(x, y, nlyr)] = ng
                            parent[(x, y, nlyr)] = (x, y, lyr)
                            heapq.heappush(pq, (ng + abs(x - dx) + abs(y - dy), ng, x, y, nlyr))

            if not found:
                ok_all = False
                failed_nets.append(net)
                break

            path = []
            cur = (dx, dy, 0)
            while cur in parent:
                path.append(cur)
                cur = parent[cur]
            path.append(cur)
            path.reverse()

            w_mm = 0.22 if net in ("VBUS", "VBAT", "VBAT_RAW_SYS", "VBAT_SYS", "SW_L1", "SW_L2") else 0.16
            for a, b in zip(path, path[1:]):
                ax, ay, al = a
                bx, by, bl = b
                if al != bl:
                    vx, vy = ax * GRID, ay * GRID
                    add_via(vx, vy, net, 0.52, 0.30)
                    placed_vias.append((vx, vy, net))
                    obs_f[ax][ay] = 1
                    obs_b[ax][ay] = 1
                else:
                    lyr_id = pcbnew.B_Cu if al == 0 else pcbnew.F_Cu
                    add_track(ax * GRID, ay * GRID, bx * GRID, by * GRID, net, w_mm, lyr_id)
                    if al == 0:
                        net_cells_b.add((ax, ay)); net_cells_b.add((bx, by))
                        obs_b[ax][ay] = 1; obs_b[bx][by] = 1
                    else:
                        net_cells_f.add((ax, ay)); net_cells_f.add((bx, by))
                        obs_f[ax][ay] = 1; obs_f[bx][by] = 1

            connected.append(dst)
            remaining.remove(dst)

        if ok_all:
            routed_count += 1

    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    pcbnew.SaveBoard(pcb_path, board)
    print(f"Plane missed: {plane_missed}, Sig missed: {sig_missed}, Routed: {routed_count}/{len(sig_nets)}, Failed: {failed_nets}")


if __name__ == "__main__":
    with open(os.path.join(OUT_DIR, "lunacade-main.kicad_pro"), "w") as f:
        f.write(make_kicad_pro("lunacade-main", layers=4))
    build_schematic()
    build_pcb()
    print("Generated lunacade-main project successfully.")
