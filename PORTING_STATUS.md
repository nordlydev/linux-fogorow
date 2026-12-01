# MT6768 / P325A porting audit

Status: research inventory only. This file does not claim that Motorola code has been ported or that the 5.15 branch supports fogorow.

## Source baseline

- Target tree: `nordlydev/linux-fogorow`, branch `5.15`
- Motorola reference: `MotorolaMobilityLLC/kernel-mtk`
- Motorola branch: `android-14-release-UTA34.82-97`
- Motorola commit inspected: `6ec00cc9d3b3ee488f2acf6b62537a081b8bfe49`
- Motorola kernel version: Linux 5.10.209
- Device configuration: `arch/arm64/configs/p325a_defconfig`

## Confirmed P325A board sources

The Motorola source contains these board-specific files:

- `arch/arm64/boot/dts/mediatek/p325a.dts` — P325A device-tree overlay.
- `arch/arm64/boot/dts/mediatek/mt6768.dts` — MT6768 SoC device tree.
- `arch/arm64/boot/dts/mediatek/tinno/p325a-overlay.dtsi` and the related `p325a-overlay-*.dtsi` files — board overlays for audio, camera, card, charger, display, fingerprint, keys, LEDs, NFC, NTC, sensors and touch.
- `arch/arm64/boot/dts/mediatek/bat_setting/p325a_battery_prop.dtsi`
- `arch/arm64/boot/dts/mediatek/bat_setting/p325a_battery_table_ext.dtsi`
- `arch/arm64/configs/p325a_defconfig`

The P325A overlay references MediaTek-specific labels, pin-function definitions, generated configuration, and vendor nodes. It is not a standalone upstream DTS file. It must be ported together with its dependencies and the corresponding driver bindings.

## MT6768 driver families selected by the vendor defconfig

The P325A configuration enables or references:

- Clock and reset: MT6768 clock controller, frequency meter, power-domain support.
- Pin control and interrupts: MT6768 pinctrl, EINT.
- Power and PMIC: MT6358/MT6370, regulator, PMIC wrapper, battery and charger.
- Interconnect and memory: MMQoS, EMI, SMI, IOMMU, DVFSRC.
- Mailbox and remote processors: mailbox, IPI, RPMsg, SCP and SSPM.
- Display and graphics: MediaTek DRM/display, DSI, panel drivers, GPU platform integration.
- Storage and buses: MTK MMC/SD, I2C, SPI, DMA.
- USB and PHY: MediaTek USB host/OTG, T-PHY, Type-C/PD.
- Audio: MT6768 ASoC, MT6358 codec, MT6660 amplifier.
- Connectivity and sensors: connectivity stack, GPS, sensor hub and related interfaces.
- Camera and multimedia: ISP, image sensors, VPU/VCU and video codec components.
- Motorola/Tinno additions: OEM charger/devinfo and P325A project-specific configuration.

## Porting constraints

The vendor source is Linux 5.10.209 while the target is upstream Linux 5.15. Copying the vendor tree wholesale would replace upstream core code and is not a safe porting method. Each driver family must be compared against 5.15, with required core API changes and Kconfig/Makefile dependencies resolved.

Some vendor functionality is supplied as external modules under `vendor/mediatek/kernel_modules`; those sources are not contained in this kernel repository and cannot be assumed available from this source tree alone.

## Validation gates

1. Import/port a driver family and all required Kconfig/Makefile/header dependencies.
2. Run configuration resolution and compile checks for that family.
3. Compile the MT6768 device trees and validate their references.
4. Build the P325A kernel configuration.
5. Package using the correct Android boot-image inputs for the actual device.
6. Keep QEMU ARM64 boot tests separate: they validate the generic virtual platform, not MT6768 or P325A hardware.

No physical-device bootability or flashability claim should be made until the matching Android boot image has been assembled and tested on the target hardware.
