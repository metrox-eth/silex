# SILEX V0.4

[Download the V0.4 plates, white basket and both camera mounts](https://github.com/metrox-eth/silex/releases/download/v0.4.0-workshop.2/SILEX-V04.zip) · [3D fit model](SILEX-V04-Fit.glb)

![SILEX V0.4 with the white basket lifted above the cover](top-basket.png)

## Upgrading a V0.3 build

Print **02, 05 and 06**. Keep the saddle pads, straps, Jetson clamps, white neck, speaker carrier, arm mount, trim and cameras. Add 07 for the removable top basket. Open each 3MF as a Bambu Studio project. The projects use PLA, a 0.4 mm nozzle and textured PEI.

| Plate | Bambu Studio | Layers | Supports | Est. material and time |
|---|---|---|---|---|
| 02 · Deck | [H2S · black](plates/02_H2S_Black_Deck_V04.3mf) | 0.20 mm | Off | 161 g · 4 h 15 min |
| 05 · Neck bridge | [H2S · black](plates/05_H2S_Black_Bridge_V04.3mf) | 0.16 mm | Off | 96 g · 4 h 11 min |
| 06 · Cover | [P1S · white](plates/06_P1S_White_Cover_V04.3mf) | 0.12 mm | Trees from bed, upright | 306 g · 27 h 22 min |
| 07 · Top basket | [H2S · white](plates/07_H2S_White_SILEX_Top_Basket_121.3mf) | 0.20 mm | Off | 258 g · 5 h 27 min |

## Top basket

![Faceted SILEX basket with an integral handle on each side](basket.png)

The new basket uses the blue MOSS bin’s Fusion sections. It keeps the 120 × 142 mm base, 184 × 212 mm rim and 232 mm total width across the handles. Its height is 121 mm, down from 151 mm. The two handles have 36 × 8 mm openings. Print in one piece with the floor on the bed. The assembly view lifts the basket by 20 mm for clarity. It shows placement only. There is no mechanical lock.

[STL](stl/SILEX_Top_Basket_121.stl) · [STEP for Fusion](step/SILEX_Top_Basket_121.step) · [Source](SilexBasket.py)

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
4. Place the basket above the rear of the cover. Keep the cooling openings clear. Check its position and retention before moving. The pickup in the film used the earlier blue basket.

## Files

[Deck STL](stl/Deck_V04.stl) · [Deck STEP](step/Deck_V04.step) · [Bridge STL](stl/Bridge_V04.stl) · [Cover STL](stl/Cover_V04.stl) · [Cover STEP](step/Cover_V04.step) · [Python source](build.py)

STLs use print orientation. STEP files use the assembly frame in millimetres. To regenerate the parts, run `python3 build.py` in this folder with CadQuery 2.8, NumPy, trimesh, Shapely and manifold3d installed. The bridge uses the original plate 05 mesh as its input.
