# SILEX assembly and fit checks

**[V0.4 assembly](hardware/v0.4/#assembly)** covers the deck, neck bridge, screw-on lid and removable top basket. Keep the white neck with its built-in locator.

**WIP 02 assembly reference.** The [V0.3 build](hardware/v0.3/) uses a different neck, deck and cover. The following fastener sequence applies to the previous geometry. Work on an unpowered Go2 with no payload. Keep the Jetson, pack and arm disconnected. Stop if the saddle rocks, a nut spins, a post cracks or a strap covers a latch.

[Plate catalogue](3DPrinting.md) · [Fastener IDs](BOM.md) · [3D view](https://www.showrobotics.ai/silex/build/#model) · [Record a fit check](docs/validation.md)

![Exploded CAD view with deck, battery, computer, cover and arm](media/exploded.jpg)

## 1. Fit the coupons before committing to the full set

1. Print **00**. Mark the midpoint between the front and rear hip axes. Set the one-hole profile 72 mm toward the nose and the two-hole profile 106 mm toward the tail. Their centres should be 178 mm apart.
2. Check contact on both sides. The model allows roughly 2 mm for removable soft strips. Measure any gap with the parts resting naturally. Tightening the straps to flatten a mismatch can hide a bad fit.
3. Point the narrow nose gauge toward the camera. Put the locator in its opening with the tab toward the tail. Check that the round feature between the shoulders stays clear. Lift the locator out vertically. It is a setup tool.
4. Slide a 7 mm across-flats M4 nut into the test pocket. The four test bores, largest first, measure 4.2 mm for the candidate M3 insert, 3.64 and 3.55 mm for M3 clearance and 1.7 mm for the M2 pilot. Confirm the insert manufacturer's dimensions against the actual coupon.

## 2. Prepare the deck and both pads

![R2 right pad with continuous bearing surface](media/right-pad-r2.png)

**01 + 02 · F01, F02, F08 · R01, R02, R03.** The R2 pad has a smooth contact surface where two bumps appeared in the first print. G is left and D is right when facing the same direction as the robot.

- Clear the support material from the channels. Slide two M4 nuts into each pad from its inner edge.
- Fit all twelve M3 inserts flush in the deck on the bench. Check both faces. Reserve six for the lid, four for the bridge and two for the computer clamps.
- Feed the two 16 mm body straps and prepare the separate pack straps through the deck slots while the underside is accessible.
- Seat the deck on both pads. Start all four low-head M4 screws by hand. Check that no metal reaches the robot. Leave the electronics off.

## 3. Check the stock battery exit

![CAD view of the two body straps around the Go2](media/saddle.jpg)

The rear strap returns under the belly **28 mm farther forward** than its upper channel. The design needs a sewn offset or positive guidance to hold that path. The buckle is absent from the model. Measure the webbing on your robot before cutting.

With the robot off and stable, check the leg openings and the two battery latches. Confirm the stock battery can slide out and lock again without dragging on the webbing. Repeat with the closures in their final positions. Stop if a strap migrates or touches a moving joint. Nothing screws into the Go2.

## 4. Lay out the electronics

![Pack at the rear, computer on two soft strips, adapter by the edge of the deck](media/deck.jpg)

**02 · F07–F09 · R02, R04–R06.** Start with a lightweight dummy in the 80 × 80 × 59 mm allowance for the wrapped pack, including the BMS. Leave extra space outside the block for leads and bend radii. Measure the actual pack at its thickest point before fitting it.

Set the Jetson base on the two 1 mm strips. Retain its base with the two clamps and M3 × 16 screws. Keep pressure off the PCB. Place the Bus Servo Adapter (A) over its four posts and check the USB-C and terminal block access before fitting four M2 × 6 screws. Check the clearances with the actual plugs.

## 5. Fit the low arm mount on the bench

Turn the part over from its [plate 04 print orientation](3DPrinting.md#plate-04--arm-mount). The flat ElRobot seat now faces up and the curved recess faces the robot.

![Four vertical fork screws and the inclined ElRobot base](media/arm.jpg)

**03 + 04 · F03–F05.** Before closing the underside, seat four M3 nuts in the inclined pockets. Check the ElRobot base on the 20° face with four **countersunk** M3 × 20 screws. Remove the arm for the empty-saddle trial.

Place the other four M3 nuts beneath the white cradle. Lower the black fork onto it and start four **socket head** M3 × 20 screws vertically. Check the cradle on the real nose and make sure the front camera, LiDAR and shoulder motion remain clear.

## 6. Route the loom and close the bridge

![Illustrative green servo loom along the cradle](media/bus.jpg)

**03 + 05 · four F06.** Trial-fit the bus lead through the bridge's 12 mm opening. Secure it away from the Jetson fan and the screw columns. The green line illustrates the route. A 6 mm cable envelope leaves little room near the cooler and excludes the plugs.

Remove the loose WIP 02 locator before closing. The V0.3 neck has an integral locator that stays in place. Seat the four integral feet, then start the four M3 × 40 screws through the bridge and cradle into the deck. The white strip from plate 03 fits the bridge with its front pin in the oblong hole. It is cosmetic. Use two dots of PLA-compatible adhesive only after the dry fit if needed.

## 7. Original six-screw cover

![Six reinforced screw columns inside the white cover](media/lid.jpg)

**06 · six F06.** Inspect all six columns after support removal. Lower the cover without trapping any cables. Start all six M3 × 40 screws before tightening them gradually by hand. Check for bottoming and leave the vents clear.

**End the first trial here.** Record the measured gaps, any rubbing, fastener engagement and access to the stock battery. A clean static fit leaves load retention, thermal behaviour, arm motion and walking tests outstanding.
