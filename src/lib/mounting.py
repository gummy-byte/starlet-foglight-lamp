"""Modular mounting tabs, lower lamp brackets, and center lugs with conformal top-rail flush surfaces."""

from __future__ import annotations

import build123d as bd
from cad.build123d import memo

from lib.datums import z_bot_at, z_top_at


def _safe_fillet(solid: bd.Solid, radius: float, edges: list) -> bd.Solid:
    """Apply a targeted fillet and keep the original solid if OCCT rejects any edge."""
    if not edges:
        return solid
    for r in (radius, radius * 0.65):
        try:
            res = solid.fillet(r, edges)
            if res.is_valid and len(res.solids()) == 1:
                return res.solids()[0]
        except Exception:
            continue
    return solid


def _extruded_xy_poly(
    pts: list[tuple[float, float]],
    z_bot: float,
    z_top: float,
    root_indices: list[int] | None = None,
    root_r: float = 8.0,
    tip_r: float = 4.0,
) -> bd.Solid:
    """Create a vertical-extruded solid from a 2D XY polygon with separate root/tip fillets."""
    with bd.BuildSketch(bd.Plane.XY) as sk:
        with bd.BuildLine():
            bd.Polyline(*pts, close=True)
        bd.make_face()
        verts = list(sk.vertices())
        if root_indices:
            r_verts = [verts[i] for i in root_indices if i < len(verts)]
            if r_verts:
                try:
                    bd.fillet(r_verts, radius=root_r)
                except Exception:
                    pass
            if tip_r > 0:
                try:
                    rem = [v for v in sk.vertices() if v.Y > pts[0][1] + 15.0]
                    if rem:
                        bd.fillet(rem, radius=tip_r)
                except Exception:
                    pass
        elif tip_r > 0:
            try:
                rem = [v for v in sk.vertices() if v.Y > pts[0][1] + 5.0]
                if rem:
                    bd.fillet(rem, radius=tip_r)
            except Exception:
                pass
    return bd.extrude(sk.sketch, amount=z_top - z_bot).translate((0.0, 0.0, z_bot))


def _gusset_yz(x_center: float, thickness: float, pts_yz: list[tuple[float, float]]) -> bd.Solid:
    """Extrude a YZ stiffening rib centered at x_center."""
    with bd.BuildSketch(bd.Plane.YZ) as sk:
        with bd.BuildLine():
            bd.Polyline(*pts_yz, close=True)
        bd.make_face()
    return bd.extrude(sk.sketch, amount=thickness / 2.0, both=True).translate((x_center, 0.0, 0.0))


@memo
def _top_rail_conformal_slab(tab_t: float) -> bd.Solid:
    """Loft a conformal curved slab matching z_arch(x) = z_top_at(x) - 0.02 across [-720, +720]."""
    xs = [-720.0 + 80.0 * i for i in range(19)]
    secs = []
    for x in xs:
        z_top = z_top_at(x) - 0.02
        z_bot = z_top - tab_t
        pln = bd.Plane.YZ.offset(x)
        pts = [(-35.0, z_bot), (105.0, z_bot), (105.0, z_top), (-35.0, z_top)]
        pts3 = [pln.from_local_coords((y, z)) for (y, z) in pts]
        secs.append(bd.Face(bd.Wire([bd.Line(pts3[i], pts3[(i + 1) % 4]) for i in range(4)])))
    return bd.loft(secs, ruled=False)


def _bot_sill_conformal_slab(tab_t: float = 3.5, wall: float = 5.0) -> bd.Solid:
    """Loft a conformal curved slab matching the lower sill top surface z_bot_at(x) + wall - 0.02."""
    xs = [-60.0 + 15.0 * i for i in range(9)]
    secs = []
    for x in xs:
        z_top = z_bot_at(x) + wall - 0.02
        z_bot = z_top - tab_t
        pln = bd.Plane.YZ.offset(x)
        pts = [(-30.0, z_bot), (45.0, z_bot), (45.0, z_top), (-30.0, z_top)]
        pts3 = [pln.from_local_coords((y, z)) for (y, z) in pts]
        secs.append(bd.Face(bd.Wire([bd.Line(pts3[i], pts3[(i + 1) % 4]) for i in range(4)])))
    return bd.loft(secs, ruled=False)


@memo
def build_top_tabs_half(tab_t: float, inner_bore_d: float) -> list[bd.Solid]:
    """Build symmetric +X top mounting tabs conformal to the curved top rail surface."""
    slab = _top_rail_conformal_slab(tab_t)

    # 1. Outer corner 3-opening tab (root within X=[596, 638] behind rounded outer top corner)
    outer_pts = [
        (596.0, 44.0),
        (632.0, 44.0),
        (638.0, 56.0),
        (638.0, 68.0),
        (631.0, 74.0),
        (631.0, 98.8),
        (611.0, 98.8),
        (611.0, 72.0),
        (596.0, 60.0),
    ]
    outer_prism = _extruded_xy_poly(outer_pts, 70.0, 96.0, root_indices=[4, 7], root_r=6.0, tip_r=3.0)
    outer_tab = (outer_prism & slab).solids()[0]

    with bd.BuildSketch(bd.Plane.XY) as sk_slot:
        bd.SlotOverall(9.5, 4.75)
    slot_cut = bd.extrude(sk_slot.sketch, amount=30.0, both=True).translate((620.8, 72.6, 85.0))
    h1 = bd.Cylinder(2.0, 30.0).translate((616.7, 90.6, 85.0))
    h2 = bd.Cylinder(2.0, 30.0).translate((625.0, 90.6, 85.0))
    outer_tab = (outer_tab - [slot_cut, h1, h2]).solids()[0]
    outer_bot_edges = [e for e in outer_tab.edges() if e.center().Y > 68.0 and e.center().Z < 85.5]
    outer_tab = _safe_fillet(outer_tab, 0.5, outer_bot_edges)

    # 2. Inner pierced mounting tab (conformal to curved top rail, root safely behind front roll)
    inner_pts = [
        (358.0, 12.0),
        (426.0, 18.0),
        (424.0, 28.0),
        (402.7, 65.5),
        (378.7, 65.5),
        (360.0, 32.0),
    ]
    inner_prism = _extruded_xy_poly(inner_pts, 70.0, 96.0, root_indices=[2, 5], root_r=9.0, tip_r=6.0)
    inner_tab = (inner_prism & slab).solids()[0]
    bore_cut = bd.Cylinder(inner_bore_d / 2.0, 30.0).translate((390.7, 50.4, 85.0))
    inner_tab = (inner_tab - bore_cut).solids()[0]
    try:
        circ_edges = [e for e in inner_tab.edges() if e.geom_type == bd.GeomType.CIRCLE and abs(e.radius - inner_bore_d / 2.0) < 0.05]
        if circ_edges:
            inner_tab = inner_tab.chamfer(0.5, None, circ_edges)
    except Exception:
        pass

    return [outer_tab, inner_tab]


@memo
def build_lower_brackets_half() -> list[bd.Solid]:
    """Build symmetric +X lower rear lamp brackets with root flares and rear gusset blends."""
    # 1. Outer lower lamp bracket (Z = -61.8..-58.3 mm, root embedded inside deep sill)
    outer_pts = [
        (566.0, 8.0),
        (609.0, 8.0),
        (602.0, 24.0),
        (593.5, 67.8),
        (583.0, 67.8),
        (574.0, 24.0),
    ]
    outer_plate = _extruded_xy_poly(outer_pts, -61.8, -58.3, root_indices=[2, 5], root_r=7.0, tip_r=3.5)
    outer_rib = _gusset_yz(
        588.25, 3.2,
        [(16.0, -64.8), (28.0, -69.6), (50.0, -69.6), (60.0, -61.8), (16.0, -61.2)],
    )
    outer_bracket = (outer_plate + outer_rib).solids()[0]
    outer_gusset_edges = [
        e for e in outer_bracket.edges()
        if abs(e.center().Z - (-61.8)) < 0.25 and 585.0 < e.center().X < 591.5 and e.center().Y > 24.0
    ]
    outer_bracket = _safe_fillet(outer_bracket, 1.5, outer_gusset_edges)
    outer_top_edges = [e for e in outer_bracket.edges() if abs(e.center().Z - (-58.3)) < 0.1 and e.center().Y > 24.0]
    outer_bracket = _safe_fillet(outer_bracket, 0.8, outer_top_edges)

    # 2. Inner lower lamp bracket (Z = -71.5..-68.0 mm, root embedded inside deep sill)
    inner_pts = [
        (384.0, -12.0),
        (428.0, -12.0),
        (421.0, 6.0),
        (410.0, 63.5),
        (399.5, 63.5),
        (390.0, 6.0),
    ]
    inner_plate = _extruded_xy_poly(inner_pts, -71.5, -68.0, root_indices=[2, 5], root_r=7.0, tip_r=3.5)
    inner_rib = _gusset_yz(
        404.75, 3.2,
        [(2.0, -72.2), (12.0, -75.0), (26.0, -79.8), (48.0, -79.8), (58.0, -71.5), (2.0, -71.0)],
    )
    inner_bracket = (inner_plate + inner_rib).solids()[0]
    inner_gusset_edges = [
        e for e in inner_bracket.edges()
        if abs(e.center().Z - (-71.5)) < 0.25 and 401.5 < e.center().X < 408.0 and e.center().Y > 6.0
    ]
    inner_bracket = _safe_fillet(inner_bracket, 1.5, inner_gusset_edges)
    inner_top_edges = [e for e in inner_bracket.edges() if abs(e.center().Z - (-68.0)) < 0.1 and e.center().Y > 6.0]
    inner_bracket = _safe_fillet(inner_bracket, 0.8, inner_top_edges)

    return [outer_bracket, inner_bracket]


@memo
def build_center_asymmetric_tabs(tab_t: float) -> list[bd.Solid]:
    """Build asymmetric center upper tab (conformal to top rail) and center lower rear lug."""
    slab = _top_rail_conformal_slab(tab_t)

    # 1. Center rounded upper tab
    up_pts = [
        (-56.0, -8.0),
        (11.0, -8.0),
        (6.0, 16.0),
        (-11.0, 46.5),
        (-44.0, 46.5),
        (-53.0, 16.0),
    ]
    up_prism = _extruded_xy_poly(up_pts, 70.0, 96.0, root_indices=[2, 5], root_r=9.0, tip_r=10.0)
    up_tab = (up_prism & slab).solids()[0]
    z_gusset_top = 82.0 + 6.0 * (22.5 / 640.0) ** 2 - tab_t + 0.5
    up_gusset = _gusset_yz(-22.5, 34.0, [(-6.0, 76.0), (20.0, z_gusset_top), (-6.0, z_gusset_top)])
    up_full = (up_tab + up_gusset).solids()[0]

    # 2. Center lower rear mounting lug (conformal to lower sill top surface z_bot_at(x) + 5.0)
    lo_pts = [
        (-6.0, -24.0),
        (14.5, -24.0),
        (11.5, -4.0),
        (8.5, 35.8),
        (-2.0, 35.8),
        (-3.5, -4.0),
    ]
    lo_slab = _bot_sill_conformal_slab(3.5)
    lo_prism = _extruded_xy_poly(lo_pts, -76.0, -67.0, root_indices=[2, 5], root_r=6.0, tip_r=3.5)
    lo_plate = (lo_prism & lo_slab).solids()[0]
    lo_rib = _gusset_yz(3.5, 3.2, [(-22.0, -81.8), (30.0, -73.12), (-22.0, -72.62)])
    lo_full = (lo_plate + lo_rib).solids()[0]
    lo_gusset_edges = [
        e for e in lo_full.edges()
        if abs(e.center().Z - (-73.12)) < 0.25 and 0.5 < e.center().X < 6.5 and e.center().Y > -10.0
    ]
    lo_full = _safe_fillet(lo_full, 1.5, lo_gusset_edges)
    lo_top_edges = [e for e in lo_full.edges() if abs(e.center().Z - (-69.62)) < 0.1 and e.center().Y > -10.0]
    lo_full = _safe_fillet(lo_full, 0.8, lo_top_edges)

    return [up_full, lo_full]
