"""Measure surface deviation between Phase 2 CAD export and scans/cover_lampu_V3alt.stl."""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import trimesh

ROOT = Path(__file__).resolve().parent.parent
SCAN_PATH = ROOT / "scans" / "cover_lampu_V3alt.stl"
CAD_PATH = ROOT / "tmp" / "phase2bf_check.stl"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", nargs="?", type=Path, default=CAD_PATH)
    parser.add_argument("--samples", type=int, default=120000)
    args = parser.parse_args()
    if args.samples < 1:
        parser.error("--samples must be positive")
    print(f"CAD mesh {args.mesh} | {args.samples} samples per surface")
    scan = trimesh.load(SCAN_PATH, force="mesh")
    cad = trimesh.load(args.mesh, force="mesh")

    s_pts, _ = trimesh.sample.sample_surface(scan, args.samples, seed=10)
    c_pts, _ = trimesh.sample.sample_surface(cad, args.samples, seed=11)

    t_scan = cKDTree(s_pts)
    t_cad = cKDTree(c_pts)

    d_c2s, _ = t_scan.query(c_pts)
    d_s2c, _ = t_cad.query(s_pts)

    print("=== Phase 2 CAD -> Scan (mm) ===")
    print("  Percentiles [50, 75, 90, 95, 99]:", np.percentile(d_c2s, [50, 75, 90, 95, 99]).round(3))

    zones = {
        "Top rail (Z>70, Y<55)": (c_pts[:, 2] > 70) & (c_pts[:, 1] < 55),
        "Top mounting tabs (Z>75, Y>=35)": (c_pts[:, 2] > 75) & (c_pts[:, 1] >= 35),
        "Lamp surround (|X|>380, Z<76)": (np.abs(c_pts[:, 0]) > 380) & (c_pts[:, 2] < 76),
        "Center grille & M6 strip (|X|<350, Z>-35, Z<40)": (np.abs(c_pts[:, 0]) < 350) & (c_pts[:, 2] > -35) & (c_pts[:, 2] < 40),
        "Lower grille fins/sill (|X|<350, Z<=-35)": (np.abs(c_pts[:, 0]) < 350) & (c_pts[:, 2] <= -35),
        "Lower rear brackets (Z<-55, Y>15)": (c_pts[:, 2] < -55) & (c_pts[:, 1] > 15),
    }
    for name, mask in zones.items():
        if mask.any():
            q = np.percentile(d_c2s[mask], [50, 90]).round(3)
            print(f"  {name}: median={q[0]} mm, p90={q[1]} mm (n={mask.sum()})")

    print("\n=== Scan -> Phase 2 CAD (mm) ===")
    print("  Percentiles [50, 75, 90, 95, 99]:", np.percentile(d_s2c, [50, 75, 90, 95, 99]).round(3))


if __name__ == "__main__":
    main()
