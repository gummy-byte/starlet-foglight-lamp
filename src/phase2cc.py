"""Phase 2CC under-lamp relief on the finished 2CB hood rail."""
import build123d as bd
from bd_materials import plastics
from bd_materials.processes import fdm
from cad import model, xbf
from lib.hood import hood_tools, rear_land_finish
from lib.recess import recess_pair
from phase2cb import BASE


@model
def phase2cc():
    base = xbf.read(BASE).solids()[0]
    backing, trim = hood_tools()
    finish = rear_land_finish()
    full = (base + backing) - trim
    full = full - [finish, bd.mirror(finish, bd.Plane.YZ)]
    full = recess_pair(full)
    assert len(full.solids()) == 1 and full.is_valid
    part = full.solids()[0]
    part.label = "starlet_foglight_frame"
    part.material = plastics.asa(process=fdm(layer_height_mm=0.2))
    part.color = "#8b95a2"
    return part


if __name__ == "__main__":
    phase2cc()
