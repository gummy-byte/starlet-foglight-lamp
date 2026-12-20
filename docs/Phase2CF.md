# Phase 2CF — modular fit prototype

Build with `cad run src/phase2cf.py` using the same frozen Phase 2CC
base as Phase 2CE (`tmp/cc_proto_base.xbf`). The grey frame keeps the
central grille mounts. Teal upper tabs and orange lower tabs retain the
2CE lamp engagement geometry. Positive and negative refer to frame X.

## Swapping a tab

Remove the gauge from the vehicle. Support the thin root and pull the pink
pin towards the centre of the grille using pliers. Slide the tab rearwards
(+Y). To refit, slide the keyed end forwards, line up the bores and insert
a straight piece of 1.75 mm filament from the inboard side. Leave the
short pull tail accessible. The upper outer hole is blind.

| Location | Pin length per side | Key width | Shoulder Y |
| --- | ---: | ---: | ---: |
| Upper inner | 62 mm | 20 mm | 40 mm |
| Upper outer | 35 mm | 13 mm | 68 mm |
| Lower inner | 30 mm | 13 mm | 21 mm |
| Lower outer | 26 mm | 12 mm | 40 mm |

The pink pins represent cut filament stock. Each key extends 10 mm forward
of its shoulder. Keep the key, shoulder and pin axis on future tab revisions.
Nominal clearance is 0.20 mm per side and the bore is 2.05 mm. The pins
have no positive lock. Check retention, play and print shrinkage on one
joint with the intended nozzle before making a full gauge. Stop if a pin
needs force or the thin skin cracks.

## Fit check

Use for stationary trial fitting only. Support the frame independently
and verify its position against the vehicle before measuring gaps. The
2CE outer upper tip still sits about 5.7 mm higher than the registered
scan at X 621, Y 95. Remove a binding tab before assessing the frame.
The assembly is a full-size CAD reference. Print planning, segmentation
and physical validation remain separate.
