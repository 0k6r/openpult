# Printing and assembling the enclosure

The openpult IR blaster lives in a small low box that stands on the table 5–15 cm in front of the TV, a bit to
the side of the sensor window so the original remote still reaches it. A hinged nose in front of the box holds
the IR LED and points it up at the TV's sensor block.

Inside: a controller board (SuperMini nRF52840 / nice!nano or Seeed XIAO nRF52840), a battery (3×AA holder by
default), a slide switch, a reset button and, optionally, an IR receiver for learning codes and a small
transistor driver. Everything is wired point to point, no headers.

This page covers the default build. To pick another board or battery, or to change sizes, see
[customizing.md](customizing.md).

## Which files to print

Ready STL files are in `enclosure/out/<variant>/`. Pick the variant that matches your modules:

| Variant | Board | Power | Case, mm (L × W × H) | Notes |
|---|---|---|---|---|
| `default` | SuperMini / nice!nano | 3×AA holder | 93.3 × 53.8 × 20.9 | recommended start |
| `xiao` | XIAO nRF52840 | 3×AA holder | 93.3 × 53.8 × 20.9 | |
| `liion` | SuperMini / nice!nano | LiPo 103450 | 86.3 × 53.8 × 18.4 | charges over USB-C |
| `liion_inserts` | SuperMini / nice!nano | LiPo 103450 | 87.8 × 53.8 × 18.4 | as `liion`, with M3 heat-set inserts in the lid bosses and the hinge (no nut, no self-tapping screws) |
| `liion_compact` | SuperMini / nice!nano | LiPo 103450 | 71.3 × 57.8 × 18.4 | as `liion_inserts`, with the cell turned front to back and the lid screw heads flush with the lid |
| `aaa` | SuperMini / nice!nano | 3×AAA holder | 88.3 × 53.8 × 18.4 | |
| `li18650` | SuperMini / nice!nano | 1×18650 holder | 111.3 × 53.8 × 23.9 | charges over USB-C |
| `full` | SuperMini / nice!nano | 3×AA holder | 107.7 × 53.8 × 20.9 | IR receiver in the back wall, driver, 2 LEDs, snap lid |
| `xiao_ir_lid` | XIAO nRF52840 | 1×18650 holder | 124.3 × 41.5 × 23.9 | IR receiver in the lid, driver |

`build.py` writes `default`, `xiao`, `liion`, `liion_inserts` and `liion_compact` by default; `build.py --all`
writes every variant (see [customizing.md](customizing.md#building)). The nose with the hinge cheeks adds about
15 mm to the depth.

**Measure your parts before printing.** Battery holders differ by a millimetre or two between makers, and
SuperMini clones are not all the same length. If your parts differ from the table in
[customizing.md](customizing.md#measure-your-parts), regenerate the STL files — it takes a second.

Each variant has three parts:

| File | Orientation on the bed | Approx. PETG | Approx. time |
|---|---|---|---|
| `tray.stl` | bottom down, as exported | 26 g | 1 h |
| `lid.stl` | outer (top) face down, as exported | 11 g | 25 min |
| `nose.stl` | flat back face down, LED hole up, as exported | 1 g | 5 min |

(Figures are for `default`; `liion` needs tray ≈ 23 g / 51 min, lid ≈ 10 g / 23 min, nose ≈ 1 g, and
`liion_compact` tray ≈ 21 g / 46 min, lid ≈ 9 g / 20 min. Times are a rough estimate for a 0.4 mm nozzle at
moderate speed.)
`assembly.stl` is the whole device with the components drawn as blocks, for viewing only — do not print it.

The STL files are already in print orientation. None of them needs supports: the small horizontal holes
(hinge bolt, LED wires) are teardrops, the nut pocket has a flat top, the heat-set insert pocket in the right
cheek (`liion_inserts`) is a teardrop with a flat top (a ~1.9 mm bridge), and everything else that hangs is a
short bridge — the USB-C window (~8 mm), the foot recesses (8 mm), the optional IR window (6 mm) — or a ledge
under 2 mm.

In the `liion_compact` lid the screw counterbores face the bed. The floor of each counterbore is printed in the air
over it as a stepped bridge: the first layer leaves a 3.4 mm slot across the counterbore, the second a 3.4 mm
square, then the round screw hole follows. Each layer bridges onto the one below it, so no supports are needed, and
the hole stays open: there is nothing to drill out. The steps assume 0.2 mm layers, so print at least the first
3.6 mm of the lid at 0.2 mm.

## Print settings

- Material: PETG (preferred, it is less brittle for the hinge and the lid fit) or PLA.
- Nozzle 0.4 mm, layer 0.2 mm.
- Walls: 3–4 perimeters (the case walls are 2.4 mm), 5 top and 5 bottom layers, 20–30 % infill.
- Nose: 100 % infill or 5 perimeters — it is small and takes the hinge clamping force.
- Supports: off. Brim: not needed.
- Elephant-foot compensation 0.1–0.2 mm helps the lid, which prints top face down and has to fit over the
  wall tongue with a 0.2 mm gap.
- The default bed check is 180 × 180 mm; the largest part (`xiao_ir_lid` tray) is 124 × 54 mm.

## What to buy

| Part | Qty | Notes |
|---|---|---|
| Controller board | 1 | SuperMini nRF52840 / nice!nano v2, or Seeed XIAO nRF52840 |
| Battery | 1 | 3×AA side-by-side holder with leads (default), or see the table above |
| Slide switch SS12D00 | 1 | body 8.6 × 3.6 × 3.5 mm, no mounting ears; the suffix is the lever length — G4 (4 mm) sticks out 2.8 mm, G3 only 1.8 mm |
| Schottky diode 1N5817 or BAT43 | 1 | AA/AAA only, goes in the battery + wire; never with a Li-ion cell |
| Tact switch 6 × 6 mm, 5 mm tall | 1 | RST, pressed with a paperclip through the lid |
| IR LED 5 mm, 940 nm | 1 (2 for `full`) | narrow beam (±10–20°) gives the best range |
| M3 × 20 bolt, ISO 4762 / DIN 912 | 1 | nose hinge; M3 × 30 for the two-LED nose |
| M3 nyloc nut, DIN 985 | 1 | sits in the pocket of the right cheek |
| Self-tapping screw for plastic, 3 × 10 mm, pan head | 2 | lid (not needed for the snap lid) |
| Stick-on rubber feet, Ø ≤ 8 mm, ~3 mm thick | 4 | go into the recesses under the case |
| Silicone wire 28–30 AWG, heat-shrink | | |
| IR receiver VS1838B / TSOP38238 | 1 | optional, bare 3-pin part, not a module on a PCB |
| Perfboard 15 × 10 mm, small NPN transistor or MOSFET, resistors | | optional LED driver |
| Thin foam pad | | optional, on top of the battery holder or cell against rattling |

The `check.py` report prints the exact bolt length and screw list for each variant.

For `liion`, replace the holder and the diode with a LiPo 103450 cell with a protection board and leads. It must
fit 51 × 34.5 × 10.5 mm including the board. Many 103450 cells with a protection board are listed longer than
51 mm: check the length in the listing, board included. A longer cell needs `power_overrides`
([customizing.md](customizing.md#measure-your-parts)). The switch, button and hardware stay the same: M3 × 20 bolt
(DIN 912), M3 nyloc nut (DIN 985), two 3 × 10 mm pan-head self-tapping screws, four Ø 8 mm feet. Wiring and
safety rules: [power.md](../hardware/power.md#li-ion-supermini).

`liion_inserts` is `liion` with brass heat-set inserts instead of the nut and the self-tapping screws. Its
hardware:

| Part | Qty | Notes |
|---|---|---|
| Heat-set insert M3 × 5, OD 5 mm, knurled brass | 3 | two in the lid bosses, one in the right hinge cheek |
| M3 × 20 socket head screw, DIN 912 | 1 | nose hinge, threads into the cheek insert; M3 × 30 for the two-LED nose |
| M3 × 10 socket head screw, DIN 912 | 2 | lid |
| Threadlocker (Loctite 222 or 243, or nail polish), or an M3 spring washer | | optional, keeps the hinge from loosening |

No nut and no self-tapping screws. The cell, switch, button and feet are the same as for `liion`.

`liion_compact` takes exactly the same parts as `liion_inserts`: three inserts, the M3 × 20 hinge screw and two
M3 × 10 DIN 912 lid screws, whose heads end up flush in counterbores in the lid. The cell has to bring its leads
out of one short end (the protection board end), as 103450 cells usually do.

## Assembly

The picture `enclosure/out/<variant>/render_exploded.png` shows where everything goes;
`render_interior.png` shows the layout with the lid off. Insert variants also get `render_inserts.png`, close-up
sections through a lid boss and the hinge cheek.

1. **Heat-set inserts** (`liion_inserts` and other insert builds only; skip otherwise). Set a soldering iron,
   with an insert tip if you have one, to about 220 °C for PETG (190–200 °C for PLA).
   - *Lid bosses* (the two posts between the bays): stand the insert on the hole, narrow end down, and press it
     straight down with the iron, slowly and without forcing, until it is just below flush with the boss top.
     Take the iron away and at once press a flat cold metal object (the flat of a spanner, a steel ruler) on top
     to seat it square; trim any rim of pushed-up plastic with a knife. In `liion_compact` the boss tops are
     3.2 mm below the rim of the wall, 4 mm from the back and front walls: the lid reaches down to them with
     bosses of its own. A plain round iron tip fits; the seating object has to be narrower than 8 mm there (the
     flat end of a drill bit shank or a bolt head).
   - *Hinge cheek* (the right one, without the angle scale): the pocket is horizontal, so hold the iron
     horizontal and press the insert in from the right side, square to the cheek, until it is flush with the
     outer face. Do not push deeper: the thin wall behind the pocket must stay. While the plastic is still warm,
     put the nose between the cheeks and pass the hinge bolt through the left cheek and the nose into the
     insert to align it; let it cool, then take the bolt and the nose out again.
   - When everything is cold, run an M3 screw through each insert to clear plastic that flowed into the thread.
   - If you are not sure the 4.6 mm hole suits your inserts, print one test boss first (cut it out of
     `tray.stl` with the slicer's cut tool) and adjust `insert_hole_d`
     ([customizing.md](customizing.md#fit-clearances)).
2. **Test fit.** Put the lid on the tray (it drops onto the inner tongue of the wall), and slide the nose
   between the cheeks. If the lid is too tight, sand the lid rim or increase `fit_gap`
   ([customizing.md](customizing.md#fit-clearances)).
3. **Nut.** Press the M3 nyloc nut into the hexagonal pocket on the outside of the right cheek (the one
   without the angle scale). A drop of glue keeps it there. Skip this step for insert variants: the bolt
   threads into the cheek insert.
4. **LED.** Solder ~10 cm wires to the LED leads, insulate them with heat-shrink and note which wire is the
   anode. Push the LED, dome first, into the round hole in the back face of the nose until the flange stops
   on the step inside; the dome sticks out of the front. The wires come out of the back face. Fix the LED with a
   drop of glue or hot glue at the back.
5. **Nose.** Feed the LED wires through the hole in the front wall into the left part of the board bay. Place
   the nose between the cheeks, LED tube below the bolt hole and pointing away from the box, and push the M3
   bolt in from the left (scale) side through the cheek, the nose and the other cheek into the nut. Tighten until the nose holds any angle but still turns by hand.
   The nyloc nut keeps that setting. With a hinge insert the bolt threads into the insert instead, and nothing
   locks it: put a small drop of threadlocker on the last 3–4 threads of the bolt only, never flooding the
   plastic (or use an M3 spring washer under the head). Inside, run the LED wires back along the left side of
   the board bay into the channel between the bays, not across the antenna end of the board.
6. **Switch.** Solder wires to the switch, then drop it into the pocket in the right wall from above, lever
   first through the slot. The lid holds it down.
7. **Reset button.** Solder two wires to one pair of legs that switch (diagonal legs are always safe) and set the
   button on its post at the front of the board bay, plunger up, legs hanging down beside the post. The lid's
   guide tube holds it in place.
8. **Options.** IR receiver in the back wall: lower it into its cradle a little away from the wall, lens
   facing the wall and leads down, then push it forward until the lens sits in the round window; a wedge on the
   lid keeps it there. IR receiver in the lid: lay it on its back on the post, lens up and leads towards the
   front; the lid's hole goes over the lens. Driver: slide the perfboard down into the two slotted posts,
   components facing the board bay.
9. **Board.** Solder the wires to the board pads from the top. Lower the board into its bay a little forward,
   drop the antenna end onto the small shelf between the two guide posts, then slide it back so the USB-C
   receptacle enters the window in the back wall. A tooth on the lid stops it from sliding forward again. Do not
   route wires over the antenna end.
10. **Battery.** Put the holder into the left bay with its leads at the right end (towards the board). With
   AA/AAA cells, put the Schottky diode in the + lead (anode towards the battery) under heat-shrink: it stops
   the board's charger from feeding current into alkaline cells. Route the wires over the low middle part of the
   divider (it is full height only at its two ends) and along the channel between the bays. A Li-ion cell
   (`liion`, `li18650`) goes in the same way, leads at the right end. It connects straight to the board's
   battery pads through the switch, no diode. Do not pierce, crush or short the cell. On a SuperMini, flash the
   `-liion` firmware ([flash.md](../firmware/flash.md#release-files)).
   In `liion_compact` the cell lies front to back, with its lead end towards the back wall (the USB-C side). Run
   the wires along the back wall to the right back corner of the bay, then forward between the cell and the
   divider, past the rear lid boss, and over the low part of the divider into the channel. Keep them flat against
   the cell: there is 1.5 mm at the back and on the right.
11. **Lid.** Check that no wire sits over a lid finger or the top of the switch, close the lid and drive the two
   screws in until snug. Do not overtighten: the pilot holes are in plastic. With inserts, use the two M3 × 10
   socket head screws and tighten them snug only. In `liion_compact` the heads sink into the lid and end
   0.2 mm below its top; the bosses under the lid sit on the tray bosses. The snap lid clicks in at three points;
   to open it, lift the edge near the left wall first.
12. **Feet.** Stick the four feet into the recesses under the case.

## Aiming the nose

The nose turns from 0° (beam level) to 90° (beam straight up). The left cheek has ticks every 15°, long ones at
0°, 45° and 90°; compare them with the LED tube. Rough settings for the default case (sensor height measured from
the table, distance from the LED to the TV sensor):

| Distance | Sensor at 30 mm | Sensor at 50 mm | Sensor at 80 mm |
|---|---|---|---|
| 50 mm | 21° | 38° | 54° |
| 100 mm | 11° | 22° | 35° |
| 150 mm | 8° | 15° | 25° |

`check.py` prints the same table for every variant. Start there, then fine-tune by watching the TV react; an
IR LED is visible as a faint purple glow through a phone camera.

## Reflashing and reset

The USB-C receptacle is reachable through the back wall. A recess on the outside thins the wall around it
(to 0.8 mm for the SuperMini, 1.0 mm for the XIAO) so the receptacle face is within 0.3 mm of the recess floor
and a normal cable plug seats fully.

To enter the bootloader, double-press the reset button with a straightened paperclip through the small hole in
the lid.

Li-ion builds charge through the same receptacle, with the switch ON. The board's charge LED cannot be seen
through the lid: check the level in the app after unplugging ([power.md](../hardware/power.md#charging)).
