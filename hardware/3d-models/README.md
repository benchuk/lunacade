# LUNACADE KiCad 3D Component Models

Reproducible VRML 2.0 (`.wrl`) 3D models for every populated component on `lunacade-main` and `lunacade-top`.

## How KiCad 9 & KiCad 10 Resolve These Paths

Every footprint in `lunacade-main/lunacade-main.kicad_pcb` and `lunacade-top/lunacade-top.kicad_pcb` references its model using a project-relative path:

```lisp
(model "${KIPRJMOD}/../3d-models/<model-name>.wrl"
  (offset (xyz 0 0 0))
  (scale (xyz 1 1 1))
  (rotate (xyz 0 0 0))
)
```

Because `${KIPRJMOD}` expands to each board's own project directory (`hardware/lunacade-main` or `hardware/lunacade-top`), `${KIPRJMOD}/../3d-models/` resolves automatically on Linux (KiCad 9) and macOS (KiCad 10) with zero manual library path configuration.

All models use KiCad's standard VRML unit scale (**1 VRML unit = 0.1 inch = 2.54 mm**) and curved features are exported as smooth `IndexedFaceSet` meshes for identical rendering across KiCad 9, KiCad 10, FreeCAD, and Blender.

## Regenerating & Re-attaching

```bash
python3 hardware/build_3d_models.py      # Regenerate all 23 .wrl models
python3 hardware/attach_3d_models.py     # Idempotently attach models to both .kicad_pcb files
```

## Model Inventory (23 Models)

| Model File | Footprint / Reference | Description |
|---|---|---|
| `ESP32-S3-WROOM-1.wrl` | `RF_Module:ESP32-S3-WROOM-1` (U1) | 18x25.5x3.1 mm module, brushed RF shield, gold WiFi meander antenna, castellated pads |
| `USB_C_Receptacle.wrl` | `Connector_USB:USB_C_16P` (J1) | Rounded stainless steel USB-C shell, dark cavity, gold-contact tongue, rear SMT pins |
| `MicroSD_TF01A.wrl` | `Connector_Card:microSD_TF01A` (J2) | Stainless steel push-push microSD cage, dark interior, 9 gull-wing pins |
| `FPC_24P_0.5mm.wrl` | `Connector_FFC-FPC:FPC_24P_P0.5mm` (main J3, top J1) | 24-pin 0.5 mm ivory ZIF housing, black flip-lock actuator, silver pins |
| `FPC_40P_0.5mm.wrl` | `Connector_FFC-FPC:FPC_40P_P0.5mm` (top J2) | 40-pin 0.5 mm ivory ZIF housing, black flip-lock actuator, silver pins |
| `JST_PH_2P_SMD.wrl` | `PinHeader_1x02_P2.54mm_Vertical` (J4 BATT, J5 SPK) | Cream shrouded 2.0 mm JST-PH 2-pin vertical header with polarization slot |
| `PinHeader_1x04.wrl` | `PinHeader_1x04_P2.54mm_Vertical` (J7, J8 sticks) | 4-pin 2.54 mm black insulator + gold square pins |
| `PinHeader_1x18.wrl` | `PinHeader_1x18_P2.54mm_Vertical` (J6 bottom LCD) | 18-pin 2.0 mm black insulator + gold square pins |
| `IC_TSSOP24.wrl` | `Package_SO:TSSOP-24` (U2 PCA9555) | Matte charcoal epoxy, pin-1 dot, 24 silver gull-wing leads |
| `IC_TSSOP16.wrl` | `Package_SO:TSSOP-16` (U3 TSC2007) | Matte charcoal epoxy, pin-1 dot, 16 silver gull-wing leads |
| `IC_QFN16.wrl` | `Package_DFN_QFN:QFN-16` (U4 MAX98357A) | Matte charcoal QFN/DFN body, pin-1 dot, silver wettable flanks |
| `IC_VSON10.wrl` | `Package_SON:VSON-10` (U6 TPS63020) | Matte charcoal VSON-10 body, pin-1 dot, 10 silver side terminals |
| `IC_ESOP8.wrl` | `Package_SO:SOIC-8` (U5 TP4056) | Matte charcoal ESOP-8/SOIC-8 body, pin-1 dot, 8 gull-wing leads |
| `IC_SOT23_6.wrl` | `Package_TO_SOT_SMD:SOT-23-6` (U7 USBLC6) | Matte charcoal SOT-23-6 body, pin-1 dot, 6 gull-wing leads |
| `IC_SOT23_3.wrl` | `Package_TO_SOT_SMD:SOT-23` (Q1, Q2, U8, top Q1) | Matte charcoal SOT-23-3 body, 3 gull-wing leads |
| `Tact_Switch_SMD.wrl` | `SW_SPST_TS1187A` (SW2–SW16, 15x) | Brushed steel cover, corner boss pins, round black plunger actuator |
| `Slide_Switch_MSK12C02.wrl` | `SW_SPDT` (SW1 power) | Steel shell with protruding black slide actuator knob |
| `Inductor_4020.wrl` | `Inductor_SMD:L_4020` (L1 1.5uH 4A) | Dark ferrite 4x4x2 mm shielded body with silver wrap-around terminals |
| `Diode_SMA.wrl` | `Diode_SMD:D_SMA` (D1 SS34) | Black molded SMA package with silver cathode band & bent leads |
| `C_0603.wrl` | `R_0603_1608Metric` (C* capacitors) | Tan ceramic MLCC body + silver end caps |
| `R_0603.wrl` | `R_0603_1608Metric` (R* resistors) | White substrate + black resistive top + silver end caps |
| `LED_0603_Red.wrl` | `R_0603_1608Metric` (D2 charge LED) | White ceramic base + translucent red lens |
| `LED_0603_Green.wrl` | `R_0603_1608Metric` (D3 full LED) | White ceramic base + translucent green lens |
