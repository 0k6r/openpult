/* Deep-discharge cutoff for Li-ion cells: when to power off, whether to boot. Pure C
 * (host tests). */
#ifndef BATTERY_GUARD_H_
#define BATTERY_GUARD_H_

#include <stdbool.h>
#include <stdint.h>

/*
 * Readings below this per cell are not a cell powering the board, and count as a failed
 * measurement. A board run from 3V3 with no cell reads near 0 mV (the BAT divider pulls
 * the node down); a protected cell disconnects itself at about 2.4 V. 500 mV below the
 * lowest cutoff Kconfig allows (2500 mV), so a cell that has run below every cutoff
 * still reads as low.
 */
#define BATTERY_GUARD_FLOOR_CELL_MV 2000

struct battery_guard_cfg {
	uint16_t cutoff_cell_mv; /* readings below this are low */
	uint16_t resume_cell_mv; /* without USB, boot only at or above this */
	uint8_t cells;
	uint8_t samples;    /* counted low readings that power off */
	uint16_t min_gap_s; /* a low reading counts this long after the last counted one */
};

struct battery_guard {
	uint8_t low;       /* counted low readings in a row */
	uint32_t last_s;   /* when the last one was counted */
	uint32_t activity; /* IR sections started, as of the last battery_guard_decide() */
};

enum battery_guard_verdict {
	BATTERY_GUARD_OK,
	/* below BATTERY_GUARD_FLOOR_CELL_MV: ignored, the count stays as it was */
	BATTERY_GUARD_INVALID,
	/* low, not confirmed yet: measure again after min_gap_s */
	BATTERY_GUARD_CONFIRM,
	/* confirmed; stays so for every further low reading */
	BATTERY_GUARD_OFF,
};

enum battery_guard_action {
	BATTERY_GUARD_IDLE,      /* measure again after the normal period */
	BATTERY_GUARD_RECHECK,   /* measure again after min_gap_s */
	BATTERY_GUARD_POWER_OFF, /* power off now */
};

/* With USB, or from an implausible reading, the bridge boots. */
bool battery_guard_boot_ok(const struct battery_guard_cfg *cfg, uint32_t stack_mv,
			   bool usb_present);

/* One idle reading. With USB present nothing is low, and the count starts over. */
enum battery_guard_verdict battery_guard_sample(struct battery_guard *g,
						const struct battery_guard_cfg *cfg,
						uint32_t stack_mv, bool usb_present,
						uint32_t now_s);

/*
 * One reading taken with no IR on air. activity: IR sections started so far; a change
 * since the last call starts the count over (the cell sags under the LED and recovers
 * afterwards). busy: IR queued or on air, learning, or a client pairing; a confirmed
 * cutoff waits for it.
 */
enum battery_guard_action battery_guard_decide(struct battery_guard *g,
					       const struct battery_guard_cfg *cfg,
					       uint32_t stack_mv, bool usb_present,
					       uint32_t now_s, uint32_t activity, bool busy);

/* Clears the count; activity is kept. */
void battery_guard_reset(struct battery_guard *g);

#endif /* BATTERY_GUARD_H_ */
