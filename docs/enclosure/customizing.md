# Customizing the enclosure

The enclosure is a parametric Python model (no CAD program needed). Every size lives in
[`enclosure/params.py`](../../enclosure/params.py); the geometry is built with
[manifold3d](https://github.com/elalish/manifold) and checked automatically before you print.

## Setup

Python 3.13 or newer. From the repository root:

```sh
cd enclosure
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Building

| Command | What it does |
|---|---|
| `.venv/bin/python build.py` | writes STL files for `default`, `xiao`, `liion`, `liion_inserts`, `liion_compact` into `out/<variant>/` |
| `.venv/bin/python build.py --all` | every variant |
| `.venv/bin/python build.py --variant aaa` | one variant (the option can be repeated) |
| `.venv/bin/python check.py` | checks every variant, prints a report, exits with 1 on failure |
| `.venv/bin/python render.py [--all]` | PNG previews into `out/<variant>/render_*.png` |
| `.venv/bin/python -m pytest tests` | the test suite (all variants) |

For each variant, `build.py` writes `tray.stl`, `lid.stl` and `nose.stl` in print orientation, plus
`assembly.stl` for viewing. It reloads every STL to make sure it is still a closed solid.

## Variants, boards and batteries

A variant is a name plus a set of parameter overrides, defined in `VARIANTS` in `params.py`:

```python
VARIANTS = {
    "default": {},
    "xiao": {"board": "xiao"},
    "liion": {"power": "lipo103450"},
    ...
    "liion_inserts": {"power": "lipo103450", "lid_fastening": "inserts", "hinge_fastening": "insert"},
    "liion_compact": {"power": "lipo103450", "lid_fastening": "inserts", "hinge_fastening": "insert",
                      "power_orient": "y", "lid_screw_flush": True},
}
```

Board presets (`BOARDS`):

| Key | Board | PCB, mm | USB-C | Notes |
|---|---|---|---|---|
| `supermini` | SuperMini nRF52840, nice!nano v2 and other Pro Micro–size nRF52840 boards | 18.0 × 33.3 × 1.6 | mid-mount, sticks out 0.8 mm | RST is an edge pad, so the case has an external reset button |
| `xiao` | Seeed XIAO nRF52840 / nRF52840 Sense | 17.8 × 21.0 × 1.2 | on top of the PCB, sticks out 1.2 mm | BAT± pads are on the bottom; the board has its own reset button next to USB-C |

Power presets (`POWERS`):

| Key | Source | Block, mm (X × Y × H) | Chemistry |
|---|---|---|---|
| `aa3` | 3×AA side-by-side holder with leads | 58 × 48 × 16 | alkaline/NiMH, needs the Schottky diode |
| `aaa3` | 3×AAA side-by-side holder | 53 × 38 × 13.5 | alkaline/NiMH, needs the diode |
| `lipo103450` | flat LiPo 103450 with protection board | 51 × 34.5 × 10.5 (+1 mm headroom) | Li-ion, charged by the board over USB-C |
| `li18650` | 1×18650 holder with leads | 76 × 21 × 19 | Li-ion, charged by the board over USB-C |

The boards charge a single Li-ion cell through their battery pads (SuperMini / nice!nano at about 100 mA, not
measured on every clone; XIAO at 50 or 100 mA). Use a cell with a protection circuit. Alkaline or NiMH packs must
not see that charge current, which is why AA/AAA builds have the series diode. Li-ion firmware and safety rules:
[power.md](../hardware/power.md#li-ion-supermini).

To make your own combination, add an entry to `VARIANTS`:

```python
VARIANTS["xiao_aaa"] = {"board": "xiao", "power": "aaa3", "ir_rx": "back"}
VARIANT_NOTES["xiao_aaa"] = "XIAO + 3×AAA + IR receiver"
```

then run `build.py --variant xiao_aaa` and `check.py --variant xiao_aaa`. New variants are picked up by the
tests automatically.

## Measure your parts

These parts vary between makers. Measure yours with calipers and override the preset:

| What | Parameter | Default | How to measure |
|---|---|---|---|
| Battery holder length / width / height | `power_overrides={"l", "w", "h"}` | 58 / 48 / 16 | outer body, without the leads; length is along the cells |
| PCB length | `board_overrides={"pcb_l": ...}` | 33.3 | from the USB-C edge to the far edge, **to ±0.2 mm**: the board is held between the back wall and a tooth on the lid, and the receptacle only reaches 0.6 mm into the wall window |
| PCB width / thickness | `pcb_w`, `pcb_t` | 18.0 / 1.6 | |
| USB-C overhang | `usb_overhang` | 0.8 | how far the receptacle sticks out past the PCB edge |
| USB-C height position | `usb_z0_rel` | −1.55 | receptacle bottom relative to the PCB top: 0 for a top-mount receptacle, about −1.5 for a mid-mount one |
| Component height | `top_h`, `bottom_h` | 3.0 / 1.5 | tallest part on top, solder joints and wires underneath |
| Switch | `sw_l`, `sw_w`, `sw_h`, `sw_lever_len` | 8.6, 3.6, 3.5, 4.0 | the SS12D00 "G3/G4/G5" suffix is the lever length in mm |
| LED | `led_d`, `led_flange_d`, `led_len` | 5.0, 5.9, 8.6 | flange diameter decides the channel the LED slides through |

Example — a 57 mm holder that is 17.5 mm tall and a board that is 33.0 mm long:

```python
# params.py
VARIANTS["mine"] = {
    "power_overrides": {"l": 57.0, "h": 17.5},
    "board_overrides": {"pcb_l": 33.0},
}
```

The case grows or shrinks around the parts; `check.py` tells you if something no longer fits (for example
the 25 mm height limit with a tall 18650 holder).

## Adding a board

Add a `BoardSpec` to `BOARDS`. The model assumes a rectangular board with USB-C on one short edge and the
antenna at the other; the board lies flat with USB-C towards the back wall.

```python
BOARDS["myboard"] = BoardSpec(
    label="My nRF52840 board",
    pcb_w=20.0, pcb_l=30.0, pcb_t=1.0,   # mm
    top_h=2.5, bottom_h=1.5,             # keep-out above and below the PCB
    usb_overhang=0.5, usb_z0_rel=0.0,    # top-mount receptacle
    shelf_w=9.0,                         # support under the antenna edge, keep it between the pin rows
    press_len=1.2,                       # strip at the antenna edge the lid finger presses on — keep it free of parts
    antenna_len=6.0,
)
```

How the board is held: the USB-C receptacle sits in a window in the back wall (0.25 mm clearance), the antenna
end rests on a narrow shelf between two guide posts, and two fingers on the lid press on the receptacle and on
the last `press_len` mm of the PCB. A tooth on the lid (`tooth_gap` behind the board) stops the board from
sliding away from the window; `check.py` makes sure the receptacle stays at least `usb_min_engage` deep in the
window even when the real board is `pcb_l_tol` shorter than `pcb_l`. If
your board has parts within `press_len` of the antenna edge, make `press_len` smaller or narrow the finger
with `finger_w`.

## Adding a power source

Add a `PowerSpec` to `POWERS`: the bounding block of the holder or battery, the number and mass of cells (used
for the balance check) and the chemistry:

```python
POWERS["aa2"] = PowerSpec("2×AA holder", 58.0, 32.0, 16.0, cells=2, cell_mass=23.0,
                          holder_mass=6.0, chemistry="alkaline")
```

The power block sits in the back-left corner with `power_gap` around it and `power_lead_gap` (1.5 mm) at the
right end, where holders usually bring out their leads. When it is narrower than the case, a low fence keeps it
in place. The divider to the right is full height only at its ends, so leads can cross it anywhere. With
`power_orient="y"` the block is turned: `l` runs from the back wall to the front, the leads come out at the back
wall, and `power_lead_gap` is left both at the back and on the right, where the leads run forward to the divider.

## Options

| Parameter | Values | Effect |
|---|---|---|
| `lid_fastening` | `"screws"` (default), `"inserts"`, `"snaps"` | two self-tapping screws into bosses between the bays; two M3 × 10 socket head screws (DIN 912) into M3 × 5 × OD 5 heat-set inserts in Ø8 mm bosses (`insert_boss_d`; the spine widens to match, so the case gets 1.5 mm longer); or three snap hooks |
| `hinge_fastening` | `"nut"` (default), `"insert"` | the hinge bolt ends in a nyloc nut in a hex pocket of the right cheek, or threads into a heat-set insert pressed into the right cheek from outside; the right cheek is then 6.5 mm thick (insert + `insert_extra_depth` + `insert_seat`), and the bolt length is picked so it engages at least `hinge_engage_min` (4 mm) of the insert: M3 × 20, or M3 × 30 for two LEDs (sticking out 2.8 mm). If the next standard length would stick out more than `hinge_protrusion_max` (3 mm), the right cheek gets thicker instead, so the tip ends flush |
| `ir_rx` | `None` (default), `"back"`, `"lid"` | IR receiver for learning codes from the original remote: a Ø6 mm window in the back wall (receiver stands up, lens facing the user) or in the lid (receiver lies on its back, lens up) |
| `driver` | `False` (default), `True` | slots for a 15 × 10 mm perfboard that stands upright, components ≤ 6 mm on one side |
| `led_count` | 1 (default), 2 | wider nose with two LEDs 7 mm apart (`led_pitch`) for more range; drive them through the transistor driver |
| `reset_button` | `True` (default), `False` | external 6 × 6 mm button under a paperclip hole in the lid; the XIAO also has its own button |
| `power_orient` | `"x"` (default), `"y"` | the power source lies along the case with its leads towards the spine, or turned front to back with its leads at the back wall. A long flat cell turned this way makes the case shorter and a little deeper (`liion_compact`: 71.3 × 57.8 mm instead of 87.8 × 53.8). The leads get `power_lead_gap` at the back and on the right; `check.py` treats them as a `power_lead_t` (1.2 mm) bundle lying against the cell |
| `lid_screw_flush` | `False` (default), `True` | only with `lid_fastening="inserts"`: the two M3 socket head screws sit in counterbores, their heads `cbore_sink` (0.2 mm) below the lid top. The tray bosses end lower by the counterbore depth (3.2 mm) and bosses on the lid underside reach down to them, so the insert and the M3 × 10 screw keep their engagement |
| `cbore_d`, `cbore_sink`, `cbore_seat` | 6.0, 0.2, 2.0 | counterbore diameter (for the 5.5 mm DIN 912 head), head top below the lid top, plastic under the head down to the bottom of the lid boss. A wider counterbore thins the wall of the lid boss around it; `check.py` wants two `nozzle` lines (0.8 mm) there, which the 8 mm boss gives up to `cbore_d` = 6.0 |
| `cbore_bridge` | `True` (default), `False` | prints the floor of each counterbore as a two-layer stepped bridge (a slot as wide as the screw hole, then a square), so the lid needs no supports; it assumes 0.2 mm layers (`layer`); with `False` the floor is a plain ring around the screw hole, which needs supports, and `check.py` fails |

The IR receiver and the driver share an extra 13 mm bay (`aux_w`) between the battery and the board, so the
case gets longer when either is enabled.

Flush lid screws need height: with an M3 × 10 screw the hole under the insert must stay 1 mm above the floor,
so the case cannot get lower than about 18.1 mm. With M3 × 8 screws `liion_compact` can come down to 16.9 mm:

```python
VARIANTS["liion_low"] = {**VARIANTS["liion_compact"], "interior_min_h": 12.5, "lid_screw_len": 8.0,
                         "cheek_r": 5.5, "nose_axis_z": 10.9}
```

The smaller cheeks let the hinge axis stay at 10.9 mm with the cheeks still below the lid top; any lower and the
nose at 0° reaches below the bottom of the case, which `check.py` rejects. `check.py` passes this variant with no
margin to spare (at 0° the nose comes down to the bottom of the case, and only the feet keep it off the table),
and it has not been printed.

## Nose height and angle

- `nose_axis_z` — height of the hinge axis. By default it is 13 mm, or lower for flat cases so that the
  cheeks stay below the lid top. The LED axis is `led_offset` (6 mm) below the hinge axis at 0°.
- `nose_back_gap` — gap between the knuckle and the front wall; 1.5 mm keeps the knuckle clear of the wall over
  the full 0–90° range.
- `nose_angle` — only used for the assembly preview and `assembly.stl`.
- `nose_x`, `wire_x_off` — the nose sits in line with the LED wire passage, 3 mm from the left edge of the board
  bay, so the wires run down the left side of the bay instead of across the antenna end.
- `nose_check_angles` — angles at which the checks look for collisions (every 2.5°).
- `led_beam_half` — half-angle of the beam cone that must stay clear of the case (10° by default).
- `cheek_t`, `hinge_gap` — cheek thickness and the knuckle-to-cheek gap that the bolt closes up for friction.

The check report has a table with the angle you need for a given sensor height and distance.

## Fit clearances

| Parameter | Default | Where |
|---|---|---|
| `fit_gap` | 0.2 | lid rim around the wall tongue |
| `power_gap` | 0.5 | battery holder to the walls (the headroom above it is the preset's `top_gap`) |
| `board_side_gap`, `board_end_gap` | 0.3, 0.2 | PCB to guides and back wall |
| `usb_window_gap` | 0.25 | around the USB-C receptacle |
| `usb_wall_thin` | auto | wall left behind the outside plug recess; by default it is thinned (down to `usb_wall_min`, 0.8 mm) until the receptacle face is flush with the recess |
| `press_gap` | 0.1 | lid fingers above the PCB, receptacle, switch |
| `hinge_gap` | 0.1 | nose to each cheek |
| `sw_gap`, `sw_slot_gap` | 0.15, 0.3 | switch in its pocket, lever in its slot |
| `led_bore` | 5.1 | grip for the 5 mm LED body |
| `m3_hole`, `pilot_d` | 3.2, 2.5 | hinge bolt hole, lid screw pilot hole |
| `insert_hole_d` | 4.6 | pocket for a heat-set insert with OD 5 mm: 4.7 if the insert will not start, 4.5 if it ends up loose |
| `insert_boss_d` | 8.0 | lid boss around an insert; `check.py` wants `insert_wall_min` (1.6 mm) of plastic around the pocket |
| `insert_recess` | 0.2 | insert top below the boss top, so the lid sits on plastic, not on brass |

If your printer prints holes small or parts fat, raise the gaps by 0.1 mm rather than scaling the model.

## Printer

`bed_x`, `bed_y` (180 × 180 by default) and `bed_margin` are used by the fit check. `max_overhang_deg` (45°),
`max_bridge` (10 mm, supported at both ends) and `max_cantilever` (2 mm, supported on one side) set what the
overhang check accepts.

## What the checks verify

`check.py` runs for every variant (and `pytest` repeats it):

- each printed part is a valid manifold, watertight after vertices are merged (as a slicer reads the STL), a
  single body with positive volume;
- each part fits the bed in its print orientation; every down-facing area steeper than 45° is either a bridge
  no longer than `max_bridge` or a one-sided ledge no longer than `max_cantilever`;
- the case is at most 25 mm tall without the nose;
- parts and components do not overlap in the assembly, with the nose every 2.5° from 0 to 90°;
- 25–40 named clearances (battery to walls and lid, USB-C to window, lever to slot, nose to wall and lid, the
  LED wire path, and so on) are at least the required value, and components keep at least 0.3 mm from each
  other; the parts that hold something (lid fingers, hinge cheeks) are also no farther than the press gap plus
  `hold_max_extra`;
- the USB-C receptacle stays in its wall window with the board pushed against the lid tooth;
- the switch lever sticks out of the wall;
- the ±10° beam cone misses the case, the lid, the nose and the hardware at every angle from 0° to 90°;
- the nose never goes below the bottom of the case;
- the USB-C receptacle face is no more than 0.3 mm behind the plug recess, so the cable seats fully;
- no metal part comes closer than 4 mm to the antenna end of the board (2.5 mm for the small diode);
- with the batteries' mass included, the centre of mass is at least 8 mm inside the outline of the feet;
- with heat-set inserts (`lid_fastening="inserts"`, `hinge_fastening="insert"`): every pocket has at least
  `insert_wall_min` of plastic around it over the insert length; the boss hole stays at least 1 mm above the
  floor and the cheek pocket leaves at least 1 mm of shoulder; the lid screws go through the whole insert and
  stop at least 0.5 mm short of the bottom of the hole; the lid holes, insert pockets and tail holes are
  coaxial; the hinge bolt engages at least `hinge_engage_min` of its insert and sticks out no more than 3 mm;
- with flush lid screws (`lid_screw_flush`): the heads end 0–0.5 mm below the lid top, rest on their seats
  (neither hovering over them nor cutting into them) and have at least 0.2 mm around them in the counterbore;
  each lid boss rests on its tray boss and keeps `fit_gap` from the walls; the seat under the head is at least
  1.2 mm thick and, with the stepped bridge cut out of it, at least 85 % solid; the wall around each counterbore
  is at least two `nozzle` lines thick, and the two layers over it leave a slot and then a square (the stepped
  bridge), so the lid prints without supports;
- with a turned power source (`power_orient="y"`): the lead path (a `power_lead_t` bundle along the back and
  right faces of the cell, running forward past the rear lid boss) keeps at least 0.1 mm from the case and the lid.

## Layout and coordinates

X runs along the front edge (left to right when you look at the TV from behind the box), Y from the back wall
(facing the user, y = 0) to the front wall (facing the TV), Z up from the bottom of the case. Left to right:
power bay → spine (wiring channel with the diode, lid screw bosses) → optional aux bay (IR receiver, driver) →
board bay. The power source brings its leads out towards the spine, or, turned, at the back wall. The board's
USB-C is at the back wall, the slide switch is in the right wall near the front, the reset button is at the front
of the board bay, the LED wires come in at its front-left corner, and the nose is in front of that corner.

## Known limitations

- The components are bounding blocks taken from datasheets and shop listings, not exact models. Measure what
  you have — especially the battery holder and the board length.
- The lid fingers press on a 1.2 mm strip at the antenna end of the board. Check that your board has no parts
  there.
- The LED wires and the Schottky diode are only approximated as keep-out blocks; the wires still pass about 2 mm
  from the corner of the antenna end, and the lid finger sits right above it.
- The friction hinge relies on the bolt clamping the cheeks; on very smooth PLA a paper or rubber washer
  between the nose and a cheek adds grip.
- With `hinge_fastening="insert"` nothing locks the hinge bolt (there is no nyloc nut), so turning the nose can
  slowly loosen it. Put a drop of threadlocker on the last few threads, or an M3 spring washer under the head.
- The battery holder has 0.5 mm of play under the lid; a thin foam pad stops it rattling.
- With a turned cell the leads have 1.5 mm at the back and on the right. Thick leads, or a protection board that
  sticks out of the end of the cell, need a larger `power_lead_gap`.
- Only bare IR receivers fit, not receiver modules soldered to a small PCB.
- 18650 holders come 17.7–21.5 mm tall; above about 20 mm the case exceeds 25 mm and `check.py` reports it.
