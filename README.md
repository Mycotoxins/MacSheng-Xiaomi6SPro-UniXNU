# UniXNU sheng

[简体中文](README.zh-CN.md)

This fork develops changes specifically for running macOS on the Xiaomi Pad
6S Pro 12.4 (`sheng`). The primary test target is macOS 27.3 (`26C5035r`)
on the China-market 12 GiB model.

The tablet uses Qualcomm SM8550. The device profile selects
[UniXNU-sm8550-common](https://github.com/UniXNU/UniXNU-sm8550-common). One
branch builds every OS profile; `--os 17|26|27` picks the target (the 27
profile is the one under active maintenance).

The comparison below uses
[`UniXNU/UniXNU-sheng`](https://github.com/UniXNU/UniXNU-sheng) at `d2e65cc`
as its upstream baseline.

## Fixed problems on macOS 27.3

Scope: China-market 12 GiB `sheng`, macOS 27.3 (`26C5035r`).

| Symptom | Fix | Result |
| --- | --- | --- |
| Safari, Clash Verge and Chess quit at launch | Supplied a legacy GPU compatibility response only to the CGL renderer. | All three passed startup; CGL enumeration and a Metal blit passed. |
| Photos quit at launch even after the CGL fix | The Photos/Tungsten display view falls back to SDR for the unsupported extended-range format. | Photos opens without the extended-range format crash. |
| Preview briefly showed a blurred screenshot, then went black | Preview uses Core Image's built-in alpha clamp instead of the failing legacy shader path. | Screenshots display normally. PNG, transparent PNG and JPEG open correctly. |
| AirDrop could not discover the tablet | Corrected Wi-Fi P2P request routing and AWDL activation. | iPhone discovery and file transfer to the tablet work. |
| Weather quit when loading its animated background | Weather's background layer falls back to a supported SDR pixel format. | Weather opens and displays normally without crashing. |
| App Store / Apple ID | FairPlay / VMM-hide process filtering and compatibility support. | App Store sign-in, app downloads and installation work. |
| Build/test regressions after syncing upstream `d2e65cc` and `Ath12kWifi 9b1a49c` | Dropped the removed `nw_wifi_country_get()` fallback in `package/WifiAwdl.cpp` and fixed the `BL_DC_STR` → `BDE_DC` typo in `scripts/check-gpu-power-host.py`. | Local ARM64e image builds, boots on hardware, and passes host tests. |
| Adreno 740 GPU (`NativeAdrenoMetal`) WebGL verification | Enabled `NativeAdrenoMetal` with SM8550 GPU DCVS and LLCC (`gpu-metal=1`, `gpu-dcvs=1`). | WebGL Aquarium reached 60 fps (1,000 fish), 33 fps (5,000), and 21 fps (10,000); DCVS scaled `level=1` → `level=8` (`busy=99%`, `failed=0`), LLCC `fail=0`. |
| Post-boot occasional Wi-Fi high latency / slow throughput | Verified proxies (`Clash Verge` and system Wi-Fi proxies) were off; rebooting the tablet cleared the degraded link state. | Network speed and internet access recovered normally after a reboot. |
| `Apps.app` missing third-party apps and Safari | Added the 4-byte `text_fixups` patch (`dyld_shared_cache_arm64e.11,7389ac4,cbce2794,7bd32294`) in `board.toml` and ADT `/chosen/text-fixups` (`URLByStandardizingPath` -> `URLByResolvingSymlinksInPath` in `AppPredictionClient`). | Verified on hardware: `Apps.app` displays third-party apps and Safari normally. |
| Xiaomi Magic Keyboard (WN8030) backlight off by default | Added `keyboard-backlight=30` boot-arg and `scripts/sheng-ctl.sh` for interactive runtime tuning of `kern.unixnu_kb_backlight`, power/sleep/UFS/Wi-Fi sysctls, and live hardware telemetry. | Permanently flashed to `boot_a`; keyboard lights up at 30% on boot, turns off on lid close/tablet mode, and adjusts live. |
| Upstream `RamBlock#7`, `Adreno740#34`, and `PasswordBreachAgent` | Pinned `RamBlock 847e720`, applied `Adreno740` PR #34 bounded snapshot patch in-place inside `drivers/Adreno740`, and disabled `PasswordBreachAgent` persistently in user space. | Clean ARM64e rebuild, repack, and permanent `boot_a` boot verified. |

## Known issues

| Issue | Current status |
| --- | --- |
| WeChat Input / WeType | **Not fixed.** Input-source registration alone does not resolve the issue in normal use; ordering or updating the WeType candidate window triggers a ~6 s `WindowServer` `display 1` swap-fence timeout. |
| System sleep and wake | System sleep is not functional in this configuration. Display standby is separate. |
| AirDrop first pairing | First-time pairing can stall at code confirmation. Reverse-direction transfers are not verified. |
| iPhone Mirroring | Not verified; distinct from AirDrop and AirPlay. |
| Safari video playback | **Not fixed.** Hardware video decode (Venus/Iris/AppleAVD) is not enabled in this build (only host register simulation exists); combined with FairPlay/EME limits, Safari video playback fails. |
| iOS/iPadOS App Store wrapped apps | **Not fixed.** App Store iOS bundles (e.g. `Carrot4-mobile.app` under `Wrapper/`) fail at `launchd` spawn (`RBSRequestErrorDomain Code=5` / `NSPOSIXErrorDomain Code=153`) before GPU/Metal init (`kern.unixnu_fairplay_diag` reports `last_unsupported_selector=0x89c`). Native macOS apps and WebGL work. |
| Occasional Wi-Fi high latency after boot | **Workaround: reboot.** A single boot occasionally exhibited 400–800 ms LAN ping and ~130–150 KB/s throughput even with all proxies disabled; rebooting restored normal speed. |
| Keyboard backlight macOS UI / hotkeys | **Not wired.** Hardware backlight works via `keyboard-backlight` boot-arg and `kern.unixnu_kb_backlight` (`0..100`, or `scripts/sheng-ctl.sh`), but is not yet bound to macOS Control Center / brightness keys; sysctl reads `0` until first written even when lit via boot-arg, and the mic-mute LED is not synced. |

See the [macOS integration and test notes](integration/macos27/README.md)
and the [detailed issue record](docs/macos27-known-issues.md).

## Changes in this fork

| Area | Change |
| --- | --- |
| Memory | Extends the high-memory window to 10 GiB on the 12 GiB model. The [matching UEFI fix](https://github.com/lvmixj/uefi-sheng/commit/54b23397f7fb41c590f22d7f6891f1584f42fe77) preserves the reserved range that faults on access. A 12 GiB tablet reported 11.408 GiB usable memory. |
| Touchscreen | Integrates the Novatek common-mode noise guard and HID touch-release retry. The display standby path checks the touch controller after wake. |
| Focus Pen | Integrates [upstream PR #163](https://github.com/UniXNU/UniXNU-sheng/pull/163) for the Xiaomi Focus Pen M80p, including magnetic-dock pairing, BLE pressure and button input, and the macOS status app. The tablet reported nonzero pen pressure and the user confirmed pen input. See the [pen guide](scripts/pen/README.md). |
| Keyboard cover | Integrates [upstream PR #179](https://github.com/UniXNU/UniXNU-sheng/pull/179) for native `AppleMultitouchTrackpadHIDEventDriver` (`AppleTopCaseDriverV2`) and `AppleMultitouchDevice` multitouch support, while preserving startup cover-auth request coalescing. |
| Audio | Integrates [upstream PR #182](https://github.com/UniXNU/UniXNU-sheng/pull/182) for low-latency CoreAudio (`ShengAudioPlugIn` / `ShengAudioService`, default `Speaker` 2ch out / 1ch in at 48 kHz). |
| Power and display | Integrates [upstream PR #183](https://github.com/UniXNU/UniXNU-sheng/pull/183) for display standby, PSCI sleep incremental support, and Wi-Fi M3 preparation, alongside staged `UniXNU` #372–#373, `AdrenoMetal` #87–#90, `ArmCpu` #10–#11, and `Ath12kWifi` #20 patches. |
| Storage, GPU & UX follow-ups | Pins `RamBlock` PR #7 (`847e720`, 4 MiB / pipelined `readv`), stages `Adreno740` PR #34 (bounded `snapshot()` IB scan), adds the `Apps.app` 4-byte `text_fixups` entry in `board.toml`, and documents disabling `PasswordBreachAgent` (`PasswordBreachDetectionOn=0` + `launchctl disable`) to eliminate boot-time CPU/traffic waste. |

The boot image must match the installed macOS root and its Data seed. Build
with the matching UEFI and your own inputs. Device-specific images include the
platform seed and are kept outside this public fork. The [porting record](porting.toml)
holds subsystem evidence and test limits.

## Structure

| Path | Contents |
| --- | --- |
| `porting.toml` | Subsystem inputs, findings, evidence and completion criteria |
| `board.toml` | Device configuration and component selection |
| `feeds.toml` | Pinned SoC source |
| `configs/sheng_defconfig` | Device kernel settings |
| `dts/sheng.dts` | Memory, CPU selection, and peripheral configuration |
| `patches/xnu/series` | Board patches |
| `proprietary-files.txt` | Firmware input paths |
| `package/` | Device policy, display, input, and diagnostics |
| `scripts/` | Device build and inspection tools |

`Adreno740` and `AdrenoMetal` provide the GPU implementation. Shared GMU,
command database, and GPU SMMU operations are in the SoC repository's
`Sm8550Platform` kit. sheng supplies GPU votes, signed ZAP firmware,
reserved memory, and display integration. GPU initialization uses the
staged platform build. The hardware DTS contains GPU resources; the ADT
exports nodes with `unixnu,adt-name`.

`ShengUfs` includes the device's storage and persistence policy.
`ShengHidInput` and `ShengNovatekTouch` provide the input integration.
`QcomGeniSpi` provides the shared SPI controller interface.
`Ath12kWifi` supplies the Wi-Fi stack through board PCIe, MSI, DMA,
and network interfaces. The payload volume is 208 MiB. The device selects
sRGB display properties and a 120 Hz display timing request.

## Technical references

The [porting record](porting.toml) describes the hardware, subsystem
configuration and test results for this fork. The [upstream device
page](https://unixnu.com/devices/sheng) provides an overview of `sheng` support.

## Build

One command from this repository builds everything: dependencies, preflight,
patches, kernel, package, firmware, payload, boot image and the manifest.

```sh
UNIXNU_UNIQUE_CHIP_ID=<8 hex digits> scripts/package.sh --os 27 --uefi ../uefi-sheng
```

- The firmware inputs come from the official fastboot archive pinned in
  `board.toml` `[firmware.image]`: the preflight downloads it with concurrent
  HTTP ranges, keeps only the porting inputs, deletes the archive and
  generates the `Binaries/sheng` modules the firmware volume builds from.
  Extracted firmware lives in no repository.
- `UNIXNU_UNIQUE_CHIP_ID` is the platform seed of the device, 8 hex digits.
  It is baked into the images and stays out of every repository.
- The kernelcache, trust caches and OS volumes come from the IPSW the OS
  profile pins; the generated GPU headers come from the pinned sources the
  kernel archives fetch.
- Outputs land under `out/sheng/<profile>/<config>/` of the UniXNU checkout:
  `boot/boot.img`, `payload/payload.img`, `kernel/kernel.macho` and
  `package.manifest.json`.
- `--check` stops after deps, preflight and patches; `--no-deps` skips
  fetching on a machine whose sources are already pinned.

See the [packaging script](https://unixnu.com/porting/packaging) page for the
fixed steps, the board.toml keys and the verification the run performs.

## Acknowledgements

Thanks to the upstream maintainers and community projects whose work made this fork possible:

- **[UniXNU](https://github.com/UniXNU)** (`UniXNU/UniXNU-sheng`, `UniXNU/UniXNU`, `UniXNU/uefi-sheng`, `UniXNU/UniXNU-sm8550-common`, `UniXNU/Adreno740`, `UniXNU/AdrenoMetal`, `UniXNU/Ath12kWifi`, `UniXNU/RamBlock`, `UniXNU/GopFramebuffer`) — upstream kernel, UEFI, SM8550/`sheng` platform drivers (including WN8030 keyboard cover backlight support), `RamBlock#7`, and `Adreno740#34`.
- **[zus12873/unixnu-huanmeng](https://github.com/zus12873/unixnu-huanmeng)** — referenced and ported the 4-byte `Apps.app` `text_fixups` patch (`dyld_shared_cache_arm64e.11,7389ac4,cbce2794,7bd32294`), the `PasswordBreachAgent` disablement workaround, and upstream PR tracking references (`RamBlock#7`, `Adreno740#34`).
