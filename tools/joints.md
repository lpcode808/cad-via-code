# Print-in-place joints

28 lessons, grouped by stage.

> **One printer.** The print-in-place and clearance numbers in these notes come from one printer (PLA, 0.4 mm nozzle). All of them are tentative or contested. Use them as a starting point for your own test plate, not as a rule.

## Stage 6: Joints and fits

- **A captive print-in-place joint needs three things: a gap everywhere, a blocked exit (an overlap behind the other body), and a gap that prints (every surface over it within the overhang limit, or a short bridge). Design to 40 degrees (L80).** `[tentative]` (L90)
  - Why: The third condition rules profiles in or out: a V at the overhang limit, a gently leaning sphere and a cone survive. A square lip leaves a flat ceiling.
  - Tested on: one family of joints. Printed on one printer (PLA, 0.4 mm nozzle).
- **Freeze a proven joint as an include file or a frozen body, and change its numbers only from a test plate with several clearances, never from a still or a feeling.** `[tentative]` (L91)
  - Why: Three separate tracks kept re-breaking joints by editing numbers by eye. Three more chats built a three-variant test piece (A, B, C) before the final part, in 3D print and in laser cut.
  - Tested on: three tracks. Printed on one printer (PLA, 0.4 mm nozzle).
- **Check the gap in the layer still: it must show two islands, not one fused region.** `[tentative]` (L92)
  - Why: Fusing is invisible in a render. One run reported the check as expected and measured: 4 separate bodies, 0.400 mm clearance, 0 empty slice layers. Those numbers are claimed, from the reply text.
  - Tested on: one track. Printed on one printer (PLA, 0.4 mm nozzle).
- **Print a clearance test plate before the real part and state the printer. On one printer, PLA, 0.4 mm nozzle, a 0.35 mm gap worked. A ball-and-socket at 19.6 then 19.4 mm was still loose and 18.6 mm held.** `[tentative]` (L93)
  - Why: Fit is a physical loop. Numbers from one printer are a starting point, not a rule. A small articulated figure with 0.50 mm body and 0.42 mm small-joint gaps also printed and moved.
  - Tested on: one printer (PLA, 0.4 mm nozzle).
- **Make assembly explicit (snap, glue, or rubber band) in the instructions.** `[tentative]` (L94)
  - Why: The first ball-and-socket confused the reader about how it goes together.
  - Tested on: one printed snap-socket series. Printed on one printer (PLA, 0.4 mm nozzle).
- **Define success as a physical test (for example, the part stays put when held upside down) and reprint only the changed part.** `[tentative]` (L95)
  - Why: It saves plastic and gives a yes or no.
  - Tested on: two parts.
- **Label simplified demos. A joint drawn with a 0.6 mm gap is about twice the real gap.** `[tentative]` (L96)
  - Why: Readers copy the picture's numbers.
  - Tested on: one explainer.
- **Freeze the joint geometry and its clearances, change only the surrounding body, and re-check every joint gap on each version. Walk each joint through small local bends (plus and minus 5 and 10 degrees) and test for collisions.** `[tentative]` (L142)
  - Why: A many-version figure kept its 0.50 mm body and 0.42 mm small-joint gaps through the later versions. Two of the later versions printed well.
  - Tested on: one figure printed twice. The same rule appears in an earlier track. Printed on one printer (PLA, 0.4 mm nozzle).
- **Print the joint test pieces first, at each joint size the model uses.** `[tentative]` (L143)
  - Why: A small test piece failing costs minutes. The full figure costs hours.
  - Tested on: one animal. Printed on one printer (PLA, 0.4 mm nozzle).
- **Reshape clearance cavities so they follow the joint instead of leaving rectangular cuts that expose bulky connector roots.** `[tentative]` (L144)
  - Why: Boxy cavities left thick roots showing under a slimmer body.
  - Tested on: one animal. Printed on one printer (PLA, 0.4 mm nozzle).
- **Friction-fit dovetail clearance is unsettled. 0.25 mm per mating face printed too loose (one or two of three mating parts dropped when the assembly was lifted). The fix was 0.05 mm by enlarging only the male part, not yet printed. Other plans bracket 0.15, 0.25 and 0.35 mm per side, and a chat advised 0.2 to 0.3 mm per side. See the appendix.** `[contested]` (L145)
  - Why: A captive gap and a friction fit need different numbers. One printer's result is not a rule.
  - Tested on: one printed assembly. The others are plans or advice. Printed on one printer (PLA, 0.4 mm nozzle).
- **A test piece that looks intact does not prove grip. Test the assembled part by lifting it, and print the test piece in the same orientation as the final part, because fit changes with orientation.** `[tentative]` (L146)
  - Why: The test piece held its shape but the mating parts still fell out when the assembly was lifted.
  - Tested on: one assembly. Printed on one printer (PLA, 0.4 mm nozzle).
- **Heat-set inserts: size the hole from the insert's outer diameter, not the screw thread, print an insert test piece first, and use a proper installation tip.** `[tentative]` (L154)
  - Why: An M3 insert is about 4 to 5 mm outside, not 3 mm.
  - Tested on: advice only, not run.
- **Plan fit gauges as three graded sizes that bracket the nominal, print them on the intended printer with the same filament and layer height, pick the smallest that moves freely, record first-layer flare, and stop if a pin jams. Treat gauge success as a first screen, not as proof the assembly works. For laser-cut parts, cut three interchangeable scrap pairs from the actual sheet and pick the one that seats firmly without rocking.** `[tentative]` (L155)
  - Why: Plans in two chats: a 3.00 mm pin in 3.20, 3.35 and 3.50 mm sockets, axle holes at 5.0, 5.2 and 5.4 mm, dovetails at 0.15, 0.25 and 0.35 mm per side. The numbers are untested. The method is the lesson.
  - Tested on: two plans, plus a later kit that shipped fit gauges, and two later chats that used a three-variant test piece. Physical fit still untested.
- **To add articulation to an existing mesh, start with two or three cuts and one joint type and print a small proof. Free options named were a Blender add-on that splits a mesh and generates joints, an OpenSCAD module that makes hinges from an SVG, and a joint-cutter STL with a slicer mesh-boolean difference.** `[tentative]` (L165)
  - Why: Do not redesign the whole animal before one joint works.
  - Tested on: advice only (one add-on also used in an earlier track).
- **For a segmented print-in-place body, build one continuous solid, split it at each seam, then subtract with an offset clearance and keep the tool body. A flush split leaves zero gap and will fuse. An offset follows a curved seam. A plain transform needs a single direction and does not. Starting clearance 0.3 to 0.4 mm is a predicted guess, not a printed result. Calibrate on a test piece and carry that number forward.** `[tentative]` (L176)
  - Why: Advice from one modelling session, not executed and not printed.
  - Tested on: one browser CAD tool planning session.
- **Do not scale a print-in-place assembly in the slicer: the gaps scale too. Change the parameter in the source and rebuild. Elephant-foot compensation is suggested. All of this is predicted. The part was mesh-checked, not printed.** `[tentative]` (L177)
  - Why: A first attempt of the same toy twisted rather than slid, which is what the untwisted-then-twist method (L30) is for.
  - Tested on: one segmented print-in-place ball, not printed.
- **A friction hinge is a bolted clamp (torque is faces times friction times preload times radius). PLA creeps and wood crushes, so preload fades in weeks. A wave washer or other spring element is what keeps a setting. A nyloc nut holds the nut, not the preload. Key any sacrificial discs so they cannot spin. At the same finger torque, a larger bolt can make a looser hinge, because diameter is in the preload denominator. Arms sag first when they are near horizontal, where the gravity lever is longest. All of these numbers are predicted. Nothing was printed or cut.** `[tentative]` (L179)
  - Why: The page is a teaching model (finger-tight M6 squeeze of about 400 to 700 N, wood relaxing 0.1 mm over weeks). Treat it as a hypothesis to test with a test piece.
  - Tested on: one explainer, not printed.
- **Snap-fit and gap numbers from fused-filament prints do not carry over to laser-cut wood: the kerf and the material are different, so calibrate each process on its own test piece.** `[tentative]` (L185)
  - Why: A research draft treated the two as parallel libraries, not as one set of numbers. Predicted, not cut or printed in that chat. Two more chats advise cutting test pairs on scrap from the actual sheet before the final cut. They do not give kerf numbers.
  - Tested on: three sources, none cut in these notes.
- **For a press-fit around a 22 mm bearing, print a test piece of several bores first. A 22.15 mm bore printed a little loose (the bearing did not fall out on its own). The next body used 22.05 mm, with 22.10 mm as the fallback if it will not press in. That tighter bore has not been reprinted yet.** `[tentative]` (L189)
  - Why: v1 was printed. The tightness of v3 is unverified. One printer, one filament.
  - Tested on: one spinner, v1 printed. Printed on one printer (PLA, 0.4 mm nozzle).
- **A loose peg in an 8 mm inner race: 7.90 mm printed too loose. The next cap used an 8.00 mm peg with four crush ribs out to 8.24 mm and a 7.6 mm lead-in, so the fit does not depend only on how the printer sizes a small cylinder. Fallbacks: ribs to 8.35 mm if still loose, sand a rib if tight. The ribbed cap has not been reprinted yet.** `[tentative]` (L190)
  - Why: v1 peg was printed loose. Crush ribs are the untested fix.
  - Tested on: one spinner, v1 printed. Printed on one printer (PLA, 0.4 mm nozzle).
- **For a captive ball in a print-in-place chain, the cup is the hollowed end of the next segment. Print with the joint axis horizontal on the bed so the roof can bridge over the ball. Do not scale the whole figure: a global scale cancels out of every clearance (L02). A starting clearance of 0.45 mm is predicted, not printed. Confirm on a test piece and watch the first layer over each lower pole (it should bridge, not merge).** `[tentative]` (L199)
  - Why: A mid-print photo of a captive joint showed the cups were the segments themselves. The 0.45 mm gap and the layer-bridge check are untested on a printer in this thread.
  - Tested on: one joint design, not printed.
- **When a design copies a rounded part with bevelled bars, print the square version first. Square bars are easier to fit and print. Round bars add play and rotation. Add a clearance test plate in either case.** `[tentative]` (L219)
  - Why: A bevelled approximation differs from the original, so the first print is a test of the approximation.
  - Tested on: claimed: one chat, not printed.
- **Print upright with supports off where you can: a shaft stands on its base, a crosspiece on a flat ring. Give a sideways socket a pointed (teardrop) roof so it closes gradually. If a part prints flat instead, run the long pins along the layers for strength.** `[tentative]` (L220)
  - Why: The pointed roof stays within the overhang limit. Two print orientations were offered for the same part.
  - Tested on: claimed: one toy kit, not printed in the chat.
- **Build the joints you will use on one test plate, take a physical fit report, then change one thing at a time. A snug cup lowers the bend angle because the neck meets the opening sooner. Leave enough rim between cuts so the ball stays captured. Bend angles read from the model are digital estimates until they are printed.** `[tentative]` (L222)
  - Why: Fit is decided on the printer. The plate makes each change one variable. Digital angle estimates show the direction of a trade, not a printed limit. In one loop the tightest socket was the one that worked, with printed feedback. The angles themselves were not measured on the print.
  - Tested on: claimed: one chat with printed feedback, angles are digital estimates. Printed on one printer (PLA, 0.4 mm nozzle).
- **Mock a joint in cardstock with a paper fastener before printing. For a fold of more than 90 degrees use two pins. Put a twist joint where the part needs to rotate, and a stop at the straight position for a bending joint.** `[tentative]` (L224)
  - Why: A cardstock mock-up previews the motion cheaply.
  - Tested on: claimed: one chat.
- **For a box lid with a printed pin hinge, a rear-mounted leaf needs a pivot offset so the lid corner clears, and a seam in front of the back wall needs a longer fixed leaf. Inset the wall about 6 mm (1/4 in) so screw holes keep enough material. Use captive hex nuts in T-slots, and test-cut the T-slot on scrap.** `[tentative]` (L225)
  - Why: The names (fixed leaf, wrap-around leaf, rear mount) let the brief be exact.
  - Tested on: claimed: one chat, digital model only, physical cut pending.

## Stage 9: Verify and report

- **Say what was not tested. The 1.22 mm overlap that holds a spinner band was never pull-tested.** `[tentative]` (L97)
  - Why: Honest limits are part of the lesson.
  - Tested on: one spinner. Printed on one printer (PLA, 0.4 mm nozzle).
