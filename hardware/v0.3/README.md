# V0.3 workshop hardware

[First basket pickup](../../docs/first-basket.md) · [Cost estimate](../../docs/v0.3-cost.md) · [Original WIP 02 plate list](../../3DPrinting.md)

The robot in the film is a hand-fitted prototype. These files supplement the WIP 02 geometry. The names *Fit 04* and *plate 04* refer to a print iteration and an arm mount respectively. Neither denotes a V0.4 release.

## Parts from this build

| Part | Files | What changed |
|---|---|---|
| [Wrist camera R1](wrist/) | [STL](wrist/SILEX_Wrist_28_R1.stl) · [STEP](wrist/SILEX_Wrist_28_R1.step) · [H2S project](wrist/SILEX_Wrist_28_R1_H2S_PLA.3mf) · [CAD source](wrist/SILEX_Wrist.py) | The 28 mm square hole pattern takes the camera supplied with our ElRobot. The mount uses the MOSS viewing angle on the stock parallel gripper. Both jaws are visible. |
| [RealSense D455f R2](depth/) | [STL](depth/SILEX_D455f_R2.stl) · [STEP](depth/SILEX_D455f_R2.step) · [H2S project](depth/SILEX_D455f_R2_H2S_Black_PLA.3mf) · [CAD source](depth/SILEX_R2.py) | The bracket attaches to the black printed support below the arm. It moves the camera forward by 25 mm. The front sensor recorded RGB and depth during testing. |
| [Neck and audio carrier](neck/) | [P1S project](neck/03_P1S_White_Neck_and_audio.3mf) · [Neck STL](neck/Neck_audio_centered.stl) · [Carrier STL](neck/Audio_Carrier.stl) · [Carrier STEP](neck/Audio_Carrier.step) | The white neck includes the locator. The separate carrier fits under the black bridge and holds the MAX98357A amplifier and 3 W speaker. |

The editable 3MF projects use a 0.4 mm nozzle and PLA. Check the printer and filament before slicing. The mounts worked on one build. We have not measured their fatigue life. The optional pre-drilled arm mount in the depth folder is a CAD alternative.

## Which parts stayed on the robot?

- **Saddle and straps.** The earlier pads stayed in place. Routing the rear strap beside the protrusions under the body left room to remove the stock Go2 battery. Check both latches on your robot.
- **Arm.** The black printed support carries a NormaCore ElRobot follower with seven arm axes and one gripper servo. The low mounting position lets the jaws reach the floor with the Go2 crouched.
- **Electronics.** A Jetson Orin Nano Super, NVMe SSD, Waveshare Bus Servo Adapter (A), Fantech receiver and power distribution sit under the cover. A separate [3S2P pack](../power/) contains six 21700 cells and a Changfa BMS. The Go2 retains its own battery.
- **Basket.** We placed a temporary open basket on the backpack for the pickup. The current deck has no mounting tabs for the two original side bins.

## Workshop fit

The cover in the film uses three screws. We removed the block facing the Jetson USB ports and widened both front cable exits. The [original deck and cover STEP files](reference-only/) show the geometry before those hand modifications.
