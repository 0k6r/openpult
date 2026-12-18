/* SoC-specific services outside the IR path (src/hal/<family>/platform_*.c). */
#ifndef PLATFORM_H_
#define PLATFORM_H_

#include <stdbool.h>
#include <zephyr/toolchain.h>

/* Resets into the UF2 bootloader's USB drive mode. Does not return. */
void platform_enter_uf2_bootloader(void);

/* USB power (VBUS) is connected. */
bool platform_usb_present(void);

/*
 * Lowest-power off state (nRF: System OFF, GPIO levels kept). Only a reset or VBUS
 * rising starts the firmware again, so with USB already connected it stays off.
 * Needs CONFIG_POWEROFF.
 */
FUNC_NORETURN void platform_power_off(void);

#endif /* PLATFORM_H_ */
