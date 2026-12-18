#include "test.h"
#include "battery_guard.h"

static const struct battery_guard_cfg one_cell = {
	.cutoff_cell_mv = 3200,
	.resume_cell_mv = 3300,
	.cells = 1,
	.samples = 2,
	.min_gap_s = 30,
};

static void test_boot(void)
{
	CHECK(!battery_guard_boot_ok(&one_cell, 3299, false));
	CHECK(battery_guard_boot_ok(&one_cell, 3300, false));
	CHECK(battery_guard_boot_ok(&one_cell, 4200, false));
	CHECK(battery_guard_boot_ok(&one_cell, 2600, true));
	CHECK(battery_guard_boot_ok(&one_cell, 0, true));
	/* between cutoff and resume: running on stays allowed, booting is not */
	CHECK(!battery_guard_boot_ok(&one_cell, 3250, false));
}

static void test_two_low_readings(void)
{
	struct battery_guard g = {0};

	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3199, false, 100), BATTERY_GUARD_CONFIRM);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3199, false, 130), BATTERY_GUARD_OFF);
	/* confirmed: a power-off put off (learning, pairing) happens on the next low one */
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3150, false, 131), BATTERY_GUARD_OFF);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3150, false, 161), BATTERY_GUARD_OFF);
}

static void test_min_gap(void)
{
	struct battery_guard g = {0};

	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3100, false, 100), BATTERY_GUARD_CONFIRM);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3100, false, 105), BATTERY_GUARD_CONFIRM);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3100, false, 129), BATTERY_GUARD_CONFIRM);
	/* counted from the first reading, not from the ones in between */
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3100, false, 130), BATTERY_GUARD_OFF);
}

static void test_recovery_restarts(void)
{
	struct battery_guard g = {0};

	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3199, false, 100), BATTERY_GUARD_CONFIRM);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3200, false, 130), BATTERY_GUARD_OK);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3199, false, 160), BATTERY_GUARD_CONFIRM);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3199, false, 190), BATTERY_GUARD_OFF);
}

static void test_boundary(void)
{
	struct battery_guard g = {0};

	for (uint32_t t = 0; t < 600; t += 30) {
		CHECK_EQ(battery_guard_sample(&g, &one_cell, 3200, false, t), BATTERY_GUARD_OK);
	}
	CHECK_EQ(g.low, 0);
}

static void test_usb(void)
{
	struct battery_guard g = {0};

	for (uint32_t t = 0; t < 600; t += 30) {
		CHECK_EQ(battery_guard_sample(&g, &one_cell, 2500, true, t), BATTERY_GUARD_OK);
	}
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3000, false, 600), BATTERY_GUARD_CONFIRM);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3000, false, 630), BATTERY_GUARD_OFF);
	/* plugging USB in clears even a confirmed cutoff */
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3000, true, 631), BATTERY_GUARD_OK);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3000, false, 632), BATTERY_GUARD_CONFIRM);
}

static void test_reset(void)
{
	struct battery_guard g = {0};

	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3000, false, 100), BATTERY_GUARD_CONFIRM);
	battery_guard_reset(&g);
	CHECK_EQ(g.low, 0);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3000, false, 130), BATTERY_GUARD_CONFIRM);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3000, false, 160), BATTERY_GUARD_OFF);
	battery_guard_reset(&g);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3000, false, 161), BATTERY_GUARD_CONFIRM);
}

static void test_two_cells(void)
{
	const struct battery_guard_cfg two_cells = {
		.cutoff_cell_mv = 3200,
		.resume_cell_mv = 3300,
		.cells = 2,
		.samples = 2,
		.min_gap_s = 30,
	};
	struct battery_guard g = {0};

	CHECK(!battery_guard_boot_ok(&two_cells, 6599, false));
	CHECK(battery_guard_boot_ok(&two_cells, 6600, false));
	CHECK(!battery_guard_boot_ok(&two_cells, 4000, false));
	/* the floor is per cell too: 1999 mV per cell is no reading */
	CHECK(battery_guard_boot_ok(&two_cells, 3999, false));
	CHECK_EQ(battery_guard_sample(&g, &two_cells, 6400, false, 0), BATTERY_GUARD_OK);
	CHECK_EQ(battery_guard_sample(&g, &two_cells, 4000, false, 30), BATTERY_GUARD_CONFIRM);
	CHECK_EQ(battery_guard_sample(&g, &two_cells, 3999, false, 60), BATTERY_GUARD_INVALID);
	CHECK_EQ(battery_guard_sample(&g, &two_cells, 6399, false, 60), BATTERY_GUARD_OFF);
}

/* No cell on BAT (board run from 3V3) or a broken measurement: near 0 mV. */
static void test_floor_boot(void)
{
	CHECK(battery_guard_boot_ok(&one_cell, 0, false));
	CHECK(battery_guard_boot_ok(&one_cell, 250, false));
	CHECK(battery_guard_boot_ok(&one_cell, BATTERY_GUARD_FLOOR_CELL_MV - 1, false));
	CHECK(!battery_guard_boot_ok(&one_cell, BATTERY_GUARD_FLOOR_CELL_MV, false));
	CHECK(!battery_guard_boot_ok(&one_cell, 2500, false));
}

static void test_floor_sample(void)
{
	struct battery_guard g = {0};

	/* never counts, however often */
	for (uint32_t t = 0; t < 600; t += 30) {
		CHECK_EQ(battery_guard_sample(&g, &one_cell, 0, false, t), BATTERY_GUARD_INVALID);
	}
	CHECK_EQ(g.low, 0);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, BATTERY_GUARD_FLOOR_CELL_MV, false, 600),
		 BATTERY_GUARD_CONFIRM);

	/* between two low readings: neither advances nor clears the count */
	g = (struct battery_guard){0};
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3100, false, 100), BATTERY_GUARD_CONFIRM);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 1999, false, 130), BATTERY_GUARD_INVALID);
	CHECK_EQ(g.low, 1);
	CHECK_EQ(g.last_s, 100);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3100, false, 131), BATTERY_GUARD_OFF);

	/* with USB nothing is low or invalid: the count starts over */
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 0, true, 132), BATTERY_GUARD_OK);
	CHECK_EQ(g.low, 0);
}

/* The decision battery_fn() acts on: IDLE = next reading in 10 min, RECHECK = in 30 s. */
static void test_decide_power_off(void)
{
	struct battery_guard g = {0};

	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3700, false, 0, 0, false), BATTERY_GUARD_IDLE);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3199, false, 600, 0, false),
		 BATTERY_GUARD_RECHECK);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3199, false, 630, 0, false),
		 BATTERY_GUARD_POWER_OFF);
}

static void test_decide_busy_defers(void)
{
	struct battery_guard g = {0};

	/* readings while learning or pairing still count; only the power-off waits */
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 0, 0, true),
		 BATTERY_GUARD_RECHECK);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 30, 0, true),
		 BATTERY_GUARD_RECHECK);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 60, 0, true),
		 BATTERY_GUARD_RECHECK);
	/* idle again: the next low reading powers off at once */
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 61, 0, false),
		 BATTERY_GUARD_POWER_OFF);

	/* busy alone never powers off nor rechecks */
	g = (struct battery_guard){0};
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3700, false, 0, 0, true), BATTERY_GUARD_IDLE);
}

static void test_decide_ir_activity(void)
{
	struct battery_guard g = {0};

	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 0, 5, false),
		 BATTERY_GUARD_RECHECK);
	/* IR in between: this reading is the first of a new count */
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 30, 6, false),
		 BATTERY_GUARD_RECHECK);
	CHECK_EQ(g.low, 1);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 60, 6, false),
		 BATTERY_GUARD_POWER_OFF);

	/* also after a confirmed cutoff that waited for a busy client */
	g = (struct battery_guard){0};
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 0, 0, false),
		 BATTERY_GUARD_RECHECK);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 30, 0, true),
		 BATTERY_GUARD_RECHECK);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 60, 1, false),
		 BATTERY_GUARD_RECHECK);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 90, 1, false),
		 BATTERY_GUARD_POWER_OFF);

	/* the counter wraps */
	g = (struct battery_guard){.activity = UINT32_MAX};
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 0, UINT32_MAX, false),
		 BATTERY_GUARD_RECHECK);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 30, 0, false),
		 BATTERY_GUARD_RECHECK);
	CHECK_EQ(g.activity, 0);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 60, 0, false),
		 BATTERY_GUARD_POWER_OFF);
}

static void test_decide_implausible(void)
{
	struct battery_guard g = {0};

	for (uint32_t t = 0; t < 3600; t += 30) {
		CHECK_EQ(battery_guard_decide(&g, &one_cell, 0, false, t, 0, false),
			 BATTERY_GUARD_IDLE);
	}
	/* a confirmed cutoff is not acted on for a reading that is no reading */
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 3600, 0, false),
		 BATTERY_GUARD_RECHECK);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 3630, 0, true),
		 BATTERY_GUARD_RECHECK);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 0, false, 3660, 0, false),
		 BATTERY_GUARD_IDLE);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 4260, 0, false),
		 BATTERY_GUARD_POWER_OFF);
}

static void test_decide_usb(void)
{
	struct battery_guard g = {0};

	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 0, 0, false),
		 BATTERY_GUARD_RECHECK);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, true, 30, 0, false), BATTERY_GUARD_IDLE);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 60, 0, false),
		 BATTERY_GUARD_RECHECK);
	CHECK_EQ(battery_guard_decide(&g, &one_cell, 3100, false, 90, 0, false),
		 BATTERY_GUARD_POWER_OFF);
}

static void test_uptime_wrap(void)
{
	struct battery_guard g = {0};

	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3000, false, UINT32_MAX - 9),
		 BATTERY_GUARD_CONFIRM);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3000, false, 10), BATTERY_GUARD_CONFIRM);
	CHECK_EQ(battery_guard_sample(&g, &one_cell, 3000, false, 20), BATTERY_GUARD_OFF);
}

static void test_single_sample(void)
{
	const struct battery_guard_cfg once = {
		.cutoff_cell_mv = 3200,
		.resume_cell_mv = 3200,
		.cells = 1,
		.samples = 1,
		.min_gap_s = 30,
	};
	struct battery_guard g = {0};

	CHECK_EQ(battery_guard_sample(&g, &once, 3199, false, 0), BATTERY_GUARD_OFF);
	CHECK(battery_guard_boot_ok(&once, 3200, false));
}

TEST_MAIN({
	RUN(test_boot);
	RUN(test_two_low_readings);
	RUN(test_min_gap);
	RUN(test_recovery_restarts);
	RUN(test_boundary);
	RUN(test_usb);
	RUN(test_reset);
	RUN(test_two_cells);
	RUN(test_uptime_wrap);
	RUN(test_single_sample);
	RUN(test_floor_boot);
	RUN(test_floor_sample);
	RUN(test_decide_power_off);
	RUN(test_decide_busy_defers);
	RUN(test_decide_ir_activity);
	RUN(test_decide_implausible);
	RUN(test_decide_usb);
})
