# Examples

One worked example for now, so every claim in the guide can point at something that was made.

## A bearing spinner and the family of joints around it

| Piece | Tool | The lessons it carries | What was and was not tested |
|---|---|---|---|
| A fidget spinner that holds a standard 608 bearing, plus a small family of print-in-place joints built from the same ideas | OpenSCAD and CadQuery | A captive joint needs a gap, a blocked exit and a gap that prints (L90). Change numbers only from a test plate (L91, L93). Say what was not tested (L97). Press-fit numbers come from a printed first try, not from the model (L189, L190). | Printed on one printer (PLA, 0.4 mm nozzle): the first version of the body and the cap. The bearing seat and the cap peg came out a little loose, so the next body and cap use a tighter bore and a ribbed peg. Those second versions have not been printed. The pull strength of the joints was never tested. |

What the example is for: it shows the whole loop in a small part. A 608 bearing has a 22 mm outside diameter and an 8 mm bore, so two fits can be checked against a known object. The first print was loose in both places, the numbers were changed in the source script, and the report says which versions were and were not printed.

## Pictures and code

A simplified spinner family and a clearance plate are built from code in `code/spinner_family.py` and rendered by `code/render_stills.py`. They show the 22.0 mm seat for a 608 bearing, the peg on the cap and four gaps from 0.30 to 0.60 mm.

![An exploded bearing spinner: a three-lobed coral body with a large centre seat, and a pale round cap with a short peg above it](assets/spinner_family.png "The body and the cap, with the cap lifted so the peg points at the seat.")

![A pale plate with four round pins in four holes, the gap growing from left to right](assets/clearance_plate.png "The clearance plate: four pins, four gaps.")

These are illustrations. The printed first version of the spinner is not in this repository, and the numbers in the pictures have not been printed. See [Visuals](visuals.md) and [recipe 12](recipes.md).

## Not shown

Other designs from the working sessions are left out on purpose. The lessons that came from them are kept only as general technique, with no design names.
