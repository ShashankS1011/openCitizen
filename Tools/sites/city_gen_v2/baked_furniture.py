"""Recover furniture placements already authored into furnished CDI meshes.

The Blender kit merges the whole building into one static mesh. Read its
literal include_part placements without importing Blender. Match each one
to a smart-object definition, then let the walkability survey reject
obstructed stations on the actual exported geometry.
"""
from __future__ import annotations

import ast
import math

import numpy as np

# Some kit authors place repeated furniture in loops. Only reproduce the
# few non-literal arrangements for which we know the exact baked transform.
REPEATED = {
    "cdi_interior_city_cantina_bar_16m": [
        ("mkf_padded_booth_table_4m", (-5.8, y, 0.), 90., .92) for y in (-3.6, -.2, 3.2)],
    "cdi_interior_industrial_dive_diner_16m": [
        ("mkf_padded_booth_table_4m", (-5.6, y, 0.), 90., .92) for y in (-3.8, -.2, 3.4)],
    "cdi_interior_medbay_clinic_16m": [
        ("mkl_medbay_scanner_bed", (x, 3.6, 0.), 0., .96) for x in (-5., 0., 5.)],
    "cdi3_interior_starport_observation_lounge_24m": [
        ("mkhs_designer_accent_armchair_1m", (x, -1.4, 4.6), 180., .96) for x in (-2.8, -.9, .9, 2.8)],
    "cdi3_interior_walkin_apartment_block_18m": [
        ("mkl_personal_workstation_desk", (sign*7.55, -1.6, 4.2), sign*90., .86)
        for sign in (-1., 1.)],
}


def source_placements(root, definitions):
    placements = {}
    for source in sorted((root / "Tools/blender/loc_kit").glob("city_diversity_interiors_kit*.py")):
        for fn in ast.parse(source.read_text()).body:
            if not isinstance(fn, ast.FunctionDef) or not fn.name.startswith("build_cdi"):
                continue
            pid = fn.name[6:]
            values = {}
            result = list(REPEATED.get(pid, []))

            def literal(node):
                if isinstance(node, ast.Name):
                    return values[node.id]
                if isinstance(node, ast.Tuple):
                    return tuple(literal(v) for v in node.elts)
                return ast.literal_eval(node)

            for statement in fn.body:
                # Do not infer transforms in conditional branches or loops.
                if isinstance(statement, ast.Assign) and isinstance(statement.targets[0], ast.Name):
                    try:
                        values[statement.targets[0].id] = literal(statement.value)
                    except (ValueError, KeyError):
                        pass
                if not isinstance(statement, ast.Expr) or not isinstance(statement.value, ast.Call):
                    continue
                call = statement.value
                if (not isinstance(call.func, ast.Attribute) or call.func.attr != "include_part"
                        or not call.args or not isinstance(call.args[0], ast.Attribute)):
                    continue
                kind = call.args[0].attr.removeprefix("build_")
                if kind not in definitions or kind.startswith("mktr_"):
                    continue  # Transit owns vehicle and ticket gate interactions.
                try:
                    args = {k.arg: literal(k.value) for k in call.keywords
                            if k.arg in ("loc", "rot_deg", "scale")}
                    point = args["loc"]
                except (ValueError, KeyError):
                    continue
                rx, ry, rz = args.get("rot_deg", (0., 0., 0.))
                scale = args.get("scale", 1.)
                if rx == ry == 0. and isinstance(scale, (float, int)) and .82 <= scale <= 1.06:
                    result.append((kind, point, rz, scale))
            placements[pid] = result
    return placements


def stand_points(desc, origin, yaw, scale):
    """Mirror the downscaled entry-clearance rule in SpaceSmartObjectRegistry."""
    lower, upper = (np.array(desc["mesh_bounds_local_m"][key])[:2] for key in ("min", "max"))
    angle = math.radians(yaw)
    c, s = math.cos(angle), math.sin(angle)
    for slot in desc["slots"]:
        x, y, z = slot["entry_stand_local_m"]
        if scale < .995:
            edge = np.clip([x, y], lower, upper)
            outside = [x, y] - edge
            length = math.hypot(*outside)
            if length > .05:
                clearance = length if slot.get("seat_hip_local_m") else max(length, .56)
                x, y = edge + outside * clearance / (scale * length)
        yield [round(float(origin[0] + (x*c-y*s)*scale), 3),
               round(float(origin[1] + (y*c+x*s)*scale), 3), round(origin[2]+z*scale, 3)]
