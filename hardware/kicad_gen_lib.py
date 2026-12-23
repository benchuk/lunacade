#!/usr/bin/env python3
"""KiCad 9 S-expression generator helpers for LUNACADE schematics & PCBs."""

import json
import math
import uuid
from typing import Dict, List, Optional, Tuple


def uid() -> str:
    return str(uuid.uuid4())


def q(s: str) -> str:
    return json.dumps(str(s))


def make_kicad_pro(name: str, layers: int = 2) -> str:
    pro = {
        "board": {
            "3dviewports": [],
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.2,
                    "copper_text_italic": False,
                    "copper_text_size_h": 1.5,
                    "copper_text_size_v": 1.5,
                    "copper_text_thickness": 0.3,
                    "copper_text_upright": False,
                    "courtyard_line_width": 0.05,
                    "dimension_precision": 4,
                    "dimension_units": 3,
                    "dimensions": {
                        "arrow_length": 1270000,
                        "extension_offset": 500000,
                        "keep_text_aligned": True,
                        "suppress_zeroes": False,
                        "text_position": 0,
                        "units_format": 1,
                    },
                    "fab_line_width": 0.1,
                    "fab_text_italic": False,
                    "fab_text_size_h": 1.0,
                    "fab_text_size_v": 1.0,
                    "fab_text_thickness": 0.15,
                    "fab_text_upright": False,
                    "other_line_width": 0.15,
                    "other_text_italic": False,
                    "other_text_size_h": 1.0,
                    "other_text_size_v": 1.0,
                    "other_text_thickness": 0.15,
                    "other_text_upright": False,
                    "pads": {"drill": 0.8, "height": 1.524, "width": 1.524},
                    "silk_line_width": 0.12,
                    "silk_text_italic": False,
                    "silk_text_size_h": 1.0,
                    "silk_text_size_v": 1.0,
                    "silk_text_thickness": 0.15,
                    "silk_text_upright": False,
                    "zones": {"min_clearance": 0.25},
                },
                "diff_pair_dimensions": [],
                "drc_exclusions": [],
                "meta": {"version": 2},
                "rule_severities": {
                    "annular_width": "error",
                    "clearance": "error",
                    "connection_width": "warning",
                    "copper_edge_clearance": "error",
                    "copper_sliver": "warning",
                    "courtyards_overlap": "warning",
                    "diff_pair_gap_out_of_range": "error",
                    "diff_pair_uncoupled_length_too_long": "error",
                    "drill_out_of_range": "error",
                    "duplicate_footprints": "warning",
                    "extra_footprint": "warning",
                    "footprint": "error",
                    "footprint_symbol_mismatch": "warning",
                    "footprint_type_mismatch": "ignore",
                    "hole_clearance": "error",
                    "hole_near_hole": "error",
                    "holes_co_located": "warning",
                    "invalid_outline": "error",
                    "isolated_copper": "warning",
                    "item_on_disabled_layer": "error",
                    "items_not_allowed": "error",
                    "length_out_of_range": "error",
                    "lib_footprint_issues": "ignore",
                    "lib_footprint_mismatch": "ignore",
                    "malformed_courtyard": "error",
                    "microvia_drill_out_of_range": "error",
                    "missing_courtyard": "ignore",
                    "missing_footprint": "warning",
                    "net_conflict": "warning",
                    "npth_inside_courtyard": "ignore",
                    "padstack": "warning",
                    "pth_inside_courtyard": "ignore",
                    "shorting_items": "error",
                    "silk_edge_clearance": "warning",
                    "silk_over_copper": "warning",
                    "silk_overlap": "warning",
                    "skew_out_of_range": "error",
                    "solder_mask_bridge": "error",
                    "starved_thermal": "error",
                    "text_height": "warning",
                    "text_thickness": "warning",
                    "through_hole_pad_without_hole": "error",
                    "too_many_vias": "error",
                    "track_dangling": "warning",
                    "track_width": "error",
                    "tracks_crossing": "error",
                    "unconnected_items": "error",
                    "unresolved_variable": "error",
                    "via_dangling": "warning",
                    "via_diameter": "error",
                    "via_hole_larger_than_pad": "error",
                    "zones_intersect": "error",
                },
                "rules": {
                    "allow_blind_buried_vias": False,
                    "allow_microvias": False,
                    "max_error": 0.005,
                    "min_clearance": 0.127,
                    "min_connection": 0.0,
                    "min_copper_edge_clearance": 0.3,
                    "min_groove_width": 0.0,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_microvia_diameter": 0.2,
                    "min_microvia_drill": 0.1,
                    "min_resolved_spokes": 2,
                    "min_silk_clearance": 0.0,
                    "min_text_height": 0.8,
                    "min_text_thickness": 0.1,
                    "min_through_hole_diameter": 0.3,
                    "min_track_width": 0.127,
                    "min_via_annular_width": 0.1,
                    "min_via_diameter": 0.45,
                    "solder_mask_clearance": 0.05,
                    "solder_mask_min_width": 0.0,
                    "use_height_for_length_calcs": True,
                },
                "teardrop_options": [],
                "teardrop_parameters": [],
                "track_widths": [0.0, 0.15, 0.2, 0.3, 0.5, 0.8],
                "tuning_pattern_settings": {},
                "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.5, "drill": 0.25}],
                "zones_allow_external_fillets": False,
            },
            "ipc2581": {},
            "layer_presets": [],
            "viewports": [],
        },
        "boards": [],
        "cvpcb": {"equivalence_files": []},
        "erc": {
            "erc_exclusions": [],
            "meta": {"version": 0},
            "pin_map": [
                [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 2],
                [0, 2, 0, 1, 0, 0, 1, 0, 2, 0, 1, 2],
                [0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 1, 2],
                [0, 1, 0, 0, 0, 0, 1, 1, 2, 0, 1, 2],
                [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 2],
                [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2],
                [1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 2],
                [0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 2],
                [0, 2, 1, 2, 0, 0, 1, 0, 2, 0, 1, 2],
                [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 2],
                [0, 1, 1, 1, 0, 0, 1, 0, 1, 0, 1, 2],
                [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2],
            ],
            "rule_severities": {
                "bus_definition_conflict": "error",
                "bus_entry_needed": "error",
                "bus_to_bus_conflict": "error",
                "bus_to_net_conflict": "error",
                "conflicting_netclass": "error",
                "different_unit_footprint": "error",
                "different_unit_net": "error",
                "duplicate_reference": "error",
                "duplicate_sheet_names": "error",
                "endpoint_off_grid": "warning",
                "extra_units": "error",
                "footprint_link_issues": "warning",
                "four_way_junction": "warning",
                "global_label_dangling": "warning",
                "hier_label_mismatch": "error",
                "label_dangling": "error",
                "lib_symbol_issues": "ignore",
                "lib_symbol_mismatch": "ignore",
                "missing_bidi_pin": "warning",
                "missing_input_pin": "warning",
                "missing_power_pin": "error",
                "missing_unit": "warning",
                "multiple_net_names": "warning",
                "net_not_bus_member": "error",
                "no_connect_connected": "warning",
                "no_connect_dangling": "warning",
                "non_driving_global_label": "ignore",
                "pin_not_connected": "error",
                "pin_not_driven": "error",
                "pin_to_pin": "warning",
                "power_pin_not_driven": "error",
                "similar_labels": "warning",
                "simulation_model_issue": "ignore",
                "single_global_label": "ignore",
                "unannotated": "error",
                "unit_value_mismatch": "error",
                "unresolved_variable": "error",
                "wire_dangling": "error",
            },
        },
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": f"{name}.kicad_pro", "version": 3},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12,
                    "clearance": 0.15,
                    "diff_pair_gap": 0.25,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.2,
                    "line_style": 0,
                    "microvia_diameter": 0.3,
                    "microvia_drill": 0.1,
                    "name": "Default",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.2,
                    "via_diameter": 0.5,
                    "via_drill": 0.25,
                    "wire_width": 6,
                }
            ],
            "meta": {"version": 4},
            "net_colors": None,
            "netclass_assignments": None,
            "netclass_patterns": [],
        },
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {
            "annotate_start_num": 0,
            "bom_export_filename": "${PROJECTNAME}.csv",
            "bom_fmt_presets": [],
            "bom_fmt_settings": {},
            "bom_presets": [],
            "bom_settings": {},
            "connection_grid_size": 50.0,
            "drawing": {
                "dashed_lines_dash_length_ratio": 12.0,
                "dashed_lines_gap_length_ratio": 3.0,
                "default_line_thickness": 6.0,
                "default_text_size": 50.0,
                "field_names": [],
                "intersheets_ref_own_page": False,
                "intersheets_ref_prefix": "",
                "intersheets_ref_short": False,
                "intersheets_ref_show": False,
                "intersheets_ref_suffix": "",
                "junction_size_choice": 3,
                "label_size_ratio": 0.375,
                "operating_point_overlay_i_precision": 3,
                "operating_point_overlay_i_range": "~A",
                "operating_point_overlay_v_precision": 3,
                "operating_point_overlay_v_range": "~V",
                "overbar_offset_ratio": 1.23,
                "pin_symbol_size": 25.0,
                "text_offset_ratio": 0.15,
            },
            "legacy_lib_dir": "",
            "legacy_lib_list": [],
            "meta": {"version": 1},
            "net_format_name": "",
            "page_layout_descr_file": "",
            "plot_directory": "",
            "spice_current_sheet_as_root": False,
            "spice_external_command": 'spice "%I"',
            "spice_model_current_sheet_as_root": True,
            "spice_save_all_currents": False,
            "spice_save_all_dissipations": False,
            "spice_save_all_voltages": False,
            "subpart_first_id": 65,
            "subpart_id_separator": 0,
        },
        "sheets": [],
        "text_variables": {},
    }
    return json.dumps(pro, indent=2) + "\n"


class SchematicBuilder:
    def __init__(self, title: str, rev: str = "0.1", paper: str = "A2", date: str = "2026-12-23"):
        self.title = title
        self.rev = rev
        self.paper = paper
        self.date = date
        self.root_uuid = uid()
        self.lib_symbols: Dict[str, str] = {}
        self.items: List[str] = []
        self.pin_coords: Dict[Tuple[str, str], Tuple[float, float]] = {}
        self._register_standard_symbols()

    def _register_standard_symbols(self):
        self.lib_symbols["power:PWR_FLAG"] = """
    (symbol "power:PWR_FLAG"
      (power)
      (pin_numbers (hide yes))
      (pin_names (offset 0) (hide yes))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "#FLG" (at 0 1.905 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (symbol "PWR_FLAG_0_0"
        (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27))
          (stroke (width 0) (type default)) (fill (type none)))
      )
      (symbol "PWR_FLAG_0_1"
        (pin power_out line (at 0 0 90) (length 0)
          (name "pwr" (effects (font (size 1.27 1.27))))
          (number "1" (effects (font (size 1.27 1.27))))
        )
      )
    )"""
        self.lib_symbols["Device:R"] = """
    (symbol "Device:R"
      (pin_numbers (hide yes))
      (pin_names (offset 0))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "R" (at 0 2.286 0) (effects (font (size 1.1 1.1))))
      (property "Value" "R" (at 0 -2.286 0) (effects (font (size 1.1 1.1))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (symbol "R_0_1"
        (rectangle (start -2.54 -0.889) (end 2.54 0.889) (stroke (width 0.254) (type default)) (fill (type background)))
      )
      (symbol "R_1_1"
        (pin passive line (at -3.81 0 0) (length 1.27) (name "~" (effects (font (size 1.0 1.0)))) (number "1" (effects (font (size 1.0 1.0)))))
        (pin passive line (at 3.81 0 180) (length 1.27) (name "~" (effects (font (size 1.0 1.0)))) (number "2" (effects (font (size 1.0 1.0)))))
      )
    )"""
        self.lib_symbols["Device:C"] = """
    (symbol "Device:C"
      (pin_numbers (hide yes))
      (pin_names (offset 0.254))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "C" (at 2.0 1.27 0) (effects (font (size 1.1 1.1)) (justify left)))
      (property "Value" "C" (at 2.0 -1.27 0) (effects (font (size 1.1 1.1)) (justify left)))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (symbol "C_0_1"
        (polyline (pts (xy -1.524 0.635) (xy 1.524 0.635)) (stroke (width 0.35) (type default)) (fill (type none)))
        (polyline (pts (xy -1.524 -0.635) (xy 1.524 -0.635)) (stroke (width 0.35) (type default)) (fill (type none)))
      )
      (symbol "C_1_1"
        (pin passive line (at 0 3.81 270) (length 3.175) (name "~" (effects (font (size 1.0 1.0)))) (number "1" (effects (font (size 1.0 1.0)))))
        (pin passive line (at 0 -3.81 90) (length 3.175) (name "~" (effects (font (size 1.0 1.0)))) (number "2" (effects (font (size 1.0 1.0)))))
      )
    )"""
        self.lib_symbols["Device:L"] = """
    (symbol "Device:L"
      (pin_numbers (hide yes))
      (pin_names (offset 0))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "L" (at 0 2.286 0) (effects (font (size 1.1 1.1))))
      (property "Value" "L" (at 0 -2.286 0) (effects (font (size 1.1 1.1))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (symbol "L_0_1"
        (rectangle (start -2.54 -0.889) (end 2.54 0.889) (stroke (width 0.254) (type default)) (fill (type background)))
      )
      (symbol "L_1_1"
        (pin passive line (at -3.81 0 0) (length 1.27) (name "1" (effects (font (size 1.0 1.0)))) (number "1" (effects (font (size 1.0 1.0)))))
        (pin passive line (at 3.81 0 180) (length 1.27) (name "2" (effects (font (size 1.0 1.0)))) (number "2" (effects (font (size 1.0 1.0)))))
      )
    )"""
        self.lib_symbols["Device:D"] = """
    (symbol "Device:D"
      (pin_numbers (hide yes))
      (pin_names (offset 0))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "D" (at 0 2.286 0) (effects (font (size 1.1 1.1))))
      (property "Value" "D" (at 0 -2.286 0) (effects (font (size 1.1 1.1))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (symbol "D_0_1"
        (polyline (pts (xy -1.27 1.27) (xy -1.27 -1.27) (xy 1.27 0) (xy -1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type background)))
        (polyline (pts (xy 1.27 1.27) (xy 1.27 -1.27)) (stroke (width 0.254) (type default)) (fill (type none)))
      )
      (symbol "D_1_1"
        (pin passive line (at -3.81 0 0) (length 2.54) (name "A" (effects (font (size 1.0 1.0)))) (number "1" (effects (font (size 1.0 1.0)))))
        (pin passive line (at 3.81 0 180) (length 2.54) (name "K" (effects (font (size 1.0 1.0)))) (number "2" (effects (font (size 1.0 1.0)))))
      )
    )"""
        self.lib_symbols["Switch:SW_Push"] = """
    (symbol "Switch:SW_Push"
      (pin_numbers (hide yes))
      (pin_names (offset 0))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "SW" (at 0 2.54 0) (effects (font (size 1.1 1.1))))
      (property "Value" "SW_Push" (at 0 -2.54 0) (effects (font (size 1.1 1.1))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (symbol "SW_Push_0_1"
        (circle (center -1.27 0) (radius 0.35) (stroke (width 0.254) (type default)) (fill (type none)))
        (circle (center 1.27 0) (radius 0.35) (stroke (width 0.254) (type default)) (fill (type none)))
        (polyline (pts (xy -1.27 0.762) (xy 1.27 0.762)) (stroke (width 0.254) (type default)) (fill (type none)))
        (polyline (pts (xy 0 0.762) (xy 0 1.778)) (stroke (width 0.254) (type default)) (fill (type none)))
      )
      (symbol "SW_Push_1_1"
        (pin passive line (at -3.81 0 0) (length 2.19) (name "1" (effects (font (size 1.0 1.0)))) (number "1" (effects (font (size 1.0 1.0)))))
        (pin passive line (at 3.81 0 180) (length 2.19) (name "2" (effects (font (size 1.0 1.0)))) (number "2" (effects (font (size 1.0 1.0)))))
      )
    )"""
        self.lib_symbols["Switch:SW_SPDT"] = """
    (symbol "Switch:SW_SPDT"
      (pin_numbers (hide yes))
      (pin_names (offset 0))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "SW" (at 0 3.81 0) (effects (font (size 1.1 1.1))))
      (property "Value" "SW_SPDT" (at 0 -3.81 0) (effects (font (size 1.1 1.1))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (symbol "SW_SPDT_0_1"
        (rectangle (start -2.54 -2.54) (end 2.54 2.54) (stroke (width 0.254) (type default)) (fill (type background)))
      )
      (symbol "SW_SPDT_1_1"
        (pin passive line (at -5.08 1.27 0) (length 2.54) (name "A" (effects (font (size 1.0 1.0)))) (number "1" (effects (font (size 1.0 1.0)))))
        (pin passive line (at 5.08 0 180) (length 2.54) (name "C" (effects (font (size 1.0 1.0)))) (number "2" (effects (font (size 1.0 1.0)))))
        (pin passive line (at -5.08 -1.27 0) (length 2.54) (name "B" (effects (font (size 1.0 1.0)))) (number "3" (effects (font (size 1.0 1.0)))))
      )
    )"""
        self.lib_symbols["Device:Q_MOSFET"] = """
    (symbol "Device:Q_MOSFET"
      (pin_numbers (hide yes))
      (pin_names (offset 0.5))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "Q" (at 3.0 2.0 0) (effects (font (size 1.1 1.1)) (justify left)))
      (property "Value" "MOSFET" (at 3.0 -2.0 0) (effects (font (size 1.1 1.1)) (justify left)))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (symbol "Q_MOSFET_0_1"
        (circle (center 0 0) (radius 2.54) (stroke (width 0.254) (type default)) (fill (type background)))
      )
      (symbol "Q_MOSFET_1_1"
        (pin passive line (at -5.08 0 0) (length 2.54) (name "G" (effects (font (size 1.0 1.0)))) (number "1" (effects (font (size 1.0 1.0)))))
        (pin passive line (at 0 -5.08 90) (length 2.54) (name "S" (effects (font (size 1.0 1.0)))) (number "2" (effects (font (size 1.0 1.0)))))
        (pin passive line (at 0 5.08 270) (length 2.54) (name "D" (effects (font (size 1.0 1.0)))) (number "3" (effects (font (size 1.0 1.0)))))
      )
    )"""

    def register_box_symbol(
        self,
        lib_id: str,
        ref_prefix: str,
        left_pins: List[Tuple[str, str, str]],
        right_pins: List[Tuple[str, str, str]],
        width_mm: float = 20.32,
        pitch_mm: float = 2.54,
    ) -> Dict[str, Tuple[float, float]]:
        n = max(len(left_pins), len(right_pins), 1)
        half_w = round(width_mm / 2.0, 3)
        top_y = round(math.floor(((n - 1) / 2.0)) * pitch_mm, 3)
        bot_y = round(top_y - (n - 1) * pitch_mm, 3)
        half_h = round(max(abs(top_y), abs(bot_y)) + 2.54, 3)
        pin_len = 2.54
        short_name = lib_id.split(":")[-1]
        pin_lines = []
        rel_pins: Dict[str, Tuple[float, float]] = {}

        for i, (num, name, etype) in enumerate(left_pins):
            py = round(top_y - i * pitch_mm, 3)
            px = round(-(half_w + pin_len), 3)
            rel_pins[str(num)] = (px, py)
            pin_lines.append(
                f'        (pin {etype} line (at {px} {py} 0) (length {pin_len}) '
                f'(name {q(name)} (effects (font (size 1.0 1.0)))) '
                f'(number {q(str(num))} (effects (font (size 1.0 1.0)))))'
            )

        for i, (num, name, etype) in enumerate(right_pins):
            py = round(top_y - i * pitch_mm, 3)
            px = round(half_w + pin_len, 3)
            rel_pins[str(num)] = (px, py)
            pin_lines.append(
                f'        (pin {etype} line (at {px} {py} 180) (length {pin_len}) '
                f'(name {q(name)} (effects (font (size 1.0 1.0)))) '
                f'(number {q(str(num))} (effects (font (size 1.0 1.0)))))'
            )

        sym = f"""
    (symbol {q(lib_id)}
      (pin_names (offset 1.016))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" {q(ref_prefix)} (at 0 {round(half_h + 2.0, 3)} 0) (effects (font (size 1.27 1.27))))
      (property "Value" {q(short_name)} (at 0 {round(-(half_h + 2.0), 3)} 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes)))
      (symbol "{short_name}_0_1"
        (rectangle (start {-half_w} {-half_h}) (end {half_w} {half_h})
          (stroke (width 0.254) (type default)) (fill (type background)))
      )
      (symbol "{short_name}_1_1"
{chr(10).join(pin_lines)}
      )
    )"""
        self.lib_symbols[lib_id] = sym
        return rel_pins

    def add_symbol(
        self,
        lib_id: str,
        ref: str,
        val: str,
        x: float,
        y: float,
        footprint: str = "",
        lcsc: str = "",
        angle: int = 0,
        rel_pins: Optional[Dict[str, Tuple[float, float]]] = None,
    ) -> Dict[str, Tuple[float, float]]:
        inst_uuid = uid()
        extra_prop = ""
        if lcsc:
            extra_prop = f'    (property "LCSC" {q(lcsc)} (at {x} {y} 0) (effects (font (size 1.0 1.0)) (hide yes)))\n'
        ref_y = round(y - 3.0, 3)
        val_y = round(y + 3.0, 3)
        if lib_id == "Device:C":
            ref_x, ref_y = round(x + 2.5, 3), round(y - 1.2, 3)
            val_x, val_y = round(x + 2.5, 3), round(y + 1.2, 3)
        elif lib_id == "power:PWR_FLAG":
            ref_x, ref_y = x, round(y - 2.0, 3)
            val_x, val_y = x, round(y - 3.81, 3)
        elif rel_pins:
            max_abs_y = max((abs(py) for _, py in rel_pins.values()), default=5.0)
            ref_x, ref_y = x, round(y - max_abs_y - 4.0, 3)
            val_x, val_y = x, round(y + max_abs_y + 4.0, 3)
        else:
            ref_x, val_x = x, x

        s = f"""  (symbol
    (lib_id {q(lib_id)})
    (at {x} {y} {angle})
    (unit 1)
    (exclude_from_sim no)
    (in_bom yes)
    (on_board yes)
    (dnp no)
    (uuid {q(inst_uuid)})
    (property "Reference" {q(ref)} (at {ref_x} {ref_y} 0) (effects (font (size 1.2 1.2))))
    (property "Value" {q(val)} (at {val_x} {val_y} 0) (effects (font (size 1.1 1.1))))
    (property "Footprint" {q(footprint)} (at {x} {y} 0) (effects (font (size 1.0 1.0)) (hide yes)))
    (property "Datasheet" "" (at {x} {y} 0) (effects (font (size 1.0 1.0)) (hide yes)))
{extra_prop}    (instances
      (project ""
        (path "/{self.root_uuid}"
          (reference {q(ref)})
          (unit 1)
        )
      )
    )
  )"""
        self.items.append(s)

        if rel_pins is None:
            if lib_id in ("Device:R", "Device:L", "Device:D", "Switch:SW_Push"):
                rel_pins = {"1": (-3.81, 0.0), "2": (3.81, 0.0)}
            elif lib_id == "Device:C":
                rel_pins = {"1": (0.0, 3.81), "2": (0.0, -3.81)}
            elif lib_id == "Switch:SW_SPDT":
                rel_pins = {"1": (-5.08, 1.27), "2": (5.08, 0.0), "3": (-5.08, -1.27)}
            elif lib_id == "Device:Q_MOSFET":
                rel_pins = {"1": (-5.08, 0.0), "2": (0.0, -5.08), "3": (0.0, 5.08)}
            elif lib_id == "power:PWR_FLAG":
                rel_pins = {"1": (0.0, 0.0)}
            else:
                rel_pins = {}

        abs_pins: Dict[str, Tuple[float, float]] = {}
        rad = math.radians(angle)
        ca, sa = round(math.cos(rad)), round(math.sin(rad))
        for pnum, (lx, ly) in rel_pins.items():
            rx = lx * ca - ly * sa
            ry = lx * sa + ly * ca
            ax = round(x + rx, 3)
            ay = round(y - ry, 3)
            abs_pins[str(pnum)] = (ax, ay)
            self.pin_coords[(ref, str(pnum))] = (ax, ay)
        return abs_pins

    def wire(self, x1: float, y1: float, x2: float, y2: float):
        if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
            return
        self.items.append(
            f'  (wire (pts (xy {round(x1, 3)} {round(y1, 3)}) (xy {round(x2, 3)} {round(y2, 3)})) '
            f'(stroke (width 0) (type default)) (uuid {q(uid())}))'
        )

    def label(self, name: str, x: float, y: float, angle: int = 0, justify: str = "left"):
        self.items.append(
            f'  (global_label {q(name)} (shape bidirectional) (at {round(x, 3)} {round(y, 3)} {angle}) '
            f'(effects (font (size 1.05 1.05)) (justify {justify})) (uuid {q(uid())}) '
            f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at 0 0 0) (effects (font (size 1.0 1.0)) (hide yes))))'
        )

    def stub_label(self, pt: Tuple[float, float], name: str, direction: str = "left", length: float = 5.08):
        x, y = pt
        if direction == "left":
            x2, y2, ang, just = x - length, y, 180, "right"
        elif direction == "right":
            x2, y2, ang, just = x + length, y, 0, "left"
        elif direction == "up":
            x2, y2, ang, just = x, y - length, 90, "left"
        else:
            x2, y2, ang, just = x, y + length, 270, "right"
        self.wire(x, y, x2, y2)
        self.label(name, x2, y2, angle=ang, justify=just)

    def no_connect(self, pt: Tuple[float, float]):
        self.items.append(f'  (no_connect (at {round(pt[0], 3)} {round(pt[1], 3)}) (uuid {q(uid())}))')

    def section_box(self, title: str, x1: float, y1: float, x2: float, y2: float):
        self.items.append(
            f'  (rectangle (start {x1} {y1}) (end {x2} {y2}) '
            f'(stroke (width 0.35) (type dash) (color 40 90 160 1)) (fill (type none)) (uuid {q(uid())}))'
        )
        self.items.append(
            f'  (text {q(title)} (exclude_from_sim no) (at {round(x1 + 3.0, 3)} {round(y1 + 4.5, 3)} 0) '
            f'(effects (font (size 2.4 2.4) bold) (justify left)) (uuid {q(uid())}))'
        )

    def note(self, text: str, x: float, y: float, size: float = 1.3):
        self.items.append(
            f'  (text {q(text)} (exclude_from_sim no) (at {round(x, 3)} {round(y, 3)} 0) '
            f'(effects (font (size {size} {size})) (justify left)) (uuid {q(uid())}))'
        )

    def build(self) -> str:
        libs = "\n".join(self.lib_symbols.values())
        body = "\n".join(self.items)
        return f"""(kicad_sch
  (version 20250114)
  (generator "lunacade_kicad_gen")
  (generator_version "9.0")
  (uuid {q(self.root_uuid)})
  (paper {q(self.paper)})
  (title_block
    (title {q(self.title)})
    (date {q(self.date)})
    (rev {q(self.rev)})
    (company "LUNACADE Open-Source Handheld - 2bitornot2bit.com")
    (comment 1 "Designed for JLCPCB PCBA + AliExpress Off-Board Parts")
  )
  (lib_symbols
{libs}
  )
{body}
  (sheet_instances
    (path "/"
      (page "1")
    )
  )
)
"""


class PCBBuilder:
    def __init__(self, title: str, width: float, height: float, layers: int = 2, corner_r: float = 3.0):
        self.title = title
        self.width = width
        self.height = height
        self.layers = layers
        self.corner_r = corner_r
        self.nets: Dict[str, int] = {"": 0}
        self.footprints: List[str] = []
        self.graphics: List[str] = []
        self.segments: List[str] = []
        self.vias: List[str] = []
        self.zones: List[str] = []
        self.pad_pos: Dict[Tuple[str, str], Tuple[float, float]] = {}

    def net_id(self, name: str) -> int:
        if not name:
            return 0
        if name not in self.nets:
            self.nets[name] = len(self.nets)
        return self.nets[name]

    def add_board_outline(self):
        w, h, r = self.width, self.height, self.corner_r
        edges = [
            ((r, 0), (w - r, 0)),
            ((w, r), (w, h - r)),
            ((w - r, h), (r, h)),
            ((0, h - r), (0, r)),
        ]
        for (x1, y1), (x2, y2) in edges:
            self.graphics.append(
                f'  (gr_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
                f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid {q(uid())}))'
            )
        s = r * (1.0 - math.sqrt(0.5))
        arcs = [
            ((0, r), (s, s), (r, 0)),
            ((w - r, 0), (w - s, s), (w, r)),
            ((w, h - r), (w - s, h - s), (w - r, h)),
            ((r, h), (s, h - s), (0, h - r)),
        ]
        for (x1, y1), (mx, my), (x2, y2) in arcs:
            self.graphics.append(
                f'  (gr_arc (start {x1:.3f} {y1:.3f}) (mid {mx:.3f} {my:.3f}) (end {x2:.3f} {y2:.3f}) '
                f'(stroke (width 0.15) (type solid)) (layer "Edge.Cuts") (uuid {q(uid())}))'
            )

    def add_silk_text(self, text: str, x: float, y: float, size: float = 1.5, layer: str = "F.SilkS", bold: bool = False):
        b = " bold" if bold else ""
        self.graphics.append(
            f'  (gr_text {q(text)} (at {x:.3f} {y:.3f} 0) (layer {q(layer)}) (uuid {q(uid())}) '
            f'(effects (font (size {size} {size}) (thickness {max(0.15, size*0.15):.2f}){b})))'
        )

    def add_silk_rect(self, x1: float, y1: float, x2: float, y2: float, layer: str = "F.SilkS", width: float = 0.15):
        self.graphics.append(
            f'  (gr_rect (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) '
            f'(stroke (width {width}) (type dash)) (fill none) (layer {q(layer)}) (uuid {q(uid())}))'
        )

    def add_mounting_hole(self, ref: str, x: float, y: float, drill: float = 2.2):
        fp = f"""  (footprint "MountingHole:MountingHole_2.2mm_M2"
    (layer "F.Cu")
    (uuid {q(uid())})
    (at {x:.3f} {y:.3f})
    (property "Reference" {q(ref)} (at 0 -2.6 0) (layer "F.SilkS") (hide yes) (uuid {q(uid())}) (effects (font (size 0.8 0.8) (thickness 0.12))))
    (property "Value" "M2" (at 0 2.6 0) (layer "F.Fab") (hide yes) (uuid {q(uid())}) (effects (font (size 0.8 0.8) (thickness 0.12))))
    (fp_circle (center 0 0) (end {drill/2 + 1.1:.3f} 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.CrtYd") (uuid {q(uid())}))
    (pad "" np_thru_hole circle (at 0 0) (size {drill:.3f} {drill:.3f}) (drill {drill:.3f}) (layers "*.Cu" "*.Mask") (uuid {q(uid())}))
  )"""
        self.footprints.append(fp)

    def add_smd_footprint(
        self,
        fp_name: str,
        ref: str,
        val: str,
        x: float,
        y: float,
        angle: float,
        pads: List[Tuple[str, float, float, float, float, str]],
        body_w: float,
        body_h: float,
        layer: str = "F.Cu",
        show_ref: bool = True,
    ):
        is_back = layer == "B.Cu"
        silk_l = "B.SilkS" if is_back else "F.SilkS"
        fab_l = "B.Fab" if is_back else "F.Fab"
        crt_l = "B.CrtYd" if is_back else "F.CrtYd"
        pad_layers = '"B.Cu" "B.Paste" "B.Mask"' if is_back else '"F.Cu" "F.Paste" "F.Mask"'
        hide_ref = "" if show_ref else " (hide yes)"

        rad = math.radians(angle)
        ca, sa = math.cos(rad), math.sin(rad)

        pad_strs = []
        for pnum, px, py, pw, ph, net_name in pads:
            nid = self.net_id(net_name)
            net_clause = f' (net {nid} {q(net_name)})' if nid > 0 else ""
            pad_strs.append(
                f'    (pad {q(str(pnum))} smd roundrect (at {px:.3f} {py:.3f} {angle:.1f}) '
                f'(size {pw:.3f} {ph:.3f}) (layers {pad_layers}) (roundrect_rratio 0.15){net_clause} (uuid {q(uid())}))'
            )
            wx = x + px * ca + py * sa
            wy = y - px * sa + py * ca
            self.pad_pos[(ref, str(pnum))] = (round(wx, 3), round(wy, 3))

        hw, hh = body_w / 2.0, body_h / 2.0
        cw, ch = hw + 0.25, hh + 0.25
        fp = f"""  (footprint {q(fp_name)}
    (layer {q(layer)})
    (uuid {q(uid())})
    (at {x:.3f} {y:.3f} {angle:.1f})
    (property "Reference" {q(ref)} (at 0 {-(hh + 1.0):.3f} 0) (layer {q(silk_l)}){hide_ref} (uuid {q(uid())}) (effects (font (size 0.8 0.8) (thickness 0.12))))
    (property "Value" {q(val)} (at 0 {hh + 1.0:.3f} 0) (layer {q(fab_l)}) (hide yes) (uuid {q(uid())}) (effects (font (size 0.8 0.8) (thickness 0.12))))
    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.1) (type solid)) (fill none) (layer {q(fab_l)}) (uuid {q(uid())}))
    (fp_rect (start {-cw:.3f} {-ch:.3f}) (end {cw:.3f} {ch:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer {q(crt_l)}) (uuid {q(uid())}))
{chr(10).join(pad_strs)}
  )"""
        self.footprints.append(fp)

    def add_0603(self, ref: str, val: str, x: float, y: float, angle: float, net1: str, net2: str, layer: str = "F.Cu"):
        pads = [
            ("1", -0.8, 0.0, 0.9, 0.95, net1),
            ("2", 0.8, 0.0, 0.9, 0.95, net2),
        ]
        self.add_smd_footprint("Resistor_SMD:R_0603_1608Metric", ref, val, x, y, angle, pads, 2.5, 1.1, layer=layer)

    def add_sot23_3(self, ref: str, val: str, x: float, y: float, angle: float, net1: str, net2: str, net3: str, layer: str = "F.Cu"):
        pads = [
            ("1", -0.95, 1.1, 0.6, 0.8, net1),
            ("2", 0.95, 1.1, 0.6, 0.8, net2),
            ("3", 0.0, -1.1, 0.6, 0.8, net3),
        ]
        self.add_smd_footprint("Package_TO_SOT_SMD:SOT-23", ref, val, x, y, angle, pads, 3.0, 3.0, layer=layer)

    def add_tht_header(self, ref: str, val: str, x: float, y: float, angle: float, pin_nets: List[str], pitch: float = 2.54):
        n = len(pin_nets)
        rad = math.radians(angle)
        ca, sa = math.cos(rad), math.sin(rad)
        pads = []
        start_x = -((n - 1) * pitch) / 2.0
        for i, net_name in enumerate(pin_nets):
            px = start_x + i * pitch
            py = 0.0
            nid = self.net_id(net_name)
            net_clause = f' (net {nid} {q(net_name)})' if nid > 0 else ""
            shape = "rect" if i == 0 else "oval"
            pads.append(
                f'    (pad {q(str(i + 1))} thru_hole {shape} (at {px:.3f} {py:.3f} {angle:.1f}) '
                f'(size 1.6 1.6) (drill 0.9) (layers "*.Cu" "*.Mask"){net_clause} (uuid {q(uid())}))'
            )
            wx = x + px * ca + py * sa
            wy = y - px * sa + py * ca
            self.pad_pos[(ref, str(i + 1))] = (round(wx, 3), round(wy, 3))
        hw = (n * pitch) / 2.0
        hh = 1.27
        fp = f"""  (footprint "Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical"
    (layer "F.Cu")
    (uuid {q(uid())})
    (at {x:.3f} {y:.3f} {angle:.1f})
    (property "Reference" {q(ref)} (at 0 -2.3 0) (layer "F.SilkS") (uuid {q(uid())}) (effects (font (size 0.8 0.8) (thickness 0.12))))
    (property "Value" {q(val)} (at 0 2.3 0) (layer "F.Fab") (hide yes) (uuid {q(uid())}) (effects (font (size 0.8 0.8) (thickness 0.12))))
    (fp_rect (start {-hw:.3f} {-hh:.3f}) (end {hw:.3f} {hh:.3f}) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid {q(uid())}))
    (fp_rect (start {-(hw+0.25):.3f} {-(hh+0.25):.3f}) (end {hw+0.25:.3f} {hh+0.25:.3f}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid {q(uid())}))
{chr(10).join(pads)}
  )"""
        self.footprints.append(fp)

    def add_fpc_connector(self, ref: str, val: str, x: float, y: float, angle: float, pin_nets: List[str], pitch: float = 0.5):
        n = len(pin_nets)
        start_x = -((n - 1) * pitch) / 2.0
        pads = []
        for i, net_name in enumerate(pin_nets):
            px = start_x + i * pitch
            pads.append((str(i + 1), px, 0.0, 0.28, 1.30, net_name))
        body_w = n * pitch + 2.0
        body_h = 3.8
        self.add_smd_footprint(f"Connector_FFC-FPC:FPC_{n}P_P0.5mm", ref, val, x, y, angle, pads, body_w, body_h)

    def track(self, x1: float, y1: float, x2: float, y2: float, net_name: str, width: float = 0.2, layer: str = "F.Cu"):
        if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
            return
        nid = self.net_id(net_name)
        self.segments.append(
            f'  (segment (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f}) (width {width:.3f}) '
            f'(layer {q(layer)}) (net {nid}) (uuid {q(uid())}))'
        )

    def route_pts(self, pts: List[Tuple[float, float]], net_name: str, width: float = 0.2, layer: str = "F.Cu"):
        for a, b in zip(pts, pts[1:]):
            self.track(a[0], a[1], b[0], b[1], net_name, width=width, layer=layer)

    def via(self, x: float, y: float, net_name: str, size: float = 0.5, drill: float = 0.25):
        nid = self.net_id(net_name)
        self.vias.append(
            f'  (via (at {x:.3f} {y:.3f}) (size {size:.3f}) (drill {drill:.3f}) '
            f'(layers "F.Cu" "B.Cu") (net {nid}) (uuid {q(uid())}))'
        )

    def add_copper_zone(self, net_name: str, layer: str, margin: float = 0.5, keepout_rects: Optional[List[Tuple[float, float, float, float]]] = None):
        nid = self.net_id(net_name)
        x1, y1 = margin, margin
        x2, y2 = self.width - margin, self.height - margin
        self.zones.append(f"""  (zone
    (net {nid})
    (net_name {q(net_name)})
    (layer {q(layer)})
    (uuid {q(uid())})
    (hatch edge 0.5)
    (connect_pads (clearance 0.2))
    (min_thickness 0.2)
    (filled_areas_thickness no)
    (fill yes (thermal_gap 0.3) (thermal_bridge_width 0.3))
    (polygon
      (pts
        (xy {x1:.3f} {y1:.3f})
        (xy {x2:.3f} {y1:.3f})
        (xy {x2:.3f} {y2:.3f})
        (xy {x1:.3f} {y2:.3f})
      )
    )
  )""")
        for rx1, ry1, rx2, ry2 in (keepout_rects or []):
            self.zones.append(f"""  (zone
    (net 0)
    (net_name "")
    (layer {q(layer)})
    (uuid {q(uid())})
    (hatch edge 0.5)
    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))
    (polygon
      (pts
        (xy {rx1:.3f} {ry1:.3f})
        (xy {rx2:.3f} {ry1:.3f})
        (xy {rx2:.3f} {ry2:.3f})
        (xy {rx1:.3f} {ry2:.3f})
      )
    )
  )""")

    def build(self) -> str:
        if self.layers == 4:
            layers_block = """  (layers
    (0 "F.Cu" signal)
    (4 "In1.Cu" power)
    (6 "In2.Cu" power)
    (31 "B.Cu" signal)
    (32 "B.Adhes" user "B.Adhesive")
    (33 "F.Adhes" user "F.Adhesive")
    (34 "B.Paste" user)
    (35 "F.Paste" user)
    (36 "B.SilkS" user "B.Silkscreen")
    (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user)
    (39 "F.Mask" user)
    (40 "Dwgs.User" user "User.Drawings")
    (41 "Cmts.User" user "User.Comments")
    (44 "Edge.Cuts" user)
    (46 "B.CrtYd" user "B.Courtyard")
    (47 "F.CrtYd" user "F.Courtyard")
    (48 "B.Fab" user)
    (49 "F.Fab" user)
  )"""
        else:
            layers_block = """  (layers
    (0 "F.Cu" signal)
    (31 "B.Cu" signal)
    (32 "B.Adhes" user "B.Adhesive")
    (33 "F.Adhes" user "F.Adhesive")
    (34 "B.Paste" user)
    (35 "F.Paste" user)
    (36 "B.SilkS" user "B.Silkscreen")
    (37 "F.SilkS" user "F.Silkscreen")
    (38 "B.Mask" user)
    (39 "F.Mask" user)
    (40 "Dwgs.User" user "User.Drawings")
    (41 "Cmts.User" user "User.Comments")
    (44 "Edge.Cuts" user)
    (46 "B.CrtYd" user "B.Courtyard")
    (47 "F.CrtYd" user "F.Courtyard")
    (48 "B.Fab" user)
    (49 "F.Fab" user)
  )"""

        net_lines = "\n".join(f'  (net {nid} {q(name)})' for name, nid in sorted(self.nets.items(), key=lambda kv: kv[1]))
        return f"""(kicad_pcb
  (version 20241229)
  (generator "lunacade_kicad_gen")
  (generator_version "9.0")
  (general
    (thickness 1.6)
    (legacy_teardrops no)
  )
  (paper "A4")
  (title_block
    (title {q(self.title)})
    (date "2026-12-23")
    (rev "0.1")
    (company "LUNACADE - 2bitornot2bit.com")
  )
{layers_block}
  (setup
    (pad_to_mask_clearance 0.05)
    (allow_soldermask_bridges_in_footprints no)
    (pcbplotparams
      (layerselection 0x00010fc_ffffffff)
      (plot_on_all_layers_selection 0x00000000_00000000)
      (disableapertmacros no)
      (usegerberextensions no)
      (usegerberattributes yes)
      (usegerberadvancedattributes yes)
      (creategerberjobfile yes)
      (dashed_line_dash_ratio 12.0)
      (dashed_line_gap_ratio 3.0)
      (svgprecision 4)
      (plotframeref no)
      (viasonmask no)
      (mode 1)
      (useauxorigin no)
      (hpglpennumber 1)
      (hpglpenspeed 20)
      (hpglpendiameter 15.0)
      (pdf_front_fp_property_popups yes)
      (pdf_back_fp_property_popups yes)
      (dxfpolygonmode yes)
      (dxfimperialunits yes)
      (dxfusepcbnewfont yes)
      (psnegative no)
      (psa4output no)
      (plotreference yes)
      (plotvalue no)
      (plotfptext yes)
      (plotinvisibletext no)
      (sketchpadsonfab no)
      (subtractmaskfromsilk no)
      (outputformat 1)
      (mirror no)
      (drillshape 1)
      (scaleselection 1)
      (outputdirectory "")
    )
  )
{net_lines}
{chr(10).join(self.footprints)}
{chr(10).join(self.graphics)}
{chr(10).join(self.segments)}
{chr(10).join(self.vias)}
{chr(10).join(self.zones)}
)
"""
