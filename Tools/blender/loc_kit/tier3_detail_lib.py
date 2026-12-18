"""SpaceGame Tier-3 AAA Shared Hard-Surface & Architectural Detail Library (`tier3_detail_lib.py`).

Wave 0 Shared Sub-Assembly Library for SpaceGame (UE 5.8.4 + Blender 5.2.1).
Integrates seamlessly with BOTH:
  - `MicroBuilder` (and all 10 `loc_kit/micro_kit*.py` kit subclasses)
  - `ShipKitBuilder` (and `VardaKitBuilder` / `AurelianBuilder` V7 ship builders)
  - Offline pure-Python mock builders for fast CI/unit tests outside Blender (`bpy`/`mathutils` optional).

Design Guarantees:
  1. Exports **30 reusable AAA Tier-3 sub-assemblies** across 5 families:
       - Family 1: Fasteners & Structural Joints (6)
       - Family 2: Mechanical & Hydraulic (6)
       - Family 3: Electronics & Diegetic UI (6)
       - Family 4: Furniture & Interior Architecture (6)
       - Family 5: Exterior, Foundation & Tactical (6)
  2. Millimeter-accurate chamfers, shadow-gap reveals, recessed fastener collars,
     and multi-material contrast (`>= 3` contrasting materials on assemblies).
  3. **ZERO translucent-glass-on-Nanite violations**: no assembly ever emits `mk_glass`,
     `ty_glass_clear`, `ty_canopy_glass`, `va_glass_*`, `aw_glass_*`, or `MI_PBR_Glass_Tinted`.
     All optical/beacon/MFD components use 100% opaque Nanite-native emissive, chrome,
     ceramic, and UV-atlas material slots.
  4. Universal `Tier3Adapter` auto-detects `MicroBuilder`, `ShipKitBuilder`, `VardaKitBuilder`,
     and `AurelianBuilder` palettes and bridges primitive differences (`push_tr`, `torus`,
     `bezier_hose`, `screen_quad`, `hex_bolt_raw`).
"""

from __future__ import annotations

import math
from typing import Any, Callable, Sequence

try:
    from mathutils import Euler, Matrix, Vector

    HAS_MATHUTILS = True
except ImportError:
    HAS_MATHUTILS = False

    class Vector:  # type: ignore[no-redef]
        """Lightweight pure-Python 3D vector fallback for offline execution outside Blender."""

        __slots__ = ("x", "y", "z")

        def __init__(self, coords: Sequence[float] = (0.0, 0.0, 0.0)):
            if isinstance(coords, Vector):
                self.x, self.y, self.z = coords.x, coords.y, coords.z
            else:
                self.x = float(coords[0])
                self.y = float(coords[1])
                self.z = float(coords[2])

        def __iter__(self):
            yield self.x
            yield self.y
            yield self.z

        def __getitem__(self, idx: int) -> float:
            return (self.x, self.y, self.z)[idx]

        def __add__(self, other: "Vector") -> "Vector":
            return Vector((self.x + other.x, self.y + other.y, self.z + other.z))

        def __sub__(self, other: "Vector") -> "Vector":
            return Vector((self.x - other.x, self.y - other.y, self.z - other.z))

        def __mul__(self, scalar: float) -> "Vector":
            return Vector((self.x * scalar, self.y * scalar, self.z * scalar))

        def __rmul__(self, scalar: float) -> "Vector":
            return self.__mul__(scalar)

        def __neg__(self) -> "Vector":
            return Vector((-self.x, -self.y, -self.z))

        @property
        def length(self) -> float:
            return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

        def normalized(self) -> "Vector":
            ln = self.length
            if ln < 1e-12:
                return Vector((0.0, 0.0, 1.0))
            return Vector((self.x / ln, self.y / ln, self.z / ln))

        def dot(self, other: "Vector") -> float:
            return self.x * other.x + self.y * other.y + self.z * other.z

        def cross(self, other: "Vector") -> "Vector":
            return Vector(
                (
                    self.y * other.z - self.z * other.y,
                    self.z * other.x - self.x * other.z,
                    self.x * other.y - self.y * other.x,
                )
            )

        def lerp(self, other: "Vector", t: float) -> "Vector":
            return self * (1.0 - t) + other * t

        def __repr__(self) -> str:
            return f"Vector(({self.x:.4f}, {self.y:.4f}, {self.z:.4f}))"

    class Matrix:  # type: ignore[no-redef]
        """Lightweight pure-Python 4x4 matrix fallback for offline execution outside Blender."""

        def __init__(self, rows: Sequence[Sequence[float]]):
            self._m = [[float(v) for v in row] for row in rows]

        @classmethod
        def Identity(cls, size: int = 4) -> "Matrix":
            return cls([[1.0 if i == j else 0.0 for j in range(size)] for i in range(size)])

        @classmethod
        def Translation(cls, vec: Sequence[float]) -> "Matrix":
            m = cls.Identity(4)
            m._m[0][3] = float(vec[0])
            m._m[1][3] = float(vec[1])
            m._m[2][3] = float(vec[2])
            return m

        @classmethod
        def Diagonal(cls, diag: Sequence[float]) -> "Matrix":
            n = len(diag)
            return cls([[float(diag[i]) if i == j else 0.0 for j in range(n)] for i in range(n)])

        @classmethod
        def Rotation(cls, angle: float, size: int, axis: str | Vector) -> "Matrix":
            c, s = math.cos(angle), math.sin(angle)
            if isinstance(axis, str):
                ax = axis.upper()
                if ax == "X":
                    r = [[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]]
                elif ax == "Y":
                    r = [[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]]
                else:
                    r = [[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]
            else:
                u = Vector(axis).normalized()
                ux, uy, uz = u.x, u.y, u.z
                oc = 1.0 - c
                r = [
                    [c + ux * ux * oc, ux * uy * oc - uz * s, ux * uz * oc + uy * s],
                    [uy * ux * oc + uz * s, c + uy * uy * oc, uy * uz * oc - ux * s],
                    [uz * ux * oc - uy * s, uz * uy * oc + ux * s, c + uz * uz * oc],
                ]
            if size == 3:
                return cls(r)
            return cls([r[0] + [0.0], r[1] + [0.0], r[2] + [0.0], [0.0, 0.0, 0.0, 1.0]])

        def __matmul__(self, other: Any) -> Any:
            if isinstance(other, Vector):
                x, y, z = other.x, other.y, other.z
                m = self._m
                if len(m) == 4:
                    return Vector(
                        (
                            m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3],
                            m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3],
                            m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3],
                        )
                    )
                return Vector(
                    (
                        m[0][0] * x + m[0][1] * y + m[0][2] * z,
                        m[1][0] * x + m[1][1] * y + m[1][2] * z,
                        m[2][0] * x + m[2][1] * y + m[2][2] * z,
                    )
                )
            if isinstance(other, Matrix):
                n = len(self._m)
                out = [
                    [sum(self._m[i][k] * other._m[k][j] for k in range(n)) for j in range(n)]
                    for i in range(n)
                ]
                return Matrix(out)
            return NotImplemented

        def to_4x4(self) -> "Matrix":
            if len(self._m) == 4:
                return self
            return Matrix([self._m[0] + [0.0], self._m[1] + [0.0], self._m[2] + [0.0], [0.0, 0.0, 0.0, 1.0]])

    class Euler:  # type: ignore[no-redef]
        """Lightweight XYZ Euler fallback."""

        def __init__(self, rot: Sequence[float], order: str = "XYZ"):
            self.x = float(rot[0])
            self.y = float(rot[1])
            self.z = float(rot[2])
            self.order = order

        def to_matrix(self) -> Matrix:
            rx = Matrix.Rotation(self.x, 3, "X")
            ry = Matrix.Rotation(self.y, 3, "Y")
            rz = Matrix.Rotation(self.z, 3, "Z")
            return rz @ ry @ rx


# ---------------------------------------------------------------------------
# Canonical Semantic Material Palettes (100% Opaque Nanite-Safe — ZERO Glass!)
# ---------------------------------------------------------------------------

FORBIDDEN_TRANSLUCENT_TOKENS: tuple[str, ...] = (
    "mi_pbr_glass_tinted",
    "mi_glass_clear",
    "mi_glass_architectural",
    "mi_pbr_waterbasin",
    "m_spacegame_glass",
    "mk_glass",
    "ty_glass_clear",
    "ty_canopy_glass",
    "va_glass_smoked",
    "va_glass_sapphire",
    "va_canopy_gold_glass",
    "aw_glass_clear",
    "aw_bridge_glass_smoked",
    "loc_glass_clear",
)

MICRO_KIT_PALETTE: dict[str, str] = {
    "hull": "mk_armor_hull",
    "gunmetal": "mk_gunmetal",
    "frame": "mk_steel_frame",
    "dark": "mk_steel_dark",
    "chrome": "mk_chrome",
    "brass": "mk_accent_paint",
    "copper": "mk_accent_paint",
    "rubber": "mk_upholstery",
    "fabric": "mk_upholstery",
    "wood": "mk_interior_wall",
    "concrete": "mk_concrete",
    "grate": "mk_grate",
    "ceramic": "mk_ceramic_tile",
    "accent": "mk_accent_paint",
    "accent_red": "mk_accent_red",
    "accent_blue": "mk_accent_blue",
    "hazard": "mk_hazard_yellow",
    "emi_cyan": "mk_emissive_cyan",
    "emi_amber": "mk_emissive_amber",
    "emi_warm": "mk_emissive_warm",
    "emi_red": "mk_emissive_red",
    "emi_green": "mk_emissive_cyan",
    "ui_screen": "mk_ui_screen",
    "signage": "mk_signage_plate",
}

TESSEL_SHIP_PALETTE: dict[str, str] = {
    "hull": "ty_hull_ceramic_white",
    "gunmetal": "ty_hull_gunmetal",
    "frame": "ty_hull_slate",
    "dark": "ty_int_frame_dark",
    "chrome": "ty_chrome_rod",
    "brass": "ty_brass_fitting",
    "copper": "ty_copper_coil",
    "rubber": "ty_hose_rubber",
    "fabric": "ty_fabric_seat",
    "wood": "ty_int_wall_mid",
    "concrete": "ty_floor_deck_tile",
    "grate": "ty_floor_grate",
    "ceramic": "ty_armor_carbon",
    "accent": "ty_hull_accent_amber",
    "accent_red": "ty_hull_accent_crimson",
    "accent_blue": "ty_pipe_coolant_cyan",
    "hazard": "ty_hazard_yellow",
    "emi_cyan": "ty_emi_cyan",
    "emi_amber": "ty_emi_amber",
    "emi_warm": "ty_emi_warm",
    "emi_red": "ty_emi_red",
    "emi_green": "ty_emi_green",
    "ui_screen": "ty_ui_mfd",
    "signage": "ty_decal_stencil",
}

VARDA_SHIP_PALETTE: dict[str, str] = {
    "hull": "va_hull_stealth_carbon",
    "gunmetal": "va_hull_obsidian_slate",
    "frame": "va_hull_titanium_silver",
    "dark": "va_int_frame_carbon",
    "chrome": "va_chrome_rod",
    "brass": "va_gold_busbar",
    "copper": "va_copper_coil",
    "rubber": "va_hose_rubber",
    "fabric": "va_alcantara_dark",
    "wood": "va_int_wall_slate",
    "concrete": "va_floor_titanium_deck",
    "grate": "va_floor_grate",
    "ceramic": "va_armor_ram_dark",
    "accent": "va_accent_cobalt",
    "accent_red": "va_accent_crimson",
    "accent_blue": "va_accent_cobalt",
    "hazard": "va_hazard_gold",
    "emi_cyan": "va_emi_ice_cyan",
    "emi_amber": "va_emi_thermal_amber",
    "emi_warm": "va_emi_white",
    "emi_red": "va_emi_red",
    "emi_green": "va_emi_hud_green",
    "ui_screen": "va_ui_mfd",
    "signage": "va_decal_stencil",
}

AURELIAN_SHIP_PALETTE: dict[str, str] = {
    "hull": "aw_hull_pearl_titanium",
    "gunmetal": "aw_hull_battleship_grey",
    "frame": "aw_hull_naval_slate",
    "dark": "aw_int_charcoal_trim",
    "chrome": "aw_chrome_rod",
    "brass": "aw_brass_fitting",
    "copper": "aw_copper_coil",
    "rubber": "aw_hose_rubber",
    "fabric": "aw_leather_navy",
    "wood": "aw_table_composite",
    "concrete": "aw_deck_titanium_plate",
    "grate": "aw_deck_grate",
    "ceramic": "aw_armor_carbon",
    "accent": "aw_accent_champagne_bronze",
    "accent_red": "aw_accent_crimson",
    "accent_blue": "aw_accent_deep_teal",
    "hazard": "aw_accent_warning_ochre",
    "emi_cyan": "aw_emi_cyan_holo",
    "emi_amber": "aw_emi_reactor_gold",
    "emi_warm": "aw_emi_warm_cove",
    "emi_red": "aw_emi_red",
    "emi_green": "aw_emi_cyan_holo",
    "ui_screen": "aw_ui_mfd",
    "signage": "aw_decal_stencil",
}


# ---------------------------------------------------------------------------
# Math Utilities (Blender + Pure-Python Compatible)
# ---------------------------------------------------------------------------

def _rot_mat4(rot: tuple[float, float, float]) -> Matrix:
    if rot == (0.0, 0.0, 0.0):
        return Matrix.Identity(4)
    return Euler(rot, "XYZ").to_matrix().to_4x4()


def _tr_mat4(
    pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float = 1.0,
) -> Matrix:
    m = Matrix.Translation(Vector(pos)) @ _rot_mat4(rot)
    if abs(scale - 1.0) > 1e-6:
        m = m @ Matrix.Diagonal((scale, scale, scale, 1.0))
    return m


def _basis_mat4(origin: Vector, x_ax: Vector, y_ax: Vector, z_ax: Vector) -> Matrix:
    """Builds a right-handed 4x4 affine transform whose columns are (x_ax, y_ax, z_ax, origin)."""
    return Matrix(
        (
            (x_ax.x, y_ax.x, z_ax.x, origin.x),
            (x_ax.y, y_ax.y, z_ax.y, origin.y),
            (x_ax.z, y_ax.z, z_ax.z, origin.z),
            (0.0, 0.0, 0.0, 1.0),
        )
    )


def _segment_frame(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    up_hint: tuple[float, float, float] = (0.0, 0.0, 1.0),
) -> tuple[Matrix, float]:
    """Returns (mat4, length) with origin at p0, local +Z along (p1 - p0), right-handed X/Y."""
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    length = d.length
    if length < 1e-6:
        return Matrix.Translation(v0), 0.0
    z_ax = d.normalized()
    up = Vector(up_hint).normalized()
    if abs(z_ax.dot(up)) > 0.96:
        up = Vector((1.0, 0.0, 0.0)) if abs(z_ax.x) < 0.9 else Vector((0.0, 1.0, 0.0))
    x_ax = up.cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    return _basis_mat4(v0, x_ax, y_ax, z_ax), length


def _cubic_bezier_pt(p0: Vector, p1: Vector, p2: Vector, p3: Vector, t: float) -> Vector:
    u = 1.0 - t
    return (
        p0 * (u * u * u)
        + p1 * (3.0 * u * u * t)
        + p2 * (3.0 * u * t * t)
        + p3 * (t * t * t)
    )


def _vec_tuple(v: Vector) -> tuple[float, float, float]:
    return (float(v.x), float(v.y), float(v.z))


# ---------------------------------------------------------------------------
# Universal Adapter for MicroBuilder & ShipKitBuilder (+ Subclasses / Mocks)
# ---------------------------------------------------------------------------

def detect_builder_kind(builder: Any) -> str:
    """Detects whether `builder` is Varda, Aurelian, Tessel ShipKitBuilder, or MicroBuilder."""
    slots = getattr(builder, "slots", None)
    if slots:
        slot_set = set(slots)
        if "va_hull_stealth_carbon" in slot_set:
            return "varda_ship"
        if "aw_hull_pearl_titanium" in slot_set:
            return "aurelian_ship"
        if "ty_hull_gunmetal" in slot_set:
            return "tessel_ship"
    cls_name = type(builder).__name__.lower()
    if "varda" in cls_name:
        return "varda_ship"
    if "aurelian" in cls_name:
        return "aurelian_ship"
    if "shipkit" in cls_name:
        return "tessel_ship"
    return "micro"


def default_palette_for_builder(builder: Any) -> dict[str, str]:
    kind = detect_builder_kind(builder)
    if kind == "varda_ship":
        return dict(VARDA_SHIP_PALETTE)
    if kind == "aurelian_ship":
        return dict(AURELIAN_SHIP_PALETTE)
    if kind == "tessel_ship":
        return dict(TESSEL_SHIP_PALETTE)
    return dict(MICRO_KIT_PALETTE)


class Tier3Adapter:
    """Thin universal CAD adapter wrapping either `MicroBuilder` or `ShipKitBuilder`.

    Normalizes:
      - Semantic material keys -> native kit/ship material slots (with zero translucent glass)
      - `push_tr` / `push_xform` / `pop_xform` across both builders
      - `box`, `chamfer_box`, `extrude_poly`, `cylinder`, `sphere`, `beam`, `tube`, `ring`,
        `lathe`, `sweep_polyline`, `torus`, `bezier_hose`, `contoured_cushion`, `screen_quad`
      - `hex_bolt_raw` (countersunk socket + washer + 6-sided hex head using semantic materials)
    """

    def __init__(self, builder: Any, palette: dict[str, str] | None = None):
        if isinstance(builder, Tier3Adapter):
            self.builder = builder.builder
            self.kind = builder.kind
            self.palette = dict(builder.palette)
        else:
            self.builder = builder
            self.kind = detect_builder_kind(builder)
            self.palette = default_palette_for_builder(builder)
        if palette:
            self.palette.update(palette)

    @property
    def is_ship(self) -> bool:
        return self.kind in ("tessel_ship", "varda_ship", "aurelian_ship")

    def mat(self, key_or_slot: str) -> str:
        """Resolves a semantic palette key (e.g. 'gunmetal') or validates a raw kit slot."""
        resolved = self.palette.get(key_or_slot, key_or_slot)
        low = resolved.lower()
        for tok in FORBIDDEN_TRANSLUCENT_TOKENS:
            if tok in low:
                raise ValueError(
                    f"Tier3Adapter forbids translucent glass slot '{resolved}' on Nanite geometry "
                    f"(from key '{key_or_slot}'). Use opaque emissive/chrome/ceramic slots instead."
                )
        return resolved

    # -- Transform Stack --

    def push_xform(self, mat4: Matrix) -> None:
        self.builder.push_xform(mat4)

    def push_tr(
        self,
        pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: float = 1.0,
    ) -> None:
        if hasattr(self.builder, "push_tr"):
            self.builder.push_tr(pos, rot, scale)
        else:
            self.builder.push_xform(_tr_mat4(pos, rot, scale))

    def pop_xform(self) -> None:
        self.builder.pop_xform()

    # -- Normalized Geometry Primitives --

    def box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        mat: str = "hull",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.builder.box(center, size, mat=self.mat(mat), bucket=bucket, rot=rot)

    def chamfer_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        cut: float = 0.02,
        mat: str = "hull",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        axis: str = "Z",
    ) -> None:
        self.builder.chamfer_box(center, size, cut=cut, mat=self.mat(mat), bucket=bucket, rot=rot, axis=axis)

    def extrude_poly(
        self,
        pts_2d: list[tuple[float, float]],
        depth: float,
        axis: str = "Y",
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mat: str = "hull",
        bucket: str = "plate",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.builder.extrude_poly(
            pts_2d, depth, axis=axis, center=center, mat=self.mat(mat), bucket=bucket, rot=rot
        )

    def cylinder(
        self,
        center: tuple[float, float, float],
        radius: float,
        height: float,
        mat: str = "gunmetal",
        segs: int = 20,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        r_top: float | None = None,
        cap_ends: bool = True,
    ) -> None:
        self.builder.cylinder(
            center,
            radius,
            height,
            mat=self.mat(mat),
            segs=segs,
            bucket=bucket,
            rot=rot,
            r_top=r_top,
            cap_ends=cap_ends,
        )

    def sphere(
        self,
        center: tuple[float, float, float],
        radius: float | tuple[float, float, float],
        mat: str = "gunmetal",
        u_segs: int = 18,
        v_segs: int = 12,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.builder.sphere(
            center, radius, mat=self.mat(mat), u_segs=u_segs, v_segs=v_segs, bucket=bucket, rot=rot
        )

    def beam(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        width: float,
        depth: float,
        mat: str = "frame",
        bucket: str = "mech",
    ) -> None:
        self.builder.beam(p0, p1, width, depth, mat=self.mat(mat), bucket=bucket)

    def tube(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        radius: float,
        mat: str = "chrome",
        segs: int = 16,
        bucket: str = "smooth",
        r1: float | None = None,
    ) -> None:
        self.builder.tube(p0, p1, radius, mat=self.mat(mat), segs=segs, bucket=bucket, r1=r1)

    def ring(
        self,
        center: tuple[float, float, float],
        r_out: float,
        r_in: float,
        height: float,
        mat: str = "gunmetal",
        segs: int = 24,
        bucket: str = "mech",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.builder.ring(
            center, r_out, r_in, height, mat=self.mat(mat), segs=segs, bucket=bucket, rot=rot
        )

    def lathe(
        self,
        profile_rz: list[tuple[float, float]],
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        segs: int = 24,
        mat: str = "gunmetal",
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        closed: bool = True,
    ) -> None:
        self.builder.lathe(
            profile_rz, center=center, segs=segs, mat=self.mat(mat), bucket=bucket, rot=rot, closed=closed
        )

    def sweep(
        self,
        pts: Sequence[Vector | tuple[float, float, float]],
        radius: float,
        ring_segs: int = 12,
        mat: str = "rubber",
        bucket: str = "smooth",
        cap_ends: bool = True,
    ) -> None:
        vec_pts = [p if isinstance(p, Vector) else Vector(p) for p in pts]
        self.builder.sweep_polyline(
            vec_pts, radius=radius, ring_segs=ring_segs, mat=self.mat(mat), bucket=bucket, cap_ends=cap_ends
        )

    def torus(
        self,
        center: tuple[float, float, float],
        major_r: float,
        minor_r: float,
        mat: str = "accent_red",
        major_segs: int = 28,
        minor_segs: int = 12,
        bucket: str = "smooth",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        resolved = self.mat(mat)
        if hasattr(self.builder, "torus"):
            self.builder.torus(
                center,
                major_r,
                minor_r,
                mat=resolved,
                major_segs=major_segs,
                minor_segs=minor_segs,
                bucket=bucket,
                rot=rot,
            )
            return
        # Clean closed sweep_polyline fallback for MicroBuilder
        self.push_tr(center, rot)
        pts = [
            Vector(
                (
                    math.cos(2.0 * math.pi * i / major_segs) * major_r,
                    math.sin(2.0 * math.pi * i / major_segs) * major_r,
                    0.0,
                )
            )
            for i in range(major_segs + 1)
        ]
        self.builder.sweep_polyline(
            pts, radius=minor_r, ring_segs=minor_segs, mat=resolved, bucket=bucket, cap_ends=False
        )
        self.pop_xform()

    def contoured_cushion(
        self,
        center: tuple[float, float, float],
        width: float,
        depth: float,
        thick: float,
        bolster_h: float = 0.026,
        curve_y: float = 0.018,
        nx: int = 12,
        ny: int = 12,
        mat: str = "fabric",
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> None:
        self.builder.contoured_cushion(
            center,
            width,
            depth,
            thick,
            bolster_h=bolster_h,
            curve_y=curve_y,
            nx=nx,
            ny=ny,
            mat=self.mat(mat),
            rot=rot,
        )

    def screen_quad(
        self,
        center: tuple[float, float, float],
        width: float,
        height: float,
        tile: str = "nav_starchart",
        facing: str = "-Y",
        tilt_x: float = 0.0,
        yaw_z: float = 0.0,
        roll_y: float = 0.0,
    ) -> None:
        """Emits a crisp UV-mapped MFD screen quad on ShipKitBuilder or MicroBuilder."""
        if hasattr(self.builder, "mfd_quad"):
            ship_tile = {
                "nav_starchart": "flight_horizon",
                "hull_diag": "shield_hull",
                "military_radar": "tactical_radar",
                "reactor_core": "reactor_core",
                "power_grid": "power_triangle",
            }.get(tile, tile)
            self.builder.mfd_quad(
                center,
                width,
                height,
                tile=ship_tile,
                facing=facing,
                tilt_x=tilt_x,
                yaw_z=yaw_z,
                roll_y=roll_y,
            )
        elif hasattr(self.builder, "atlas_quad"):
            self.builder.atlas_quad(
                center,
                width,
                height,
                atlas="ui",
                region=tile,
                facing=facing,
                tilt_x=tilt_x,
                yaw_z=yaw_z,
                roll_y=roll_y,
            )
        else:
            # Fallback opaque emissive screen slab
            self.box(center, (width, 0.006, height), mat="emi_cyan", bucket="raw")

    def hex_bolt_raw(
        self,
        center: tuple[float, float, float],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        radius: float = 0.012,
        height: float = 0.010,
        mat: str = "chrome",
        washer_mat: str = "dark",
        washer: bool = True,
        countersink: bool = False,
    ) -> None:
        """Machined 6-sided hex bolt head with optional washer and recessed dark countersink collar."""
        self.push_tr(center, rot)
        if countersink:
            self.ring((0.0, 0.0, 0.0), radius * 1.65, radius * 1.20, height * 0.45, mat=washer_mat, segs=12, bucket="fine")
        if washer:
            self.cylinder((0.0, 0.0, height * 0.16), radius * 1.36, height * 0.32, mat=washer_mat, segs=12, bucket="fine")
        self.cylinder((0.0, 0.0, height * 0.56), radius, height * 0.84, mat=mat, segs=6, bucket="fine")
        self.cylinder((0.0, 0.0, height * 0.98), radius * 0.52, height * 0.14, mat=washer_mat, segs=6, bucket="fine")
        self.pop_xform()


def ensure_adapter(builder: Any, palette: dict[str, str] | None = None) -> Tier3Adapter:
    """Wraps a `MicroBuilder`, `ShipKitBuilder`, or existing `Tier3Adapter` uniformly."""
    if isinstance(builder, Tier3Adapter) and palette is None:
        return builder
    return Tier3Adapter(builder, palette=palette)


# ===========================================================================
# FAMILY 1: FASTENERS & STRUCTURAL JOINTS (6)
# ===========================================================================

def add_recessed_hex_bolt_plate(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 0.28,
    height: float = 0.22,
    thick: float = 0.018,
    cols: int = 2,
    rows: int = 2,
    bolt_r: float = 0.011,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    plate_mat: str = "gunmetal",
    bolt_mat: str = "chrome",
    recess_mat: str = "dark",
    palette: dict[str, str] | None = None,
) -> None:
    """Chamfered inspection/splice anchor plate with shadow gasket, recessed pocket & countersunk hex bolts (+Z face)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # Shadow-gap dark neoprene backing gasket
    a.chamfer_box((0.0, 0.0, thick * 0.22), (width + 0.014, height + 0.014, thick * 0.44), cut=min(0.016, width * 0.08), mat=recess_mat, bucket="fine")
    # Primary 45-deg beveled armor plate
    a.chamfer_box((0.0, 0.0, thick * 0.68), (width, height, thick * 0.64), cut=min(0.020, width * 0.09), mat=plate_mat, bucket="mech")
    # Recessed inner pocket frame + central stamped boss
    iw, ih = max(0.04, width * 0.56), max(0.04, height * 0.50)
    a.box((0.0, 0.0, thick * 0.96), (iw, ih, thick * 0.20), mat=recess_mat, bucket="fine")
    a.chamfer_box((0.0, 0.0, thick * 1.04), (iw * 0.84, ih * 0.78, thick * 0.16), cut=min(0.008, iw * 0.1), mat=plate_mat, bucket="fine")
    # Grid of recessed countersunk hex bolts around plate perimeter
    cols = max(1, int(cols))
    rows = max(1, int(rows))
    mx = max(0.012, width * 0.5 - max(0.026, bolt_r * 2.4))
    my = max(0.012, height * 0.5 - max(0.026, bolt_r * 2.4))
    for ri in range(rows):
        ty = 0.0 if rows == 1 else (ri / (rows - 1) * 2.0 - 1.0)
        for ci in range(cols):
            tx = 0.0 if cols == 1 else (ci / (cols - 1) * 2.0 - 1.0)
            a.hex_bolt_raw(
                (tx * mx, ty * my, thick * 1.00),
                radius=bolt_r,
                height=max(0.007, thick * 0.52),
                mat=bolt_mat,
                washer_mat=recess_mat,
                washer=True,
                countersink=True,
            )
    a.pop_xform()


def add_rivet_seam_strip(
    builder: Any,
    p0: tuple[float, float, float] = (-0.5, 0.0, 0.0),
    p1: tuple[float, float, float] = (0.5, 0.0, 0.0),
    width: float = 0.056,
    thick: float = 0.010,
    pitch: float = 0.085,
    rivet_r: float = 0.006,
    up: tuple[float, float, float] = (0.0, 0.0, 1.0),
    strip_mat: str = "frame",
    groove_mat: str = "dark",
    rivet_mat: str = "chrome",
    palette: dict[str, str] | None = None,
) -> None:
    """Aerospace lap-joint splice strap spanning `p0 -> p1` with shadow seam groove & twin-row rivets."""
    a = ensure_adapter(builder, palette)
    mat4, length = _segment_frame(p0, p1, up_hint=up)
    if length < 1e-4:
        return
    a.push_xform(mat4)
    # Local +Z runs p0->p1, local +Y is outward normal (along `up` approx)
    # Recessed dark backing seam strip
    a.box((0.0, thick * 0.20, length * 0.5), (width + 0.008, thick * 0.40, length), mat=groove_mat, bucket="fine")
    # Twin beveled overlap straps leaving a crisp central shadow reveal groove
    half_w = width * 0.46
    for sx in (-1.0, 1.0):
        a.chamfer_box(
            (sx * width * 0.26, thick * 0.65, length * 0.5),
            (half_w, thick * 0.72, length),
            cut=min(0.004, thick * 0.35),
            mat=strip_mat,
            bucket="fine",
            axis="Z",
        )
    # Twin staggered flush/domed rivets along the seam
    n_rivets = max(2, int(round(length / max(0.025, pitch))))
    margin = min(0.03, length * 0.08)
    span = max(0.01, length - 2.0 * margin)
    for i in range(n_rivets):
        t = i / max(1, n_rivets - 1)
        lz = margin + t * span
        for sx in (-1.0, 1.0):
            rx = sx * width * 0.27
            a.cylinder(
                (rx, thick * 1.06, lz),
                rivet_r,
                thick * 0.45,
                mat=rivet_mat,
                segs=8,
                bucket="fine",
                rot=(-math.pi * 0.5, 0.0, 0.0),
                r_top=rivet_r * 0.72,
            )
    a.pop_xform()


def add_gusset_bracket_rib(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    length: float = 0.34,
    height: float = 0.28,
    thick: float = 0.024,
    flange_w: float = 0.072,
    lightening_holes: int = 2,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat: str = "frame",
    flange_mat: str = "gunmetal",
    bolt_mat: str = "chrome",
    palette: dict[str, str] | None = None,
) -> None:
    """Triangular chamfered structural gusset web in XZ plane (+X, +Z from corner) with bolted flanges & lightening collars."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # Clipped aerospace gusset web polygon in XZ (extruded along Y)
    c_cut = min(length, height) * 0.14
    pts_xz = [
        (0.0, 0.0),
        (length, 0.0),
        (length, c_cut),
        (c_cut, height),
        (0.0, height),
    ]
    a.extrude_poly(pts_xz, thick, axis="Y", center=(0.0, 0.0, 0.0), mat=mat, bucket="mech")
    # Diagonal outer stiffener flange along hypotenuse
    a.beam((length * 0.96, 0.0, c_cut * 0.8), (c_cut * 0.8, 0.0, height * 0.96), thick * 1.75, thick * 0.9, mat=flange_mat, bucket="mech")
    # Bottom (+X) & vertical (+Z) mounting foot flanges
    ft = max(0.012, thick * 0.58)
    a.chamfer_box((length * 0.5, 0.0, ft * 0.5), (length, flange_w, ft), cut=0.008, mat=flange_mat, bucket="mech")
    a.chamfer_box((ft * 0.5, 0.0, height * 0.5), (ft, flange_w, height), cut=0.008, mat=flange_mat, bucket="mech")
    # Recessed circular weight-saving lightening collars on both sides of web
    for hi in range(max(0, lightening_holes)):
        hx = length * (0.48 - hi * 0.14)
        hz = height * (0.24 + hi * 0.24)
        hr = min(length, height) * (0.11 - hi * 0.02)
        if hr > 0.012 and hx + hr < length * 0.88 and hz + hr < height * 0.88:
            for sy in (-1.0, 1.0):
                a.ring((hx, sy * (thick * 0.5 + 0.004), hz), hr, hr * 0.68, 0.010, mat=flange_mat, segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
                a.cylinder((hx, sy * (thick * 0.5 + 0.002), hz), hr * 0.66, 0.006, mat="dark", segs=16, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    # Mounting hex bolts on both flanges
    for sy in (-1.0, 1.0):
        by = sy * (flange_w * 0.34)
        for bx in (length * 0.30, length * 0.74):
            a.hex_bolt_raw((bx, by, ft), radius=0.009, height=0.008, mat=bolt_mat, washer_mat="dark")
        for bz in (height * 0.30, height * 0.74):
            a.hex_bolt_raw((ft, by, bz), rot=(0.0, math.pi * 0.5, 0.0), radius=0.009, height=0.008, mat=bolt_mat, washer_mat="dark")
    a.pop_xform()


def add_machined_anchor_flange(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    outer_r: float = 0.22,
    inner_r: float = 0.11,
    height: float = 0.068,
    bolt_count: int = 8,
    gusset_count: int = 4,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat: str = "gunmetal",
    gasket_mat: str = "dark",
    bolt_mat: str = "chrome",
    palette: dict[str, str] | None = None,
) -> None:
    """Lathe-turned deck anchor flange resting at local Z=0 with neoprene gasket, gussets & hex bolt circle."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # 1. Ground-contact dark neoprene isolation gasket (Z=0..0.010)
    gasket_h = min(0.012, height * 0.16)
    a.cylinder((0.0, 0.0, gasket_h * 0.5), outer_r * 1.03, gasket_h, mat=gasket_mat, segs=24, bucket="smooth")
    # 2. Stepped chamfered machined flange ring via lathe
    prof = [
        (outer_r, gasket_h * 0.85),
        (outer_r, height * 0.55),
        (outer_r * 0.94, height * 0.70),
        (inner_r * 1.24, height * 0.74),
        (inner_r * 1.12, height),
        (max(0.01, inner_r * 0.85), height),
    ]
    a.lathe(prof, segs=24, mat=mat, bucket="smooth", closed=False)
    # 3. Recessed upper seal collar ring
    a.ring((0.0, 0.0, height * 0.96), inner_r * 1.18, inner_r * 0.96, height * 0.16, mat=gasket_mat, segs=24, bucket="fine")
    # 4. Radial machined reinforcement gusset ribs
    bolt_ring_r = (outer_r * 0.90 + inner_r * 1.18) * 0.5
    for gi in range(max(0, gusset_count)):
        ang = 2.0 * math.pi * gi / max(1, gusset_count) + math.pi / max(1, bolt_count)
        a.push_tr((0.0, 0.0, 0.0), (0.0, 0.0, ang))
        pts = [
            (inner_r * 1.04, height * 0.66),
            (outer_r * 0.92, height * 0.66),
            (outer_r * 0.92, height * 0.86),
            (inner_r * 1.14, height * 1.48),
            (inner_r * 1.04, height * 1.48),
        ]
        a.extrude_poly(pts, max(0.014, outer_r * 0.09), axis="Y", center=(0.0, 0.0, 0.0), mat="frame", bucket="mech")
        a.pop_xform()
    # 5. Anchor hex bolt circle
    br = max(0.008, (outer_r - inner_r) * 0.12)
    for bi in range(max(3, bolt_count)):
        ang = 2.0 * math.pi * bi / max(3, bolt_count)
        a.hex_bolt_raw(
            (math.cos(ang) * bolt_ring_r, math.sin(ang) * bolt_ring_r, height * 0.72),
            radius=br,
            height=max(0.010, height * 0.24),
            mat=bolt_mat,
            washer_mat=gasket_mat,
            washer=True,
        )
    a.pop_xform()


def add_hinge_knuckle_pin(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    length: float = 0.28,
    leaf_w: float = 0.095,
    leaf_t: float = 0.014,
    knuckle_r: float = 0.022,
    knuckles: int = 5,
    open_angle_deg: float = 0.0,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat: str = "gunmetal",
    pin_mat: str = "chrome",
    dark_mat: str = "dark",
    palette: dict[str, str] | None = None,
) -> None:
    """Heavy-duty armored door/hatch knuckle hinge with alternating barrels, through-pin & bolted leaves (pin along Z)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    knuckles = max(3, int(knuckles))
    step = length / knuckles
    # Central chrome hinge pin + crowned end caps + snap-ring grooves
    a.cylinder((0.0, 0.0, 0.0), knuckle_r * 0.56, length + knuckle_r * 1.4, mat=pin_mat, segs=16, bucket="smooth")
    for sz in (-1.0, 1.0):
        a.cylinder((0.0, 0.0, sz * (length * 0.5 + knuckle_r * 0.45)), knuckle_r * 0.86, knuckle_r * 0.55, mat=dark_mat, segs=16, bucket="fine")
        a.sphere((0.0, 0.0, sz * (length * 0.5 + knuckle_r * 0.72)), knuckle_r * 0.58, mat=pin_mat, u_segs=12, v_segs=8, bucket="smooth")

    # Alternating interlocking barrel knuckles + friction brass/dark thrust washers
    for ki in range(knuckles):
        kz = -length * 0.5 + (ki + 0.5) * step
        k_mat = mat if ki % 2 == 0 else "frame"
        a.cylinder((0.0, 0.0, kz), knuckle_r, step * 0.88, mat=k_mat, segs=18, bucket="mech")
        if ki < knuckles - 1:
            wz = -length * 0.5 + (ki + 1.0) * step
            a.ring((0.0, 0.0, wz), knuckle_r * 1.04, knuckle_r * 0.58, step * 0.11, mat=dark_mat, segs=18, bucket="fine")

    # Fixed leaf (-X) and articulated leaf (+X rotated by open_angle_deg)
    for side_idx, (sx, ang_deg) in enumerate(((-1.0, 0.0), (1.0, open_angle_deg))):
        a.push_tr((0.0, 0.0, 0.0), (0.0, 0.0, math.radians(ang_deg)))
        lx = sx * (knuckle_r * 0.85 + leaf_w * 0.5)
        a.chamfer_box((lx, -knuckle_r * 0.35, 0.0), (leaf_w, leaf_t, length * 0.92), cut=0.005, mat=mat if side_idx == 0 else "frame", bucket="mech")
        # Countersunk mounting fasteners
        for bz in (-length * 0.32, 0.0, length * 0.32):
            a.hex_bolt_raw(
                (sx * (knuckle_r * 0.85 + leaf_w * 0.58), -knuckle_r * 0.35 - leaf_t * 0.5, bz),
                rot=(math.pi * 0.5, 0.0, 0.0),
                radius=max(0.006, leaf_t * 0.55),
                height=leaf_t * 0.48,
                mat=pin_mat,
                washer_mat=dark_mat,
            )
        a.pop_xform()
    a.pop_xform()


def add_compression_latch_handle(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 0.16,
    height: float = 0.22,
    depth: float = 0.042,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    housing_mat: str = "dark",
    paddle_mat: str = "accent",
    pin_mat: str = "chrome",
    palette: dict[str, str] | None = None,
) -> None:
    """Flush recessed aerospace compression paddle latch with pivot pin, grip ribs & lock cylinder (faces -Y)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # Chamfered outer flush bezel rim
    a.chamfer_box((0.0, depth * 0.25, 0.0), (width, depth * 0.50, height), cut=0.014, mat="gunmetal", bucket="mech", axis="Y")
    # Recessed dark dish well
    a.box((0.0, depth * 0.52, 0.0), (width * 0.78, depth * 0.42, height * 0.78), mat=housing_mat, bucket="fine")
    # Pivot hinge ears + chrome cross-pin at upper pocket
    a.cylinder((0.0, 0.002, height * 0.26), 0.008, width * 0.72, mat=pin_mat, segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # Contoured compression cam paddle lever (angled slightly outward at bottom for tactile pull)
    a.chamfer_box((0.0, -depth * 0.08, -height * 0.02), (width * 0.60, depth * 0.28, height * 0.56), cut=0.007, mat=paddle_mat, bucket="fine", rot=(0.12, 0.0, 0.0), axis="Y")
    # 3 machined tactile finger grip grooves on paddle lower lip
    for gi in range(3):
        gz = -height * 0.16 - gi * 0.015
        a.box((0.0, -depth * 0.23, gz), (width * 0.48, 0.006, 0.006), mat=housing_mat, bucket="fine")
    # Upper security keyway lock barrel + status pip
    a.cylinder((0.0, -depth * 0.02, height * 0.38), 0.013, 0.014, mat=pin_mat, segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    a.box((0.0, -depth * 0.10, height * 0.38), (0.004, 0.006, 0.014), mat=housing_mat, bucket="fine")
    # 4 corner bezel fasteners
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            a.hex_bolt_raw(
                (sx * width * 0.42, -0.002, sz * height * 0.42),
                rot=(math.pi * 0.5, 0.0, 0.0),
                radius=0.006,
                height=0.005,
                mat=pin_mat,
                washer_mat=housing_mat,
                washer=False,
            )
    a.pop_xform()


# ===========================================================================
# FAMILY 2: MECHANICAL & HYDRAULIC (6)
# ===========================================================================

def add_telescoping_hydraulic_piston(
    builder: Any,
    p0: tuple[float, float, float] = (0.0, 0.0, 0.0),
    p1: tuple[float, float, float] = (0.0, 0.0, 1.10),
    barrel_r: float = 0.044,
    extend_frac: float = 0.45,
    stages: int = 2,
    barrel_mat: str = "gunmetal",
    collar_mat: str = "accent",
    rod_mat: str = "chrome",
    seal_mat: str = "rubber",
    palette: dict[str, str] | None = None,
) -> None:
    """Multi-stage hydraulic actuator piston from `p0` to `p1` with forged clevis yokes, gland nut, wiper seal & bleed nipple."""
    a = ensure_adapter(builder, palette)
    mat4, total_l = _segment_frame(p0, p1)
    if total_l < 1e-4:
        return
    a.push_xform(mat4)

    clevis_h = min(total_l * 0.14, barrel_r * 2.1)
    work_l = max(0.05, total_l - 2.0 * clevis_h)
    barrel_l = work_l * max(0.32, min(0.74, 1.0 - extend_frac))

    # 1. Forged clevis anchor yokes at base (z=0) and rod end (z=total_l)
    for cz, r_scale in ((0.0, 1.0), (total_l, 0.78)):
        cw = barrel_r * 2.3 * r_scale
        ct = barrel_r * 0.52 * r_scale
        a.cylinder((0.0, 0.0, cz), barrel_r * 0.92 * r_scale, cw * 1.15, mat=rod_mat, segs=16, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for sx in (-1.0, 1.0):
            a.box((sx * (cw * 0.44), 0.0, cz), (ct, barrel_r * 1.75 * r_scale, barrel_r * 1.75 * r_scale), mat=barrel_mat, bucket="mech")
            a.cylinder((sx * (cw * 0.56), 0.0, cz), barrel_r * 0.55 * r_scale, 0.012, mat="dark", segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))

    # 2. Main hydraulic cylinder barrel + end bulkhead cap + side manifold ports + brass bleed nipple
    z_bar_start = clevis_h * 0.65
    z_bar_end = z_bar_start + barrel_l
    a.cylinder((0.0, 0.0, z_bar_start), barrel_r * 1.16, barrel_r * 0.65, mat=barrel_mat, segs=20, bucket="mech")
    a.cylinder((0.0, 0.0, (z_bar_start + z_bar_end) * 0.5), barrel_r, barrel_l, mat=barrel_mat, segs=22, bucket="smooth")
    # Twin side hydraulic supply port bosses + brass hex bleed nipple
    for pz in (z_bar_start + barrel_r * 1.2, z_bar_end - barrel_r * 1.4):
        a.box((barrel_r * 0.95, 0.0, pz), (barrel_r * 0.72, barrel_r * 0.72, barrel_r * 0.85), mat="frame", bucket="fine")
        a.cylinder((barrel_r * 1.38, 0.0, pz), barrel_r * 0.28, barrel_r * 0.55, mat="brass", segs=6, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    # Bleed nipple on opposite side of gland cap
    a.cylinder((-barrel_r * 1.18, 0.0, z_bar_end - barrel_r * 0.5), barrel_r * 0.18, barrel_r * 0.42, mat="brass", segs=6, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    a.sphere((-barrel_r * 1.40, 0.0, z_bar_end - barrel_r * 0.5), barrel_r * 0.15, mat=seal_mat, u_segs=8, v_segs=6, bucket="smooth")

    # 3. Machined bolted gland collar + black rubber wiper seal ring
    a.cylinder((0.0, 0.0, z_bar_end), barrel_r * 1.22, barrel_r * 0.85, mat=collar_mat, segs=18, bucket="mech")
    a.ring((0.0, 0.0, z_bar_end + barrel_r * 0.46), barrel_r * 0.92, barrel_r * 0.58, barrel_r * 0.28, mat=seal_mat, segs=20, bucket="smooth")

    # 4. Telescoping chrome stage(s)
    rem_l = max(0.02, (total_l - clevis_h * 0.65) - z_bar_end)
    stages = max(1, min(3, int(stages)))
    cur_z = z_bar_end
    cur_r = barrel_r * 0.64
    for si in range(stages):
        seg_l = rem_l / stages
        a.cylinder((0.0, 0.0, cur_z + seg_l * 0.5), cur_r, seg_l + barrel_r * 0.25, mat=rod_mat, segs=18, bucket="smooth")
        if si < stages - 1:
            # Stage step collar + rubber wiper seal
            a.cylinder((0.0, 0.0, cur_z + seg_l), cur_r * 1.18, barrel_r * 0.36, mat=collar_mat, segs=16, bucket="fine")
            a.ring((0.0, 0.0, cur_z + seg_l + barrel_r * 0.20), cur_r * 1.02, cur_r * 0.72, barrel_r * 0.18, mat=seal_mat, segs=18, bucket="smooth")
        cur_z += seg_l
        cur_r *= 0.74
    a.pop_xform()


def add_braided_hose_loom(
    builder: Any,
    p0: tuple[float, float, float] = (0.0, 0.0, 0.0),
    p1: tuple[float, float, float] = (0.18, -0.06, 0.28),
    p2: tuple[float, float, float] = (0.42, -0.06, 0.24),
    p3: tuple[float, float, float] = (0.60, 0.0, 0.0),
    radius: float = 0.020,
    strands: int = 2,
    segs: int = 22,
    ring_segs: int = 12,
    n_clamps: int = 3,
    hose_mat: str = "rubber",
    braid_mat: str = "gunmetal",
    clamp_mat: str = "chrome",
    accent_mat: str = "brass",
    palette: dict[str, str] | None = None,
) -> None:
    """Multi-strand swept cubic Bezier hydraulic/power hose loom with AN hex end-fittings & bolted P-clamps."""
    a = ensure_adapter(builder, palette)
    v0, v1, v2, v3 = Vector(p0), Vector(p1), Vector(p2), Vector(p3)
    center_pts = [_cubic_bezier_pt(v0, v1, v2, v3, i / max(4, segs)) for i in range(max(4, segs) + 1)]
    chord = (v3 - v0)
    side_ref = Vector((0.0, 1.0, 0.0)) if abs(chord.normalized().y) < 0.85 else Vector((0.0, 0.0, 1.0))
    offset_dir = chord.cross(side_ref).normalized()
    if offset_dir.length < 1e-4:
        offset_dir = Vector((0.0, 1.0, 0.0))

    strands = max(1, min(4, int(strands)))
    spacing = radius * 2.35
    for si in range(strands):
        off = offset_dir * ((si - (strands - 1) * 0.5) * spacing)
        s_pts = [p + off for p in center_pts]
        s_mat = hose_mat if si % 2 == 0 else braid_mat
        a.sweep(s_pts, radius=radius, ring_segs=ring_segs, mat=s_mat, bucket="smooth")
        # Hex AN end-fittings + crimp ferrules at both ends
        for end_i, nxt_i in ((0, 1), (len(s_pts) - 1, len(s_pts) - 2)):
            pe = s_pts[end_i]
            pn = s_pts[nxt_i]
            m_end, _ = _segment_frame(_vec_tuple(pe), _vec_tuple(pn))
            a.push_xform(m_end)
            a.cylinder((0.0, 0.0, radius * 0.7), radius * 1.48, radius * 1.6, mat=accent_mat, segs=6, bucket="fine")
            a.cylinder((0.0, 0.0, radius * 1.9), radius * 1.32, radius * 1.2, mat=clamp_mat, segs=12, bucket="fine")
            a.pop_xform()

    # Mid-span bolted multi-hose P-clamp retainer bars
    for ci in range(max(0, n_clamps)):
        idx = int(round((ci + 1) * (len(center_pts) - 1) / (n_clamps + 1)))
        i0, i1 = max(0, idx - 1), min(len(center_pts) - 1, idx + 1)
        m_cl, _ = _segment_frame(_vec_tuple(center_pts[i0]), _vec_tuple(center_pts[i1]))
        a.push_xform(m_cl)
        span_w = max(radius * 2.8, (strands - 1) * spacing + radius * 3.0)
        a.chamfer_box((0.0, 0.0, 0.0), (span_w, radius * 2.55, radius * 1.6), cut=radius * 0.25, mat=braid_mat, bucket="fine")
        for sx in (-1.0, 1.0):
            a.hex_bolt_raw((sx * (span_w * 0.44), radius * 1.28, 0.0), rot=(-math.pi * 0.5, 0.0, 0.0), radius=radius * 0.36, height=radius * 0.32, mat=clamp_mat, washer_mat="dark", washer=False)
        a.pop_xform()


def add_flanged_pipe_elbow_manifold(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    pipe_r: float = 0.058,
    bend_r: float = 0.18,
    angle_deg: float = 90.0,
    bolt_count: int = 8,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    pipe_mat: str = "frame",
    flange_mat: str = "gunmetal",
    gasket_mat: str = "dark",
    bolt_mat: str = "chrome",
    palette: dict[str, str] | None = None,
) -> None:
    """Machined swept pipe elbow with bolted twin flanges, rubber gaskets & pressure-tap boss."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    ang_rad = math.radians(max(15.0, min(180.0, angle_deg)))
    n_arc = 14
    # Center of curvature at (bend_r, 0, 0); elbow sweeps in XZ from (0,0,0) upward/rightward
    pts = [
        Vector((bend_r * (1.0 - math.cos(ang_rad * i / n_arc)), 0.0, bend_r * math.sin(ang_rad * i / n_arc)))
        for i in range(n_arc + 1)
    ]
    a.sweep(pts, radius=pipe_r, ring_segs=18, mat=pipe_mat, bucket="smooth")

    def _pipe_flange(pos: tuple[float, float, float], frot: tuple[float, float, float]) -> None:
        a.push_tr(pos, frot)
        fr = pipe_r * 1.54
        ft = max(0.018, pipe_r * 0.28)
        a.cylinder((0.0, 0.0, -ft * 0.55), fr, ft, mat=flange_mat, segs=22, bucket="mech")
        a.cylinder((0.0, 0.0, +ft * 0.55), fr, ft, mat=flange_mat, segs=22, bucket="mech")
        a.cylinder((0.0, 0.0, 0.0), fr * 0.94, ft * 0.34, mat=gasket_mat, segs=22, bucket="fine")
        br = max(0.008, pipe_r * 0.13)
        ring_r = pipe_r * 1.28
        for bi in range(max(4, bolt_count)):
            ba = 2.0 * math.pi * bi / max(4, bolt_count)
            a.cylinder((math.cos(ba) * ring_r, math.sin(ba) * ring_r, 0.0), br, ft * 2.55, mat=bolt_mat, segs=6, bucket="fine")
        a.pop_xform()

    # Start flange at (0, 0, 0) normal +Z
    _pipe_flange((0.0, 0.0, 0.0), (0.0, 0.0, 0.0))
    # End flange at pts[-1] tilted by ang_rad around Y
    _pipe_flange(_vec_tuple(pts[-1]), (0.0, ang_rad, 0.0))

    # Mid-elbow pressure-tap boss + brass hex test plug on outer radius
    mid_ang = ang_rad * 0.5
    mx = bend_r * (1.0 - math.cos(mid_ang)) - math.cos(mid_ang) * (pipe_r * 0.92)
    mz = bend_r * math.sin(mid_ang) + math.sin(mid_ang) * (pipe_r * 0.92)
    a.push_tr((mx, 0.0, mz), (0.0, mid_ang - math.pi * 0.5, 0.0))
    a.cylinder((0.0, 0.0, pipe_r * 0.25), pipe_r * 0.36, pipe_r * 0.55, mat=flange_mat, segs=12, bucket="fine")
    a.cylinder((0.0, 0.0, pipe_r * 0.62), pipe_r * 0.24, pipe_r * 0.28, mat="brass", segs=6, bucket="fine")
    a.pop_xform()
    a.pop_xform()


def add_rotary_handwheel_valve(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    radius: float = 0.14,
    spokes: int = 5,
    stem_h: float = 0.16,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    wheel_mat: str = "accent_red",
    body_mat: str = "gunmetal",
    stem_mat: str = "chrome",
    nut_mat: str = "brass",
    palette: dict[str, str] | None = None,
) -> None:
    """Industrial shutoff handwheel valve with cast bonnet, brass packing gland, rising stem & spoked torus wheel (+Z)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # Cast valve bonnet flange + hex brass packing nut + chrome rising stem
    a.cylinder((0.0, 0.0, stem_h * 0.14), radius * 0.42, stem_h * 0.28, mat=body_mat, segs=16, bucket="mech")
    a.cylinder((0.0, 0.0, stem_h * 0.36), radius * 0.26, stem_h * 0.20, mat=nut_mat, segs=6, bucket="fine")
    a.cylinder((0.0, 0.0, stem_h * 0.68), radius * 0.12, stem_h * 0.64, mat=stem_mat, segs=14, bucket="smooth")
    # Handwheel hub + lock nut + torus rim + radial spokes + tactile grip beads
    wz = stem_h
    a.cylinder((0.0, 0.0, wz), radius * 0.24, max(0.022, radius * 0.22), mat=body_mat, segs=16, bucket="mech")
    a.cylinder((0.0, 0.0, wz + radius * 0.14), radius * 0.13, 0.014, mat=nut_mat, segs=6, bucket="fine")
    rim_r = max(0.011, radius * 0.12)
    a.torus((0.0, 0.0, wz), radius, rim_r, mat=wheel_mat, major_segs=28, minor_segs=12, bucket="smooth")
    spokes = max(3, int(spokes))
    for i in range(spokes):
        ang = 2.0 * math.pi * i / spokes
        ca, sa = math.cos(ang), math.sin(ang)
        a.tube((ca * radius * 0.18, sa * radius * 0.18, wz), (ca * radius * 0.96, sa * radius * 0.96, wz), max(0.008, radius * 0.072), mat=wheel_mat, segs=10, bucket="smooth")
        a.sphere((ca * radius, sa * radius, wz), rim_r * 1.18, mat="dark", u_segs=10, v_segs=8, bucket="smooth")
    a.pop_xform()


def add_cooling_fin_heatsink_block(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 0.44,
    depth: float = 0.14,
    height: float = 0.28,
    fin_count: int = 16,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    fin_mat: str = "gunmetal",
    base_mat: str = "dark",
    pipe_mat: str = "copper",
    clamp_mat: str = "chrome",
    palette: dict[str, str] | None = None,
) -> None:
    """Stacked aerospace radiator/heatsink fin matrix with spreader baseplate, copper heat-pipes & bolted shrouds."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # Machined thermal spreader backing plate (+Y side)
    bt = max(0.016, depth * 0.16)
    a.chamfer_box((0.0, depth * 0.5 - bt * 0.5, 0.0), (width + 0.024, bt, height + 0.024), cut=0.010, mat=base_mat, bucket="mech", axis="Y")
    # Densely stacked radiator fins along X
    fin_count = max(4, int(fin_count))
    step = width / fin_count
    fin_t = max(0.004, min(0.012, step * 0.34))
    fin_d = depth - bt
    for i in range(fin_count):
        lx = -width * 0.5 + (i + 0.5) * step
        a.box((lx, -bt * 0.5, 0.0), (fin_t, fin_d, height), mat=fin_mat, bucket="fine")
    # Top & bottom machined retaining shroud rails
    for sz in (-1.0, 1.0):
        a.chamfer_box((0.0, -bt * 0.5, sz * (height * 0.5 + 0.009)), (width + 0.016, fin_d * 0.78, 0.018), cut=0.004, mat="frame", bucket="fine")
    # Twin transverse copper heat-pipes piercing the entire fin array + chrome end collars
    pipe_r = max(0.009, min(0.020, fin_d * 0.16))
    for sz in (-0.28, 0.28):
        a.cylinder((0.0, -bt * 0.45, sz * height), pipe_r, width + 0.048, mat=pipe_mat, segs=14, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
        for sx in (-1.0, 1.0):
            a.cylinder((sx * (width * 0.5 + 0.014), -bt * 0.45, sz * height), pipe_r * 1.28, 0.014, mat=clamp_mat, segs=12, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
    # 4 corner mounting fasteners on spreader plate
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            a.hex_bolt_raw((sx * (width * 0.5 + 0.002), depth * 0.5 - bt - 0.002, sz * (height * 0.5 + 0.002)), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.007, height=0.007, mat=clamp_mat, washer_mat=base_mat, washer=False)
    a.pop_xform()


def add_angled_louver_vent_grille(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 0.56,
    height: float = 0.34,
    depth: float = 0.075,
    blade_count: int = 8,
    angle_deg: float = 30.0,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    frame_mat: str = "gunmetal",
    blade_mat: str = "frame",
    plenum_mat: str = "dark",
    bolt_mat: str = "chrome",
    palette: dict[str, str] | None = None,
) -> None:
    """Recessed aerodynamic HVAC intake louver vent with plenum shadow box, bezel frame, mullion & angled blades (-Y)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    fw = max(0.024, min(0.042, min(width, height) * 0.09))
    # Deep dark plenum shadow backing
    a.box((0.0, depth * 0.38, 0.0), (width - fw * 1.4, depth * 0.24, height - fw * 1.4), mat=plenum_mat, bucket="fine")
    # 4-piece chamfered perimeter outer frame
    for sz in (-1.0, 1.0):
        a.chamfer_box((0.0, 0.0, sz * (height - fw) * 0.5), (width, depth, fw), cut=0.007, mat=frame_mat, bucket="mech")
    for sx in (-1.0, 1.0):
        a.chamfer_box((sx * (width - fw) * 0.5, 0.0, 0.0), (fw, depth, height - fw * 1.9), cut=0.007, mat=frame_mat, bucket="mech")
    # Vertical center stiffener mullion
    a.box((0.0, depth * 0.08, 0.0), (fw * 0.55, depth * 0.72, height - fw * 1.8), mat=frame_mat, bucket="fine")
    # Angled louver slats
    blade_count = max(2, int(blade_count))
    ih = max(0.04, height - fw * 2.0)
    iw = max(0.04, width - fw * 2.0)
    step = ih / blade_count
    blade_t = max(0.007, min(0.016, step * 0.24))
    for i in range(blade_count):
        lz = -ih * 0.5 + (i + 0.5) * step
        a.box((0.0, -depth * 0.04, lz), (iw, depth * 0.76, blade_t), mat=blade_mat, bucket="fine", rot=(math.radians(angle_deg), 0.0, 0.0))
    # Perimeter frame fasteners
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            a.hex_bolt_raw((sx * (width * 0.5 - fw * 0.5), -depth * 0.5, sz * (height * 0.5 - fw * 0.5)), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.006, height=0.006, mat=bolt_mat, washer_mat=plenum_mat, washer=False)
    a.pop_xform()


# ===========================================================================
# FAMILY 3: ELECTRONICS & DIEGETIC UI (6)
# ===========================================================================

def add_recessed_mfd_bezel_screen(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 0.44,
    height: float = 0.30,
    depth: float = 0.075,
    tile: str = "nav_starchart",
    hood_depth: float = 0.055,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bezel_mat: str = "gunmetal",
    recess_mat: str = "dark",
    key_mat: str = "ceramic",
    led_mat: str = "emi_cyan",
    palette: dict[str, str] | None = None,
) -> None:
    """Recessed cockpit/console MFD screen with anti-glare hood, tactile side soft-keys, rotary encoders & LEDs (-Y)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    bw = max(0.030, min(0.048, width * 0.10))
    bh = max(0.028, min(0.044, height * 0.13))
    # Armored chamfered housing shell
    a.chamfer_box((0.0, depth * 0.25, 0.0), (width, depth * 0.75, height), cut=0.014, mat=bezel_mat, bucket="mech", axis="Y")
    # Recessed dark screen cavity + opaque UV-mapped MFD screen quad (ZERO translucent glass!)
    sw, sh = max(0.08, width - bw * 2.2), max(0.06, height - bh * 2.2)
    a.box((0.0, depth * 0.06, 0.0), (sw + 0.012, depth * 0.22, sh + 0.012), mat=recess_mat, bucket="fine")
    a.screen_quad((0.0, -depth * 0.06, 0.0), sw, sh, tile=tile, facing="-Y")
    # Anti-glare angled top & side sun-hood shroud
    if hood_depth > 0.005:
        a.chamfer_box((0.0, -depth * 0.12 - hood_depth * 0.5, height * 0.5 - 0.009), (width * 0.98, hood_depth, 0.016), cut=0.004, mat=bezel_mat, bucket="fine")
        for sx in (-1.0, 1.0):
            pts_yz = [
                (-depth * 0.12, -height * 0.42),
                (-depth * 0.12 - hood_depth * 0.35, -height * 0.42),
                (-depth * 0.12 - hood_depth, height * 0.48),
                (-depth * 0.12, height * 0.48),
            ]
            a.extrude_poly(pts_yz, 0.014, axis="X", center=(sx * (width * 0.5 - 0.007), 0.0, 0.0), mat=bezel_mat, bucket="fine")
    # Flanking tactile soft-key columns (5 keys per side)
    n_keys = 5
    for sx in (-1.0, 1.0):
        kx = sx * (sw * 0.5 + bw * 0.56)
        for ki in range(n_keys):
            kz = (ki - (n_keys - 1) * 0.5) * (sh / max(n_keys, 1)) * 0.86
            a.box((kx, -depth * 0.14, kz), (bw * 0.46, 0.014, max(0.014, sh * 0.095)), mat=key_mat, bucket="fine")
            a.box((kx - sx * bw * 0.14, -depth * 0.19, kz), (0.004, 0.004, 0.008), mat=led_mat if ki % 2 == 0 else "emi_amber", bucket="raw")
    # Bottom bezel rotary brightness/contrast knobs + 3 status LEDs
    for sx in (-0.32, 0.32):
        a.cylinder((sx * width, -depth * 0.18, -height * 0.5 + bh * 0.48), 0.013, 0.018, mat="chrome", segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
        a.cylinder((sx * width, -depth * 0.25, -height * 0.5 + bh * 0.48), 0.010, 0.008, mat=recess_mat, segs=12, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    for li, lm in enumerate((led_mat, "emi_green", "emi_amber")):
        lx = (li - 1) * 0.026
        a.box((lx, -depth * 0.14, -height * 0.5 + bh * 0.48), (0.012, 0.006, 0.007), mat=lm, bucket="raw")
    a.pop_xform()


def add_industrial_toggle_breaker_panel(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 0.36,
    height: float = 0.26,
    depth: float = 0.048,
    cols: int = 5,
    rows: int = 2,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    panel_mat: str = "ceramic",
    frame_mat: str = "gunmetal",
    lever_mat: str = "chrome",
    guard_mat: str = "accent_red",
    led_mat: str = "emi_green",
    palette: dict[str, str] | None = None,
) -> None:
    """Guarded aerospace toggle/circuit-breaker switch bank with hex bushings, bat levers, guards & status LEDs (-Y)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # Chamfered outer aluminum collar + recessed matte ceramic faceplate
    a.chamfer_box((0.0, depth * 0.25, 0.0), (width, depth * 0.50, height), cut=0.012, mat=frame_mat, bucket="mech", axis="Y")
    a.box((0.0, 0.002, 0.0), (width - 0.030, depth * 0.22, height - 0.030), mat=panel_mat, bucket="fine")
    cols = max(1, int(cols))
    rows = max(1, int(rows))
    px = (width - 0.075) / max(1, cols)
    pz = (height - 0.068) / max(1, rows)
    led_cycle = (led_mat, "emi_cyan", led_mat, "emi_amber", "emi_red")
    for r in range(rows):
        for c in range(cols):
            lx = (c - (cols - 1) * 0.5) * px
            lz = (r - (rows - 1) * 0.5) * pz
            # Threaded hex bushing collar
            a.cylinder((lx, -0.006, lz), 0.0085, 0.010, mat=lever_mat, segs=6, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
            # Canted chrome toggle bat lever
            tilt = 0.011 if (c + r) % 3 != 0 else -0.010
            a.tube((lx, -0.008, lz), (lx, -0.032, lz + tilt), 0.0036, mat=lever_mat, segs=8, bucket="smooth")
            a.sphere((lx, -0.033, lz + tilt), 0.0048, mat=lever_mat, u_segs=8, v_segs=6, bucket="smooth")
            # Twin protective flip-guards on alternating & end critical switches
            if (c + r) % 2 == 0 or c == cols - 1:
                gm = guard_mat if c == cols - 1 else frame_mat
                for sx in (-0.013, 0.013):
                    a.box((lx + sx, -0.016, lz), (0.0032, 0.022, 0.030), mat=gm, bucket="fine")
            # Status indicator LED bezel above switch
            lm = led_cycle[(c + r * 2) % len(led_cycle)]
            a.box((lx, -0.006, lz + pz * 0.34), (0.012, 0.005, 0.006), mat=lm, bucket="raw")
    # 4 corner security screws
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            a.hex_bolt_raw((sx * (width * 0.5 - 0.014), -0.002, sz * (height * 0.5 - 0.014)), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.0055, height=0.005, mat=lever_mat, washer_mat="dark", washer=False)
    a.pop_xform()


def add_holo_projector_emitter_lens(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    radius: float = 0.14,
    height: float = 0.095,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    housing_mat: str = "gunmetal",
    baffle_mat: str = "dark",
    ring_mat: str = "chrome",
    emitter_mat: str = "emi_cyan",
    palette: dict[str, str] | None = None,
) -> None:
    """Machined holographic emitter lens turret (+Z projection) using 100% opaque Nanite-native optics & baffles."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # 1. Stepped lathe-machined outer turret body
    prof = [
        (radius * 1.06, 0.0),
        (radius * 1.06, height * 0.30),
        (radius * 0.96, height * 0.45),
        (radius * 0.92, height * 0.88),
        (radius * 0.80, height),
        (radius * 0.66, height),
        (radius * 0.60, height * 0.56),
    ]
    a.lathe(prof, segs=28, mat=housing_mat, bucket="smooth", closed=False)
    # 2. Concentric matte optical aperture baffles + chrome parabolic collector collar
    a.ring((0.0, 0.0, height * 0.92), radius * 0.78, radius * 0.58, height * 0.22, mat=ring_mat, segs=28, bucket="smooth")
    a.ring((0.0, 0.0, height * 0.72), radius * 0.62, radius * 0.44, height * 0.16, mat=baffle_mat, segs=24, bucket="fine")
    # 3. Multi-tiered opaque emissive emitter core (ZERO translucent glass!)
    a.cylinder((0.0, 0.0, height * 0.58), radius * 0.45, height * 0.14, mat=emitter_mat, segs=24, bucket="raw")
    a.ring((0.0, 0.0, height * 0.68), radius * 0.42, radius * 0.30, height * 0.08, mat=ring_mat, segs=24, bucket="fine")
    a.cylinder((0.0, 0.0, height * 0.68), radius * 0.26, height * 0.10, mat=emitter_mat, segs=20, bucket="raw", r_top=radius * 0.14)
    # 4. 6 radial cooling fins + calibration alignment vernier lugs
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        ca, sa = math.cos(ang), math.sin(ang)
        a.box((ca * radius * 0.98, sa * radius * 0.98, height * 0.60), (radius * 0.22, 0.014, height * 0.56), mat=baffle_mat, bucket="fine", rot=(0.0, 0.0, ang))
        a.hex_bolt_raw((ca * radius * 0.90, sa * radius * 0.90, height * 0.98), radius=max(0.005, radius * 0.045), height=0.006, mat=ring_mat, washer_mat=baffle_mat, washer=False)
    a.pop_xform()


def add_cable_gland_junction_box(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 0.28,
    height: float = 0.22,
    depth: float = 0.11,
    glands_bottom: int = 3,
    glands_side: int = 1,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    box_mat: str = "frame",
    lid_mat: str = "gunmetal",
    gasket_mat: str = "rubber",
    gland_mat: str = "chrome",
    led_mat: str = "emi_amber",
    palette: dict[str, str] | None = None,
) -> None:
    """Cast NEMA industrial electrical junction box with rubber lid gasket, mounting ears & hex cable glands (-Y face)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # Cast main body + perimeter rubber O-ring gasket + chamfered bolted lid
    a.chamfer_box((0.0, depth * 0.08, 0.0), (width, depth * 0.78, height), cut=0.014, mat=box_mat, bucket="mech", axis="Y")
    a.box((0.0, -depth * 0.34, 0.0), (width * 0.96, 0.010, height * 0.96), mat=gasket_mat, bucket="fine")
    a.chamfer_box((0.0, -depth * 0.44, 0.0), (width * 0.94, depth * 0.18, height * 0.94), cut=0.012, mat=lid_mat, bucket="mech", axis="Y")
    # 4 wall-mounting flange ears on rear (+Y) corners
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            a.chamfer_box((sx * (width * 0.5 + 0.014), depth * 0.42, sz * (height * 0.34)), (0.036, 0.014, 0.036), cut=0.005, mat=lid_mat, bucket="fine", axis="Y")
            a.hex_bolt_raw((sx * (width * 0.41), -depth * 0.53, sz * (height * 0.40)), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.007, height=0.007, mat=gland_mat, washer_mat=gasket_mat)
    # Lid status LED + warning nameplate bar
    a.box((width * 0.28, -depth * 0.54, height * 0.28), (0.014, 0.006, 0.014), mat=led_mat, bucket="raw")
    a.box((-width * 0.08, -depth * 0.54, height * 0.28), (width * 0.44, 0.006, 0.024), mat="hazard", bucket="fine")
    # Hexagonal compression cable glands exiting bottom (-Z) and right side (+X)
    glands_bottom = max(0, int(glands_bottom))
    for gi in range(glands_bottom):
        gx = (gi - (glands_bottom - 1) * 0.5) * min(0.068, (width * 0.72) / max(1, glands_bottom))
        a.cylinder((gx, 0.0, -height * 0.5 - 0.012), 0.016, 0.024, mat=gland_mat, segs=6, bucket="fine")
        a.cylinder((gx, 0.0, -height * 0.5 - 0.034), 0.012, 0.024, mat=gasket_mat, segs=12, bucket="smooth", r_top=0.008)
    glands_side = max(0, int(glands_side))
    for si in range(glands_side):
        gz = (si - (glands_side - 1) * 0.5) * min(0.064, (height * 0.60) / max(1, glands_side))
        a.cylinder((width * 0.5 + 0.012, 0.0, gz), 0.015, 0.024, mat=gland_mat, segs=6, bucket="fine", rot=(0.0, math.pi * 0.5, 0.0))
        a.cylinder((width * 0.5 + 0.032, 0.0, gz), 0.011, 0.022, mat=gasket_mat, segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    a.pop_xform()


def add_fresnel_strobe_beacon(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    radius: float = 0.11,
    height: float = 0.26,
    guard_posts: int = 4,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    base_mat: str = "gunmetal",
    cage_mat: str = "dark",
    reflector_mat: str = "chrome",
    emitter_mat: str = "emi_amber",
    palette: dict[str, str] | None = None,
) -> None:
    """Armored 360-deg Fresnel warning strobe beacon (base at Z=0, extends +Z) — 100% opaque Nanite-safe."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    base_h = height * 0.20
    lens_h = height * 0.58
    cap_z0 = base_h + lens_h
    # 1. Grounded base gasket + bolted circular pedestal flange
    a.cylinder((0.0, 0.0, base_h * 0.18), radius * 1.12, base_h * 0.36, mat=cage_mat, segs=24, bucket="smooth")
    a.cylinder((0.0, 0.0, base_h * 0.62), radius * 1.04, base_h * 0.68, mat=base_mat, segs=24, bucket="smooth", r_top=radius * 0.94)
    # 2. High-intensity emissive core + 6 chrome vertical parabolic reflector ribs + 5 opaque Fresnel prism rings
    lens_mid = base_h + lens_h * 0.5
    a.cylinder((0.0, 0.0, lens_mid), radius * 0.56, lens_h * 0.96, mat=emitter_mat, segs=24, bucket="raw")
    for i in range(6):
        ang = 2.0 * math.pi * i / 6.0
        a.box((math.cos(ang) * radius * 0.62, math.sin(ang) * radius * 0.62, lens_mid), (radius * 0.14, 0.005, lens_h * 0.90), mat=reflector_mat, bucket="fine", rot=(0.0, 0.0, ang))
    # Concentric faceted Fresnel optical rings (opaque emissive + chrome optical retainers, ZERO translucent glass!)
    for fi in range(5):
        fz = base_h + lens_h * (0.14 + fi * 0.18)
        a.ring((0.0, 0.0, fz), radius * 0.78, radius * 0.68, lens_h * 0.09, mat=emitter_mat, segs=24, bucket="raw")
    # 3. Armored guard cage: lower/mid/upper rings + angled posts + bolts
    a.ring((0.0, 0.0, base_h + 0.008), radius * 1.06, radius * 0.88, 0.018, mat=base_mat, segs=24, bucket="smooth")
    a.ring((0.0, 0.0, lens_mid), radius * 1.02, radius * 0.90, 0.012, mat=cage_mat, segs=24, bucket="smooth")
    a.ring((0.0, 0.0, cap_z0 - 0.006), radius * 1.00, radius * 0.84, 0.018, mat=base_mat, segs=24, bucket="smooth")
    guard_posts = max(3, int(guard_posts))
    for i in range(guard_posts):
        ang = 2.0 * math.pi * i / guard_posts + math.pi * 0.25
        ca, sa = math.cos(ang), math.sin(ang)
        a.beam((ca * radius * 0.98, sa * radius * 0.98, base_h), (ca * radius * 0.92, sa * radius * 0.92, cap_z0 + 0.008), max(0.012, radius * 0.16), max(0.014, radius * 0.18), mat=base_mat, bucket="mech")
        a.hex_bolt_raw((ca * radius * 1.00, sa * radius * 1.00, lens_mid), rot=(0.0, math.pi * 0.5, ang), radius=max(0.005, radius * 0.06), height=0.006, mat=reflector_mat, washer_mat=cage_mat, washer=False)
    # 4. Lathe-turned domed armored crown cap + center bolt
    cap_h = height - cap_z0
    crown_prof = [
        (radius * 0.96, cap_z0),
        (radius * 0.96, cap_z0 + cap_h * 0.26),
        (radius * 0.80, cap_z0 + cap_h * 0.64),
        (radius * 0.44, cap_z0 + cap_h * 0.92),
        (radius * 0.22, cap_z0 + cap_h * 0.94),
    ]
    a.lathe(crown_prof, segs=24, mat=base_mat, bucket="smooth", closed=False)
    a.hex_bolt_raw((0.0, 0.0, cap_z0 + cap_h * 0.92), radius=max(0.009, radius * 0.12), height=max(0.007, cap_h * 0.18), mat=reflector_mat, washer_mat=cage_mat)
    a.pop_xform()


def add_keypad_access_terminal(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 0.18,
    height: float = 0.28,
    depth: float = 0.055,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    housing_mat: str = "gunmetal",
    recess_mat: str = "dark",
    key_mat: str = "ceramic",
    scan_mat: str = "emi_cyan",
    status_mat: str = "emi_green",
    palette: dict[str, str] | None = None,
) -> None:
    """Weather-hooded security door keypad & RFID access terminal with 3x4 tactile buttons & scanner strip (-Y)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # Sloped armored outer shell + top rain/glare brow hood
    a.chamfer_box((0.0, depth * 0.15, 0.0), (width, depth * 0.70, height), cut=0.014, mat=housing_mat, bucket="mech", axis="Y")
    a.chamfer_box((0.0, -depth * 0.36, height * 0.47), (width * 0.96, depth * 0.45, 0.016), cut=0.005, mat=housing_mat, bucket="fine")
    # Recessed dark faceplate well
    a.box((0.0, -depth * 0.16, -height * 0.02), (width * 0.78, depth * 0.18, height * 0.78), mat=recess_mat, bucket="fine")
    # Upper biometric/RFID glowing scanner strip + status LED trio
    a.box((0.0, -depth * 0.24, height * 0.27), (width * 0.62, 0.008, height * 0.11), mat=scan_mat, bucket="raw")
    for li, lm in enumerate((status_mat, "emi_amber", "emi_red")):
        a.box(((li - 1) * 0.022, -depth * 0.25, height * 0.16), (0.011, 0.006, 0.007), mat=lm, bucket="raw")
    # 3x4 raised beveled numeric tactile keypad matrix
    kw = (width * 0.64) / 3.0
    kh = (height * 0.46) / 4.0
    for r in range(4):
        for c in range(3):
            kx = (c - 1.0) * kw
            kz = height * 0.06 - r * kh
            km = "accent_red" if (r == 3 and c == 0) else ("accent" if (r == 3 and c == 2) else key_mat)
            a.box((kx, -depth * 0.26, kz), (kw * 0.76, 0.012, kh * 0.72), mat=km, bucket="fine")
    # 4 tamper-proof corner security bolts
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            a.hex_bolt_raw((sx * width * 0.42, -depth * 0.20, sz * height * 0.42), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.005, height=0.005, mat="chrome", washer_mat=recess_mat, washer=False)
    a.pop_xform()


# ===========================================================================
# FAMILY 4: FURNITURE & INTERIOR ARCHITECTURE (6)
# ===========================================================================

def add_tufted_bolster_cushion(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 0.68,
    depth: float = 0.56,
    thick: float = 0.11,
    bolster_h: float = 0.028,
    tufts_x: int = 3,
    tufts_y: int = 2,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    cushion_mat: str = "fabric",
    welt_mat: str = "dark",
    button_mat: str = "gunmetal",
    palette: dict[str, str] | None = None,
) -> None:
    """Ergonomic sculpted bolster cushion with piped perimeter welt cord, seam channels & recessed tuft buttons."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # 1. Sculpted contoured upholstery cushion core (ZERO boxy slabs!)
    a.contoured_cushion(
        (0.0, 0.0, 0.0),
        width,
        depth,
        thick,
        bolster_h=bolster_h,
        curve_y=0.016,
        nx=12,
        ny=12,
        mat=cushion_mat,
    )
    # 2. Continuous perimeter piped welt-seam cord around upper cushion contour
    hw, hd = width * 0.47, depth * 0.47
    wz = thick * 0.34
    welt_pts: list[Vector] = []
    n_arc = 28
    for i in range(n_arc + 1):
        ang = 2.0 * math.pi * i / n_arc
        ca, sa = math.cos(ang), math.sin(ang)
        # Superellipse squircle matching contoured_cushion corners
        sx = math.copysign(abs(ca) ** 0.55, ca) * hw
        sy = math.copysign(abs(sa) ** 0.55, sa) * hd
        bz = wz + bolster_h * 0.55 * (sx / max(1e-4, hw)) ** 2
        welt_pts.append(Vector((sx, sy, bz)))
    a.sweep(welt_pts, radius=max(0.005, thick * 0.055), ring_segs=8, mat=welt_mat, bucket="smooth", cap_ends=False)
    # 3. Recessed upholstery tuft buttons + subtle stitch channels
    tufts_x = max(1, int(tufts_x))
    tufts_y = max(1, int(tufts_y))
    for iy in range(tufts_y):
        uy = 0.0 if tufts_y == 1 else (iy / (tufts_y - 1) * 2.0 - 1.0) * 0.52
        for ix in range(tufts_x):
            ux = 0.0 if tufts_x == 1 else (ix / (tufts_x - 1) * 2.0 - 1.0) * 0.56
            tx, ty = ux * width * 0.5, uy * depth * 0.5
            tz = thick * 0.46 + bolster_h * (ux * ux) * 0.65
            a.ring((tx, ty, tz), 0.016, 0.009, 0.008, mat=welt_mat, segs=12, bucket="smooth")
            a.sphere((tx, ty, tz + 0.003), (0.011, 0.011, 0.006), mat=button_mat, u_segs=10, v_segs=6, bucket="smooth")
    a.pop_xform()


def add_bullnose_slat_bench_deck(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    length: float = 2.40,
    depth: float = 0.54,
    thick: float = 0.056,
    slat_count: int = 5,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    slat_mat: str = "wood",
    rail_mat: str = "gunmetal",
    bolt_mat: str = "chrome",
    spacer_mat: str = "dark",
    palette: dict[str, str] | None = None,
) -> None:
    """Multi-slat architectural bench/deck top with profiled bullnose front/rear edges, steel battens & carriage bolts."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    slat_count = max(2, int(slat_count))
    gap = min(0.016, depth * 0.03)
    slat_d = (depth - gap * (slat_count - 1)) / slat_count
    slat_h = thick * 0.62
    ht = slat_h * 0.5
    hd = slat_d * 0.5
    c = min(ht * 0.55, hd * 0.28)
    # 8-point bullnose chamfered slat profile in YZ (extruded along X)
    slat_prof = [
        (-hd + c, -ht), (hd - c, -ht),
        (hd, -ht + c), (hd, ht - c),
        (hd - c, ht), (-hd + c, ht),
        (-hd, ht - c), (-hd, -ht + c),
    ]
    z_slat = thick * 0.5 - ht
    for i in range(slat_count):
        ly = -depth * 0.5 + hd + i * (slat_d + gap)
        a.extrude_poly(slat_prof, length, axis="X", center=(0.0, ly, z_slat), mat=slat_mat, bucket="plate")
    # Transverse recessed steel cross-battens + shadow spacers + stainless carriage bolts
    n_battens = max(2, int(round(length / 0.85)) + 1)
    batten_h = thick * 0.38
    z_bat = -thick * 0.5 + batten_h * 0.5
    for bi in range(n_battens):
        bx = -length * 0.42 + (length * 0.84) * (bi / max(1, n_battens - 1))
        a.chamfer_box((bx, 0.0, z_bat), (0.052, depth * 0.92, batten_h), cut=0.006, mat=rail_mat, bucket="mech")
        a.box((bx, 0.0, z_bat + batten_h * 0.48), (0.056, depth * 0.88, 0.006), mat=spacer_mat, bucket="fine")
        for i in (0, slat_count - 1):
            ly = -depth * 0.5 + hd + i * (slat_d + gap)
            a.sphere((bx, ly, thick * 0.5 + 0.002), (0.009, 0.009, 0.005), mat=bolt_mat, u_segs=10, v_segs=6, bucket="smooth")
    a.pop_xform()


def add_cantilever_desk_leg_frame(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    depth: float = 0.72,
    height: float = 0.74,
    width: float = 0.065,
    foot_len: float = 0.66,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    leg_mat: str = "frame",
    gusset_mat: str = "gunmetal",
    pad_mat: str = "rubber",
    bolt_mat: str = "chrome",
    palette: dict[str, str] | None = None,
) -> None:
    """Cantilevered architectural desk/bench steel C-leg frame resting at local Z=0 with rubber glides & gusset."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    pad_h = 0.016
    runner_h = 0.044
    # 1. Twin floor-contact rubber leveling glide pads (Z=0..pad_h)
    for sy in (-1.0, 1.0):
        a.cylinder((0.0, sy * (foot_len * 0.40), pad_h * 0.5), width * 0.52, pad_h, mat=pad_mat, segs=16, bucket="smooth")
        a.cylinder((0.0, sy * (foot_len * 0.40), pad_h + 0.006), width * 0.24, 0.012, mat=bolt_mat, segs=8, bucket="fine")
    # 2. Tapered low-profile floor runner shoe
    a.chamfer_box((0.0, 0.0, pad_h + runner_h * 0.5), (width, foot_len, runner_h), cut=0.010, mat=leg_mat, bucket="mech")
    # 3. Inclined cantilevered spine column + inner web stiffener
    col_y_bot = foot_len * 0.34
    col_y_top = depth * 0.26
    a.beam((0.0, col_y_bot, pad_h + runner_h * 0.8), (0.0, col_y_top, height - 0.032), width * 0.92, width * 1.18, mat=leg_mat, bucket="mech")
    a.beam((0.0, col_y_bot - 0.055, pad_h + runner_h * 0.8), (0.0, col_y_top - 0.055, height - 0.040), width * 0.36, 0.036, mat=gusset_mat, bucket="fine")
    # 4. Top cantilevered desktop support arm + bolted saddle plate + corner knee gusset
    a.chamfer_box((0.0, 0.0, height - 0.022), (width * 1.15, depth, 0.032), cut=0.008, mat=gusset_mat, bucket="mech")
    a.box((0.0, 0.0, height - 0.004), (width * 1.55, depth * 0.86, 0.008), mat="dark", bucket="fine")
    # Corner knee gusset triangle under rear cantilever elbow
    pts_yz = [
        (col_y_top - 0.02, height - 0.036),
        (col_y_top - 0.24, height - 0.036),
        (col_y_top - 0.02, height - 0.24),
    ]
    a.extrude_poly(pts_yz, width * 0.42, axis="X", center=(0.0, 0.0, 0.0), mat=gusset_mat, bucket="mech")
    # Cable management clip + underside mounting bolts
    a.chamfer_box((0.0, col_y_bot + 0.048, height * 0.45), (width * 0.68, 0.036, 0.064), cut=0.005, mat=pad_mat, bucket="fine")
    for sy in (-0.34, 0.34):
        a.hex_bolt_raw((0.0, sy * depth, height - 0.038), rot=(math.pi, 0.0, 0.0), radius=0.008, height=0.007, mat=bolt_mat, washer_mat="dark")
    a.pop_xform()


def add_recessed_drawer_pull_front(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 0.54,
    height: float = 0.18,
    thick: float = 0.026,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    front_mat: str = "hull",
    recess_mat: str = "dark",
    pull_mat: str = "chrome",
    trim_mat: str = "gunmetal",
    palette: dict[str, str] | None = None,
) -> None:
    """Beveled cabinetry drawer face with shadow reveal frame, recessed finger pocket & machined bar pull (-Y)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # Shadow-gap backing reveal plate
    a.box((0.0, thick * 0.36, 0.0), (width - 0.008, thick * 0.28, height - 0.008), mat=recess_mat, bucket="fine")
    # Primary beveled drawer front panel
    a.chamfer_box((0.0, 0.0, 0.0), (width, thick * 0.78, height), cut=0.008, mat=front_mat, bucket="plate", axis="Y")
    # Upper-center recessed pull dish pocket + anodized metal finger bar
    pw = min(width * 0.58, 0.28)
    ph = min(height * 0.28, 0.046)
    pz = height * 0.20
    a.chamfer_box((0.0, -thick * 0.32, pz), (pw + 0.018, thick * 0.30, ph + 0.014), cut=0.005, mat=trim_mat, bucket="fine", axis="Y")
    a.box((0.0, -thick * 0.38, pz), (pw, thick * 0.22, ph), mat=recess_mat, bucket="fine")
    a.chamfer_box((0.0, -thick * 0.52, pz + ph * 0.36), (pw * 0.94, 0.016, 0.012), cut=0.003, mat=pull_mat, bucket="fine")
    # Index label holder plate on top-left corner
    a.box((-width * 0.36, -thick * 0.42, height * 0.22), (0.068, 0.006, 0.026), mat=trim_mat, bucket="fine")
    a.box((-width * 0.36, -thick * 0.46, height * 0.22), (0.054, 0.004, 0.014), mat="accent", bucket="fine")
    a.pop_xform()


def add_sliding_door_track_and_seal(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    length: float = 2.20,
    track_w: float = 0.16,
    track_h: float = 0.085,
    is_overhead: bool = True,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    track_mat: str = "gunmetal",
    rail_mat: str = "chrome",
    seal_mat: str = "rubber",
    carriage_mat: str = "frame",
    palette: dict[str, str] | None = None,
) -> None:
    """Extruded bulkhead sliding door rail track with twin chrome roller rods, trolley carriages & rubber pressure seals (along X)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    flip = 1.0 if is_overhead else -1.0
    wall_t = max(0.016, track_w * 0.14)
    # 1. C-channel steel track housing (top/bottom spine + twin side skirts)
    a.chamfer_box((0.0, 0.0, flip * (track_h * 0.5 - wall_t * 0.5)), (length, track_w, wall_t), cut=0.005, mat=track_mat, bucket="mech")
    for sy in (-1.0, 1.0):
        a.chamfer_box((0.0, sy * (track_w * 0.5 - wall_t * 0.5), 0.0), (length, wall_t, track_h), cut=0.004, mat=track_mat, bucket="mech")
        # Twin continuous rubber acoustic/airlock brush seals flanking the door slot
        a.box((0.0, sy * (track_w * 0.24), -flip * (track_h * 0.44)), (length * 0.98, 0.014, 0.020), mat=seal_mat, bucket="fine")
        # Precision machined chrome cylindrical guide rails
        a.cylinder((0.0, sy * (track_w * 0.30), flip * (track_h * 0.10)), 0.011, length * 0.96, mat=rail_mat, segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # 2. Twin end bumper stops + roller carriage trolleys
    for sx in (-1.0, 1.0):
        a.chamfer_box((sx * (length * 0.5 - 0.024), 0.0, 0.0), (0.044, track_w * 0.86, track_h * 0.82), cut=0.006, mat="dark", bucket="fine")
        cx = sx * (length * 0.22)
        a.chamfer_box((cx, 0.0, flip * (track_h * 0.04)), (0.14, track_w * 0.56, track_h * 0.46), cut=0.005, mat=carriage_mat, bucket="fine")
        for wx in (-0.045, 0.045):
            a.cylinder((cx + wx, 0.0, flip * (track_h * 0.14)), 0.018, track_w * 0.64, mat=rail_mat, segs=14, bucket="smooth", rot=(math.pi * 0.5, 0.0, 0.0))
    a.pop_xform()


def add_architectural_coping_drip_trim(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    length: float = 3.00,
    width: float = 0.36,
    height: float = 0.11,
    joints: int = 2,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    coping_mat: str = "concrete",
    trim_mat: str = "gunmetal",
    drip_mat: str = "dark",
    cleat_mat: str = "chrome",
    palette: dict[str, str] | None = None,
) -> None:
    """Sloped watershed parapet/planter coping cap with drip-kerf undercut, expansion joint straps & rivets (along X)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    hw = width * 0.5
    hh = height * 0.5
    # Profiled sloped coping cross-section in YZ with drip kerf notch under front/back eaves
    prof_yz = [
        (-hw * 0.82, -hh),
        (hw * 0.82, -hh),
        (hw * 0.82, -hh + height * 0.28),
        (hw, -hh + height * 0.22),
        (hw, hh - height * 0.26),
        (hw * 0.86, hh - height * 0.08),
        (-hw * 0.86, hh),
        (-hw, hh - height * 0.16),
        (-hw, -hh + height * 0.22),
        (-hw * 0.82, -hh + height * 0.28),
    ]
    a.extrude_poly(prof_yz, length, axis="X", center=(0.0, 0.0, 0.0), mat=coping_mat, bucket="heavy")
    # Dark underside metal drip flashing shadow-reveal strips
    for sy in (-1.0, 1.0):
        a.box((0.0, sy * hw * 0.90, -hh + height * 0.16), (length, 0.022, 0.016), mat=drip_mat, bucket="fine")
    # Standing-seam expansion joint cover straps + stainless cleat rivets
    joints = max(0, int(joints))
    for ji in range(joints):
        jx = -length * 0.5 + length * ((ji + 1) / (joints + 1))
        a.chamfer_box((jx, 0.0, height * 0.06), (0.064, width + 0.018, height * 0.92), cut=0.008, mat=trim_mat, bucket="mech")
        for sy in (-1.0, 1.0):
            a.hex_bolt_raw((jx, sy * (hw + 0.009), 0.0), rot=(-sy * math.pi * 0.5, 0.0, 0.0), radius=0.007, height=0.006, mat=cleat_mat, washer_mat=drip_mat, washer=False)
    a.pop_xform()


# ===========================================================================
# FAMILY 5: EXTERIOR, FOUNDATION & TACTICAL (6)
# ===========================================================================

def add_ballistic_reactive_armor_tile(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 0.46,
    height: float = 0.34,
    thick: float = 0.068,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    tile_mat: str = "hull",
    frame_mat: str = "gunmetal",
    backing_mat: str = "dark",
    bolt_mat: str = "chrome",
    stripe_mat: str = "hazard",
    palette: dict[str, str] | None = None,
) -> None:
    """Sloped composite ERA ballistic armor tile with shock gasket, retention cradle, shear bolts & tactical stripe (-Y)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # 1. Shock-isolation rubber/dark backing pad + forged perimeter cradle frame
    a.chamfer_box((0.0, thick * 0.34, 0.0), (width + 0.018, thick * 0.32, height + 0.018), cut=0.018, mat=backing_mat, bucket="mech", axis="Y")
    a.chamfer_box((0.0, thick * 0.14, 0.0), (width + 0.010, thick * 0.44, height + 0.010), cut=0.022, mat=frame_mat, bucket="plate", axis="Y")
    # 2. Compound beveled ceramic-composite reactive armor block (stepped inner boss)
    a.chamfer_box((0.0, -thick * 0.12, 0.0), (width * 0.94, thick * 0.52, height * 0.92), cut=0.028, mat=tile_mat, bucket="plate", axis="Y")
    a.chamfer_box((0.0, -thick * 0.34, 0.0), (width * 0.72, thick * 0.24, height * 0.66), cut=0.018, mat=tile_mat, bucket="mech", axis="Y")
    # 3. Recessed horizontal blast-deflection channel + high-vis tactical accent bar
    a.box((0.0, -thick * 0.44, 0.0), (width * 0.62, 0.010, 0.016), mat=backing_mat, bucket="fine")
    a.box((0.0, -thick * 0.45, -height * 0.24), (width * 0.52, 0.008, 0.022), mat=stripe_mat, bucket="fine")
    # 4. 4 recessed corner shear bolts + upper hoist lug
    for sx in (-1.0, 1.0):
        for sz in (-1.0, 1.0):
            a.hex_bolt_raw(
                (sx * width * 0.39, -thick * 0.38, sz * height * 0.36),
                rot=(math.pi * 0.5, 0.0, 0.0),
                radius=0.011,
                height=0.010,
                mat=bolt_mat,
                washer_mat=backing_mat,
                washer=True,
                countersink=True,
            )
    a.ring((0.0, -thick * 0.02, height * 0.48), 0.024, 0.013, 0.018, mat=frame_mat, segs=14, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    a.pop_xform()


def add_tie_down_d_ring_recess(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    size: float = 0.22,
    depth: float = 0.042,
    ring_r: float = 0.062,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    pan_mat: str = "dark",
    bezel_mat: str = "gunmetal",
    ring_mat: str = "chrome",
    hazard_mat: str = "hazard",
    palette: dict[str, str] | None = None,
) -> None:
    """Flush deck/cargo tie-down pan with chamfered bezel, forged saddle, hinged D-ring & safety bars (+Z face)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    # 1. Flush chamfered deck perimeter bezel + recessed dark pan dish
    a.chamfer_box((0.0, 0.0, -depth * 0.32), (size, size, depth * 0.64), cut=0.022, mat=bezel_mat, bucket="mech")
    a.chamfer_box((0.0, 0.0, -depth * 0.22), (size * 0.76, size * 0.76, depth * 0.56), cut=0.016, mat=pan_mat, bucket="fine")
    # 2. Forged saddle anchor strap + hinged steel D-ring loop
    a.chamfer_box((0.0, -size * 0.14, -depth * 0.08), (ring_r * 1.45, 0.032, 0.026), cut=0.005, mat=bezel_mat, bucket="fine")
    a.cylinder((0.0, -size * 0.14, -depth * 0.06), 0.010, ring_r * 1.75, mat=ring_mat, segs=12, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # D-ring arc swept cleanly from left pin -> curved top -> right pin
    d_pts = [Vector((-ring_r * 0.85, -size * 0.14, -depth * 0.06))]
    for i in range(13):
        ang = math.pi - math.pi * (i / 12.0)
        d_pts.append(Vector((math.cos(ang) * ring_r * 0.85, -size * 0.14 + math.sin(ang) * ring_r * 1.15, -depth * 0.02 + math.sin(ang) * 0.018)))
    d_pts.append(Vector((ring_r * 0.85, -size * 0.14, -depth * 0.06)))
    a.sweep(d_pts, radius=max(0.008, ring_r * 0.15), ring_segs=10, mat=ring_mat, bucket="smooth")
    # 3. High-vis corner hazard accent strips + 4 countersunk corner deck bolts
    for sy in (-1.0, 1.0):
        a.box((0.0, sy * (size * 0.44), 0.002), (size * 0.44, 0.012, 0.004), mat=hazard_mat, bucket="fine")
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            a.hex_bolt_raw((sx * size * 0.39, sy * size * 0.39, 0.0), radius=0.008, height=0.006, mat=ring_mat, washer_mat=pan_mat, washer=False)
    a.pop_xform()


def add_corrugated_ribbed_sheet_panel(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    width: float = 1.80,
    height: float = 1.20,
    depth: float = 0.055,
    ribs: int = 9,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    sheet_mat: str = "hull",
    frame_mat: str = "gunmetal",
    rivet_mat: str = "chrome",
    palette: dict[str, str] | None = None,
) -> None:
    """True 3D trapezoidal corrugated industrial cladding sheet with Z-channel framing, purlin & seam rivets (-Y)."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    ribs = max(3, int(ribs))
    pitch = width / ribs
    t = max(0.008, depth * 0.18)
    hy = depth * 0.5
    # Build continuous 3D corrugated sheet profile in XY (extruded along Z)
    prof_xy: list[tuple[float, float]] = []
    for i in range(ribs):
        x0 = -width * 0.5 + i * pitch
        prof_xy.extend(
            [
                (x0, hy),
                (x0 + pitch * 0.20, hy),
                (x0 + pitch * 0.34, -hy),
                (x0 + pitch * 0.66, -hy),
                (x0 + pitch * 0.80, hy),
            ]
        )
    prof_xy.append((width * 0.5, hy))
    # Return bottom thickness contour in reverse so polygon is closed & watertight
    back = [(x, y + t) for x, y in reversed(prof_xy)]
    a.extrude_poly(prof_xy + back, height - 0.04, axis="Z", center=(0.0, 0.0, 0.0), mat=sheet_mat, bucket="plate")
    # Top, bottom & mid-height horizontal steel stiffening Z-channels
    for sz in (-0.5, 0.0, 0.5):
        ch_h = 0.048 if sz != 0.0 else 0.036
        a.chamfer_box((0.0, 0.0, sz * (height - ch_h)), (width + 0.02, depth * 1.25, ch_h), cut=0.006, mat=frame_mat, bucket="mech")
    # Vertical perimeter edge trim bars
    for sx in (-1.0, 1.0):
        a.chamfer_box((sx * (width * 0.5 + 0.012), 0.0, 0.0), (0.034, depth * 1.25, height), cut=0.006, mat=frame_mat, bucket="mech")
    # Seam rivets along top & bottom flanges
    for i in range(ribs):
        rx = -width * 0.5 + (i + 0.5) * pitch
        for sz in (-1.0, 1.0):
            a.hex_bolt_raw((rx, -depth * 0.64, sz * (height * 0.5 - 0.024)), rot=(math.pi * 0.5, 0.0, 0.0), radius=0.007, height=0.006, mat=rivet_mat, washer_mat="dark", washer=False)
    a.pop_xform()


def add_grated_trench_frame(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    length: float = 2.00,
    width: float = 0.46,
    depth: float = 0.075,
    bar_pitch: float = 0.065,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    frame_mat: str = "gunmetal",
    grate_mat: str = "grate",
    trough_mat: str = "dark",
    bolt_mat: str = "chrome",
    palette: dict[str, str] | None = None,
) -> None:
    """Open-bar 3D floor conduit/drainage trench with L-angle curb frame, dark catch-trough, grating bars & lock bolts."""
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    curb_w = max(0.032, width * 0.09)
    # 1. Recessed dark sub-trough basin
    a.box((0.0, 0.0, -depth * 0.36), (length - curb_w, width - curb_w, depth * 0.24), mat=trough_mat, bucket="fine")
    # 2. Heavy L-angle perimeter curb frame rails
    for sy in (-1.0, 1.0):
        a.chamfer_box((0.0, sy * (width - curb_w) * 0.5, 0.0), (length, curb_w, depth), cut=0.006, mat=frame_mat, bucket="mech")
    for sx in (-1.0, 1.0):
        a.chamfer_box((sx * (length - curb_w) * 0.5, 0.0, 0.0), (curb_w, width - curb_w * 1.9, depth), cut=0.006, mat=frame_mat, bucket="mech")
    # 3. True 3D open-bar transverse load-bearing bars + longitudinal tie-rods
    inner_l = max(0.10, length - curb_w * 2.0)
    inner_w = max(0.08, width - curb_w * 2.0)
    n_bars = max(4, int(round(inner_l / max(0.025, bar_pitch))))
    bar_t = max(0.009, min(0.018, bar_pitch * 0.24))
    bar_h = depth * 0.44
    z_bar = depth * 0.5 - bar_h * 0.5 - 0.004
    for i in range(n_bars):
        bx = -inner_l * 0.5 + (i + 0.5) * (inner_l / n_bars)
        a.box((bx, 0.0, z_bar), (bar_t, inner_w, bar_h), mat=grate_mat, bucket="fine")
    for ry in (-0.30, 0.0, 0.30):
        a.cylinder((0.0, ry * inner_w, z_bar + bar_h * 0.14), bar_t * 0.42, inner_l, mat=grate_mat, segs=8, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # 4. Corner grate hold-down lock bolts
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            a.hex_bolt_raw((sx * (length * 0.5 - curb_w * 0.5), sy * (width * 0.5 - curb_w * 0.5), depth * 0.5), radius=0.008, height=0.007, mat=bolt_mat, washer_mat=trough_mat, washer=False)
    a.pop_xform()


def add_awning_tension_strut_and_grommet(
    builder: Any,
    p_wall: tuple[float, float, float] = (0.0, 0.0, 2.40),
    p_edge: tuple[float, float, float] = (0.0, -1.35, 2.15),
    strut_r: float = 0.018,
    wire_r: float = 0.005,
    mat: str = "frame",
    hardware_mat: str = "chrome",
    grommet_mat: str = "brass",
    bracket_mat: str = "gunmetal",
    palette: dict[str, str] | None = None,
) -> None:
    """Architectural canopy/awning tension strut from `p_wall` to `p_edge` with wall clevis, turnbuckle, cable & brass grommet."""
    a = ensure_adapter(builder, palette)
    mat4, length = _segment_frame(p_wall, p_edge)
    if length < 1e-4:
        return
    a.push_xform(mat4)
    # 1. Bolted wall anchor clevis bracket at z=0
    a.chamfer_box((0.0, 0.0, 0.010), (strut_r * 4.6, strut_r * 5.2, 0.020), cut=0.006, mat=bracket_mat, bucket="mech")
    for sy in (-1.0, 1.0):
        a.hex_bolt_raw((0.0, sy * strut_r * 1.75, 0.020), radius=max(0.005, strut_r * 0.35), height=0.006, mat=hardware_mat, washer_mat="dark", washer=False)
    for sx in (-1.0, 1.0):
        a.box((sx * strut_r * 1.25, 0.0, strut_r * 1.5), (strut_r * 0.55, strut_r * 2.0, strut_r * 2.6), mat=bracket_mat, bucket="fine")
    a.cylinder((0.0, 0.0, strut_r * 2.1), strut_r * 0.45, strut_r * 3.6, mat=hardware_mat, segs=10, bucket="smooth", rot=(0.0, math.pi * 0.5, 0.0))
    # 2. Telescoping tubular compression strut + mid-span stainless turnbuckle collar
    a.cylinder((0.0, 0.0, length * 0.30), strut_r, length * 0.54, mat=mat, segs=14, bucket="smooth")
    a.cylinder((0.0, 0.0, length * 0.58), strut_r * 1.32, strut_r * 3.2, mat=hardware_mat, segs=6, bucket="fine")
    a.cylinder((0.0, 0.0, length * 0.78), strut_r * 0.72, length * 0.42, mat=hardware_mat, segs=12, bucket="smooth")
    # 3. Parallel upper tension guy-wire + micro swage sleeves
    a.tube((0.0, strut_r * 2.2, strut_r * 1.8), (0.0, strut_r * 0.9, length - strut_r * 1.2), wire_r, mat=hardware_mat, segs=8, bucket="smooth")
    # 4. Reinforced brass awning fabric corner grommet eyelet + shackle loop at `p_edge` (z=length)
    a.ring((0.0, 0.0, length), strut_r * 1.65, strut_r * 0.88, strut_r * 0.65, mat=grommet_mat, segs=20, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    a.ring((0.0, 0.0, length), strut_r * 1.90, strut_r * 1.58, strut_r * 0.34, mat="rubber", segs=20, bucket="fine", rot=(math.pi * 0.5, 0.0, 0.0))
    a.pop_xform()


def add_structural_support_pylon_truss(
    builder: Any,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    top_w: float = 0.68,
    top_d: float = 0.68,
    height: float = 2.60,
    spread: float = 1.32,
    bays: int = 3,
    anchor_top: bool = False,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    steel_mat: str = "frame",
    concrete_mat: str = "concrete",
    gusset_mat: str = "gunmetal",
    bolt_mat: str = "chrome",
    hazard_mat: str = "hazard",
    palette: dict[str, str] | None = None,
) -> None:
    """Deep terrain-adaptive structural support pylon truss & footing flange for pads, ramps & cantilevered bases.

    Coordinate convention:
      - `anchor_top=False` (default): `center` is at ground footing bottom (`Z=0`), truss rises to `+height`.
      - `anchor_top=True`: `center` is at the top deck saddle attachment (`Z=0`), truss extends down to `-height`.
    """
    a = ensure_adapter(builder, palette)
    a.push_tr(center, rot)
    z_base = -height if anchor_top else 0.0
    z_top = 0.0 if anchor_top else height

    foot_h = min(0.34, height * 0.16)
    bot_w = top_w * max(1.0, spread)
    bot_d = top_d * max(1.0, spread)
    bays = max(1, int(bays))

    # 1. Heavy chamfered reinforced-concrete footing plinth + steel anchor baseplate
    a.chamfer_box((0.0, 0.0, z_base + foot_h * 0.42), (bot_w + 0.24, bot_d + 0.24, foot_h * 0.84), cut=0.055, mat=concrete_mat, bucket="heavy")
    a.chamfer_box((0.0, 0.0, z_base + foot_h * 0.92), (bot_w + 0.12, bot_d + 0.12, foot_h * 0.20), cut=0.028, mat=gusset_mat, bucket="mech")

    # 2. 4 splayed structural steel corner legs + anchor bolts at each corner shoe
    z_leg0 = z_base + foot_h
    z_leg1 = z_top - 0.075
    leg_t = max(0.055, min(0.11, top_w * 0.11))
    corners_b = [(-bot_w * 0.5, -bot_d * 0.5), (bot_w * 0.5, -bot_d * 0.5), (bot_w * 0.5, bot_d * 0.5), (-bot_w * 0.5, bot_d * 0.5)]
    corners_t = [(-top_w * 0.5, -top_d * 0.5), (top_w * 0.5, -top_d * 0.5), (top_w * 0.5, top_d * 0.5), (-top_w * 0.5, top_d * 0.5)]
    for (xb, yb), (xt, yt) in zip(corners_b, corners_t):
        a.beam((xb, yb, z_leg0), (xt, yt, z_leg1), leg_t, leg_t, mat=steel_mat, bucket="mech")
        # Footing base shoe collar + twin anchor bolts
        a.chamfer_box((xb, yb, z_leg0 + 0.03), (leg_t * 2.1, leg_t * 2.1, 0.065), cut=0.012, mat=gusset_mat, bucket="mech")
        a.hex_bolt_raw((xb * 1.07, yb * 1.07, z_leg0 + 0.062), radius=0.014, height=0.014, mat=bolt_mat, washer_mat="dark")

    # 3. Tiered horizontal girts + X-bracing diagonal truss struts + corner gusset collars
    def _lerp_corner(ci: int, frac: float) -> tuple[float, float, float]:
        xb, yb = corners_b[ci]
        xt, yt = corners_t[ci]
        return (xb + (xt - xb) * frac, yb + (yt - yb) * frac, z_leg0 + (z_leg1 - z_leg0) * frac)

    brace_t = leg_t * 0.52
    for bi in range(bays):
        f0 = bi / bays
        f1 = (bi + 1) / bays
        for ci in range(4):
            cn = (ci + 1) % 4
            p00 = _lerp_corner(ci, f0)
            p10 = _lerp_corner(cn, f0)
            p01 = _lerp_corner(ci, f1)
            p11 = _lerp_corner(cn, f1)
            # Horizontal girt at top of bay
            a.beam(p01, p11, brace_t * 1.15, brace_t * 1.15, mat=gusset_mat, bucket="mech")
            # Cross X-bracing diagonals on all 4 faces
            a.beam(p00, p11, brace_t, brace_t, mat=steel_mat, bucket="fine")
            a.beam(p10, p01, brace_t, brace_t, mat=steel_mat, bucket="fine")
            # Mid-X gusset node clamp
            mid = ((p00[0] + p11[0]) * 0.5, (p00[1] + p11[1]) * 0.5, (p00[2] + p11[2]) * 0.5)
            a.box(mid, (brace_t * 2.2, brace_t * 2.2, brace_t * 2.2), mat=gusset_mat, bucket="fine")

    # 4. High-vis hazard identification collar near base + heavy top deck saddle cap plate
    haz_z = z_leg0 + (z_leg1 - z_leg0) * 0.16
    haz_w = bot_w * 0.86 + top_w * 0.14 + leg_t * 1.3
    haz_d = bot_d * 0.86 + top_d * 0.14 + leg_t * 1.3
    a.chamfer_box((0.0, 0.0, haz_z), (haz_w, haz_d, 0.095), cut=0.018, mat=hazard_mat, bucket="fine")
    a.chamfer_box((0.0, 0.0, z_top - 0.038), (top_w + 0.18, top_d + 0.18, 0.076), cut=0.022, mat=gusset_mat, bucket="heavy")
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            a.hex_bolt_raw((sx * (top_w * 0.5 + 0.04), sy * (top_d * 0.5 + 0.04), z_top - 0.076), rot=(math.pi, 0.0, 0.0), radius=0.013, height=0.012, mat=bolt_mat, washer_mat="dark")
    a.pop_xform()


# ---------------------------------------------------------------------------
# Complete Registry of All 30 Tier-3 Sub-Assemblies (Grouped by Family)
# ---------------------------------------------------------------------------

TIER3_FAMILIES: dict[str, dict[str, Callable[..., None]]] = {
    "fasteners_structural": {
        "add_recessed_hex_bolt_plate": add_recessed_hex_bolt_plate,
        "add_rivet_seam_strip": add_rivet_seam_strip,
        "add_gusset_bracket_rib": add_gusset_bracket_rib,
        "add_machined_anchor_flange": add_machined_anchor_flange,
        "add_hinge_knuckle_pin": add_hinge_knuckle_pin,
        "add_compression_latch_handle": add_compression_latch_handle,
    },
    "mechanical_hydraulic": {
        "add_telescoping_hydraulic_piston": add_telescoping_hydraulic_piston,
        "add_braided_hose_loom": add_braided_hose_loom,
        "add_flanged_pipe_elbow_manifold": add_flanged_pipe_elbow_manifold,
        "add_rotary_handwheel_valve": add_rotary_handwheel_valve,
        "add_cooling_fin_heatsink_block": add_cooling_fin_heatsink_block,
        "add_angled_louver_vent_grille": add_angled_louver_vent_grille,
    },
    "electronics_diegetic_ui": {
        "add_recessed_mfd_bezel_screen": add_recessed_mfd_bezel_screen,
        "add_industrial_toggle_breaker_panel": add_industrial_toggle_breaker_panel,
        "add_holo_projector_emitter_lens": add_holo_projector_emitter_lens,
        "add_cable_gland_junction_box": add_cable_gland_junction_box,
        "add_fresnel_strobe_beacon": add_fresnel_strobe_beacon,
        "add_keypad_access_terminal": add_keypad_access_terminal,
    },
    "furniture_interior_arch": {
        "add_tufted_bolster_cushion": add_tufted_bolster_cushion,
        "add_bullnose_slat_bench_deck": add_bullnose_slat_bench_deck,
        "add_cantilever_desk_leg_frame": add_cantilever_desk_leg_frame,
        "add_recessed_drawer_pull_front": add_recessed_drawer_pull_front,
        "add_sliding_door_track_and_seal": add_sliding_door_track_and_seal,
        "add_architectural_coping_drip_trim": add_architectural_coping_drip_trim,
    },
    "exterior_foundation_tactical": {
        "add_ballistic_reactive_armor_tile": add_ballistic_reactive_armor_tile,
        "add_tie_down_d_ring_recess": add_tie_down_d_ring_recess,
        "add_corrugated_ribbed_sheet_panel": add_corrugated_ribbed_sheet_panel,
        "add_grated_trench_frame": add_grated_trench_frame,
        "add_awning_tension_strut_and_grommet": add_awning_tension_strut_and_grommet,
        "add_structural_support_pylon_truss": add_structural_support_pylon_truss,
    },
}

ALL_TIER3_ASSEMBLIES: dict[str, Callable[..., None]] = {
    fn_name: fn
    for family in TIER3_FAMILIES.values()
    for fn_name, fn in family.items()
}

__all__ = [
    "ALL_TIER3_ASSEMBLIES",
    "AURELIAN_SHIP_PALETTE",
    "FORBIDDEN_TRANSLUCENT_TOKENS",
    "HAS_MATHUTILS",
    "MICRO_KIT_PALETTE",
    "TESSEL_SHIP_PALETTE",
    "TIER3_FAMILIES",
    "Tier3Adapter",
    "VARDA_SHIP_PALETTE",
    "default_palette_for_builder",
    "detect_builder_kind",
    "ensure_adapter",
    *ALL_TIER3_ASSEMBLIES.keys(),
]
