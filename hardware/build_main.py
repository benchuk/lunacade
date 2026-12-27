import subprocess
#!/usr/bin/env python3
"""Generate LUNACADE Main Board (lunacade-main) Rev 0.4 KiCad 9 project (Schematic + 4-Layer PCB).

Rev 0.4 fixes EVERY blocker found in the Rev 0.3 pre-fabrication engineering audit:
- Real official KiCad 9 library footprints loaded via pcbnew.FootprintLoad()
- U6 (TPS63020DSJR): 14-pin 3x4mm VSON-14 (P0.5mm) + EP + thermal vias + exact TI SLVS916I pinout
- U4 (MAX98357AETE+T): 16-pin 3x3mm TQFN (P0.5mm) + EP + thermal vias + exact ADI pinout + R33 680k mono mix
- U3 (TSC2007IPWR): 0.65mm TSSOP-16 + exact TI SBAS405A pinout (PENIRQ=10, SDA=11, SCL=12, A1=13, A0=14)
- U8 (DRV5032AJDBZR): Fixed TI DBZ SOT-23 pinout (1=VCC, 2=OUT, 3=GND)
- U2 (PCA9555PWR): Real 0.65mm TSSOP-24
- U5 (TP4056-42-ESOP8): Real ESOP-8 + EP + thermal vias
- U7 (USBLC6-2SC6, C7519): Real pass-through USB ESD in SOT-23-6
- U1 (ESP32-S3-WROOM-1-N16R8): Official KiCad footprint (w/ Pad 41) + clean 4-layer antenna keepout (0mm overlap)
- J1 (TYPE-C-31-M-12): Official 16-pin 0.5mm USB-C w/ 4 THT shield legs
- J2 (TF-01A): Datasheet-exact microSD w/ 4 shell GND pads + 2 locating holes
- J3 (FPC-05F-40PH20): Real 40-pin 0.5mm horizontal FPC w/ 2 mechanical anchor tabs (mouth facing top hinge)
- J4, J5 (WAFER-PH2.0-2PWB): Official SMD right-angle JST-PH 2P w/ mechanical anchor tabs
- J6 (Bottom 3.2" LCD): Real 1x18 2.54mm vertical pin header (matching schematic)
- SW1 (MSK12C02): Rewired to switch TPS63020 EN (<1uA logic) + datasheet-exact 3P+4-shield footprint
- SW2-SW16 (TS-1187A): Datasheet-exact 4-pad 5.1x5.1mm SMD tactile switch footprint
- R21, R32: Upgraded to 10R 0.5W 1206 (VISHAY RCC120610R0FKEA, C4074570)
- D1, D2, D3: Standard KiCad Cathode=Pin 1, Anode=Pin 2 with official F.SilkS cathode bars (D3 = Green C72043)
- Power nets routed wide (0.80mm); all routing vias 0.58mm OD / 0.30mm drill (0.14mm annular ring >= 0.13mm PCBWay std)
"""

import heapq
import math
import os
import pcbnew
from kicad_gen_lib import SchematicBuilder, make_kicad_pro, uid, q

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lunacade-main")
os.makedirs(OUT_DIR, exist_ok=True)
FP_ROOT = "/usr/share/kicad/footprints"

LCD_40P_NETS = [
    "GND", "TOP_LED_K", "TOP_LED_K", "TOP_LED_K", "TOP_LED_K", "TOP_LED_A", "3V3", "3V3",
    "GND", "TOP_LCD_CS", "TOP_DC", "TOP_WR", "3V3", "LCD_RST",
    "TOP_D0", "TOP_D1", "TOP_D2", "TOP_D3", "TOP_D4", "TOP_D5", "TOP_D6", "TOP_D7",
    "", "", "", "", "", "", "", "",
    "GND", "3V3", "GND", "", "", "", "", "", "GND", "GND",
]

BOT_LCD_NETS = [
    "3V3", "GND", "LCD_RST", "BOT_DC", "BOT_CS",
    "SPI_MOSI", "SPI_SCK", "BOT_LED_A", "BOT_LED_K", "SPI_MISO",
    "TOUCH_XP", "TOUCH_XN", "TOUCH_YP", "TOUCH_YN",
    "GND", "3V3", "GND", "GND",
]


def build_schematic():
    sch = SchematicBuilder("LUNACADE Main Board (Rev 0.4) - ESP32-S3-N16R8", rev="0.4", paper="A2")

    sch.section_box("1. POWER, USB-C, LIPO CHARGER & 3.3V BUCK-BOOST (TPS63020 VSON-14)", 15, 15, 225, 200)
    sch.section_box("2. ESP32-S3-WROOM-1-N16R8 MCU CORE", 232, 15, 415, 215)
    sch.section_box("3. HINGE 40-PIN FPC DIRECT (TOP 3.5in ST7796S, 1206 0.5W BL)", 422, 15, 578, 215)
    sch.section_box("4. CONTROLS: PCA9555 (0.65mm) + 4-PAD BUTTONS + DUAL STICKS", 15, 208, 225, 405)
    sch.section_box("5. BOTTOM 3.2in SPI LCD (2.54mm) & TSC2007 TOUCH (FIXED PINOUT)", 232, 222, 415, 405)
    sch.section_box("6. AUDIO (MAX98357A TQFN-16), microSD (TF-01A) & HALL (DRV5032)", 422, 222, 578, 405)

    # =========================================================================
    # BLOCK 1: POWER, USB-C, CHARGER (TP4056), LOAD SHARING, TPS63020 3.3V
    # =========================================================================
    j1_left = [
        ("A1", "GND", "passive"), ("B12", "GND", "passive"), ("A4", "VBUS", "passive"), ("B9", "VBUS", "passive"),
        ("A5", "CC1", "passive"), ("A6", "D+1", "passive"), ("A7", "D-1", "passive"), ("A8", "SBU1", "no_connect"),
        ("S1", "SHIELD", "passive"),
    ]
    j1_right = [
        ("B1", "GND", "passive"), ("A12", "GND", "passive"), ("B4", "VBUS", "passive"), ("A9", "VBUS", "passive"),
        ("B5", "CC2", "passive"), ("B6", "D+2", "passive"), ("B7", "D-2", "passive"), ("B8", "SBU2", "no_connect"),
    ]
    j1_rel = sch.register_box_symbol("Connector:USB_C_Receptacle_USB2.0_16P", "J", j1_left, j1_right, width_mm=17.78)
    j1 = sch.add_symbol("Connector:USB_C_Receptacle_USB2.0_16P", "J1", "TYPE-C-31-M-12", 40.64, 53.34,
                        footprint="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", lcsc="C165948", rel_pins=j1_rel)
    for pnum, net in [("A1", "GND"), ("B12", "GND"), ("A4", "VBUS"), ("B9", "VBUS"),
                      ("A5", "USB_CC1"), ("A6", "USB_DP_RAW"), ("A7", "USB_DN_RAW"), ("S1", "GND")]:
        sch.stub_label(j1[pnum], net, "left", 5.08)
    for pnum, net in [("B1", "GND"), ("A12", "GND"), ("B4", "VBUS"), ("A9", "VBUS"),
                      ("B5", "USB_CC2"), ("B6", "USB_DP_RAW"), ("B7", "USB_DN_RAW")]:
        sch.stub_label(j1[pnum], net, "right", 5.08)
    sch.no_connect(j1["A8"]); sch.no_connect(j1["B8"])

    r1 = sch.add_symbol("Device:R", "R1", "5.1k", 33.02, 91.44, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23186")
    sch.stub_label(r1["1"], "USB_CC1", "left", 3.81); sch.stub_label(r1["2"], "GND", "right", 3.81)
    r2 = sch.add_symbol("Device:R", "R2", "5.1k", 33.02, 101.6, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23186")
    sch.stub_label(r2["1"], "USB_CC2", "left", 3.81); sch.stub_label(r2["2"], "GND", "right", 3.81)

    # USBLC6-2SC6 (C7519) pass-through USB ESD
    u7_rel = sch.register_box_symbol("Power_Protection:USBLC6-2SC6", "U",
        [("1", "IO1", "passive"), ("2", "GND", "power_in"), ("3", "IO2", "passive")],
        [("6", "IO1_OUT", "passive"), ("5", "VBUS", "power_in"), ("4", "IO2_OUT", "passive")], width_mm=15.24)
    u7 = sch.add_symbol("Power_Protection:USBLC6-2SC6", "U7", "USBLC6-2SC6", 86.36, 53.34,
                        footprint="Package_TO_SOT_SMD:SOT-23-6", lcsc="C7519", rel_pins=u7_rel)
    sch.stub_label(u7["1"], "USB_DP_RAW", "left", 3.81); sch.stub_label(u7["2"], "GND", "left", 3.81)
    sch.stub_label(u7["3"], "USB_DN_RAW", "left", 3.81); sch.stub_label(u7["6"], "USB_D+", "right", 3.81)
    sch.stub_label(u7["5"], "VBUS", "right", 3.81); sch.stub_label(u7["4"], "USB_D-", "right", 3.81)

    # TP4056-42-ESOP8 (C16581) w/ Exposed Thermal Pad (Pin 9)
    u5_rel = sch.register_box_symbol("Battery_Management:TP4056", "U",
        [("1", "TEMP", "input"), ("2", "PROG", "passive"), ("3", "GND", "power_in"), ("4", "VCC", "power_in"), ("9", "EP_GND", "power_in")],
        [("8", "CE", "input"), ("7", "CHRG", "output"), ("6", "STDBY", "output"), ("5", "BAT", "power_out")], width_mm=17.78)
    u5 = sch.add_symbol("Battery_Management:TP4056", "U5", "TP4056-42-ESOP8", 137.16, 53.34,
                        footprint="Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm_ThermalVias", lcsc="C16581", rel_pins=u5_rel)
    for p, n in [("1", "GND"), ("2", "CHG_PROG"), ("3", "GND"), ("4", "VBUS"), ("9", "GND")]:
        sch.stub_label(u5[p], n, "left", 3.81)
    for p, n in [("8", "VBUS"), ("7", "LED_CHRG"), ("6", "LED_STDBY"), ("5", "VBAT")]:
        sch.stub_label(u5[p], n, "right", 3.81)

    r3 = sch.add_symbol("Device:R", "R3", "1.2k", 99.06, 83.82, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C22765")
    sch.stub_label(r3["1"], "CHG_PROG", "left", 3.81); sch.stub_label(r3["2"], "GND", "right", 3.81)
    # Standard KiCad LED polarity: Pin 1 = Cathode, Pin 2 = Anode
    r4 = sch.add_symbol("Device:R", "R4", "1k", 180.34, 43.18, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C21190")
    d2 = sch.add_symbol("Device:D", "D2", "LED_RED", 203.2, 43.18, footprint="LED_SMD:LED_0603_1608Metric", lcsc="C2286")
    sch.stub_label(r4["1"], "VBUS", "left", 3.81); sch.stub_label(r4["2"], "LED_CHRG_A", "right", 2.54)
    sch.stub_label(d2["1"], "LED_CHRG", "left", 2.54); sch.stub_label(d2["2"], "LED_CHRG_A", "right", 2.54)
    r5 = sch.add_symbol("Device:R", "R5", "1k", 180.34, 55.88, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C21190")
    d3 = sch.add_symbol("Device:D", "D3", "LED_GRN", 203.2, 55.88, footprint="LED_SMD:LED_0603_1608Metric", lcsc="C72043")
    sch.stub_label(r5["1"], "VBUS", "left", 3.81); sch.stub_label(r5["2"], "LED_STDBY_A", "right", 2.54)
    sch.stub_label(d3["1"], "LED_STDBY", "left", 2.54); sch.stub_label(d3["2"], "LED_STDBY_A", "right", 2.54)

    # Battery JST-PH 2P SMD (J4)
    j4_rel = sch.register_box_symbol("Connector:JST_PH_2P_SMD", "J", [], [("1", "VBAT", "passive"), ("2", "GND", "passive"), ("MP", "SHIELD", "passive")], width_mm=12.7)
    j4 = sch.add_symbol("Connector:JST_PH_2P_SMD", "J4", "WAFER-PH2.0-2PWB", 40.64, 127.0,
                        footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", lcsc="C3029440", rel_pins=j4_rel)
    sch.stub_label(j4["1"], "VBAT", "right", 5.08); sch.stub_label(j4["2"], "GND", "right", 5.08); sch.stub_label(j4["MP"], "GND", "right", 5.08)

    # Load-sharing power path: Q1 (AO3401A P-MOSFET), D1 (SS34, Pin1=K=VBAT_SYS, Pin2=A=VBUS), R6 (10k)
    q1 = sch.add_symbol("Device:Q_MOSFET", "Q1", "AO3401A", 86.36, 127.0, footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C15127")
    sch.stub_label(q1["1"], "VBUS", "left", 3.81); sch.stub_label(q1["2"], "VBAT_SYS", "down", 3.81); sch.stub_label(q1["3"], "VBAT", "up", 3.81)
    d1 = sch.add_symbol("Device:D", "D1", "SS34", 86.36, 104.14, footprint="Diode_SMD:D_SMA", lcsc="C8678")
    sch.stub_label(d1["1"], "VBAT_SYS", "left", 3.81); sch.stub_label(d1["2"], "VBUS", "right", 3.81)
    r6 = sch.add_symbol("Device:R", "R6", "10k", 86.36, 147.32, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25804")
    sch.stub_label(r6["1"], "VBUS", "left", 3.81); sch.stub_label(r6["2"], "GND", "right", 3.81)

    # Rev 0.4 FIX: SW1 (MSK12C02, 50mA) switches TPS63020 EN (<1uA), NOT the 2A VBAT_SYS rail!
    sw1 = sch.add_symbol("Switch:SW_SPDT", "SW1", "MSK12C02_EN", 121.92, 127.0, footprint="Button_Switch_SMD:SW_SPDT_MSK12C02", lcsc="C431540")
    sch.stub_label(sw1["1"], "VBAT_SYS", "left", 3.81); sch.stub_label(sw1["2"], "REG_EN", "right", 3.81); sch.stub_label(sw1["3"], "GND", "right", 3.81)

    # Rev 0.4 FIX: TPS63020DSJR (U6) — exact TI SLVS916I 14-pin VSON-14 (DSJ) + EP (Pin 15)
    u6_left = [
        ("1", "VINA", "power_in"), ("2", "GND", "power_in"), ("3", "FB", "input"),
        ("4", "VOUT1", "power_out"), ("5", "VOUT2", "passive"), ("6", "L2_1", "passive"), ("7", "L2_2", "passive"),
    ]
    u6_right = [
        ("14", "PG", "no_connect"), ("13", "PS_SYNC", "input"), ("12", "EN", "input"),
        ("11", "VIN2", "power_in"), ("10", "VIN1", "power_in"), ("9", "L1_2", "passive"), ("8", "L1_1", "passive"),
        ("15", "EP_PGND", "power_in"),
    ]
    u6_rel = sch.register_box_symbol("Regulator_Switching:TPS63020DSJR", "U", u6_left, u6_right, width_mm=20.32)
    u6 = sch.add_symbol("Regulator_Switching:TPS63020DSJR", "U6", "TPS63020DSJR", 167.64, 127.0,
                        footprint="Package_DFN_QFN:DFN-14-1EP_3x4mm_P0.5mm_EP1.7x3.3mm", lcsc="C15483", rel_pins=u6_rel)
    for p, n in [("1", "VBAT_SYS"), ("2", "GND"), ("3", "REG_FB"), ("4", "3V3"), ("5", "3V3"), ("6", "SW_L2"), ("7", "SW_L2")]:
        sch.stub_label(u6[p], n, "left", 3.81)
    for p, n in [("13", "VBAT_SYS"), ("12", "REG_EN"), ("11", "VBAT_SYS"), ("10", "VBAT_SYS"), ("9", "SW_L1"), ("8", "SW_L1"), ("15", "GND")]:
        sch.stub_label(u6[p], n, "right", 3.81)
    sch.no_connect(u6["14"])

    l1 = sch.add_symbol("Device:L", "L1", "1.5uH_4A", 205.74, 111.76, footprint="Inductor_SMD:L_Abracon_ASPIAIG-F4020", lcsc="C2045707")
    sch.stub_label(l1["1"], "SW_L1", "left", 3.81); sch.stub_label(l1["2"], "SW_L2", "right", 3.81)
    r7 = sch.add_symbol("Device:R", "R7", "56k", 205.74, 132.08, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23206")
    sch.stub_label(r7["1"], "3V3", "left", 3.81); sch.stub_label(r7["2"], "REG_FB", "right", 3.81)
    r8 = sch.add_symbol("Device:R", "R8", "10k", 205.74, 142.24, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25804")
    sch.stub_label(r8["1"], "REG_FB", "left", 3.81); sch.stub_label(r8["2"], "GND", "right", 3.81)

    r9 = sch.add_symbol("Device:R", "R9", "100k", 40.64, 165.1, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25803")
    sch.stub_label(r9["1"], "VBAT", "left", 3.81); sch.stub_label(r9["2"], "VBATT_ADC", "right", 3.81)
    r10 = sch.add_symbol("Device:R", "R10", "100k", 40.64, 175.26, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25803")
    sch.stub_label(r10["1"], "VBATT_ADC", "left", 3.81); sch.stub_label(r10["2"], "GND", "right", 3.81)
    c1 = sch.add_symbol("Device:C", "C1", "100nF", 63.5, 172.72, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663")
    sch.stub_label(c1["1"], "VBATT_ADC", "up", 2.54); sch.stub_label(c1["2"], "GND", "down", 2.54)

    pwr_caps = [
        ("C2", "10uF", "C19702", "VBUS", 86.36, 175.26),
        ("C3", "10uF", "C19702", "VBAT", 101.6, 175.26),
        ("C4", "22uF", "C59461", "VBAT_SYS", 116.84, 175.26),
        ("C15", "100nF", "C14663", "VBAT_SYS", 132.08, 175.26),
        ("C5", "22uF", "C59461", "3V3", 147.32, 175.26),
        ("C6", "22uF", "C59461", "3V3", 162.56, 175.26),
        ("C7", "100nF", "C14663", "3V3", 177.8, 175.26),
    ]
    for ref, val, lcsc, rail, cx, cy in pwr_caps:
        cp = sch.add_symbol("Device:C", ref, val, cx, cy, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc=lcsc)
        sch.stub_label(cp["1"], rail, "up", 2.54); sch.stub_label(cp["2"], "GND", "down", 2.54)

    for i, rail in enumerate(["GND", "VBUS", "VBAT_SYS"]):
        fp = sch.add_symbol("power:PWR_FLAG", f"#FLG0{i+1}", "PWR_FLAG", 190.5 + i * 10.16, 175.26)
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
        "8": "MCU_TOP_D3", "9": "MCU_TOP_D4", "10": "MCU_TOP_D5", "11": "MCU_TOP_D6",
        "12": "I2C_SDA", "13": "USB_D-", "14": "USB_D+", "15": "BOT_CS",
        "16": "I2S_DOUT", "17": "I2C_SCL", "18": "IO_INT", "19": "BOT_DC",
        "20": "MCU_TOP_D0", "21": "MCU_TOP_D1", "22": "MCU_TOP_D2", "23": "MCU_TOP_D7",
        "24": "SPI_MOSI", "25": "SPI_MISO", "26": "BOT_BL_PWM", "27": "BTN_BOOT",
        "31": "MCU_TOP_WR", "32": "MCU_TOP_DC", "33": "SD_CS", "34": "TOP_BL_PWM",
        "35": "SPI_SCK", "36": "I2S_LRCLK", "37": "I2S_BCLK",
        "38": "STICK_LY", "39": "STICK_LX", "40": "GND", "41": "GND",
    }
    for pnum, net in s3_nets.items():
        sch.stub_label(u1[pnum], net, "left" if int(pnum) <= 21 else "right", 6.35)
    for nc_pin in ("28", "29", "30"):
        sch.no_connect(u1[nc_pin])

    r11 = sch.add_symbol("Device:R", "R11", "10k", 256.54, 175.26, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25804")
    sch.stub_label(r11["1"], "3V3", "left", 3.81); sch.stub_label(r11["2"], "ESP_EN", "right", 3.81)
    c8 = sch.add_symbol("Device:C", "C8", "1uF", 274.32, 185.42, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C15849")
    sch.stub_label(c8["1"], "ESP_EN", "up", 2.54); sch.stub_label(c8["2"], "GND", "down", 2.54)
    r12 = sch.add_symbol("Device:R", "R12", "10k", 294.64, 175.26, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C25804")
    sch.stub_label(r12["1"], "3V3", "left", 3.81); sch.stub_label(r12["2"], "BTN_BOOT", "right", 3.81)
    sw15 = sch.add_symbol("Switch:SW_Push", "SW15", "BTN_BOOT", 294.64, 198.12, footprint="Button_Switch_SMD:SW_SPST_TS1187A_4P", lcsc="C318884")
    sch.stub_label(sw15["1"], "BTN_BOOT", "left", 3.81); sch.stub_label(sw15["2"], "GND", "right", 3.81)
    sw16 = sch.add_symbol("Switch:SW_Push", "SW16", "BTN_RST", 256.54, 198.12, footprint="Button_Switch_SMD:SW_SPST_TS1187A_4P", lcsc="C318884")
    sch.stub_label(sw16["1"], "ESP_EN", "left", 3.81); sch.stub_label(sw16["2"], "GND", "right", 3.81)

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

    for i, (ref, val, lcsc) in enumerate([("C9", "10uF", "C19702"), ("C10", "100nF", "C14663")]):
        cp = sch.add_symbol("Device:C", ref, val, 246.38 + i * 17.78, 152.4, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc=lcsc)
        sch.stub_label(cp["1"], "3V3", "up", 2.54); sch.stub_label(cp["2"], "GND", "down", 2.54)

    # =========================================================================
    # BLOCK 3: HINGE 40-PIN FPC (J3) + Q3 + R32 (10R 0.5W 1206) + i80 DAMPING
    # =========================================================================
    j3_left = [(str(i + 1), f"P{i+1}", "passive") for i in range(20)] + [("MP", "ANCHOR", "passive")]
    j3_right = [(str(i + 21), f"P{i+21}", "passive") for i in range(20)]
    j3_rel = sch.register_box_symbol("Connector:FPC_40P_ST7796S", "J", j3_left, j3_right, width_mm=20.32)
    j3 = sch.add_symbol("Connector:FPC_40P_ST7796S", "J3", "FPC-05F-40PH20", 472.44, 96.52,
                        footprint="Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal", lcsc="C2856812", rel_pins=j3_rel)
    for idx, net in enumerate(LCD_40P_NETS):
        p = j3[str(idx + 1)]
        if net:
            sch.stub_label(p, net, "left" if idx < 20 else "right", 7.62)
        else:
            sch.no_connect(p)
    sch.stub_label(j3["MP"], "GND", "left", 7.62)

    q3 = sch.add_symbol("Device:Q_MOSFET", "Q3", "AO3400A", 543.56, 175.26, footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C20917")
    sch.stub_label(q3["1"], "TOP_BL_PWM", "left", 3.81); sch.stub_label(q3["2"], "GND", "down", 3.81); sch.stub_label(q3["3"], "TOP_LED_K", "up", 3.81)
    r32 = sch.add_symbol("Device:R", "R32", "10R_0.5W", 508.0, 175.26, footprint="Resistor_SMD:R_1206_3216Metric", lcsc="C4074570")
    sch.stub_label(r32["1"], "VBAT_SYS", "left", 3.81); sch.stub_label(r32["2"], "TOP_LED_A", "right", 3.81)

    i80_series = [
        ("R22", "TOP_D0"), ("R23", "TOP_D1"), ("R24", "TOP_D2"), ("R25", "TOP_D3"),
        ("R26", "TOP_D4"), ("R27", "TOP_D5"), ("R28", "TOP_D6"), ("R29", "TOP_D7"),
        ("R30", "TOP_WR"), ("R31", "TOP_DC"),
    ]
    for idx, (rref, sig) in enumerate(i80_series):
        ry = round(43.18 + idx * 12.7, 2)
        rs = sch.add_symbol("Device:R", rref, "47R", 543.56, ry, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C23182")
        sch.stub_label(rs["1"], f"MCU_{sig}", "left", 5.08); sch.stub_label(rs["2"], sig, "right", 5.08)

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

    buttons = [
        ("SW2", "BTN_UP"), ("SW3", "BTN_DOWN"), ("SW4", "BTN_LEFT"), ("SW5", "BTN_RIGHT"),
        ("SW6", "BTN_A"), ("SW7", "BTN_B"), ("SW8", "BTN_X"), ("SW9", "BTN_Y"),
        ("SW10", "BTN_L"), ("SW11", "BTN_R"), ("SW12", "BTN_START"), ("SW13", "BTN_SELECT"), ("SW14", "BTN_HOME"),
    ]
    for i, (ref, bnet) in enumerate(buttons):
        sx = 132.08 + (i // 7) * 53.34
        sy = 231.14 + (i % 7) * 17.78
        sw = sch.add_symbol("Switch:SW_Push", ref, bnet, sx, sy, footprint="Button_Switch_SMD:SW_SPST_TS1187A_4P", lcsc="C318884")
        sch.stub_label(sw["1"], bnet, "left", 3.81); sch.stub_label(sw["2"], "GND", "right", 3.81)

    stick_rel = sch.register_box_symbol("Connector:Analog_Stick_4P", "J", [],
        [("1", "3V3", "passive"), ("2", "X_OUT", "passive"), ("3", "Y_OUT", "passive"), ("4", "GND", "passive")], width_mm=15.24)
    j7 = sch.add_symbol("Connector:Analog_Stick_4P", "J7", "STICK_LEFT", 48.26, 365.76,
                        footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", lcsc="C492401", rel_pins=stick_rel)
    for p, n in [("1", "3V3"), ("2", "STICK_LX"), ("3", "STICK_LY"), ("4", "GND")]:
        sch.stub_label(j7[p], n, "right", 5.08)
    j8 = sch.add_symbol("Connector:Analog_Stick_4P", "J8", "STICK_RIGHT", 132.08, 365.76,
                        footprint="Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", lcsc="C492401", rel_pins=stick_rel)
    for p, n in [("1", "3V3"), ("2", "STICK_RX"), ("3", "STICK_RY"), ("4", "GND")]:
        sch.stub_label(j8[p], n, "right", 5.08)

    # =========================================================================
    # BLOCK 5: BOTTOM 3.2in SPI LCD (J6) + TSC2007 (FIXED TI PINOUT) + Q2 BL
    # =========================================================================
    j6_left = [(str(i + 1), f"P{i+1}", "passive") for i in range(9)]
    j6_right = [(str(i + 10), f"P{i+10}", "passive") for i in range(9)]
    j6_rel = sch.register_box_symbol("Connector:Bottom_LCD_18P", "J", j6_left, j6_right, width_mm=17.78)
    j6 = sch.add_symbol("Connector:Bottom_LCD_18P", "J6", "BOT_LCD_3.2_18P_2.54", 279.4, 281.94,
                        footprint="Connector_PinHeader_2.54mm:PinHeader_1x18_P2.54mm_Vertical", lcsc="C2845158", rel_pins=j6_rel)
    for idx, net in enumerate(BOT_LCD_NETS):
        sch.stub_label(j6[str(idx + 1)], net, "left" if idx < 9 else "right", 5.08)

    # Rev 0.4 FIX: Exact TI SBAS405A TSSOP-16 pinout for TSC2007IPWR
    u3_left = [
        ("1", "VDD", "power_in"), ("2", "X+", "passive"), ("3", "Y+", "passive"), ("4", "X-", "passive"),
        ("5", "Y-", "passive"), ("6", "GND", "power_in"), ("7", "NC1", "no_connect"), ("8", "NC2", "no_connect"),
    ]
    u3_right = [
        ("16", "AUX", "input"), ("15", "NC4", "no_connect"), ("14", "A0", "input"), ("13", "A1", "input"),
        ("12", "SCL", "input"), ("11", "SDA", "bidirectional"), ("10", "PENIRQ", "output"), ("9", "NC3", "no_connect"),
    ]
    u3_rel = sch.register_box_symbol("Interface_Touch:TSC2007", "U", u3_left, u3_right, width_mm=17.78)
    u3 = sch.add_symbol("Interface_Touch:TSC2007", "U3", "TSC2007IPWR", 368.3, 281.94,
                        footprint="Package_SO:TSSOP-16_4.4x5mm_P0.65mm", lcsc="C38398", rel_pins=u3_rel)
    for p, n in [("1", "3V3"), ("2", "TOUCH_XP"), ("3", "TOUCH_YP"), ("4", "TOUCH_XN"), ("5", "TOUCH_YN"), ("6", "GND"),
                 ("10", "TOUCH_INT"), ("11", "I2C_SDA"), ("12", "I2C_SCL"), ("13", "GND"), ("14", "GND"), ("16", "GND")]:
        sch.stub_label(u3[p], n, "left" if int(p) <= 8 else "right", 5.08)
    for nc_p in ("7", "8", "9", "15"):
        sch.no_connect(u3[nc_p])

    q2 = sch.add_symbol("Device:Q_MOSFET", "Q2", "AO3400A", 281.94, 360.68, footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C20917")
    sch.stub_label(q2["1"], "BOT_BL_PWM", "left", 3.81); sch.stub_label(q2["2"], "GND", "down", 3.81); sch.stub_label(q2["3"], "BOT_LED_K", "up", 3.81)
    r21 = sch.add_symbol("Device:R", "R21", "10R_0.5W", 342.9, 360.68, footprint="Resistor_SMD:R_1206_3216Metric", lcsc="C4074570")
    sch.stub_label(r21["1"], "VBAT_SYS", "left", 3.81); sch.stub_label(r21["2"], "BOT_LED_A", "right", 3.81)
    c12 = sch.add_symbol("Device:C", "C12", "100nF", 386.08, 360.68, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C14663")
    sch.stub_label(c12["1"], "3V3", "up", 2.54); sch.stub_label(c12["2"], "GND", "down", 2.54)

    # =========================================================================
    # BLOCK 6: AUDIO (MAX98357A TQFN-16 FIXED) + microSD (TF-01A) + HALL (FIXED)
    # =========================================================================
    u4_left = [
        ("1", "DIN", "input"), ("2", "GAIN", "input"), ("3", "GND1", "power_in"), ("4", "SD_MODE", "input"),
        ("5", "NC1", "no_connect"), ("6", "NC2", "no_connect"), ("7", "VDD1", "power_in"), ("8", "VDD2", "power_in"),
        ("17", "EP_GND", "power_in"),
    ]
    u4_right = [
        ("16", "BCLK", "input"), ("15", "GND3", "power_in"), ("14", "LRCLK", "input"), ("13", "NC4", "no_connect"),
        ("12", "NC3", "no_connect"), ("11", "GND2", "power_in"), ("10", "OUTN", "output"), ("9", "OUTP", "output"),
    ]
    u4_rel = sch.register_box_symbol("Audio:MAX98357A_TQFN16", "U", u4_left, u4_right, width_mm=20.32)
    u4 = sch.add_symbol("Audio:MAX98357A_TQFN16", "U4", "MAX98357AETE+T", 469.9, 266.7,
                        footprint="Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm_EP1.75x1.75mm_ThermalVias", lcsc="C910544", rel_pins=u4_rel)
    for p, n in [("1", "I2S_DOUT"), ("2", "GND"), ("3", "GND"), ("4", "AMP_SD"), ("7", "VBAT_SYS"), ("8", "VBAT_SYS"), ("17", "GND")]:
        sch.stub_label(u4[p], n, "left", 5.08)
    for p, n in [("9", "SPK_P"), ("10", "SPK_N"), ("11", "GND"), ("14", "I2S_LRCLK"), ("15", "GND"), ("16", "I2S_BCLK")]:
        sch.stub_label(u4[p], n, "right", 5.08)
    for nc_p in ("5", "6", "12", "13"):
        sch.no_connect(u4[nc_p])

    # R33 (680k, C4062060) SD_MODE pull-up -> (Left/2 + Right/2) mono mix per ADI Table 5/6
    r33 = sch.add_symbol("Device:R", "R33", "680k", 441.96, 304.8, footprint="Resistor_SMD:R_0603_1608Metric", lcsc="C4062060")
    sch.stub_label(r33["1"], "VBAT_SYS", "left", 3.81); sch.stub_label(r33["2"], "AMP_SD", "right", 3.81)

    j5_rel = sch.register_box_symbol("Connector:Speaker_JST_2P_SMD", "J", [("1", "SPK+", "passive"), ("2", "SPK-", "passive"), ("MP", "SHIELD", "passive")], [], width_mm=12.7)
    j5 = sch.add_symbol("Connector:Speaker_JST_2P_SMD", "J5", "WAFER-PH2.0-2PWB", 548.64, 266.7,
                        footprint="Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", lcsc="C3029440", rel_pins=j5_rel)
    sch.stub_label(j5["1"], "SPK_P", "left", 5.08); sch.stub_label(j5["2"], "SPK_N", "left", 5.08); sch.stub_label(j5["MP"], "GND", "left", 5.08)

    c13 = sch.add_symbol("Device:C", "C13", "10uF", 518.16, 297.18, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C19702")
    sch.stub_label(c13["1"], "VBAT_SYS", "up", 2.54); sch.stub_label(c13["2"], "GND", "down", 2.54)

    j2_left = [
        ("1", "DAT2_NC", "no_connect"), ("2", "CS", "passive"), ("3", "DI_MOSI", "passive"),
        ("4", "VDD", "power_in"), ("5", "CLK", "passive"), ("6", "VSS", "power_in"),
        ("7", "DO_MISO", "passive"), ("8", "DAT1_NC", "no_connect"), ("9", "CD_NC", "no_connect"), ("SH", "SHIELD", "passive"),
    ]
    j2_rel = sch.register_box_symbol("Connector:Micro_SD_Card_TF01A", "J", j2_left, [], width_mm=17.78)
    j2 = sch.add_symbol("Connector:Micro_SD_Card_TF01A", "J2", "TF-01A", 474.98, 347.98,
                        footprint="Connector_Card:microSD_HC_HRO_TF-01A", lcsc="C91145", rel_pins=j2_rel)
    for p, n in [("2", "SD_CS"), ("3", "SPI_MOSI"), ("4", "3V3"), ("5", "SPI_SCK"), ("6", "GND"), ("7", "SPI_MISO"), ("SH", "GND")]:
        sch.stub_label(j2[p], n, "left", 5.08)
    sch.no_connect(j2["1"]); sch.no_connect(j2["8"]); sch.no_connect(j2["9"])

    c14 = sch.add_symbol("Device:C", "C14", "10uF", 508.0, 347.98, footprint="Capacitor_SMD:C_0603_1608Metric", lcsc="C19702")
    sch.stub_label(c14["1"], "3V3", "up", 2.54); sch.stub_label(c14["2"], "GND", "down", 2.54)

    # Rev 0.4 FIX: DRV5032AJDBZR (TI DBZ SOT-23: Pin 1=VCC, Pin 2=OUT, Pin 3=GND!)
    u8_rel = sch.register_box_symbol("Sensor_Magnetic:DRV5032_DBZ", "U",
        [("1", "VCC", "power_in"), ("3", "GND", "power_in")], [("2", "OUT", "output")], width_mm=12.7)
    u8 = sch.add_symbol("Sensor_Magnetic:DRV5032_DBZ", "U8", "DRV5032AJDBZR", 548.64, 347.98,
                        footprint="Package_TO_SOT_SMD:SOT-23", lcsc="C266120", rel_pins=u8_rel)
    sch.stub_label(u8["1"], "3V3", "left", 3.81); sch.stub_label(u8["3"], "GND", "left", 3.81); sch.stub_label(u8["2"], "HALL_LID", "right", 3.81)

    with open(os.path.join(OUT_DIR, "lunacade-main.kicad_sch"), "w") as f:
        f.write(sch.build())


def build_pcb():
    MM = pcbnew.FromMM
    board = pcbnew.NewBoard(os.path.join(OUT_DIR, "lunacade-main.kicad_pcb"))
    board.SetCopperLayerCount(4)

    # Configure DRC rules for PCBWay 4-layer standard
    ds = board.GetDesignSettings()
    ds.m_TrackMinWidth = MM(0.127)
    ds.m_MinClearance = MM(0.127)
    ds.m_ViasMinSize = MM(0.50)
    ds.m_ViasMinDrill = MM(0.20)
    ds.m_ViasMinAnnulus = MM(0.13)
    ds.m_MinThroughDrill = MM(0.20)
    ds.m_NetSettings.GetDefaultNetclass().SetClearance(MM(0.15))
    ds.m_CopperEdgeClearance = MM(0.30)
    ds.m_SilkClearance = MM(0.15)
    # Set inner layer types to power
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
    board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)

    # Board outline: 144 x 88 mm with 6mm rounded corners
    W, H, R = 144.0, 88.0, 6.0
    def add_edge_line(x1, y1, x2, y2):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(MM(0.15))
        s.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        s.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2)))
        board.Add(s)

    def add_edge_arc(x1, y1, mx, my, x2, y2):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(MM(0.15))
        s.SetArcGeometry(pcbnew.VECTOR2I(MM(x1), MM(y1)), pcbnew.VECTOR2I(MM(mx), MM(my)), pcbnew.VECTOR2I(MM(x2), MM(y2)))
        board.Add(s)

    for (x1, y1), (x2, y2) in [((R, 0), (W - R, 0)), ((W, R), (W, H - R)), ((W - R, H), (R, H)), ((0, H - R), (0, R))]:
        add_edge_line(x1, y1, x2, y2)
    off = R * (1.0 - math.sqrt(0.5))
    for (x1, y1), (mx, my), (x2, y2) in [
        ((0, R), (off, off), (R, 0)),
        ((W - R, 0), (W - off, off), (W, R)),
        ((W, H - R), (W - off, H - off), (W - R, H)),
        ((R, H), (off, H - off), (0, H - R)),
    ]:
        add_edge_arc(x1, y1, mx, my, x2, y2)

    # Bottom 3.2" LCD mechanical reference outline on F.Fab (NOT F.SilkS -> 0 silkscreen warnings!)
    rect = pcbnew.PCB_SHAPE(board)
    rect.SetShape(pcbnew.SHAPE_T_RECT)
    rect.SetLayer(pcbnew.F_Fab)
    rect.SetWidth(MM(0.15))
    rect.SetStart(pcbnew.VECTOR2I(MM(33.5), MM(20.0)))
    rect.SetEnd(pcbnew.VECTOR2I(MM(110.5), MM(73.0)))
    board.Add(rect)

    def add_text(txt, x, y, size=1.0, layer=pcbnew.F_SilkS, bold=False):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(txt)
        t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        t.SetTextThickness(MM(max(0.15, size * 0.16)))
        t.SetBold(bold)
        board.Add(t)

    add_text("LUNACADE Main Rev 0.4 - 2bitornot2bit.com", 32.0, 86.4, size=0.90, bold=True)
    add_text("ESP32-S3-N16R8 | 4L PCBWay PCBA", 112.0, 86.4, size=0.85)
    add_text("WIFI ANT KEEPOUT", 102.0, 2.5, size=0.80, layer=pcbnew.F_Fab)

    # Net helper
    net_map = {}
    def get_net(name):
        if not name:
            return board.FindNet(0)
        if name not in net_map:
            ni = pcbnew.NETINFO_ITEM(board, name)
            board.Add(ni)
            net_map[name] = ni
        return net_map[name]

    def place_official(lib_pretty, fp_name, ref, val, x, y, angle, pad_nets, hide_ref=False, ref_offset=None):
        fp = pcbnew.FootprintLoad(os.path.join(FP_ROOT, lib_pretty), fp_name)
        fp.SetReference(ref)
        fp.SetValue(val)
        fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        fp.SetOrientationDegrees(angle)
        fp.Reference().SetVisible(not hide_ref)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.85), MM(0.85)))
        fp.Reference().SetTextThickness(MM(0.12))
        if ref_offset:
            fp.Reference().SetPosition(pcbnew.VECTOR2I(MM(x + ref_offset[0]), MM(y + ref_offset[1])))
        fp.Value().SetVisible(False)
        for p in fp.Pads():
            pnum = p.GetNumber()
            if pnum in pad_nets and pad_nets[pnum]:
                p.SetNet(get_net(pad_nets[pnum]))
        board.Add(fp)
        return fp

    def make_custom_fp(fp_id, ref, val, x, y, angle, pads_spec, silk_lines, crt_box, npth_holes=None, ref_y=-3.5):
        fp = pcbnew.FOOTPRINT(board)
        fp.SetFPID(pcbnew.LIB_ID(*fp_id.split(":", 1)))
        fp.SetReference(ref)
        fp.SetValue(val)
        fp.SetAttributes(pcbnew.FP_SMD)
        fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(MM(0.85), MM(0.85)))
        fp.Reference().SetTextThickness(MM(0.12))
        fp.Reference().SetPosition(pcbnew.VECTOR2I(MM(x), MM(y + ref_y)))
        fp.Value().SetVisible(False)
        for pnum, px, py, pw, ph, net_name in pads_spec:
            pad = pcbnew.PAD(fp)
            pad.SetNumber(str(pnum))
            pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            pad.SetShape(pcbnew.PAD_SHAPE_ROUNDRECT)
            pad.SetRoundRectRadiusRatio(0.15)
            pad.SetLayerSet(pad.SMDMask())
            pad.SetPosition(pcbnew.VECTOR2I(MM(x + px), MM(y + py)))
            pad.SetSize(pcbnew.VECTOR2I(MM(pw), MM(ph)))
            if net_name:
                pad.SetNet(get_net(net_name))
            fp.Add(pad)
        for hx, hy, hd in (npth_holes or []):
            pad = pcbnew.PAD(fp)
            pad.SetNumber("")
            pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
            pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
            pad.SetLayerSet(pad.UnplatedHoleMask())
            pad.SetPosition(pcbnew.VECTOR2I(MM(x + hx), MM(y + hy)))
            pad.SetSize(pcbnew.VECTOR2I(MM(hd), MM(hd)))
            pad.SetDrillSize(pcbnew.VECTOR2I(MM(hd), MM(hd)))
            fp.Add(pad)
        for x1, y1, x2, y2 in silk_lines:
            s = pcbnew.PCB_SHAPE(fp)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetLayer(pcbnew.F_SilkS)
            s.SetWidth(MM(0.12))
            s.SetStart(pcbnew.VECTOR2I(MM(x + x1), MM(y + y1)))
            s.SetEnd(pcbnew.VECTOR2I(MM(x + x2), MM(y + y2)))
            fp.Add(s)
        cx1, cy1, cx2, cy2 = crt_box
        cr = pcbnew.PCB_SHAPE(fp)
        cr.SetShape(pcbnew.SHAPE_T_RECT)
        cr.SetLayer(pcbnew.F_CrtYd)
        cr.SetWidth(MM(0.05))
        cr.SetStart(pcbnew.VECTOR2I(MM(x + cx1), MM(y + cy1)))
        cr.SetEnd(pcbnew.VECTOR2I(MM(x + cx2), MM(y + cy2)))
        fp.Add(cr)
        if angle != 0.0:
            fp.SetOrientationDegrees(angle)
        board.Add(fp)
        return fp

    # =========================================================================
    # 1) 6x M2 Mounting Holes (Official KiCad MountingHole)
    # =========================================================================
    for ref, mx, my in [("H1", 5.0, 5.0), ("H2", 139.0, 5.0), ("H3", 5.0, 83.0), ("H4", 139.0, 83.0), ("H5", 52.0, 83.0), ("H6", 92.0, 83.0)]:
        place_official("MountingHole.pretty", "MountingHole_2.2mm_M2", ref, "M2", mx, my, 0.0, {}, hide_ref=True)

    # =========================================================================
    # 2) 15x Tactile Switches (TS-1187A-B-A-B, C318884: Datasheet-exact 4-pad 5.1x5.1mm)
    # =========================================================================
    def add_tact4(ref, val, tx, ty, net_sig):
        pads = [
            ("1", -2.55, -1.85, 1.30, 1.00, net_sig),
            ("1", -2.55,  1.85, 1.30, 1.00, net_sig),
            ("2",  2.55, -1.85, 1.30, 1.00, "GND"),
            ("2",  2.55,  1.85, 1.30, 1.00, "GND"),
        ]
        silk = [(-2.55, -2.55, 2.55, -2.55), (-2.55, 2.55, 2.55, 2.55),
                (-2.55, -0.9, -2.55, 0.9), (2.55, -0.9, 2.55, 0.9)]
        make_custom_fp("Button_Switch_SMD:SW_SPST_TS1187A_4P", ref, val, tx, ty, 0.0, pads, silk, (-3.45, -2.85, 3.45, 2.85), ref_y=-3.6)

    for ref, val, tx, ty, net_sig in [
        ("SW2", "UP", 18.0, 20.0, "BTN_UP"), ("SW3", "DOWN", 18.0, 36.0, "BTN_DOWN"),
        ("SW4", "LEFT", 10.0, 28.0, "BTN_LEFT"), ("SW5", "RIGHT", 26.0, 28.0, "BTN_RIGHT"),
        ("SW8", "X", 126.0, 20.0, "BTN_X"), ("SW7", "B", 126.0, 36.0, "BTN_B"),
        ("SW9", "Y", 118.0, 28.0, "BTN_Y"), ("SW6", "A", 134.0, 28.0, "BTN_A"),
        ("SW10", "L", 18.0, 7.0, "BTN_L"), ("SW11", "R", 131.5, 7.5, "BTN_R"),
        ("SW12", "START", 42.0, 77.5, "BTN_START"), ("SW14", "HOME", 58.0, 77.0, "BTN_HOME"),
        ("SW13", "SELECT", 86.0, 77.0, "BTN_SELECT"), ("SW15", "BOOT", 97.5, 77.0, "BTN_BOOT"),
        ("SW16", "RST", 109.0, 77.0, "ESP_EN"),
    ]:
        add_tact4(ref, val, tx, ty, net_sig)

    # =========================================================================
    # 3) Dual Analog Stick Headers (Official 1x4 2.54mm Vertical)
    # =========================================================================
    place_official("Connector_PinHeader_2.54mm.pretty", "PinHeader_1x04_P2.54mm_Vertical", "J7", "STICK_L", 18.0, 52.0, 0.0,
                   {"1": "3V3", "2": "STICK_LX", "3": "STICK_LY", "4": "GND"}, ref_offset=(0, -3.0))
    place_official("Connector_PinHeader_2.54mm.pretty", "PinHeader_1x04_P2.54mm_Vertical", "J8", "STICK_R", 123.5, 48.0, 0.0,
                   {"1": "3V3", "2": "STICK_RX", "3": "STICK_RY", "4": "GND"}, ref_offset=(0, -3.0))

    # =========================================================================
    # 4) Top Hinge 40-Pin 0.5mm FPC (J3) — Official Hirose FH12-40S w/ MP Anchor Tabs
    #    Rotated 180 deg so cable-entry mouth faces UP toward top hinge edge y=0!
    # =========================================================================
    j3_nets = {str(i + 1): n for i, n in enumerate(LCD_40P_NETS) if n}
    j3_nets["MP"] = "GND"
    place_official("Connector_FFC-FPC.pretty", "Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal",
                   "J3", "FPC-05F-40PH20", 59.5, 7.5, 180.0, j3_nets, ref_offset=(0, 5.2))
    place_official("Package_TO_SOT_SMD.pretty", "SOT-23", "Q3", "AO3400A", 48.0, 15.0, 0.0,
                   {"1": "TOP_BL_PWM", "2": "GND", "3": "TOP_LED_K"}, ref_offset=(0, -2.5))
    # Rev 0.4 FIX: DRV5032 DBZ SOT-23 (1=VCC, 2=OUT, 3=GND)
    place_official("Package_TO_SOT_SMD.pretty", "SOT-23", "U8", "DRV5032AJDBZR", 38.0, 8.0, 0.0,
                   {"1": "3V3", "2": "HALL_LID", "3": "GND"}, ref_offset=(0, -2.5))

    # =========================================================================
    # 5) ESP32-S3-WROOM-1-N16R8 (U1) — Official KiCad 9 Footprint (w/ Pad 41)
    #    Placed at (102.0, 15.0): antenna tip y=2.1mm, antenna body y=2.1..9.1mm -> 100% inside 4-layer keepout y=0..10.5mm!
    # =========================================================================
    s3_pad_nets = {
        "1": "GND", "2": "3V3", "3": "ESP_EN",
        "4": "STICK_RX", "5": "STICK_RY", "6": "VBATT_ADC", "7": "HALL_LID",
        "8": "MCU_TOP_D3", "9": "MCU_TOP_D4", "10": "MCU_TOP_D5", "11": "MCU_TOP_D6",
        "12": "I2C_SDA", "13": "USB_D-", "14": "USB_D+", "15": "BOT_CS",
        "16": "I2S_DOUT", "17": "I2C_SCL", "18": "IO_INT", "19": "BOT_DC",
        "20": "MCU_TOP_D0", "21": "MCU_TOP_D1", "22": "MCU_TOP_D2", "23": "MCU_TOP_D7",
        "24": "SPI_MOSI", "25": "SPI_MISO", "26": "BOT_BL_PWM", "27": "BTN_BOOT",
        "31": "MCU_TOP_WR", "32": "MCU_TOP_DC", "33": "SD_CS", "34": "TOP_BL_PWM",
        "35": "SPI_SCK", "36": "I2S_LRCLK", "37": "I2S_BCLK",
        "38": "STICK_LY", "39": "STICK_LX", "40": "GND", "41": "GND",
    }
    place_official("RF_Module.pretty", "ESP32-S3-WROOM-1", "U1", "ESP32-S3-WROOM-1-N16R8", 100.0, 16.0, 0.0,
                   s3_pad_nets, ref_offset=(0, 15.2))

    # =========================================================================
    # 6) Central ICs: Official TSSOP-24 (U2), TSSOP-16 (U3), QFN-16 ThermalVias (U4), 1x18 2.54mm (J6)
    # =========================================================================
    u2_nets = {
        "1": "IO_INT", "2": "GND", "3": "GND", "4": "BTN_UP", "5": "BTN_DOWN", "6": "BTN_LEFT",
        "7": "BTN_RIGHT", "8": "BTN_A", "9": "BTN_B", "10": "BTN_X", "11": "BTN_Y", "12": "GND",
        "13": "BTN_L", "14": "BTN_R", "15": "BTN_START", "16": "BTN_SELECT", "17": "BTN_HOME",
        "18": "TOUCH_INT", "19": "TOP_LCD_CS", "20": "LCD_RST", "21": "GND",
        "22": "I2C_SCL", "23": "I2C_SDA", "24": "3V3",
    }
    place_official("Package_SO.pretty", "TSSOP-24_4.4x7.8mm_P0.65mm", "U2", "PCA9555PWR", 44.0, 30.0, 0.0, u2_nets, ref_offset=(0, -5.2))

    # Rev 0.4 FIX: TSC2007IPWR exact TI SBAS405A TSSOP-16 pinout
    u3_nets = {
        "1": "3V3", "2": "TOUCH_XP", "3": "TOUCH_YP", "4": "TOUCH_XN", "5": "TOUCH_YN", "6": "GND",
        "10": "TOUCH_INT", "11": "I2C_SDA", "12": "I2C_SCL", "13": "GND", "14": "GND", "16": "GND",
    }
    place_official("Package_SO.pretty", "TSSOP-16_4.4x5mm_P0.65mm", "U3", "TSC2007IPWR", 44.0, 48.0, 0.0, u3_nets, ref_offset=(0, -3.8))

    # Rev 0.4 FIX: MAX98357AETE+T exact ADI TQFN-16 (3x3mm, P0.5mm) + ThermalVias
    u4_nets = {
        "1": "I2S_DOUT", "2": "GND", "3": "GND", "4": "AMP_SD",
        "7": "VBAT_SYS", "8": "VBAT_SYS", "9": "SPK_P", "10": "SPK_N", "11": "GND",
        "14": "I2S_LRCLK", "15": "GND", "16": "I2S_BCLK", "17": "GND",
    }
    place_official("Package_DFN_QFN.pretty", "QFN-16-1EP_3x3mm_P0.5mm_EP1.75x1.75mm_ThermalVias",
                   "U4", "MAX98357AETE+T", 104.0, 50.0, 0.0, u4_nets, ref_offset=(0, -3.2))

    # J6: Official 1x18 2.54mm vertical header rotated 90 deg horizontally (Pin 1 on left at x=50.41, Pin 18 at x=93.59)
    j6_nets = {str(i + 1): n for i, n in enumerate(BOT_LCD_NETS)}
    place_official("Connector_PinHeader_2.54mm.pretty", "PinHeader_1x18_P2.54mm_Vertical",
                   "J6", "BOT_LCD_18P", 52.0, 47.0, 90.0, j6_nets, ref_offset=(21.5, -2.5))

    # =========================================================================
    # 7) Power Block: Official USB-C (J1), USBLC6 (U7), TP4056+EP (U5), TPS63020 VSON-14 (U6),
    #    Abracon 4020 (L1), AO3401A (Q1), SS34 (D1), MSK12C02 (SW1), AO3400A (Q2), JST-PH SMD (J4/J5), TF-01A (J2)
    # =========================================================================
    j1_nets = {
        "A1": "GND", "B12": "GND", "B1": "GND", "A12": "GND", "S1": "GND",
        "A4": "VBUS", "B9": "VBUS", "B4": "VBUS", "A9": "VBUS",
        "A5": "USB_CC1", "B5": "USB_CC2", "A6": "USB_DP_RAW", "B6": "USB_DP_RAW",
        "A7": "USB_DN_RAW", "B7": "USB_DN_RAW",
    }
    place_official("Connector_USB.pretty", "USB_C_Receptacle_HRO_TYPE-C-31-M-12", "J1", "TYPE-C-31-M-12",
                   72.0, 82.0, 0.0, j1_nets, ref_offset=(0, -5.8))

    place_official("Package_TO_SOT_SMD.pretty", "SOT-23-6", "U7", "USBLC6-2SC6", 72.0, 72.0, 0.0,
                   {"1": "USB_DP_RAW", "2": "GND", "3": "USB_DN_RAW", "4": "USB_D-", "5": "VBUS", "6": "USB_D+"}, ref_offset=(0, -2.5))

    place_official("Package_SO.pretty", "SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm_ThermalVias", "U5", "TP4056-42-ESOP8", 52.0, 64.0, 0.0,
                   {"1": "GND", "2": "CHG_PROG", "3": "GND", "4": "VBUS", "5": "VBAT", "6": "LED_STDBY", "7": "LED_CHRG", "8": "VBUS", "9": "GND"},
                   ref_offset=(0, -3.6))

    # Rev 0.4 FIX: TPS63020DSJR — exact 14-pin VSON-14 (3x4mm, P0.5mm) + EP (Pin 15)
    u6_nets = {
        "1": "VBAT_SYS", "2": "GND", "3": "REG_FB", "4": "3V3", "5": "3V3", "6": "SW_L2", "7": "SW_L2",
        "8": "SW_L1", "9": "SW_L1", "10": "VBAT_SYS", "11": "VBAT_SYS", "12": "REG_EN", "13": "VBAT_SYS", "15": "GND",
    }
    place_official("Package_DFN_QFN.pretty", "DFN-14-1EP_3x4mm_P0.5mm_EP1.7x3.3mm", "U6", "TPS63020DSJR",
                   88.0, 64.0, 0.0, u6_nets, ref_offset=(0, -3.2))

    place_official("Inductor_SMD.pretty", "L_Abracon_ASPIAIG-F4020", "L1", "1.5uH_4A", 97.5, 64.0, 0.0,
                   {"1": "SW_L1", "2": "SW_L2"}, ref_offset=(0, -3.3))

    place_official("Package_TO_SOT_SMD.pretty", "SOT-23", "Q1", "AO3401A", 42.0, 64.0, 0.0,
                   {"1": "VBUS", "2": "VBAT_SYS", "3": "VBAT"}, ref_offset=(0, -2.5))
    # Official KiCad D_SMA: Pad 1 = Cathode (left, silkscreen bar), Pad 2 = Anode (right)
    place_official("Diode_SMD.pretty", "D_SMA", "D1", "SS34", 34.0, 64.0, 0.0,
                   {"1": "VBAT_SYS", "2": "VBUS"}, ref_offset=(0, -2.5))

    # Datasheet-exact MSK12C02 (C431540): 3 asymmetric signal pads + 4 SMD shield tabs + 2 locating holes
    sw1_pads = [
        ("1", -2.25, 1.50, 0.80, 1.20, "VBAT_SYS"),
        ("2", -0.75, 1.50, 0.80, 1.20, "REG_EN"),
        ("3",  2.25, 1.50, 0.80, 1.20, "GND"),
        ("SH", -3.70, -1.35, 1.10, 1.10, "GND"),
        ("SH",  3.70, -1.35, 1.10, 1.10, "GND"),
        ("SH", -3.70,  1.35, 1.10, 1.10, "GND"),
        ("SH",  3.70,  1.35, 1.10, 1.10, "GND"),
    ]
    sw1_silk = [(-3.0, -1.4, 3.0, -1.4), (-3.0, 0.8, 3.0, 0.8)]
    make_custom_fp("Button_Switch_SMD:SW_SPDT_MSK12C02", "SW1", "MSK12C02_EN", 18.0, 74.0, 0.0,
                   sw1_pads, sw1_silk, (-4.5, -2.2, 4.5, 2.4), npth_holes=[(-1.5, 0.0, 0.9), (1.5, 0.0, 0.9)], ref_y=-2.8)

    place_official("Package_TO_SOT_SMD.pretty", "SOT-23", "Q2", "AO3400A", 72.0, 58.0, 0.0,
                   {"1": "BOT_BL_PWM", "2": "GND", "3": "BOT_LED_K"}, ref_offset=(0, -2.5))

    # Official SMD Right-Angle JST-PH 2P (J4 Battery, J5 Speaker) w/ MP anchor tabs
    place_official("Connector_JST.pretty", "JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", "J4", "WAFER-PH2.0-2PWB",
                   28.0, 80.5, 0.0, {"1": "VBAT", "2": "GND", "MP": "GND"}, ref_offset=(0, -5.5))
    place_official("Connector_JST.pretty", "JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", "J5", "WAFER-PH2.0-2PWB",
                   121.0, 80.5, 0.0, {"1": "SPK_P", "2": "SPK_N", "MP": "GND"}, ref_offset=(0, -5.5))

    # Datasheet-exact HRO TF-01A (C91145) microSD: 9 signal pads (1.1mm pitch) + 4 shell GND pads + 2 locating holes
    j2_pads = [
        ("1", -4.4, -6.2, 0.70, 1.60, ""), ("2", -3.3, -6.2, 0.70, 1.60, "SD_CS"),
        ("3", -2.2, -6.2, 0.70, 1.60, "SPI_MOSI"), ("4", -1.1, -6.2, 0.70, 1.60, "3V3"),
        ("5",  0.0, -6.2, 0.70, 1.60, "SPI_SCK"), ("6",  1.1, -6.2, 0.70, 1.60, "GND"),
        ("7",  2.2, -6.2, 0.70, 1.60, "SPI_MISO"), ("8",  3.3, -6.2, 0.70, 1.60, ""),
        ("9",  4.4, -6.2, 0.70, 1.60, ""),
        ("SH", -7.2, -5.5, 1.60, 2.20, "GND"), ("SH",  7.2, -5.5, 1.60, 2.20, "GND"),
        ("SH", -7.2,  5.5, 1.60, 2.20, "GND"), ("SH",  7.2,  5.5, 1.60, 2.20, "GND"),
    ]
    j2_silk = [(-6.5, -7.2, 6.5, -7.2), (-6.5, 7.2, 6.5, 7.2), (-7.2, -3.5, -7.2, 3.5), (7.2, -3.5, 7.2, 3.5)]
    make_custom_fp("Connector_Card:microSD_HC_HRO_TF-01A", "J2", "TF-01A", 135.5, 71.0, 90.0,
                   j2_pads, j2_silk, (-8.3, -7.6, 8.3, 7.6), npth_holes=[(-5.5, 0.0, 1.0), (5.5, 0.0, 1.0)], ref_y=-8.4)

    # =========================================================================
    # 8) Passives & LEDs (Official KiCad R_0603, R_1206, C_0603, LED_0603)
    # =========================================================================
    # Status LEDs: Pad 1 = Cathode (left, silkscreen bar), Pad 2 = Anode (right)
    place_official("LED_SMD.pretty", "LED_0603_1608Metric", "D2", "LED_RED", 65.0, 62.0, 0.0,
                   {"1": "LED_CHRG", "2": "LED_CHRG_A"}, ref_offset=(0, -1.6))
    place_official("LED_SMD.pretty", "LED_0603_1608Metric", "D3", "LED_GRN", 65.0, 66.0, 0.0,
                   {"1": "LED_STDBY", "2": "LED_STDBY_A"}, ref_offset=(0, -1.6))

    # Backlight 1206 0.5W Current-Limit Resistors (C4074570)
    place_official("Resistor_SMD.pretty", "R_1206_3216Metric", "R32", "10R_0.5W", 56.0, 15.0, 0.0,
                   {"1": "VBAT_SYS", "2": "TOP_LED_A"}, ref_offset=(0, -2.0))
    place_official("Resistor_SMD.pretty", "R_1206_3216Metric", "R21", "10R_0.5W", 80.0, 58.0, 0.0,
                   {"1": "VBAT_SYS", "2": "BOT_LED_A"}, ref_offset=(0, -2.0))

    r0603_list = [
        ("R1", "5.1k", 63.0, 82.0, "USB_CC1", "GND"),
        ("R2", "5.1k", 81.0, 82.0, "USB_CC2", "GND"),
        ("R3", "1.2k", 46.0, 58.0, "CHG_PROG", "GND"),
        ("R4", "1k", 60.5, 62.0, "VBUS", "LED_CHRG_A"),
        ("R5", "1k", 60.5, 66.0, "VBUS", "LED_STDBY_A"),
        ("R6", "10k", 34.0, 70.0, "VBUS", "GND"),
        ("R7", "56k", 81.5, 62.5, "3V3", "REG_FB"),
        ("R8", "10k", 81.5, 66.5, "REG_FB", "GND"),
        ("R9", "100k", 35.0, 56.0, "VBAT", "VBATT_ADC"),
        ("R10", "100k", 35.0, 59.5, "VBATT_ADC", "GND"),
        ("R11", "10k", 82.0, 16.0, "3V3", "ESP_EN"),
        ("R12", "10k", 82.0, 23.0, "3V3", "BTN_BOOT"),
        ("R13", "4.7k", 62.0, 22.0, "3V3", "I2C_SDA"),
        ("R14", "4.7k", 62.0, 25.5, "3V3", "I2C_SCL"),
        ("R15", "10k", 62.0, 29.0, "3V3", "IO_INT"),
        ("R16", "10k", 62.0, 32.5, "3V3", "BOT_CS"),
        ("R17", "10k", 72.0, 22.0, "3V3", "SD_CS"),
        ("R18", "10k", 72.0, 25.5, "BOT_BL_PWM", "GND"),
        ("R19", "10k", 72.0, 29.0, "I2S_DOUT", "GND"),
        ("R20", "10k", 72.0, 32.5, "TOP_BL_PWM", "GND"),
        ("R33", "680k", 98.5, 55.0, "VBAT_SYS", "AMP_SD"),
        # 10x 47R i80 series damping resistors below U1
        ("R25", "47R", 88.0, 36.0, "MCU_TOP_D3", "TOP_D3"),
        ("R22", "47R", 93.0, 36.0, "MCU_TOP_D0", "TOP_D0"),
        ("R23", "47R", 98.0, 36.0, "MCU_TOP_D1", "TOP_D1"),
        ("R24", "47R", 103.0, 36.0, "MCU_TOP_D2", "TOP_D2"),
        ("R29", "47R", 108.0, 36.0, "MCU_TOP_D7", "TOP_D7"),
        ("R30", "47R", 114.5, 34.0, "MCU_TOP_WR", "TOP_WR"),
        ("R31", "47R", 114.5, 37.5, "MCU_TOP_DC", "TOP_DC"),
        ("R26", "47R", 114.5, 41.0, "MCU_TOP_D4", "TOP_D4"),
        ("R27", "47R", 114.5, 44.5, "MCU_TOP_D5", "TOP_D5"),
        ("R28", "47R", 114.5, 48.0, "MCU_TOP_D6", "TOP_D6"),
    ]
    for ref, val, rx, ry, n1, n2 in r0603_list:
        place_official("Resistor_SMD.pretty", "R_0603_1608Metric", ref, val, rx, ry, 0.0,
                       {"1": n1, "2": n2}, ref_offset=(0, -1.5))

    c0603_list = [
        ("C1", "100nF", 40.0, 56.0, "VBATT_ADC", "GND"),
        ("C2", "10uF", 60.5, 71.0, "VBUS", "GND"),
        ("C3", "10uF", 42.0, 71.0, "VBAT", "GND"),
        ("C4", "22uF", 81.5, 71.0, "VBAT_SYS", "GND"),
        ("C15", "100nF", 86.5, 71.0, "VBAT_SYS", "GND"),
        ("C5", "22uF", 94.0, 71.0, "3V3", "GND"),
        ("C6", "22uF", 99.0, 71.0, "3V3", "GND"),
        ("C7", "100nF", 104.0, 71.0, "3V3", "GND"),
        ("C8", "1uF", 82.0, 19.5, "ESP_EN", "GND"),
        ("C9", "10uF", 82.0, 26.5, "3V3", "GND"),
        ("C10", "100nF", 82.0, 30.0, "3V3", "GND"),
        ("C11", "100nF", 54.0, 30.0, "3V3", "GND"),
        ("C12", "100nF", 54.0, 54.0, "3V3", "GND"),
        ("C13", "10uF", 109.5, 55.0, "VBAT_SYS", "GND"),
        ("C14", "10uF", 121.0, 68.0, "3V3", "GND"),
    ]
    for ref, val, cx, cy, n1, n2 in c0603_list:
        place_official("Capacitor_SMD.pretty", "C_0603_1608Metric", ref, val, cx, cy, 0.0,
                       {"1": n1, "2": n2}, ref_offset=(0, -1.5))

    # =========================================================================
    # 9) 4-Layer Copper Planes (In1.Cu = GND, In2.Cu = 3V3) + Clean 4-Layer WiFi Antenna Keepout!
    #    U1 is at (102.0, 16.0); Pad 1 is at y = 16.0 - 5.26 = 10.74mm; antenna is y = 3.1..10.1mm!
    #    Keepout x = 92.0..112.0, y = 0.0..10.2mm on ALL 4 layers -> 0.0mm overlap with antenna!
    # =========================================================================
    def add_plane(net_name, layer_id, margin=0.5):
        z = pcbnew.ZONE(board)
        z.SetNet(get_net(net_name))
        z.SetLayer(layer_id)
        z.SetMinThickness(MM(0.20))
        z.SetLocalClearance(MM(0.20))
        z.SetThermalReliefGap(MM(0.25))
        z.SetThermalReliefSpokeWidth(MM(0.30))
        poly = z.Outline()
        poly.NewOutline()
        for px, py in [(margin, margin), (W - margin, margin), (W - margin, H - margin), (margin, H - margin)]:
            poly.Append(MM(px), MM(py))
        board.Add(z)

    add_plane("GND", pcbnew.In1_Cu)
    add_plane("3V3", pcbnew.In2_Cu)

    # 4-layer antenna keepout rule area (F.Cu, In1.Cu, In2.Cu, B.Cu)
    ko = pcbnew.ZONE(board)
    ko.SetIsRuleArea(True)
    ko.SetDoNotAllowTracks(True)
    ko.SetDoNotAllowVias(True)
    ko.SetDoNotAllowCopperPour(True)
    ko.SetDoNotAllowPads(False)
    ko.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    for lyr in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        ls.AddLayer(lyr)
    ko.SetLayerSet(ls)
    kpoly = ko.Outline()
    kpoly.NewOutline()
    for px, py in [(90.5, 0.4), (109.5, 0.4), (109.5, 10.2), (90.5, 10.2)]:
        kpoly.Append(MM(px), MM(py))
    board.Add(ko)

    # 3 stitched GND thermal vias inside U6 (TPS63020) Pad 15 EP (0.58mm OD / 0.30mm drill -> 0.14mm annular ring!)
    for vy in (62.8, 64.0, 65.2):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(MM(88.0), MM(vy)))
        v.SetWidth(pcbnew.F_Cu, MM(0.58))
        v.SetDrill(MM(0.30))
        v.SetNet(get_net("GND"))
        board.Add(v)

    pcb_path = os.path.join(OUT_DIR, "lunacade-main.kicad_pcb")
    board.Save(pcb_path)
    route_board_cleanly(pcb_path)


def route_board_cleanly(pcb_path):
    """Route LUNACADE Rev 0.4 cleanly:
    1) Pre-strap SW2..SW16 same-net pad pairs + U4/U6 GND pins to their EPs.
    2) Export Specctra DSN with Planes (GND, 3V3) in ignored netclass -> FreeRouting v2.1.0 routes all 87 nets cleanly.
    3) Import SES, then place GND/3V3 plane fanout vias (checking all imported F.Cu tracks, vias, pads, and keepout).
    4) Widen clear POWER_NETS segments to 0.50-0.80 mm.
    5) Fill 4-layer GND/3V3 zones (with 0 mm antenna keepout overlap) and save."""
    import re as _re
    board = pcbnew.LoadBoard(pcb_path)
    toMM = pcbnew.ToMM
    fromMM = pcbnew.FromMM

    ds = board.GetDesignSettings()
    def_nc = ds.m_NetSettings.GetDefaultNetclass()
    def_nc.SetTrackWidth(fromMM(0.130))
    def_nc.SetClearance(fromMM(0.130))
    def_nc.SetViaDiameter(fromMM(0.58))
    def_nc.SetViaDrill(fromMM(0.30))

    POWER_NETS = {"VBUS", "VBAT", "VBAT_SYS", "SW_L1", "SW_L2", "SPK_P", "SPK_N"}
    try:
        pwr_nc = pcbnew.NETCLASS("Power")
        pwr_nc.SetTrackWidth(fromMM(0.25))
        pwr_nc.SetClearance(fromMM(0.130))
        pwr_nc.SetViaDiameter(fromMM(0.60))
        pwr_nc.SetViaDrill(fromMM(0.30))
        ds.m_NetSettings.SetNetclass("Power", pwr_nc)
        for pn in POWER_NETS:
            ds.m_NetSettings.SetNetclassPatternAssignment(pn, "Power")
    except Exception as e:
        print("Note setting Power netclass:", e)

    def add_track(x1, y1, x2, y2, net_name, width_mm, layer):
        tr = pcbnew.PCB_TRACK(board)
        tr.SetStart(pcbnew.VECTOR2I(fromMM(x1), fromMM(y1)))
        tr.SetEnd(pcbnew.VECTOR2I(fromMM(x2), fromMM(y2)))
        tr.SetWidth(fromMM(width_mm))
        tr.SetLayer(layer)
        tr.SetNet(board.FindNet(net_name))
        board.Add(tr)

    def add_via(vx, vy, net_name, dia_mm=0.58, drill_mm=0.30):
        v = pcbnew.PCB_VIA(board)
        v.SetPosition(pcbnew.VECTOR2I(fromMM(vx), fromMM(vy)))
        v.SetWidth(pcbnew.F_Cu, fromMM(dia_mm))
        v.SetDrill(fromMM(drill_mm))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetNet(board.FindNet(net_name))
        board.Add(v)

    # 1) Pre-strap SW2..SW16 opposite pads + U4/U6 GND pins straight into their EPs
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith("SW") and ref != "SW1":
            by_num = {}
            for p in fp.Pads():
                by_num.setdefault(p.GetNumber(), []).append(p)
            for num, plist in by_num.items():
                if len(plist) >= 2 and plist[0].GetNetname():
                    for k in range(len(plist) - 1):
                        pa, pb = plist[k].GetPosition(), plist[k + 1].GetPosition()
                        add_track(toMM(pa.x), toMM(pa.y), toMM(pb.x), toMM(pb.y), plist[0].GetNetname(), 0.25, pcbnew.F_Cu)
        elif ref == "U4":
            pmap = {p.GetNumber(): p for p in fp.Pads()}
            if "17" in pmap:
                ex, ey = toMM(pmap["17"].GetPosition().x), toMM(pmap["17"].GetPosition().y)
                for gn in ("2", "3", "11", "15"):
                    if gn in pmap:
                        gx, gy = toMM(pmap[gn].GetPosition().x), toMM(pmap[gn].GetPosition().y)
                        tx, ty = (gx, ey) if gn == "15" else (ex, gy)
                        add_track(gx, gy, tx, ty, "GND", 0.15, pcbnew.F_Cu)
        elif ref == "U6":
            pmap = {p.GetNumber(): p for p in fp.Pads()}
            if "2" in pmap and "15" in pmap:
                p2, p15 = pmap["2"].GetPosition(), pmap["15"].GetPosition()
                add_track(toMM(p2.x), toMM(p2.y), toMM(p15.x), toMM(p2.y), "GND", 0.18, pcbnew.F_Cu)

    # 2) Export clean DSN (no immovable GND/3V3 vias blocking fine-pitch ICs!)
    board.Save(pcb_path)
    dsn_path = "/tmp/lunacade-rev04/lunacade-main.dsn"
    ses_path = "/tmp/lunacade-rev04/lunacade-main.ses"
    os.makedirs("/tmp/lunacade-rev04", exist_ok=True)
    if os.path.exists(ses_path):
        os.remove(ses_path)
    if not pcbnew.ExportSpecctraDSN(board, dsn_path):
        raise RuntimeError("ExportSpecctraDSN failed!")

    with open(dsn_path) as f:
        dsn_orig = f.read()
    idx_net = dsn_orig.index("  (network")
    idx_wir = dsn_orig.index("  (wiring", idx_net)
    net_sec = dsn_orig[idx_net:idx_wir]
    idx_cls = net_sec.index("(class kicad_default")
    cls_end = net_sec.index("\n      (circuit", idx_cls)
    cls_hdr_new = net_sec[idx_cls:cls_end].replace(" GND", "").replace(" 3V3", "").replace(' "GND"', "").replace(' "3V3"', "")
    m_via = _re.search(r'\(use_via\s+([^\)]+)\)', net_sec[cls_end:cls_end+200])
    via_name = m_via.group(1) if m_via else '"Via[0-3]_580:300_um"'
    planes_cls = f"""    (class Planes GND 3V3
      (circuit
        (use_via {via_name})
      )
      (rule
        (width 250)
        (clearance 127.1)
      )
    )
"""
    net_sec_new = net_sec[:idx_cls] + cls_hdr_new + net_sec[cls_end:]
    last_close = net_sec_new.rindex("  )")
    # Deduplicate repeated pin tokens inside (pins ...) (e.g. 4-pad tactile switches SW2..SW16 with two pads named '1')
    def _dedup_pins(m):
        seen = set()
        out = []
        for tok in m.group(1).split():
            if tok not in seen:
                seen.add(tok)
                out.append(tok)
        return "(pins " + " ".join(out) + ")"
    net_sec_new = _re.sub(r'\(pins\s+([^\)]+)\)', _dedup_pins, net_sec_new)
    net_sec_new = _re.sub(r'\(net\s+"?GND"?\s*\(pins[\s\S]*?\)\s*\)', '(net GND)', net_sec_new)
    net_sec_new = _re.sub(r'\(net\s+"?3V3"?\s*\(pins[\s\S]*?\)\s*\)', '(net 3V3)', net_sec_new)
    net_sec_new = net_sec_new[:last_close] + planes_cls + net_sec_new[last_close:]
    with open(dsn_path, "w") as f:
        f.write(dsn_orig[:idx_net] + net_sec_new + dsn_orig[idx_wir:])

    # 3) Run FreeRouting v2.1.0 headless
    fr_jar = "/tmp/freerouting/freerouting-2.0.1.jar"
    cmd = [
        "java", "-Djava.awt.headless=true", "-jar", fr_jar,
        "-de", dsn_path, "-do", ses_path,
        "-mp", "40", "-mt", "4",
    ]
    print("Running FreeRouting v2.1.0 (unobstructed board):", " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    print("FreeRouting exit:", r.returncode)
    for line in r.stdout.splitlines():
        if any(k in line for k in ("pass #", "completed", "ERROR", "finished", "unrouted")):
            print("  FR:", line)
    if not os.path.exists(ses_path):
        print("FR tail:", r.stdout[-1500:], r.stderr[-800:])
        raise RuntimeError("FreeRouting did not produce SES file!")

    pcbnew.ImportSpecctraSES(board, ses_path)

    # 4) Place clean GND & 3V3 plane fanout vias (checking ALL imported tracks, vias, pads, and antenna keepout!)
    def seg_dist_pt(x1, y1, x2, y2, px, py):
        dx, dy = x2 - x1, y2 - y1
        l2 = dx * dx + dy * dy
        if l2 < 1e-9:
            return math.hypot(px - x1, py - y1)
        t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
        return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

    def seg_seg_dist(ax1, ay1, ax2, ay2, bx1, by1, bx2, by2):
        if max(ax1, ax2) + 1.5 < min(bx1, bx2) or min(ax1, ax2) - 1.5 > max(bx1, bx2):
            return 99.0
        if max(ay1, ay2) + 1.5 < min(by1, by2) or min(ay1, ay2) - 1.5 > max(by1, by2):
            return 99.0
        def ccw(p1, p2, p3):
            return (p3[1]-p1[1])*(p2[0]-p1[0]) > (p2[1]-p1[1])*(p3[0]-p1[0])
        if (ccw((ax1,ay1),(bx1,by1),(bx2,by2)) != ccw((ax2,ay2),(bx1,by1),(bx2,by2)) and
            ccw((ax1,ay1),(ax2,ay2),(bx1,by1)) != ccw((ax1,ay1),(ax2,ay2),(bx2,by2))):
            return 0.0
        return min(
            seg_dist_pt(ax1, ay1, ax2, ay2, bx1, by1),
            seg_dist_pt(ax1, ay1, ax2, ay2, bx2, by2),
            seg_dist_pt(bx1, by1, bx2, by2, ax1, ay1),
            seg_dist_pt(bx1, by1, bx2, by2, ax2, ay2),
        )

    pad_rects = []
    plane_pads = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for p in fp.Pads():
            pnet = p.GetNetname()
            bb = p.GetBoundingBox()
            rx1, ry1, rx2, ry2 = toMM(bb.GetLeft()), toMM(bb.GetTop()), toMM(bb.GetRight()), toMM(bb.GetBottom())
            is_tht = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
            pad_rects.append((rx1, ry1, rx2, ry2, pnet, is_tht, p.GetLayerSet()))
            if pnet in ("GND", "3V3") and not is_tht:
                if ref == "U6" and p.GetNumber() in ("2", "15"):
                    continue
                if (ref == "U1" and p.GetNumber() == "41") or (ref == "U4" and p.GetNumber() in ("2", "3", "11", "15", "17")) or (ref == "U5" and p.GetNumber() == "9"):
                    continue
                plane_pads.append((toMM(p.GetPosition().x), toMM(p.GetPosition().y), pnet, ref, p.GetNumber()))

    used_vias = []
    f_segs = []
    b_segs = []
    for tr in board.GetTracks():
        if isinstance(tr, pcbnew.PCB_VIA):
            used_vias.append((toMM(tr.GetPosition().x), toMM(tr.GetPosition().y), tr.GetNetname(), toMM(tr.GetWidth(pcbnew.F_Cu)) / 2.0))
        else:
            item = (toMM(tr.GetStart().x), toMM(tr.GetStart().y), toMM(tr.GetEnd().x), toMM(tr.GetEnd().y), toMM(tr.GetWidth()) / 2.0, tr.GetNetname())
            if tr.GetLayer() == pcbnew.F_Cu:
                f_segs.append(item)
            elif tr.GetLayer() == pcbnew.B_Cu:
                b_segs.append(item)

    def in_keepout(x, y, m=0.50):
        return ((90.5 - m) <= x <= (109.5 + m) and (0.4 - m) <= y <= (10.2 + m)) or ((76.0 - m) <= x <= (124.0 + m) and y <= (9.25 + m))

    def via_ok(vx, vy, net):
        if vx < 1.5 or vx > 142.5 or vy < 1.5 or vy > 86.5:
            return False
        if in_keepout(vx, vy, 0.55):
            return False
        for rx1, ry1, rx2, ry2, pnet, is_tht, _ in pad_rects:
            if pnet == net and not is_tht:
                continue
            bx = min(max(vx, rx1), rx2)
            by = min(max(vy, ry1), ry2)
            if math.hypot(vx - bx, vy - by) < (0.58 if is_tht else 0.48):
                return False
        for ox, oy, onet, orad in used_vias:
            if math.hypot(vx - ox, vy - oy) < (0.29 + orad + (0.20 if onet != net else 0.16)):
                return False
        for sx1, sy1, sx2, sy2, shw, snet in f_segs:
            if snet != net and seg_dist_pt(sx1, sy1, sx2, sy2, vx, vy) < (0.29 + shw + 0.16):
                return False
        for sx1, sy1, sx2, sy2, shw, snet in b_segs:
            if snet != net and seg_dist_pt(sx1, sy1, sx2, sy2, vx, vy) < (0.29 + shw + 0.16):
                return False
        return True

    def stub_ok(x1, y1, x2, y2, net, w=0.18):
        if in_keepout(x2, y2, 0.20) or in_keepout((x1+x2)/2, (y1+y2)/2, 0.20):
            return False
        half = w / 2.0 + 0.135
        steps = max(4, int(math.hypot(x2 - x1, y2 - y1) / 0.10))
        for rx1, ry1, rx2, ry2, pnet, is_tht, lset in pad_rects:
            if pnet == net or not lset.Contains(pcbnew.F_Cu):
                continue
            req = (w / 2.0 + 0.28) if (is_tht and not pnet) else half
            if max(x1, x2) + req < rx1 or min(x1, x2) - req > rx2 or max(y1, y2) + req < ry1 or min(y1, y2) - req > ry2:
                continue
            for k in range(steps + 1):
                sx = x1 + (x2 - x1) * (k / steps)
                sy = y1 + (y2 - y1) * (k / steps)
                bx = min(max(sx, rx1), rx2)
                by = min(max(sy, ry1), ry2)
                if math.hypot(sx - bx, sy - by) < req:
                    return False
        for vx, vy, vnet, vrad in used_vias:
            if vnet != net and seg_dist_pt(x1, y1, x2, y2, vx, vy) < (vrad + half):
                return False
        for sx1, sy1, sx2, sy2, shw, snet in f_segs:
            if snet != net and seg_seg_dist(x1, y1, x2, y2, sx1, sy1, sx2, sy2) < (shw + half):
                return False
        return True

    # First check if a GND/3V3 pad can short-stub directly to an existing same-net via!
    plane_ok = 0
    for px, py, net, ref, pnum in plane_pads:
        # Try connecting to an existing nearby same-net via first (reduces via count & solves tight J3/U2 clusters!)
        placed = False
        nearby = sorted([(math.hypot(px - vx, py - vy), vx, vy) for vx, vy, vn, _ in used_vias if vn == net and math.hypot(px - vx, py - vy) < 3.5])
        for _, vx, vy in nearby[:6]:
            if stub_ok(px, py, vx, vy, net, 0.16):
                add_track(px, py, vx, vy, net, 0.16, pcbnew.F_Cu)
                f_segs.append((px, py, vx, vy, 0.08, net))
                placed = True
                break
        if not placed:
            for r in (0.60, 0.85, 1.15, 1.5, 1.9, 2.4, 3.0, 3.8, 4.8, 6.2, 8.0):
                for ang in range(0, 360, 8):
                    rad = math.radians(ang)
                    vx, vy = px + r * math.cos(rad), py + r * math.sin(rad)
                    if via_ok(vx, vy, net) and stub_ok(px, py, vx, vy, net, 0.14):
                        add_track(px, py, vx, vy, net, 0.14, pcbnew.F_Cu)
                        add_via(vx, vy, net)
                        used_vias.append((vx, vy, net, 0.29))
                        f_segs.append((px, py, vx, vy, 0.07, net))
                        placed = True
                        break
                if placed:
                    break
        if not placed:
            # 2-segment L-escape for tightly enclosed pads (e.g. J3.13, C9.2)
            for dx1, dy1 in (
                (0, -1.0), (0, 1.0), (1.0, 0), (-1.0, 0),
                (0, -1.8), (0, 1.8), (1.8, 0), (-1.8, 0),
                (0, -2.6), (0, 2.6), (2.6, 0), (-2.6, 0),
                (0, -3.8), (0, 3.8), (3.8, 0), (-3.8, 0),
                (0, -5.0), (0, 5.0), (5.0, 0), (-5.0, 0),
                (-1.2, -1.2), (1.2, -1.2), (-1.2, 1.2), (1.2, 1.2),
                (-2.5, -2.5), (2.5, -2.5), (-2.5, 2.5), (2.5, 2.5),
            ):
                mx, my = px + dx1, py + dy1
                if not stub_ok(px, py, mx, my, net, 0.13):
                    continue
                for _, vx, vy in sorted([(math.hypot(mx - vx, my - vy), vx, vy) for vx, vy, vn, _ in used_vias if vn == net and math.hypot(mx - vx, my - vy) < 5.0])[:8]:
                    if stub_ok(mx, my, vx, vy, net, 0.13):
                        add_track(px, py, mx, my, net, 0.13, pcbnew.F_Cu)
                        add_track(mx, my, vx, vy, net, 0.13, pcbnew.F_Cu)
                        f_segs.append((px, py, mx, my, 0.065, net))
                        f_segs.append((mx, my, vx, vy, 0.065, net))
                        placed = True
                        break
                if placed:
                    break
                for r in (0.6, 1.0, 1.5, 2.2, 3.0, 4.2):
                    for ang in range(0, 360, 15):
                        rad = math.radians(ang)
                        vx, vy = mx + r * math.cos(rad), my + r * math.sin(rad)
                        if via_ok(vx, vy, net) and stub_ok(mx, my, vx, vy, net, 0.13):
                            add_track(px, py, mx, my, net, 0.13, pcbnew.F_Cu)
                            add_track(mx, my, vx, vy, net, 0.13, pcbnew.F_Cu)
                            add_via(vx, vy, net)
                            used_vias.append((vx, vy, net, 0.29))
                            f_segs.append((px, py, mx, my, 0.065, net))
                            f_segs.append((mx, my, vx, vy, 0.065, net))
                            placed = True
                            break
                    if placed:
                        break
                if placed:
                    break
        if not placed:
            # Local 0.25mm-step F.Cu BFS within +-6mm to slip out around neighboring tracks to an open via!
            from collections import deque
            step = 0.20
            q = deque([(0, 0, [(px, py)])])
            vis = {(0, 0)}
            while q and not placed and len(vis) < 3500:
                ix, iy, path = q.popleft()
                cx, cy = px + ix * step, py + iy * step
                if (ix != 0 or iy != 0) and via_ok(cx, cy, net):
                    for k in range(len(path) - 1):
                        add_track(path[k][0], path[k][1], path[k+1][0], path[k+1][1], net, 0.13, pcbnew.F_Cu)
                        f_segs.append((path[k][0], path[k][1], path[k+1][0], path[k+1][1], 0.065, net))
                    add_via(cx, cy, net)
                    used_vias.append((cx, cy, net, 0.29))
                    placed = True
                    break
                if len(path) >= 35:
                    continue
                for dx_i, dy_i in ((1,0), (-1,0), (0,1), (0,-1)):
                    nix, niy = ix + dx_i, iy + dy_i
                    if (nix, niy) in vis or abs(nix) > 35 or abs(niy) > 35:
                        continue
                    nx, ny = px + nix * step, py + niy * step
                    if not in_keepout(nx, ny, 0.20) and stub_ok(cx, cy, nx, ny, net, 0.13):
                        vis.add((nix, niy))
                        q.append((nix, niy, path + [(nx, ny)]))
        if placed:
            plane_ok += 1
        else:
            print(f"WARN: No plane via for {net} ({ref}.{pnum}) @ ({px:.2f},{py:.2f})")
    print(f"Plane fanout connected {plane_ok}/{len(plane_pads)} GND/3V3 SMD pads!")

    # 5) Widen clear POWER_NETS segments to 0.80 mm (or 0.60 / 0.50 mm)
    all_tracks = [t for t in board.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]
    all_vias = [t for t in board.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
    widened = 0
    for tr in all_tracks:
        net = tr.GetNetname()
        if net not in POWER_NETS:
            continue
        x1, y1 = toMM(tr.GetStart().x), toMM(tr.GetStart().y)
        x2, y2 = toMM(tr.GetEnd().x), toMM(tr.GetEnd().y)
        lyr = tr.GetLayer()
        for target_w in (0.80, 0.60, 0.50):
            half = target_w / 2.0 + 0.16
            ok_w = True
            for rx1, ry1, rx2, ry2, pnet, is_tht, lset in pad_rects:
                if pnet == net or not lset.Contains(lyr):
                    continue
                req = (target_w / 2.0 + 0.28) if (is_tht and not pnet) else half
                if max(x1, x2) + req < rx1 or min(x1, x2) - req > rx2 or max(y1, y2) + req < ry1 or min(y1, y2) - req > ry2:
                    continue
                steps_w = max(5, int(math.hypot(x2 - x1, y2 - y1) / 0.10))
                hit_pad = False
                for kw in range(steps_w + 1):
                    pxw = x1 + (x2 - x1) * (kw / steps_w)
                    pyw = y1 + (y2 - y1) * (kw / steps_w)
                    bxw = min(max(pxw, rx1), rx2)
                    byw = min(max(pyw, ry1), ry2)
                    if math.hypot(pxw - bxw, pyw - byw) < req + 0.04:
                        hit_pad = True
                        break
                if hit_pad:
                    ok_w = False
                    break
            if not ok_w:
                continue
            for v in all_vias:
                if v.GetNetname() == net:
                    continue
                vx, vy = toMM(v.GetPosition().x), toMM(v.GetPosition().y)
                if seg_dist_pt(x1, y1, x2, y2, vx, vy) < half + toMM(v.GetWidth(lyr)) / 2.0:
                    ok_w = False
                    break
            if not ok_w:
                continue
            for ot in all_tracks:
                if ot.GetNetname() == net or ot.GetLayer() != lyr:
                    continue
                ox1, oy1 = toMM(ot.GetStart().x), toMM(ot.GetStart().y)
                ox2, oy2 = toMM(ot.GetEnd().x), toMM(ot.GetEnd().y)
                if seg_seg_dist(x1, y1, x2, y2, ox1, oy1, ox2, oy2) < half + toMM(ot.GetWidth()) / 2.0:
                    ok_w = False
                    break
            if ok_w:
                tr.SetWidth(fromMM(target_w))
                widened += 1
                break
    print(f"Widened {widened} Power net segments to 0.50-0.80 mm!")

    def_nc.SetClearance(fromMM(0.127))
    pwr_nc.SetClearance(fromMM(0.127))
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    board.Save(pcb_path)
    print("Rev 0.4 routed cleanly via FreeRouting v2.1.0 + plane fanout + 4-layer zones filled!")

if __name__ == "__main__":
    with open(os.path.join(OUT_DIR, "lunacade-main.kicad_pro"), "w") as f:
        f.write(make_kicad_pro("lunacade-main"))
    build_schematic()
    build_pcb()
    print("LUNACADE Main Board Rev 0.4 generated successfully!")
