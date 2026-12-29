# SILEX · RealSense D455f · R2

Prototype for the black printed SILEX arm mount beneath the ElRobot. The adapter is highlighted in orange for the mounting views. The H2S project uses black PLA. We recorded front RGB and depth on the V0.3 robot. Cable clearance and long-term retention depend on the installation. The optional arm support with pilot holes is a separate design option.

![Assembly sequence](SILEX_D455f_R2_Mounting.png)

[STL](SILEX_D455f_R2.stl) · [STEP](SILEX_D455f_R2.step) · [CadQuery source](SILEX_R2.py)

## Print and check

Open [the single-part H2S project](SILEX_D455f_R2_H2S_Black_PLA.3mf). The broad underside lies on the build plate. The top locating lips face up. The project uses a 0.4 mm nozzle, 0.20 mm layers, five walls, 28% gyroid and build-plate-only supports. Bambu Studio estimated 17.2 g and about 45 minutes. Re-slice with your actual filament and plate selected before printing. The CLI returned success with no plate warnings. Its log flags the standard H2S end-of-print AMS command T65535, also present in the stock profile. This is an editable project and contains no sliced G-code.

The rear bonding face spans 76 mm with about 709 mm² of planar contact. Two upper stops follow the 20° seat with a nominal 0.18 mm adhesive gap. At the camera centreline the back of the camera lies 25 mm ahead of the black face. Its optical axis points down 20° relative to the robot body.

## Fit the adapter

1. Remove power and take the printed black arm mount off the robot before drilling. Confirm it is the matching WIP-04 shape. The grey ElRobot feet and Go2 shell remain untouched.
2. Clean the support material under the two lips. Centre the crossbar on the front face of the black mount. Fit both lips over the upper edge, inboard of the grey feet. Check for a flat seat before marking anything.
3. The two inner recesses accept socket-head M3 × 12 screws from the front, 52 mm apart. Mark the centres at ±26 mm from the centreline, about 5.32 mm below the front top edge. The drill axis is horizontal, normal to the black front face. It does not follow the slope of the camera.
4. For a tapped M3 × 0.5 thread in solid PLA, the proposed pilot is 2.5 mm with a 7.5 mm blind depth. Use a depth stop and finish the thread with a bottoming tap. Each screw projects about 6 mm past the adapter. Verify actual thread depth and printed wall stock. If a pilot breaks into sparse infill, do not rely on that thread. The [optional replacement black mount](Optional/Porte_bras_WIP04_R2_Pilots_2p5.stl) carries both pilot bores in the model so the slicer can form walls around them. It keeps the WIP-04 print orientation. Check the pilot diameter after printing and before tapping. This replacement is unnecessary if the existing mount holds securely.
5. Dry-fit all four screws and check clearance. After confirming fit, bond only the adapter's rear land and upper stops to the black printed mount with a PLA-compatible adhesive. Keep glue out of all moving parts and bores. Tighten the two inner screws by hand, then allow the adhesive to cure.
6. Position the camera on the inclined front pads. The two outer holes are 95 mm apart. Insert the two M4 × 8 socket-head screws from behind the pads, toward the camera. Use a short 3 mm hex key from the side. The 5 mm pads leave 3 mm nominal projection. Measure the actual protrusion before fitting. Maximum camera thread insertion is 4 mm. See the [manufacturer drawing, figure 10-12](https://www.realsenseai.com/wp-content/uploads/2026/03/RealSense-D400-Series-Datasheet-Mar-2026.pdf#page=142).
7. Choose a USB-C plug that clears the head. Secure the cable separately. Verify clearance throughout the intended motion at low speed before walking. Check the factory sensors' view and the camera image on the actual robot.

## Verification scope

The real SILEX WIP-04 shoe mesh was aligned to its assembly position. The contact face is on the black mount only. The nominal gap to the grey base is 1.67 mm. The adapter is one closed solid. The two pilot volumes lie within the modelled black mount. The STL contains no information about the infill inside a previously printed part.

The check used the NormaCore follower joint axis and limits from −88.86° to +88.86° over 361 samples. The first rotating link and the servo it carries had at least 4.98 mm sampled clearance to the adapter and 12.56 mm to the conservative camera envelope. The reference render uses a D455 housing with illustrative optics. The clearance check uses a 124.5 × 29.5 × 27.5 mm envelope. It excludes loose wiring, flex, tolerances, higher arm joints, gripper paths and load testing.
