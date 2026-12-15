"""Extract symmetric geometric datums and diagnostic plots from cover_lampu_V3alt.stl."""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from scipy.spatial import cKDTree
import trimesh

ROOT = Path(__file__).resolve().parent.parent
SCAN_PATH = ROOT / "scans" / "cover_lampu_V3alt.stl"
OUT_JSON = ROOT / "data" / "scan_datums.json"
OUT_PNG = ROOT / "docs" / "scan_analysis" / "scan_sections_and_datums.png"


def load_scan() -> trimesh.Trimesh:
    mesh = trimesh.load(SCAN_PATH, force="mesh")
    return mesh


def extract_bow_and_envelope(pts: np.ndarray) -> dict:
    """Sample symmetric (|X|) bow and envelope curves from X=0 to X=654."""
    x_stations = [
        0, 25, 50, 75, 100, 125, 150, 175, 200, 225, 250, 275, 300, 325,
        350, 375, 400, 425, 450, 475, 500, 525, 550, 575, 600, 615, 630, 642, 650,
    ]
    bow = []
    abs_x = np.abs(pts[:, 0])
    for x in x_stations:
        hw = 3.0 if x < 640 else 2.0
        m = np.abs(abs_x - x) < hw
        sub = pts[m]
        if len(sub) < 10:
            continue

        # Front-most Y in upper fascia (Z in [45, 72])
        m_up = (sub[:, 2] >= 45) & (sub[:, 2] <= 72)
        y_front_upper = float(np.percentile(sub[m_up, 1], 1)) if m_up.any() else None

        # Front-most Y in lower sill (Z in [-76, -55])
        m_lo = (sub[:, 2] >= -76) & (sub[:, 2] <= -55)
        y_front_lower = float(np.percentile(sub[m_lo, 1], 1)) if m_lo.any() else None

        # Top rail (Z >= 72): exclude rear mounting tabs by taking front 40 mm band
        m_top = sub[:, 2] >= 72
        if m_top.any():
            top_pts = sub[m_top]
            y_f_top = float(np.percentile(top_pts[:, 1], 1))
            # Top rail flat extends ~25-35 mm back from y_f_top
            rail_band = top_pts[top_pts[:, 1] <= y_f_top + 32.0]
            z_top = float(np.percentile(rail_band[:, 2], 95))
            # Rear of top rail (excluding outer tab at X>600 where Y goes to 98)
            if x >= 600:
                rail_no_tab = top_pts[top_pts[:, 1] <= y_f_top + 42.0]
                y_rear_top = float(np.percentile(rail_no_tab[:, 1], 95))
            else:
                y_rear_top = float(np.percentile(rail_band[:, 1], 98))
        else:
            y_f_top, z_top, y_rear_top = None, None, None

        # Bottom sill Z (exclude rear brackets where Y > y_front_lower + 40)
        if m_lo.any() and y_front_lower is not None:
            sill_band = sub[(sub[:, 2] <= -45) & (sub[:, 1] <= y_front_lower + 40.0)]
            z_bot = float(np.percentile(sill_band[:, 2], 2)) if len(sill_band) else None
            y_rear_bot = float(np.percentile(sill_band[:, 1], 98)) if len(sill_band) else None
        else:
            z_bot, y_rear_bot = None, None

        bow.append({
            "x": float(x),
            "y_front_upper": y_front_upper,
            "y_front_lower": y_front_lower,
            "y_front_top": y_f_top,
            "y_rear_top": y_rear_top,
            "z_top": z_top,
            "z_bot": z_bot,
            "y_rear_bot": y_rear_bot,
        })
    return bow


def extract_yz_slices(mesh: trimesh.Trimesh, stations: list[float]) -> dict:
    """Intersect mesh with X = +station and X = -station planes."""
    slices = {}
    for x in stations:
        entry = {"pos_x": [], "neg_x": []}
        for sign, key in [(1.0, "pos_x"), (-1.0, "neg_x")]:
            if x == 0 and sign < 0:
                continue
            sec = mesh.section(plane_origin=[sign * x, 0.0, 0.0], plane_normal=[1.0, 0.0, 0.0])
            if sec is not None:
                # Sample points along each entity in 3D -> keep (Y, Z)
                pts_yz = []
                for v in sec.vertices:
                    pts_yz.append([round(float(v[1]), 3), round(float(v[2]), 3)])
                entry[key] = pts_yz
        slices[str(x)] = entry
    return slices


def extract_openings_xz(mesh: trimesh.Trimesh) -> dict:
    """Rasterize XZ projection at 0.5 mm/px to locate all openings and bores."""
    res = 0.5  # mm per pixel
    x_min, x_max = -660.0, 660.0
    z_min, z_max = -88.0, 94.0
    w = int(round((x_max - x_min) / res))
    h = int(round((z_max - z_min) / res))

    img = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(img)

    tris = mesh.triangles  # (N, 3, 3)
    px = (tris[:, :, 0] - x_min) / res
    pz = (z_max - tris[:, :, 2]) / res  # +Z up -> top of image

    for i in range(len(tris)):
        poly = [(float(px[i, 0]), float(pz[i, 0])),
                (float(px[i, 1]), float(pz[i, 1])),
                (float(px[i, 2]), float(pz[i, 2]))]
        draw.polygon(poly, fill=255)

    mask = np.array(img) > 127  # True where solid frame exists
    # Holes are connected components of ~mask that do NOT touch the outer image border
    empty = ~mask
    labeled, n_comp = ndimage.label(empty)
    border_labels = set(np.unique(labeled[0, :])) | set(np.unique(labeled[-1, :])) | \
                    set(np.unique(labeled[:, 0])) | set(np.unique(labeled[:, -1]))

    openings = []
    for lbl in range(1, n_comp + 1):
        if lbl in border_labels:
            continue
        ys_px, xs_px = np.where(labeled == lbl)
        area_mm2 = len(xs_px) * (res * res)
        if area_mm2 < 10.0:  # ignore tiny scan pinholes
            continue
        xs = x_min + (xs_px + 0.5) * res
        zs = z_max - (ys_px + 0.5) * res
        cx, cz = float(xs.mean()), float(zs.mean())
        xmin, xmax = float(xs.min()), float(xs.max())
        zmin, zmax = float(zs.min()), float(zs.max())
        openings.append({
            "cx": round(cx, 2),
            "cz": round(cz, 2),
            "xmin": round(xmin, 2),
            "xmax": round(xmax, 2),
            "zmin": round(zmin, 2),
            "zmax": round(zmax, 2),
            "width": round(xmax - xmin, 2),
            "height": round(zmax - zmin, 2),
            "area_mm2": round(area_mm2, 1),
        })

    openings.sort(key=lambda o: (o["cx"], -o["cz"]))
    return {
        "resolution_mm": res,
        "bounds": {"x_min": x_min, "x_max": x_max, "z_min": z_min, "z_max": z_max},
        "count": len(openings),
        "items": openings,
        "mask": mask,
    }


def extract_rear_panel_planes(pts: np.ndarray) -> dict:
    """Measure Y depth and tilt of the flat rear panels around G1/G2/G3/G4/G5/G6."""
    # Sample on right side (+X) in panel regions away from borders
    # Center strip around M6 bore: X in [115, 145], Z in [-25, 25]
    # Mid divider between G2 & G1: X in [295, 345], Z in [-20, 25]
    regions = {
        "right_m6_strip": (115, 145, -25, 25),
        "left_m6_strip": (-145, -115, -25, 25),
        "right_outer_panel": (300, 345, -20, 25),
        "left_outer_panel": (-345, -300, -20, 25),
    }
    out = {}
    for name, (x0, x1, z0, z1) in regions.items():
        m = (pts[:, 0] >= x0) & (pts[:, 0] <= x1) & (pts[:, 2] >= z0) & (pts[:, 2] <= z1)
        sub = pts[m]
        if len(sub) < 20:
            continue
        # Front face of rear panel is min Y in this recessed zone, back face is max Y
        y_front = float(np.percentile(sub[:, 1], 5))
        y_back = float(np.percentile(sub[:, 1], 95))
        out[name] = {
            "y_front": round(y_front, 2),
            "y_back": round(y_back, 2),
            "thickness_est": round(y_back - y_front, 2),
        }
    return out


def render_diagnostic_png(bow: list[dict], slices: dict, openings_data: dict) -> None:
    """Render a clean diagnostic sheet using PIL."""
    W, H = 1800, 1300
    canvas = Image.new("RGB", (W, H), (24, 27, 32))
    draw = ImageDraw.Draw(canvas)

    # 1. Top panel: Front XZ silhouette + detected openings
    mask = openings_data["mask"]
    mh, mw = mask.shape
    scale_x = 1720.0 / mw
    scale_z = scale_x
    ox, oz = 40, 50
    draw.text((ox, 16), "1. Front XZ Projection (0.5 mm grid) & Detected Openings", fill=(230, 235, 240))

    # Paste resized silhouette
    sil = Image.fromarray(np.where(mask, 160, 36).astype(np.uint8))
    sil_rgb = Image.merge("RGB", (sil, sil, sil.point(lambda p: min(255, int(p * 1.1)))))
    sil_res = sil_rgb.resize((int(mw * scale_x), int(mh * scale_z)), Image.NEAREST)
    canvas.paste(sil_res, (ox, oz))

    b = openings_data["bounds"]
    for o in openings_data["items"]:
        x0 = ox + (o["xmin"] - b["x_min"]) / openings_data["resolution_mm"] * scale_x
        x1 = ox + (o["xmax"] - b["x_min"]) / openings_data["resolution_mm"] * scale_x
        z0 = oz + (b["z_max"] - o["zmax"]) / openings_data["resolution_mm"] * scale_z
        z1 = oz + (b["z_max"] - o["zmin"]) / openings_data["resolution_mm"] * scale_z
        col = (80, 210, 140) if o["area_mm2"] > 100 else (255, 190, 70)
        draw.rectangle([x0, z0, x1, z1], outline=col, width=1)

    # 2. Middle panel: Top XY bow curve
    top_y0 = 360
    draw.text((ox, top_y0 - 24), "2. Symmetric Top-View Bow Profile (X=0..650 mm, averaged +X/-X)", fill=(230, 235, 240))
    draw.rectangle([ox, top_y0, ox + 1720, top_y0 + 260], outline=(70, 76, 86), fill=(18, 20, 24))

    def xy_to_px(x, y):
        px = ox + 40 + (x / 660.0) * 1640.0
        py = top_y0 + 30 + ((y + 60.0) / 160.0) * 200.0
        return (px, py)

    for key, col in [("y_front_upper", (90, 190, 255)), ("y_front_lower", (100, 230, 150)),
                     ("y_front_top", (255, 210, 90)), ("y_rear_top", (255, 110, 110))]:
        pts_line = [xy_to_px(r["x"], r[key]) for r in bow if r[key] is not None]
        if len(pts_line) >= 2:
            draw.line(pts_line, fill=col, width=2)
    draw.text((ox + 50, top_y0 + 8), "Cyan=FrontUpper  Green=FrontLower  Yellow=TopRailFront  Red=TopRailRear", fill=(200, 205, 215))

    # 3. Bottom grid: 8 YZ cross-sections
    sec_x_list = [0, 100, 200, 300, 335, 365, 480, 620]
    grid_y0 = 665
    draw.text((ox, grid_y0 - 24), "3. YZ Cross-Sections (+X Cyan, -X Orange; Y=fore-aft, Z=height)", fill=(230, 235, 240))
    cw, ch = 415, 280
    for idx, sx in enumerate(sec_x_list):
        col_i = idx % 4
        row_i = idx // 4
        gx = ox + col_i * (cw + 20)
        gy = grid_y0 + row_i * (ch + 20)
        draw.rectangle([gx, gy, gx + cw, gy + ch], outline=(70, 76, 86), fill=(18, 20, 24))
        draw.text((gx + 8, gy + 6), f"X = +/-{sx} mm", fill=(230, 235, 240))
        entry = slices.get(str(sx), {})
        # Plot Y in [-60, 100], Z in [-85, 95]
        for key, col in [("pos_x", (80, 200, 255)), ("neg_x", (255, 150, 70))]:
            for yv, zv in entry.get(key, []):
                px = gx + 15 + ((yv + 60.0) / 160.0) * (cw - 30)
                py = gy + ch - 15 - ((zv + 85.0) / 180.0) * (ch - 35)
                if gx <= px <= gx + cw and gy <= py <= gy + ch:
                    draw.rectangle([px - 1, py - 1, px + 1, py + 1], fill=col)

    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT_PNG)


def main() -> None:
    print("Loading scan:", SCAN_PATH)
    mesh = load_scan()
    pts, _ = trimesh.sample.sample_surface(mesh, 250000, seed=42)

    bow = extract_bow_and_envelope(pts)
    slice_xs = [0, 50, 100, 150, 200, 250, 300, 335, 365, 420, 480, 540, 600, 620, 635, 648]
    slices = extract_yz_slices(mesh, slice_xs)
    openings = extract_openings_xz(mesh)
    panels = extract_rear_panel_planes(pts)

    render_diagnostic_png(bow, slices, openings)

    # Save JSON without the huge pixel mask
    openings_json = {k: v for k, v in openings.items() if k != "mask"}
    payload = {
        "bounds_mm": {"min": mesh.bounds[0].round(3).tolist(), "max": mesh.bounds[1].round(3).tolist()},
        "bow": bow,
        "rear_panels": panels,
        "openings": openings_json,
        "yz_slices": slices,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2))
    print(f"Wrote {OUT_JSON} and {OUT_PNG}")
    print(f"Detected {openings['count']} openings/holes in XZ projection.")
    print("Rear panel planes:", panels)
    print("\nRight-side (cx >= -5) openings:")
    for o in openings["items"]:
        if o["cx"] >= -5:
            print(f"  cx={o['cx']:6.1f} cz={o['cz']:6.1f}  X=[{o['xmin']:6.1f},{o['xmax']:6.1f}] (w={o['width']:5.1f})  Z=[{o['zmin']:6.1f},{o['zmax']:6.1f}] (h={o['height']:5.1f})  area={o['area_mm2']:7.1f}")


if __name__ == "__main__":
    main()
