#include <hal/nrf_power.h>
#include <zephyr/sys/poweroff.h>
#include <zephyr/sys/reboot.h>
#include <soc.h>

#include "platform.h"

/* Adafruit nRF52 bootloader (and its forks): DFU_MAGIC_UF2_RESET */
#define UF2_GPREGRET_MAGIC 0x57

void platform_enter_uf2_bootloader(void)
{
	NRF_POWER->GPREGRET = UF2_GPREGRET_MAGIC;
	sys_reboot(SYS_REBOOT_COLD);
}

bool platform_usb_present(void)
{
#if NRF_POWER_HAS_USBREG
	return nrf_power_usbregstatus_vbusdet_get(NRF_POWER);
#else
	return false;
#endif
}

#if defined(CONFIG_POWEROFF)
void platform_power_off(void)
{
	sys_poweroff();
}
#endif
