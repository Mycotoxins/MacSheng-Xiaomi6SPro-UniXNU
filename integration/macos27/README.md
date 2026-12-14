# macOS 27.3 upstream integration

This is the opt-in integration recipe for macOS 27.3 (26C5035r). The Linux
device checkout is the source of truth. Use a Mac build host for steps that
need Apple tools, then make and inspect the final image on Linux. This
recipe does not change release CI or write a tablet's boot partitions.

| Upstream change | Integration decision |
| --- | --- |
| UniXNU #351 + Adreno740 #37 | Use the linked upstream GPU revision together with the pinned AdrenoMetal revision. |
| UniXNU #352 | Use the macOS session restorer; the local Focus Pen packaging overlay is applied before the runtime trust bundle is finalized. |
| UniXNU #355 | Use the AppleTopCase prelink root and its matching XnuPrelink revision. This does not replace the sheng keyboard-cover handshake fix. |
| UniXNU #366 | Use the new kernel/VM profile. The device's UEFI reservation guard remains pinned separately. |
| UniXNU #324 | Already in the earlier core base. The new base inherits it; no separate change. |
| UniXNU #354 | Not included; open upstream and was not mergeable at review. |
| UniXNU #201 | Not selected by the macOS profile. |

The core merge commit is `46e7331`, not a cherry-pick across repositories.
Device changes that were needed to link the current board are committed
separately. ArmCpu, GopFramebuffer and QcaBluetooth are pinned local build
overrides. The optional display-triggered AWDL power hint and optional GPU
lock-free fence fast path have no provider in this combination; the regular
paths remain in place. The Rust compiler does not outline machine functions
for this build; the existing PAC audit is still required.

## Prepare and check on Linux

Use Python 3.12 from this device worktree, with the reference checkouts beside it:

```sh
python3.12 scripts/prepare-macos27-upstream.py --core ../UniXNU --uefi ../uefi-sheng
python3.12 scripts/prepare-macos27-upstream.py --core ../UniXNU --uefi ../uefi-sheng \
  --stage /path/to/new-macos27-scratch
python3.12 scripts/tests/test-sheng-payload-ab.py
```

The optional second command prepares detached scratch clones with the
recorded patches and writes `build-inputs.json`; it does not change the
source checkouts. On the build host, prepare the same recipe from the synced
Linux commits, initialize submodules in the staged core and device
checkout, and use the JSON options for all `unixnu` calls. Start with
`defconfig sheng_macos_defconfig`, then build the kernel and payload using
the preserved installation Data seed, the 26C5035r kernelcache, and the
recorded `RUSTFLAGS`. Pass `--kernel-arg touch-pen=1 --kernel-arg battery=1`
to the payload step for the pen-enabled test. Keep the platform seed in the
build environment; do not commit it or publish personalized images.

## Boot comparison on Linux

The first native-transport candidate showed a powered black screen, never
came up on SSH, and was seen again in bootloader Fastboot. Host compilation
and static prelink verification passed, but the result does not isolate
kernel vs. transport.

Use two locally verified, 26C5035r boot files that correspond to the same
device and Data installation. Keep the known-good daily boot file as the
donor and use the new compiled boot file as the payload source:

```sh
python3.12 scripts/package-sheng-payload-ab.py "$KNOWN_GOOD" "$NEW_BUILD" "$RESULT" \
  --donor-sha256 "$KNOWN_GOOD_SHA256" --candidate-sha256 "$NEW_BUILD_SHA256" \
  --max-bytes 201326592
```

The packer checks both input hashes and preserves the entire donor Android
kernel field (BootShim, UEFI and eight appended FDTs) byte for byte. It
replaces only the packed ramdisk payload and the header fields required for
that replacement. It refuses to overwrite an output. A checksum and
readback do not replace a physical temporary-boot test. Do not promote the
candidate or change release CI before that test.

## App launch regression: CGL initialization

On the first successful payload-only boot, Photos, Safari, Chess and the
Clash Verge reports all terminated in
`AppleMetalOpenGLRenderer / GLDDeviceRec::initWithDisplayMask`. Chess stderr
reported assertion line 405. Calculator, TextEdit and Activity Monitor
launched; Preview was already running. The main display and the default
Metal device were both reported as Adreno 740, so this was not a missing
Metal device or a blanket app-start problem.

The [independent piano renderer diagnosis](https://github.com/lenzhang/UniXNU-xiaomipad8pro/blob/main/tooling/metal/turnip-a830/frontend/0015-frontend-gld-apple7.patch)
identifies the same failure when the legacy OpenGL renderer recognizes
neither of its accepted GPU families. The sheng build uses a narrow
compatibility candidate: only the Apple OpenGL renderer's Apple5 inquiry
receives the legacy profile, and the surrounding Metal hardware capability
answers are unchanged. This is not an Apple7 capability claim, does not
disable any signing or PAC checks, and does not modify app data. It still
requires an arm64e plug-in build and a real CGL test on sheng.

After staging, verify the policy on Linux:

```sh
python3 scripts/tests/check-macos27-cgl-host.py \
  --metal /path/to/new-macos27-scratch/UniXNU/drivers/AdrenoMetal
```

For the device check, rebuild the Metal/runtime payload on the macOS build
host with the existing audit and signing steps; the pinned XNU and UEFI
are unchanged. On Linux, repack with the same tested daily transport. In
the next temporary boot, test both a real OpenGL renderer/context and the
four formerly affected apps, then rerun the 4 KiB Metal blit readback. Do
not replace the installed image based on the host test alone.

The first CGL candidate passed CGL enumeration and a Metal readback on sheng,
and Safari, Clash Verge and Chess survived startup. Photos got past CGL, then
hit a separate `CAMetalLayerInvalid: unsupported extended range format`
exception from Tungsten through MetalKit. The sheng scanout is SDR; the second
overlay selects BGRA8 at the original MTKView setter for XR10 requests from
Tungsten in Photos only, keeping linear/sRGB selection. It does not advertise
XR10 to WindowServer or modify the Photos library. Run
`scripts/tests/check-macos27-photos-sdr-host.py --metal STAGED_ADRENO`;
the Photos launch now passes on the China 12 GiB sheng. The temporary A-slot
test kept all ten sampled apps running with no new target crash report and
passed CGL enumeration and a 4 KiB Metal blit readback. Photos remained alive
through a second activation; photos and thumbnails were not inspected.

## Preview screenshot rendering

On sheng, Preview uses the default PNG handler. Its CIKL-to-Metal conversion
failed in a fresh Preview process on a synthetic image with
`CIKernelMetalLib.h file not found`. The same runtime compiled a minimal
shader when the include used the existing macOS system header's absolute
path. The macOS-only overlay normalizes that one quoted directive before
forming the compiler request and cache key; existing absolute paths, other
shader includes and iPadOS are unchanged. The standard signatures and PAC
audit still apply. Full image rendering must be tested on sheng.

The first hardware candidate resolved the public header, but both Preview and
a minimal CIKL pixel test then failed on `CIKernelMetalLibPrivate.h`. The tested
installed system framework and SDK did not provide it as a normal file. The
same pixel test passed on an Apple M4 host through Apple's Metal path. Adding
the observed Core Image preprocessor definitions to the direct compiler
request did not resolve the missing private header. This overlay is therefore
a partial fix, not a qualified Preview rendering fix.

The separate CIKL argument-forwarding experiment was rejected: it hit a
null access in `CIKernelReflection::consolidate` on sheng. It is not part
of this build. Generic Core Image shader compatibility is not claimed.

The Preview-only alpha compatibility route does not enable the crashing CIKL
experiment. It substitutes Core Image's built-in alpha clamp for ImageKit's
private legacy CIKL operation only in the signed Preview application, with an
ABI check. The host fixture compares ordinary, semi-transparent, extended RGB,
out-of-range and negative alpha pixels against Apple's original operation.

Hardware acceptance for `a73a2be` used a temporary A-slot boot on the China
12 GiB sheng. The on-device Metal pixel comparison matched all five alpha
and extended RGB reference cases. Preview itself logged the built-in path
while opening a synthetic PNG; it remained running after JPEG and transparent
PNG launches with no new CIKL errors or Preview crash reports. Photos,
CGL enumeration and a 4 KiB Metal blit readback passed. The test did not
capture the screen, read the user's image or write a boot partition.

### Weather astronomy layer fallback

On sheng 26C5035r, Weather aborts in the WeatherUI astronomy background
(`CLKUIMetalQuadView` / `NUNIAstronomyVistaView`): Core Animation reports
`CAMetalLayerInvalid: unsupported extended range format`. The isolated patch
maps only XR10 requests from WeatherUI in the Weather bundle to matching
linear/sRGB BGRA8 before the original layer setter. Other layer formats,
processes and callers are unchanged. The host test exhausts values 0–1023
across seven caller/format cases. This is not a device-wide HDR implementation.
The arm64e plug-in build and a temporary boot passed. Weather remained
running with no new crash report and logged the former failing request as
an XR10-to-sRGB-BGRA8 fallback (555 to 81). Wi-Fi and AWDL initialized on
that boot. Weather was not permanently flashed during qualification.

## AirDrop on the macOS profile

The board routes the infrastructure interface's P2P-options request to the
existing AWDL handler only when AWDL is enabled and the handler is ready.
The tested normal-boot payload used these additional kernel arguments:

```text
awdl=1 deny-exec=/usr/libexec/mobileactivationd,/usr/libexec/cryptexd vmm-hide=adid,fairplayd,fairplaydeviceidentityd,akd,wifip2pd
```

Apply them only to the normal macOS boot entry. If the entry already sets
one of those keys, update it instead of duplicating it. This starts the
standard signed Wi-Fi P2P daemon and gives it the Wi-Fi capability signal
required to activate AWDL without changing the global VM indicator,
signing enforcement, or AirDrop authentication. Do not add a test
auto-restart delay to a daily image. An iPhone discovered the tablet
and sent a file. Ordinary Wi-Fi and AirDrop services came back after an
independent boot from the installed AirDrop image. One first pairing
attempt stalled; a retry succeeded. Sleep/wake and first pairing on a
fresh peer still need separate validation.

## WeType diagnostic only (unresolved)

If the official WeType is installed and enabled but cannot be selected
(`TISSelectInputSource` returns `-50`), macOS 27 can be missing its separate
third-party input source entries. In a controlled test on sheng, adding those entries let the isolated native
test field select WeType and commit a Han character. This did not fix the
problem in normal use. Do not treat the helper as a release fix or run it
as part of image installation. The input method binary is not changed.
A related macOS 27 case is documented by
[Qingjian #209](https://github.com/qingjian-team/qingjian/issues/209).

Compile the helper on a Mac with Apple command-line tools; run it in the
tablet user's active login session without `sudo`. It updates only the
WeType entries and refuses conflicting preferences. Keep the backup private.

```sh
xcrun swiftc -O scripts/macos/register-wetype.swift -o register-wetype
./register-wetype --check
./register-wetype --apply "$HOME/wetype-registration-backup.plist"
# Optional: restore the backup only if the entries have not changed since.
./register-wetype --rollback "$HOME/wetype-registration-backup.plist"
```
