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

## Fixed problems on macOS 27.3

Verified on the China-market 12 GiB `sheng` running `26C5035r`. The last
column describes what was tested, not support for every use of the app.

| Before the fix | What changed | Verification |
| --- | --- | --- |
| Safari, Clash Verge and Chess quit at launch | Supplied a legacy GPU compatibility response only to the CGL renderer. | All three passed startup; CGL enumeration and a Metal blit passed. |
| Photos quit at launch even after the CGL fix | The Photos/Tungsten display view falls back to SDR for the unsupported extended-range format. | Photos opened and stayed running; photo-library contents were not part of the test. |
| Preview briefly showed a blurred screenshot, then went black | Preview uses Core Image's built-in alpha clamp instead of the failing legacy shader path. | The original screenshot displayed normally; synthetic PNG, transparent PNG and JPEG tests passed. |
| AirDrop could not discover the tablet | Corrected Wi-Fi P2P request routing and AWDL activation. | An iPhone discovered the tablet and sent a file. The installed AirDrop build rebooted with Wi-Fi and AirDrop services active. |
| Weather quit when loading its animated background | Weather's background layer falls back to a supported SDR pixel format. | No crash on a **temporary test boot**. The patch is published, but the Weather build was **not permanently flashed**. |

## Known issues

| Issue | Current status |
| --- | --- |
| WeChat Input / WeType | **Not fixed.** A controlled test could select WeType and enter a Han character after a per-user registration change, but the problem persists in normal use. The registration helper is diagnostic, not a confirmed fix. |
| Apps grid missing third-party apps | **Not fixed.** Dinox and Douyin are searchable in Spotlight and registered, but visibility in the Apps grid has not been restored and verified. |
| System sleep and wake | **Not working on the tested setup.** Display standby is separate; Wi-Fi and AirDrop after system sleep remain untested. |
| AirDrop first pairing | A first code confirmation stalled once; a retry succeeded. Reliability with an unpaired device and transfer in the reverse direction are not verified. |
| App Store | End-to-end sign-in, download and installation are not verified. |
| iPhone Mirroring | Not verified; distinct from AirDrop and AirPlay. |

See the [macOS integration and test notes](integration/macos27/README.md)
and the [detailed issue record](docs/macos27-known-issues.md).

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
