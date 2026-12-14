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
[`UniXNU/UniXNU-sheng`](https://github.com/UniXNU/UniXNU-sheng) at `639d6a0`
as its upstream baseline.

## Changes in this fork

| Area | Change |
| --- | --- |
| Memory | Extends the high-memory window to 10 GiB on the 12 GiB model. The [matching UEFI fix](https://github.com/lvmixj/uefi-sheng/commit/54b23397f7fb41c590f22d7f6891f1584f42fe77) preserves the reserved range that faults on access. A 12 GiB tablet reported 11.408 GiB usable memory. |
| Touchscreen | Integrates the Novatek common-mode noise guard and HID touch-release retry. The display standby path checks the touch controller after wake. |
| Focus Pen | Integrates [upstream PR #163](https://github.com/UniXNU/UniXNU-sheng/pull/163) for the Xiaomi Focus Pen M80p, including magnetic-dock pairing, BLE pressure and button input, and the macOS status app. The tablet reported nonzero pen pressure and the user confirmed pen input. See the [pen guide](scripts/pen/README.md). |
| Keyboard cover | Adds tap-to-click and three-finger gestures on macOS. The startup fix coalesces duplicate authentication requests while the first handshake is in progress. On the tested tablet, the cover responded within 10 seconds of the login screen, down from about 100 seconds. |
| Power and display | Integrates [upstream PR #183](https://github.com/UniXNU/UniXNU-sheng/pull/183) for display standby and power tuning, plus local charging and CPU changes. |

The boot image must match the installed macOS root and its Data seed. Build
with the matching UEFI and your own inputs. Device-specific images include the
platform seed and are kept outside this public fork. The [porting record](porting.toml)
holds subsystem evidence and test limits.

## Verified on macOS 27.3

- **Application launch:** The scoped CGL fix restored Safari, Clash Verge
  and Chess startup. Photos passed startup with a separate SDR fallback.
- **Preview:** The screenshot rendering fix passed PNG, transparent PNG
  and JPEG tests; a synthetic image test covered five alpha cases.
- **AirDrop:** An iPhone successfully sent a file to the tablet. The
  AirDrop build also rebooted from the installed startup slot with Wi-Fi
  and AirDrop services active.
- **Weather:** The astronomy background no longer crashed in the
  temporary hardware test. The tested Weather build was not permanently
  flashed.
- **WeType:** Per-user input source registration restored selection and
  Han character input in a native test field.

See the [pinned build and verification recipe](integration/macos27/README.md)
and [known issues](docs/macos27-known-issues.md), including the Apps grid,
system sleep/wake, App Store, and iPhone Mirroring.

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
