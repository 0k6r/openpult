# Power

The nRF52840 can run from 1.7–3.6 V on `VDD`, or from 2.5–5.5 V on `VDDH` through its internal regulator
("high-voltage mode"). The SuperMini's `B+` pin is `VDDH`, which makes a 3-cell pack the simplest supply.

## Options

| Supply | Board input | Firmware configuration | Notes |
|---|---|---|---|
| **3×AA alkaline + Schottky diode** (recommended) | SuperMini `B+` | default (`CELLS=3`, `DIODE_MV=250`) | 2.75–4.6 V on `VDDH`; 1–3 years |
| **3×AAA alkaline + diode** | SuperMini `B+` | default | same voltages, ~40 % of the AA capacity |
| **3×NiMH + diode** | SuperMini `B+` | default | 3.3–4.0 V; the alkaline curve shows ~35 % for a full NiMH pack — fine as a trend |
| **1 Li-ion / LiPo cell with protection board** | SuperMini `B+` (no diode), XIAO `BAT`, Feather JST | `CONFIG_OPENPULT_BATT_LI_ION=y`, `CELLS=1`, `DIODE_MV=0`: `liion.conf` or the `-liion` release file for the SuperMini, preset for XIAO and Feather | recharged by the board's charger over USB; cutoff below 3.20 V; [details](#li-ion-supermini) |
| **USB** (charger, TV USB port) | USB connector, dongle | `CONFIG_OPENPULT_USB_POWERED=y` (preset for the dongle) | Status reports external power; a TV port may switch off with the TV |

**Never use:**

- **4 alkaline cells** (6.4 V fresh) or anything else above 5.5 V on `VDDH`;
- **lithium AA/AAA primary cells** (Li-FeS2, "Ultimate Lithium"): 1.8 V per cell fresh, 5.4 V for three — the
  absolute limit is a few hundred millivolts away, and the voltage stays flat until the cell is empty, so the
  battery gauge is useless;
- AA/AAA cells on `B+` **without** the diode: the board's charger would push current into them;
- a Li-ion cell **without** a protection board;
- a Li-ion cell **together with** AA cells, or a Li-ion cell on `B+` **through** the diode (it could never be
  charged).

## 3×AA wiring (SuperMini)

```
 + 3×AA ──► SS12D00 switch ──►|── B+        Schottky diode, anode (no band) to the battery,
 − 3×AA ─────────────────────────── GND     cathode (band) to B+
```

The diode does two jobs:

1. **Reverse-polarity protection** for cells inserted the wrong way.
2. **Blocks the on-board Li-ion charger.** nice!nano-style boards charge `B+` to 4.2 V whenever USB is connected
   (e.g. while flashing). Without the diode that current would flow into the alkaline cells, which then leak or
   swell. With the diode the board simply runs from USB.

Use a Schottky diode rated for the peak LED current: **1N5817** or **SS14** (1 A) for any transmitter, **BAT43**
(200 mA) is enough for a GPIO-driven LED. Its forward drop is ~0.1 V in idle and ~0.2–0.3 V at the milliamps the
chip draws while measuring; the firmware adds `CONFIG_OPENPULT_BATT_DIODE_MV` (250 mV) to the measured `VDDH`, so
the reported voltage is a slight overestimate of the pack.

## Li-ion (SuperMini)

```
 + LiPo ──► SS12D00 switch ──── B+        protected cell, no diode
 − LiPo ──────────────────────── GND
```

One LiPo cell goes straight to `B+` through the switch. The board's charger charges it over USB-C. Pins and
the rest of the board: [wiring.md](wiring.md#minimal-li-ion). The `liion` case takes a 103450 cell of at most
51 × 34.5 × 10.5 mm including its protection board ([printing.md](../enclosure/printing.md#what-to-buy)). Many
103450 cells with a protection board are listed longer than 51 mm: check the length in the listing, board
included. A longer cell needs `power_overrides` ([customizing.md](../enclosure/customizing.md#measure-your-parts)).

Firmware: build with `-DEXTRA_CONF_FILE=liion.conf` ([build.md](../firmware/build.md#3-build)) or flash
`openpult-promicro_nrf52840-liion-release.uf2` ([flash.md](../firmware/flash.md#release-files)). It selects the
Li-ion curve, one cell, no diode offset and the deep-discharge cutoff. From firmware 2.1.0 the bridge reports a
rechargeable battery: the app then says "Battery" and asks you to charge it over USB when it runs low.

Rules:

- Use only a cell with a protection board. It is the last safeguard after the firmware cutoff.
- Keep the switch ON while charging. The switch sits between the cell and `B+`, so with it off the charger cannot
  reach the cell.
- Flash only the `-liion` firmware on this build. The 3×AA firmware has no cutoff, and its gauge shows about 30 %
  on an empty cell.
- Never fit AA or AAA cells to this wiring: there is no diode to block the charger.
- Do not pierce, crush or short the cell. Solder and insulate one lead at a time.

### Charging

Plug a USB-C charger or a computer into the board, with the switch ON. The board is expected to charge at about
100 mA, as nice!nano-style boards do; this is not measured on every clone, see [bench checks](#bench-checks). At
100 mA a 2000 mAh cell needs about 22–24 h from empty, and a monthly top-up 1–2 h.

Expect the gauge to read high while USB is connected: it then measures the charger's voltage on `B+`, not the
resting cell. For a real reading, unplug USB and open the app; the bridge measures when a phone connects.

### Battery life (estimates)

- The bridge itself draws the same as on AA: 0.7–2.3 mAh/day, or 21–69 mAh/month (see *Energy budget* below).
- Self-discharge and the protection board add to that: ≈ 40–130 mAh/month in total.
- A 2000 mAh cell would last ~15–45 months on paper. A top-up every 6–12 months is realistic.
- *Battery low* starts at 3.50 V, about 5 % or 100 mAh left. That gives roughly one to a few months of warning.

### Deep-discharge cutoff

Every Li-ion build that is not USB-powered has it: the SuperMini with `liion.conf`, the XIAO and the Feather.

- Below 3.20 V per cell the bridge switches itself off. It needs two idle readings at least 30 s apart, with no IR
  activity in between. It never cuts off while USB is present, and waits for learning or a pairing to finish (until the bond is saved).
- It stops advertising, disconnects phones and stops IR, then the chip enters System OFF. The saved bridge stays
  in the app, but the app cannot reach it: it shows *Connecting…*, and a button press reports that the bridge
  isn't responding. Once USB wakes it, the app reconnects without pairing again.
- Readings come every 10 minutes, so the cutoff follows within ~10.5 min of crossing 3.20 V.
- To wake it, plug in USB with the switch ON. The bridge starts and the cell charges.
- Reset or a switch cycle also starts it, but without USB only at ≥ 3.30 V. Below that it turns off again at once.
  A resting cell recovers only 30–80 mV, so a reset cannot buy another short run.
- If plugging in does not wake it or the cell does not charge, check:
  - the switch must be ON: with it OFF the cell is cut off from the board and its charger;
  - the cable and the charger: try another cable, or a computer's USB port;
  - a USB-C charger on a C-to-C cable: some clones may lack the 5.1 kΩ CC resistors on the USB-C receptacle, and
    such a charger then supplies no 5 V. Try a USB-A charger or port with an A-to-C cable.

  If the bootloader's USB drive has appeared on this board, USB 5 V does reach the chip's `VBUS` pin, which is
  how the firmware sees USB, so its routing is not the cause.
- In System OFF the cell still drains slowly (protection board, self-discharge, board leakage), so charge it soon.
  On the Feather the NeoPixel and the VBAT divider keep drawing ~0.5–1 mA ([boards.md](boards.md)).

3.20 V is 100 mV below the gauge's 0 % (3.30 V). It stays above typical protection-board trip points (~2.4–3.0 V)
and the 2.5 V `VDDH` minimum, with room for the ADC tolerance of about ±100 mV. Both thresholds are Kconfig options
([configuration.md](../firmware/configuration.md#openpult-options)).

### Bench checks

Not everything above is verified on every clone. Check once per board, before closing the case; how to put the
meter in: [measuring-current.md](../usage/measuring-current.md).

1. **Charge current.** Meter on the mA range in the cell's + lead, switch ON, USB plugged in. Expect about 100 mA
   on a part-charged cell, falling towards zero near 4.2 V. No current means the switch is off or there is no
   charger.
2. **Idle current.** USB unplugged: 20–90 µA, as on AA.
3. **Cutoff and wake-up.** Build a test firmware that cuts off at any normal cell voltage:

   ```sh
   west build -p -b promicro_nrf52840/nrf52840/uf2 -d firmware/build-cutoff firmware -- \
     -DEXTRA_CONF_FILE=liion.conf -DCONFIG_OPENPULT_BATT_CUTOFF_MV=4300 -DCONFIG_OPENPULT_BATT_RESUME_MV=4300
   ```

   - Keep the meter shorted with its jumper except while you read the System OFF current.
   - Flash it and switch on with USB plugged in. The bridge must keep running.
   - Unplug USB. Within ~11 min the bridge must switch off: a button press in the app reports that the bridge
     isn't responding. Note the current: it must be well below the idle value.
   - Short the meter, then plug USB in. The bridge must start, and the app must reconnect without pairing again.
   - Unplug USB and press reset. The bridge must stay off.
4. Flash the normal `-liion` firmware again.

## Battery gauge

Measured with the SAADC at boot, when a phone connects, and every 10 minutes, never while transmitting (the LED
current sags the cells). Alkaline curve per cell: 1.50 V → 100 %, 1.30 V → 60 %, 1.20 V → 35 %, 1.10 V → 15 %,
1.00 V → 0 %; Status raises *battery low* below 1.10 V per cell. Li-ion curve: 4.20 V → 100 %, 4.00 V → 80 %,
3.87 V → 60 %, 3.78 V → 40 %, 3.70 V → 20 %, 3.60 V → 8 %, 3.30 V → 0 %; *battery low* below 3.50 V. The chip
keeps working down to 2.5 V on `VDDH` (≈ 0.92 V per cell for 3×AA after the diode), but the IR output weakens as
`VDD` follows the falling supply.

## Energy budget (SuperMini, 3×AA, GPIO-driven LED)

| State | Current | Per day | Charge per day |
|---|---|---|---|
| Idle, advertising every 546 ms | 20–90 µA (clone dependent) | ~23.5 h | 0.5–2.1 mAh |
| Connected (app open, plus up to 10 min after the last command) | 150–300 µA | ~30 min | 0.1–0.15 mAh |
| Transmitting (CPU, crystal, LED) | 3–5 mA | 100 presses × 0.25 s | ~0.03 mAh |
| **Total** | | | **≈ 0.7–2.3 mAh** |

Alkaline AA cells deliver roughly 2000–2500 mAh at these currents, so the pack lasts well beyond a year; idle
current dominates. Measure yours: [measuring-current.md](../usage/measuring-current.md). A transistor driver
(100–300 mA bursts) adds about 0.3–1 mAh per 100 presses.

The firmware helps by advertising slowly (152.5 ms for 30 s after power-on or disconnect, then 546.25 ms),
dropping connections idle for 10 minutes, turning on the crystal oscillator only while transmitting, powering the
receiver only while learning, and having no console, USB or logging in the production build.
