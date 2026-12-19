# Stage 5: Print rules

Lessons are grouped by the stage where you will need them. Each has a confidence tag and a note on what it was tested on.

## Lessons

### Print rules

- **Design to 40 degrees, not 45.** `[confirmed]` (L80)
  - Why: At exactly 45 degrees, float error and the facets of curves tip faces past the limit. One build measured the angle from horizontal instead of vertical and got a 50 degree ceiling.
  - Tested on: two projects.
- **Break the first-layer edge (about 0.4 mm chamfer) and put it on the face that sits on the bed. Pass the print orientation into the CAD phase.** `[confirmed]` (L81)
  - Why: It offsets elephant's foot. When the CAD phase chamfered one face and the mesh phase printed another face down, a strip of the old chamfer became 57.5 mm² of overhang.
  - Tested on: two projects.
- **Give sideways holes a teardrop roof so every face stays within the overhang limit (design to 40 degrees, L80). Small holes usually bridge.** `[confirmed]` (L82)
  - Why: The top of a circle is flat enough to sag.
  - Tested on: three sources.
- **Classify triangles by normal: floor or roof when |n.z| is at least 0.707 (at least 3 layers thick), otherwise wall (at least 2 nozzle widths). Call it an overhang when n.z is below minus 0.708 and the face is not on the bed.** `[tentative]` (L83)
  - Why: One rule set drives both the check and the design limit.
  - Tested on: one checker.
- **Centre the part, drop its lowest point to z = 0, report the bed contact area, and fail if it does not sit flat.** `[tentative]` (L84)
  - Why: A part that floats or sinks is a failed first layer.
  - Tested on: one checker.
- **Slice supports-off by default and ship each part in its print orientation. Gate on "empty layers: none".** `[confirmed]` (L85)
  - Why: It keeps the part honest and the file ready to print.
  - Tested on: three projects.
- **Put the load along the layers. A clamp load in the layer plane is fine. The weak Z axis should only see bending.** `[tentative]` (L86)
  - Why: Layer adhesion is the weakest direction.
  - Tested on: one review.
- **Thicken roots and flatten flares on tall thin parts, and brace small feet.** `[tentative]` (L87)
  - Why: A tall thin post sheared at its flare. A foot of 1.8 mm needed braces.
  - Tested on: two failures.
- **Print a dovetail frame upright or on its side? Upright gives cleaner dovetails and no local supports. On its side the long frame is stronger but needs local supports at the dovetails. Triangular openings add a flat ceiling that needs a bridge. See the appendix.** `[contested]` (L147)
  - Why: Strength and surface quality pull the choice in opposite directions. A cup-and-ball toy kit also offered both: upright with no supports, and flat with the long pins along the layers. No orientation was printed in the chat.
  - Tested on: one frame design. Neither orientation printed in the notes.
- **Use open dovetail channels rather than enclosed slots, and give the dovetail shoulders that set the seating height.** `[tentative]` (L148)
  - Why: Enclosed slots are awkward to print. Shoulders set where the part stops.
  - Tested on: one dovetail frame.
- **A rounded fillet where a part meets its base is the cheap reinforcement: three large fillets at acute inside corners added only about 2 g, and rounded bases on tall posts are the same idea.** `[tentative]` (L149)
  - Why: Both chats used it as the standard reinforcement. Nobody measured strength.
  - Tested on: two designs. No strength test.
- **On a large flat-bottomed part, expect warped outer corners and add a brim (5 mm was used, 8 mm suggested after the corners lifted). A brim will not tighten a loose joint.** `[tentative]` (L150)
  - Why: The loose joints were a clearance problem, not an adhesion one.
  - Tested on: one large flat-bottomed part.
- **Design walls as whole multiples of the line width: one line (0.4 mm) is a test or vase-mode wall, two lines (0.8 mm, 0.032 in) is the practical minimum, three (1.2 mm, 0.047 in) is a normal strong wall. Make floors a whole number of layers, 0.8 to 1.2 mm. Filament diameter does not set wall thickness.** `[tentative]` (L151)
  - Why: Slicers lay whole extrusion lines, so walls modelled to a multiple of the line width give clean perimeters. This is advice repeated in two chats, not a measured print.
  - Tested on: two chats. Advice, not measured.
- **Exaggerate small details and thicken thin sails to 0.8 to 1.2 mm. Fine detail disappears after slicing.** `[tentative]` (L152)
  - Why: Realistic detail below a nozzle width does not print.
  - Tested on: one boat.
- **Add-ons: fuse them into one model, or print them as separate accessories on an intact base? One chat advised separate accessories (a collar over a 7 mm post, 0.2 to 0.3 mm clearance per side). The finished model fused the posts and sails and needed continuous solids and fillets. See the appendix.** `[contested]` (L153)
  - Why: Separate parts print cleaner and allow colours. Fused parts are stronger but need more care with overhangs.
  - Tested on: one boat, two approaches.
- **Put a hanging hole through a thickened tip with a sloped roof (4 mm hole in a reinforced tail tip took a small split ring), and keep the model within its stated length.** `[tentative]` (L166)
  - Why: A hole needs material around it and a roof within 45 degrees.
  - Tested on: one figure, a later version printed.
- **When is a face an overhang: any face steeper than 45 degrees (n.z below minus 0.708), or only if it also reaches past one extrusion line? One lab used the first rule. A later gate required more than 45 degrees and a reach past 0.45 mm (0.6 mm in the earlier version), after which 0.37 mm letter ceilings passed. See the appendix. Not printed.** `[contested]` (L175)
  - Why: A tight angle-only rule flagged details that a reach test then allowed.
  - Tested on: two versions of one checker, sliced but not printed.
- **A twist that looks right can still leave a steep overhang. A 180 degree pole-to-pole twist left a 57 degree face near the outer edge. 150 degrees is the fallback. Predicted, not printed.** `[tentative]` (L178)
  - Why: Mesh checks passed. The 57 degree face is the risk the slicer would have to handle.
  - Tested on: one ball, not printed.
- **Do not use a trimmed teardrop as a side-facing pin: the corners sit outside the circle and leave a flat that prints in mid-air. A half-circle over a 90 degree V stays within 45 degrees. Size the pin so a printed hole still has a little clearance. A laser-cut hole in wood will be larger because of kerf. Software-checked, not printed.** `[tentative]` (L197)
  - Why: A candidate pin needed a larger hole and left a mid-air flat until the profile was changed.
  - Tested on: one design review, not printed.
- **Missing-material bands or thin spots mid-print can be intermittent under-extrusion, not a bad model. A temporary heat-and-push clear can look like a fix and then fail again. Print a small known-good test piece at the normal filament temperature before changing the model. If the gaps return, inspect the filament path, the hotend cooling fan (heat creep), the extruder gears, and the nozzle, in that order, rather than raising the temperature again.** `[tentative]` (L232)
  - Why: Two pieces of a segmented ball printed well after a heat-and-push clear. A later set on the same printer developed missing-material bands midway, and a common printer benchmark boat printed straight after showed the same kind of gaps. That is better evidence of a restriction in the filament path than of a fault in the twist geometry.
  - Tested on: one printer. Two ball pieces printed well, a later set and a common printer benchmark boat showed gaps.
- **For a hollow functional part (a windway, a chamber, a channel), assert in the exported solids that the path is open, that each body sits on the bed, and that the assembled parts do not interfere. Keep the first build easy to open for cleaning and adjustment.** `[tentative]` (L234)
  - Why: A closed mesh can still hide a blocked passage. An easy-to-open first build lets you inspect and tune the path before you commit to a sealed shape.
  - Tested on: claimed: one two-piece pocket instrument, not printed.
