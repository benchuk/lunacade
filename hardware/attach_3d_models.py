#!/usr/bin/env python3
"""
Idempotently attach VRML 2.0 3D models to every component footprint in
lunacade-main.kicad_pcb and lunacade-top.kicad_pcb using portable
${KIPRJMOD}/../3d-models/<name>.wrl paths (works on Linux KiCad 9 and macOS KiCad 10).
"""

import os
import re

HW_DIR = os.path.dirname(os.path.abspath(__file__))

LIB_MODEL_MAP = {
    "RF_Module:ESP32-S3-WROOM-1": "ESP32-S3-WROOM-1.wrl",
    "Connector_USB:USB_C_16P": "USB_C_Receptacle.wrl",
    "Connector_Card:microSD_TF01A": "MicroSD_TF01A.wrl",
    "Connector_FFC-FPC:FPC_24P_P0.5mm": "FPC_24P_0.5mm.wrl",
    "Connector_FFC-FPC:FPC_40P_P0.5mm": "FPC_40P_0.5mm.wrl",
    "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical": "JST_PH_2P_SMD.wrl",
    "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical": "PinHeader_1x04.wrl",
    "Connector_PinHeader_2.54mm:PinHeader_1x18_P2.54mm_Vertical": "PinHeader_1x18.wrl",
    "Package_SO:TSSOP-24": "IC_TSSOP24.wrl",
    "Package_SO:TSSOP-16": "IC_TSSOP16.wrl",
    "Package_DFN_QFN:QFN-16": "IC_QFN16.wrl",
    "Package_SON:VSON-10": "IC_VSON10.wrl",
    "Package_SO:SOIC-8": "IC_ESOP8.wrl",
    "Package_TO_SOT_SMD:SOT-23-6": "IC_SOT23_6.wrl",
    "Package_TO_SOT_SMD:SOT-23": "IC_SOT23_3.wrl",
    "Button_Switch_SMD:SW_SPST_TS1187A": "Tact_Switch_SMD.wrl",
    "Button_Switch_SMD:SW_SPDT": "Slide_Switch_MSK12C02.wrl",
    "Inductor_SMD:L_4020": "Inductor_4020.wrl",
    "Diode_SMD:D_SMA": "Diode_SMA.wrl",
}


def resolve_model(board: str, lib: str, ref: str, val: str):
    """Returns (wrl_filename, rot_xyz) or None for non-3D mechanical items."""
    if lib.startswith("MountingHole:"):
        return None
    if lib == "Resistor_SMD:R_0603_1608Metric":
        if ref.startswith("C"):
            return ("C_0603.wrl", (0, 0, 0))
        if ref.startswith("R"):
            return ("R_0603.wrl", (0, 0, 0))
        if "LED_R" in val or ref == "D2":
            return ("LED_0603_Red.wrl", (0, 0, 0))
        if "LED_G" in val or ref == "D3":
            return ("LED_0603_Green.wrl", (0, 0, 0))
        return ("R_0603.wrl", (0, 0, 0))

    wrl = LIB_MODEL_MAP.get(lib)
    if not wrl:
        raise ValueError(f"Unmapped footprint on {board}: {lib} ({ref}={val})")

    # On lunacade-top, J1 (24P FPC) sits near bottom hinge edge (Y=31 of 38),
    # so rotate 180 deg around Z so cable entry slot faces the hinge edge (+Y).
    rot = (0, 0, 180) if (board == "lunacade-top" and ref == "J1") else (0, 0, 0)
    return (wrl, rot)


def strip_existing_models(fp_block: str) -> str:
    """Remove any existing (model ...) sub-expressions inside a footprint block."""
    out = []
    i = 0
    n = len(fp_block)
    while i < n:
        idx = fp_block.find("(model ", i)
        if idx == -1:
            out.append(fp_block[i:])
            break
        j = idx
        while j > i and fp_block[j - 1] in " \t":
            j -= 1
        if j > i and fp_block[j - 1] == "\n":
            j -= 1
        out.append(fp_block[i:j])
        depth = 0
        in_str = False
        k = idx
        while k < n:
            ch = fp_block[k]
            if ch == '"' and (k == 0 or fp_block[k - 1] != '\\'):
                in_str = not in_str
            if not in_str:
                if ch == '(':
                    depth += 1
                elif ch == ')':
                    depth -= 1
                    if depth == 0:
                        k += 1
                        break
            k += 1
        i = k
    return "".join(out)


def process_pcb(board: str, pcb_path: str):
    with open(pcb_path, "r", encoding="utf-8") as f:
        text = f.read()

    out = []
    i = 0
    n = len(text)
    attached = 0
    skipped = 0

    while i < n:
        start = text.find("(footprint ", i)
        if start == -1:
            out.append(text[i:])
            break
        out.append(text[i:start])

        depth = 0
        in_str = False
        end = start
        for k in range(start, n):
            ch = text[k]
            if ch == '"' and (k == 0 or text[k - 1] != '\\'):
                in_str = not in_str
            if not in_str:
                if ch == '(':
                    depth += 1
                elif ch == ')':
                    depth -= 1
                    if depth == 0:
                        end = k + 1
                        break

        block = strip_existing_models(text[start:end])
        lib_m = re.match(r'^\(footprint\s+"([^"]+)"', block)
        ref_m = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block)
        val_m = re.search(r'\(property\s+"Value"\s+"([^"]+)"', block)
        lib = lib_m.group(1) if lib_m else ""
        ref = ref_m.group(1) if ref_m else ""
        val = val_m.group(1) if val_m else ""

        resolved = resolve_model(board, lib, ref, val)
        if resolved is not None:
            wrl, (rx, ry, rz) = resolved
            model_sexp = (
                f'\n\t\t(model "${{KIPRJMOD}}/../3d-models/{wrl}"'
                f'\n\t\t\t(offset (xyz 0 0 0))'
                f'\n\t\t\t(scale (xyz 1 1 1))'
                f'\n\t\t\t(rotate (xyz {rx} {ry} {rz}))'
                f'\n\t\t)'
            )
            insert_at = block.rfind(")")
            block = block[:insert_at] + model_sexp + "\n\t)"
            attached += 1
        else:
            skipped += 1

        out.append(block)
        i = end

    new_text = "".join(out)
    with open(pcb_path, "w", encoding="utf-8") as f:
        f.write(new_text)

    print(f"[{board}] Attached 3D models to {attached} footprints (skipped {skipped} mounting holes)")


def main():
    process_pcb("lunacade-main", os.path.join(HW_DIR, "lunacade-main", "lunacade-main.kicad_pcb"))
    process_pcb("lunacade-top", os.path.join(HW_DIR, "lunacade-top", "lunacade-top.kicad_pcb"))


if __name__ == "__main__":
    main()
