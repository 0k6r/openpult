#include "battery_guard.h"

static bool plausible(const struct battery_guard_cfg *cfg, uint32_t stack_mv)
{
	return stack_mv >= (uint32_t)BATTERY_GUARD_FLOOR_CELL_MV * cfg->cells;
}

bool battery_guard_boot_ok(const struct battery_guard_cfg *cfg, uint32_t stack_mv,
			   bool usb_present)
{
	return usb_present || !plausible(cfg, stack_mv) ||
	       stack_mv >= (uint32_t)cfg->resume_cell_mv * cfg->cells;
}

enum battery_guard_verdict battery_guard_sample(struct battery_guard *g,
						const struct battery_guard_cfg *cfg,
						uint32_t stack_mv, bool usb_present,
						uint32_t now_s)
{
	if (usb_present || stack_mv >= (uint32_t)cfg->cutoff_cell_mv * cfg->cells) {
		battery_guard_reset(g);
		return BATTERY_GUARD_OK;
	}
	if (!plausible(cfg, stack_mv)) {
		return BATTERY_GUARD_INVALID;
	}
	if (g->low == 0 || now_s - g->last_s >= cfg->min_gap_s) {
		if (g->low < UINT8_MAX) {
			g->low++;
		}
		g->last_s = now_s;
	}
	return g->low >= cfg->samples ? BATTERY_GUARD_OFF : BATTERY_GUARD_CONFIRM;
}

enum battery_guard_action battery_guard_decide(struct battery_guard *g,
					       const struct battery_guard_cfg *cfg,
					       uint32_t stack_mv, bool usb_present,
					       uint32_t now_s, uint32_t activity, bool busy)
{
	if (activity != g->activity) {
		g->activity = activity;
		battery_guard_reset(g);
	}

	switch (battery_guard_sample(g, cfg, stack_mv, usb_present, now_s)) {
	case BATTERY_GUARD_CONFIRM:
		return BATTERY_GUARD_RECHECK;
	case BATTERY_GUARD_OFF:
		return busy ? BATTERY_GUARD_RECHECK : BATTERY_GUARD_POWER_OFF;
	default:
		return BATTERY_GUARD_IDLE;
	}
}

void battery_guard_reset(struct battery_guard *g)
{
	g->low = 0;
	g->last_s = 0;
}
