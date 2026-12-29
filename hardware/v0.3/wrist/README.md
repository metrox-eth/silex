# SILEX wrist camera mount R1

One printed piece for the stock ElRobot parallel gripper. We fitted it to the V0.3 gripper and recorded both jaws during the [first basket pickup](../../../docs/first-basket.md). Durability under repeated use is still unknown. The original NormaCore files are unchanged.

![Mount and assembled wrist](SILEX_Wrist_28_R1.png)

## Print one mount

Open [the H2S project](SILEX_Wrist_28_R1_H2S_PLA.3mf) in Bambu Studio and select the correct PLA spool before slicing. The alternative [STL](SILEX_Wrist_28_R1.stl) contains the same part. Keep the long flat back on the plate with the four pads up. The [STEP](SILEX_Wrist_28_R1.step) uses the assembly position. The [CadQuery 2.8 source](SILEX_Wrist.py) generates both orientations.

The H2S profile uses a 0.4 mm nozzle, 0.20 mm layers, black PLA Basic, five walls and 28% gyroid. Snug supports start on the bed under the foot and at the lower edge of the opening. The local slice estimated 41 min 45 s and 13.5 g total. The project contains no machine toolpath.

## Fit and installation

1. With power off, verify the camera. The four inner hole centres should form a 28 × 28 mm square. Keep the outer frame intact. The camera model in the render is approximate. Its dimensions were inferred from photos. Check the back of the board for protrusions exceeding the 4.1 mm free space over the rails.
2. Remove the small supports and dry-fit the tapered locating key in the gripper. Check that it rests flat without force. The holes have a 14 mm pitch and a 3.6 mm clearance diameter.
3. Secure the foot first. The model allows two M3 × 10 socket screws with heads up to 5.6 mm in diameter and two standard M3 nuts in the underside recess. Verify nut access and clearance to the actual servo before tightening. The modeled screw end clears the servo case by about 0.65 mm. Longer screws may hit it.
4. Route the camera lead through the large central opening. Keep the connector near the foot. Fit the board on the four pads with the lens facing the jaws. The 1.9 mm pilot holes follow the NormaCore board pattern. Check screw fit before tightening. Four M2 × 6 pan-head screws are a trial size for a 1.6 mm board. Avoid contact with components and traces.
5. Verify cable slack and the image in a stationary test before operating the arm. Keep the lead out of the jaws and wrist. Check image rotation and recalibrate for this camera.

## Design checks

The reference was the MOSS R92 Gripper Camera Mount R30 and IMX335 geometry in the local tool frame. The SILEX part uses the stock gripper. The projected optical centre is 51.93 mm from the fastener datum along the camera plane, assuming a centred lens. Both reference designs have a 25-degree tilt towards the fingers. The nominal optical line moved 7.54 mm from the original 28 mm mount. We have not measured the focal length or angular field of view.

The tapered ribs join a 5.5 mm screw seat. The flat spine keeps long printed paths between the mounting foot and the board. Section area at 6 mm above the seat datum grew from approximately 82 to 329 square mm. No strength multiplier or load rating has been established.

CAD and print checks passed for one closed solid. No collision appeared in 53 jaw positions over about 50.7 mm of travel or 143 wrist roll positions with the remaining joints at their reference pose. These checks used the [ElRobot model](https://github.com/norma-core/norma-core/tree/78dd9f3774f16d0be0f5c7409943dbabc0d4096e/hardware/elrobot/simulation), a 38 mm board envelope and an approximate lens and connector. The full flexible harness was not simulated. Install the bracket before the board because the connector overlaps the screwdriver path.

The original [NormaCore 28 mm bracket](https://github.com/norma-core/norma-core/blob/78dd9f3774f16d0be0f5c7409943dbabc0d4096e/hardware/elrobot/STL/gripper_camera_mounts/CameraMount_square_28mm.stl) provided the interface reference. This folder contains a new CAD construction.
