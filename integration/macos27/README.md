# macOS 27.3 integration for sheng

This recipe targets macOS 27.3 (`26C5035r`). See the repository
[README](../../README.md) for compatibility results and known issues.

## Build inputs

[`lock.json`](lock.json) pins the UniXNU core, board companion components,
graphics drivers and UEFI. The core baseline is `036dcad`. This includes the
graphics revisions associated with UniXNU #351, the session restorer from
#352, the AppleTopCase prelink root from #355 and the kernel/VM profile from
#366. UniXNU #354 is not required for this fork's AirDrop implementation.

On top of the pinned baseline, `scripts/prepare-macos27-upstream.py` also
stages:

- **UniXNU:** #372 (`core-pr372-kqueue-wl-discover-only.patch`) and #373
  (`core-pr373-darwin26-syscalls.patch`).
- **AdrenoMetal:** #87 (`adreno-metal-pr87-function-constant.patch`), #88
  (`adreno-metal-pr88-caps-selectors.patch`), #89
  (`adreno-metal-pr89-reflection-cache.patch`), and #90
  (`adreno-metal-pr90-sandbox-ir3-cache.patch`).
- **Sleep / Wi-Fi M3 / Display VBlank:** ArmCpu #10/#11 (`d606344`),
  Ath12kWifi #18/#20 (`9b1a49c`), GopFramebuffer #16 (`85d0873`), and
  QcaBluetooth #7 (`745fa87`) are now pinned directly from upstream `main`.

Use Python 3.12 to check the source revisions and prepare the build
inputs. The optional staging step applies the patches in a separate
directory without changing the source checkouts.

```sh
python3.12 scripts/prepare-macos27-upstream.py --core ../UniXNU --uefi ../uefi-sheng
python3.12 scripts/prepare-macos27-upstream.py --core ../UniXNU --uefi ../uefi-sheng \
  --stage /path/to/staging
python3.12 scripts/tests/test-sheng-payload-ab.py
```

Use the `sheng_macos_defconfig` profile with the options in the generated
`build-inputs.json`. The packaging command and required firmware and OS
inputs are documented in the [repository README](../../README.md).

## Graphics compatibility

- **Application launch:** The CGL overlay supplies its legacy Apple5
  compatibility response only to the Apple OpenGL renderer. It does not
  advertise a different Metal capability to other applications.
- **Photos:** The Tungsten display view uses BGRA8 for unsupported XR10
  requests, preserving the corresponding linear or sRGB encoding.
- **Preview:** ImageKit uses Core Image's built-in alpha clamp instead of
  the failing legacy CIKL operation in Preview. This does not change
  general Core Image shader handling.
- **Weather:** The WeatherUI astronomy background uses SDR for the
  unsupported XR10 display layer. This does not enable system-wide HDR.

The host checks for these overlays are in [`scripts/tests/`](../../scripts/tests/).

## AirDrop

The board routes the infrastructure interface's P2P-options request to the
AWDL handler only when AWDL is enabled and the handler is ready. The macOS
normal boot profile uses these arguments for AirDrop:

```text
awdl=1 deny-exec=/usr/libexec/mobileactivationd,/usr/libexec/cryptexd vmm-hide=adid,fairplayd,fairplaydeviceidentityd,akd,wifip2pd
```

Update the corresponding keys rather than appending duplicates. This
enables the standard Wi-Fi P2P daemon without changing the global VM
indicator, signing enforcement or AirDrop authentication.

## WeChat Input / WeType

Normal use remains unsupported. The optional
[registration helper](../../scripts/macos/register-wetype.swift) only
checks or updates the current user's WeType input-source registration.
It does not resolve the application issue and is not required for building
or installing the port.
