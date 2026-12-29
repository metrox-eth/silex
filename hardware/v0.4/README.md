# SILEX V0.4

[Download the three upgrade plates, both camera mounts and CAD sources](https://github.com/metrox-eth/silex/releases/download/v0.4.0-workshop.1/SILEX-V04.zip) · [3D fit model](SILEX-V04-Fit.glb)

![SILEX V0.4 with the divided left bin and open right bin](baskets.png)

## Upgrading a V0.3 build

Print **02, 05 and 06**. Keep the saddle pads, straps, Jetson clamps, white neck, speaker carrier, arm mount, trim, cameras and both bins. Open each 3MF as a Bambu Studio project. All three use PLA, a 0.4 mm nozzle and textured PEI.

| Plate | Bambu Studio | Layers | Supports | Est. material and time |
|---|---|---|---|---|
| 02 · Deck | [H2S · black](plates/02_H2S_Black_Deck_V04.3mf) | 0.20 mm | Off | 184 g · 4 h 52 min |
| 05 · Neck bridge | [H2S · black](plates/05_H2S_Black_Bridge_V04.3mf) | 0.16 mm | Off | 96 g · 4 h 11 min |
| 06 · Cover | [P1S · white](plates/06_P1S_White_Cover_V04.3mf) | 0.12 mm | Trees from bed, upright | 306 g · 27 h 22 min |

## Camera mounts

Both mounts carry over from V0.3. If you already fitted them, keep them in place. For a new build use black PLA on the H2S with a 0.4 mm nozzle.

| Camera | Mount | Bambu Studio | CAD |
|---|---|---|---|
| ElRobot wrist | [28 mm board · R1](../v0.3/wrist/README.md) | [H2S 3MF](../v0.3/wrist/SILEX_Wrist_28_R1_H2S_PLA.3mf) | [STL](../v0.3/wrist/SILEX_Wrist_28_R1.stl) · [STEP](../v0.3/wrist/SILEX_Wrist_28_R1.step) |
| RealSense D455f | [Front bracket · R2](../v0.3/depth/README.md) | [H2S 3MF](../v0.3/depth/SILEX_D455f_R2_H2S_Black_PLA.3mf) | [STL](../v0.3/depth/SILEX_D455f_R2.stl) · [STEP](../v0.3/depth/SILEX_D455f_R2.step) |

## Assembly

![Cover with the open USB side and matching front slots on the bridge](pair.png)

1. Reuse the four M4 × 14 low-head screws and captive nuts for the saddle. The deck takes six M3 inserts, four for the neck bridge and two for the computer clamps.
2. Fit the cover to the bare deck away from the robot and electronics. The four Ø3.4 mm side holes locate the screws. The rounded blocks are solid. Mark their centres through the cover, remove it and prepare pilot holes to suit your screws. The design allows four M3 × 8 mm pan-head screws for plastic with approximately 5 mm engagement. Check the thread on a scrap print first.
3. Leave the USB opening clear. Route both bundles through the 44 mm opening in the white cover. Use the two matching 18 mm slots at the nose of the black bridge. Fit the four existing M3 × 40 bridge screws and the white trim.
4. Fit the cover before the bins so the side screws remain accessible. The four deck tabs match the original [divided left bin](bins/T_G_Double.stl) and [long right bin](bins/T_D_Long.stl). Use two M3 fasteners per tab through the Ø3.6 mm holes. Allow for a 12 mm plastic stack plus washers and nuts. Check clearance at the straps and battery latches.

## Files

[Deck STL](stl/Deck_V04.stl) · [Deck STEP](step/Deck_V04.step) · [Bridge STL](stl/Bridge_V04.stl) · [Cover STL](stl/Cover_V04.stl) · [Cover STEP](step/Cover_V04.step) · [Python source](build.py)

STLs use print orientation. STEP files use the assembly frame in millimetres. To regenerate the parts, run `python3 build.py` in this folder with CadQuery 2.8, NumPy, trimesh, Shapely and manifold3d installed. The bridge uses the original plate 05 mesh as its input.
