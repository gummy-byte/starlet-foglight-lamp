"""Smooth monotonic single-arch geometric datums derived from scans/cover_lampu_V3alt.stl."""

from __future__ import annotations

import json
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "scan_datums.json"


def load_bow_table() -> list[dict]:
    """Load the symmetric bow table from scan_datums.json."""
    data = json.loads(DATA_PATH.read_text())
    return data["bow"]


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if x <= edge0:
        return 0.0
    if x >= edge1:
        return 1.0
    t = (x - edge0) / (edge1 - edge0)
    return t * t * (3.0 - 2.0 * t)


def _solve_even_poly(xs: list[float], ys: list[float], deg: int = 4) -> list[float]:
    """Fit c0 + c2*x^2 + c4*x^4 via normal equations in pure Python."""
    cols = deg // 2 + 1
    s = 650.0
    A = [[(x / s) ** (2 * j) for j in range(cols)] for x in xs]
    M = [[sum(A[i][r] * A[i][c] for i in range(len(xs))) for c in range(cols)] for r in range(cols)]
    b = [sum(A[i][r] * ys[i] for i in range(len(xs))) for r in range(cols)]
    for k in range(cols):
        piv = max(range(k, cols), key=lambda r: abs(M[r][k]))
        M[k], M[piv] = M[piv], M[k]
        b[k], b[piv] = b[piv], b[k]
        for r in range(k + 1, cols):
            f = M[r][k] / M[k][k]
            for c in range(k, cols):
                M[r][c] -= f * M[k][c]
            b[r] -= f * b[k]
    coef = [0.0] * cols
    for r in range(cols - 1, -1, -1):
        coef[r] = (b[r] - sum(M[r][c] * coef[c] for c in range(r + 1, cols))) / M[r][r]
    return coef


def _eval_even_poly(coef: list[float], x: float) -> float:
    u = (x / 650.0) ** 2
    val = 0.0
    p = 1.0
    for c in coef:
        val += c * p
        p *= u
    return val


def fit_bow_curves(bow: list[dict]) -> dict[str, list[float]]:
    """Precompute smooth monotonic even-polynomial coefficients from the scan bow table."""
    def pts(key: str, max_x: float) -> tuple[list[float], list[float]]:
        sel = [(r["x"], r[key]) for r in bow if r[key] is not None and r["x"] <= max_x]
        return [p[0] for p in sel], [p[1] for p in sel]

    return {
        "y_ft": _solve_even_poly(*pts("y_front_top", 635.0), deg=4),
        "y_fu": _solve_even_poly(*pts("y_front_upper", 400.0), deg=2),
        "y_fl": _solve_even_poly(*pts("y_front_lower", 615.0), deg=2),
    }


def z_top_at(x: float) -> float:
    """Single continuous monotonic quadratic arch for top rail height across full span."""
    ax = min(abs(x), 652.0)
    return 82.0 + 6.0 * (ax / 640.0) ** 2


def z_bot_at(x: float) -> float:
    """Single continuous monotonic quadratic arch for bottom sill height across full span."""
    ax = min(abs(x), 652.0)
    return -74.6 + 9.2 * (ax / 640.0) ** 2


def bow_profile_at(
    bow: list[dict],
    x: float,
    top_d_base: float = 26.0,
    bot_d_base: float = 38.0,
    coeffs: dict[str, list[float]] | None = None,
) -> dict[str, float]:
    """Evaluate C-infinity smooth symmetric envelope values at signed X."""
    if coeffs is None:
        coeffs = fit_bow_curves(bow)

    ax = abs(x)
    y_ft = _eval_even_poly(coeffs["y_ft"], min(ax, 652.0))
    z_top = z_top_at(ax)
    z_bot = z_bot_at(ax)

    # Constant 20.00-degree front brow slope across [-640, +640] for uniform fillet band width
    y_fu = y_ft - (z_top - 42.0) * 0.363970234

    # Lower sill front Y: pure parabola across [-640, +640], pillar sweep strictly > 640
    y_fl_poly = _eval_even_poly(coeffs["y_fl"], min(ax, 640.0))
    t_l = _smoothstep(640.0, 652.0, ax)
    y_fl = y_fl_poly * (1.0 - t_l) + 20.0 * t_l

    # Single smooth monotonic quadratic tapers up to +-640, then pillar taper 640..652
    u640 = (min(ax, 640.0) / 640.0) ** 2
    top_d = top_d_base - (top_d_base - 20.0) * u640
    bot_d = bot_d_base - (bot_d_base - 24.0) * u640
    if ax > 640.0:
        t_cap = _smoothstep(640.0, 652.0, ax)
        top_d = top_d * (1.0 - t_cap) + 12.5 * t_cap
        bot_d = bot_d * (1.0 - t_cap) + 12.5 * t_cap

    return {
        "x": float(x),
        "y_front_top": float(y_ft),
        "y_front_upper": float(y_fu),
        "y_front_lower": float(y_fl),
        "z_top": float(z_top),
        "z_bot": float(z_bot),
        "top_depth": float(top_d),
        "bot_depth": float(bot_d),
    }
