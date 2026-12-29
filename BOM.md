# SILEX bill of materials

**V0.4** · [Upgrade fasteners](hardware/v0.4/#assembly). The deck uses six M3 inserts. Allow four cover screws and eight M3 bolt-and-nut sets for the two bins.

**V0.3** · [Costed US parts list](docs/v0.3-cost.md) · [Camera mounts and updated hardware](hardware/v0.3/)

## WIP 02 parts and fasteners

**These counts describe WIP 02.** V0.3 has a different deck and uses three screws added by hand after the clips failed. The older six lid screws and lid inserts below do not apply to that repair. Start with plate 00 on an unpowered robot. Keep the arm and both power systems disconnected during fitting.

Quantities cover one backpack and the reference equipment. The pack rows describe the contents of **one** auxiliary pack. If a qualified pack builder supplies it complete, avoid ordering the same parts twice. Check what the arm and developer kit already include.

**28 screws, 12 nuts and 12 threaded inserts.** The two M3 × 20 mm head styles serve different joints. Dimensions come from the design. Confirm head clearance, engagement and protrusion with the real parts before ordering a batch.

[Printable part list](3DPrinting.md) · [CSV checklist](hardware/SILEX-WIP-BOM.csv) · [Machine-readable BOM](hardware/bom.json) · [Assembly order](Assembly.md) · [Power notes](hardware/power/README.md) · [Interactive checklist](https://www.showrobotics.ai/silex/build/#bom)

## Fasteners

| ID | Qty | Part | Where it goes and what to check |
|---|---:|---|---|
| F01 | 4 | M4 × 14 mm low-head screw | Deck to saddle pads. Modelled head Ø7 × 2.3 mm. Check that it sits flush. |
| F02 | 4 | M4 hex nut | Two per pad. 7 mm across flats, 3.2 mm thick. Test side entry with plate 00. |
| F03 | 4 | M3 × 20 mm socket head screw | Vertical joint between the fork and front cradle. Length under the head. |
| F04 | 4 | M3 × 20 mm countersunk screw | ElRobot base on the 20° face. Overall length includes the head. Check the actual countersink. |
| F05 | 8 | M3 hex nut | 5.5 mm across flats. Four under the cradle and four under the angled mount. |
| F06 | 10 | M3 × 40 mm screw | Four for the bridge and six for the cover. Head Ø6 mm maximum. Check thread depth and bottoming. |
| F07 | 2 | M3 × 16 mm screw | One per Jetson clamp. |
| F08 | 12 | M3 threaded insert for plastic | Four bridge, six cover, two clamps. Plate 00 has a Ø4.2 mm trial bore. Select the insert for the actual bore and 6 mm deck. |
| F09 | 4 | M2 × 6 mm screw for plastic | Waveshare board. Four Ø1.7 mm pilots on a 37 × 28 mm pattern. Test the thread form on the coupon. |

## Robot and electronics

| ID | Qty | Part | Where it goes and what to check |
|---|---:|---|---|
| E01 | 1 | Unitree Go2 Air with stock battery | Reference robot. No attachment screws into the robot. |
| E02 | 1 | NormaCore ElRobot arm with base and gripper | Check the four mounting holes, base seating and cable exit against your revision. |
| E03 | 1 | NVIDIA Jetson Orin Nano Super Developer Kit | Includes cooling assembly and carrier. The model assumes a 103 × 90.5 × 6.5 mm base. Check the actual feet. |
| E04 | 1 | Compatible boot medium | Use the storage required by your Jetson software image. |
| E05 | 1 | Waveshare Bus Servo Adapter (A) | 42 × 33 mm board with USB-C and terminal block. Confirm revision and servo supply. |
| E06 | 1 | USB data cable, Type A to Type C | Jetson to adapter. Check plug height under the lid. |
| E07 | 1 | Servo bus lead | Adapter to arm. Check connector and pin assignment. Leave room for the motion of the base. |
| E08 | 1 set | Accessory power harness and disconnect | Pack mating plug, separate protected branches to compute and servo supply, strain relief and insulation. Electrical design pending. |

## Retention and padding

| ID | Qty | Part | Where it goes and what to check |
|---|---:|---|---|
| R01 | 2 | 16 mm textile body straps with closures | Measure on the actual Go2. The rear return needs a guided or sewn 28 mm offset toward the nose. Keep the closures away from the battery door and joints. |
| R02 | 2 | 10 mm pack straps | Separate from the two body straps. Dry-fit the inner return before bolting the deck down. |
| R03 | 1 set | Removable soft contact strips | The saddle model allows roughly 2 mm. Measure the real gap and compression before choosing thickness. |
| R04 | 2 | 13 × 74 × 1 mm soft strips | Under the Jetson base. Keep cooling and connectors clear. |
| R05 | 1 | 79 × 78 × 1 mm insulating pad | Beneath the wrapped pack. Check actual stack height. |
| R06 | 1 set | Cable restraints and edge protection | Keep the loom away from the fan, servo motion and screw seats. |
| R07 | Optional | PLA-compatible adhesive | Two small dots on the white inlay after the dry fit. No adhesive on the Go2. |

## Auxiliary pack

| ID | Qty | Part | Where it goes and what to check |
|---|---:|---|---|
| B01 | 6 | Matched 21700 Li-ion cells | Three series groups of two parallel cells. Verify the cell data sheet. Capacity and pack runtime unmeasured. |
| B02 | 2 | 2 × 3 cell holders for 21700 | One per end. Check spacing, diameter and clearance at the centre boss. |
| B03 | 1 | Changfa 3S 30 A Li-ion BMS with four-wire harness | Workshop board marked B− and C− with B−, B1, B2, B3 sense markings. Confirm exact revision with supplier. |
| B04 | 1 set | Cell interconnects | Two perimeter links and two end strips. Material, section and joint ratings still require engineering review. |
| B05 | 6 | Positive terminal insulating rings | Fit the cell ends. Keep factory sleeves intact. |
| B06 | 1 set | Insulating barriers, terminal covers and outer sleeve | Insulate the BMS underside and edges. Pack envelope including BMS and wrap is 80 × 80 × 59 mm in CAD. |
| B07 | 1 | Two-pole output pigtail and mating connector | Yellow connector in the photograph. Verify series, polarity and rating on the actual hardware. |
| B08 | 1 | Charging pigtail with barrel socket | Verify size and polarity against the charger before use. |
| B09 | 1 set | Main fuse, branch protection, cable and connectors | Protection required by the design. Actual fuse installation and values are unconfirmed. Size to the weakest component. |
| B10 | 1 | Compatible 3S Li-ion CC/CV charger | 12.6 V only for cells rated at 4.20 V each. Confirm charge current, polarity and the completed pack specification. |

## Printing

| ID | Qty | Part | Where it goes and what to check |
|---|---:|---|---|
| P01 | 1 spool | White PLA for P1S | Approximately 500 g including fit coupons and supports. Allow for retries. |
| P02 | 1 spool | Black PLA for H2S | Approximately 569 g including supports. Excludes optional replacement plate 01D. |

## Workshop tools

Calipers, a ruler, suitable drivers, a tool matched to the inserts, flush cutters, eye protection and a deburring tool. For the mechanical trial use a light, nonconductive dummy block in place of the pack. A qualified battery builder should review the electrical system.

## Before buying

The [Waveshare board specification](https://www.waveshare.com/wiki/Bus_Servo_Adapter_%28A%29) lists a 9–12.6 V input and requires a supply matched to the servos. A 3S pack varies with state of charge and load. Verify allowable voltage, startup current and transient behaviour for the exact electronics before choosing distribution or regulation. This release contains no validated direct-power harness. Collection bins and extra navigation sensors are outside this build.
