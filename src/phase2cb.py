"""Rebuild the hood revision from the frozen 449bf42 solid without re-filleting the grille."""
from pathlib import Path
import build123d as bd

from bd_materials import plastics
from bd_materials.processes import fdm
from cad import model, xbf

from lib.hood import hood_tools, rear_land_finish

BASE = Path(__file__).resolve().parents[1] / 'data' / 'phase2ca_master.xbf'


@model
def phase2cb():
    base = xbf.read(BASE).solids()[0]
    backing, trim = hood_tools()
    full = (base + backing) - trim
    finish = rear_land_finish()
    full = full - [finish, bd.mirror(finish, bd.Plane.YZ)]
    assert len(full.solids()) == 1 and full.is_valid
    part = full.solids()[0]
    part.label = "starlet_foglight_frame"
    part.material = plastics.asa(process=fdm(layer_height_mm=0.2))
    part.color = "#8b95a2"
    return part


if __name__ == "__main__":
    phase2cb()
