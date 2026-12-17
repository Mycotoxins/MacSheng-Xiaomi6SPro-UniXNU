# macOS 27.3 known issues on sheng

[简体中文](macos27-known-issues.zh-CN.md) · [Integration and build notes](../integration/macos27/README.md)

Validated on a China-market 12 GiB Xiaomi Pad 6S Pro 12.4 (26C5035r) unless otherwise noted.

| Area | Status and limits |
| --- | --- |
| WeChat Input / WeType | **Not fixed.** Input-source registration alone does not resolve the problem in normal use; ordering or updating the candidate window triggers a ~6 s `WindowServer` `display 1` swap-fence timeout. |
| Apps browser | **Fixed (verified on hardware in v2).** Patched via the 4-byte `text_fixups` entry (`dyld_shared_cache_arm64e.11,7389ac4,cbce2794,7bd32294`) in `board.toml` and ADT `/chosen/text-fixups`; third-party apps and Safari now appear normally. |
| Sleep and wake | System sleep and resume have not been validated. Display standby is not system sleep. AirDrop and ordinary Wi-Fi after sleep therefore remain untested. |
| AirDrop first pairing | iPhone-to-tablet transfer works. First-time pairing can stall at code confirmation. Reverse-direction transfer is not verified. |
| iPhone Mirroring | Not verified. It is separate from AirDrop and AirPlay. |
| Graphics | The app-specific fallbacks do not provide general HDR or Core Image shader compatibility. |
| Safari video playback | **Not fixed.** Hardware video decoding (Venus/Iris/AppleAVD) is not enabled in this build (`check-video-platform.py` is host register simulation only), and FairPlay/EME playback is limited; Safari video playback fails on hardware. |
| iOS/iPadOS wrapped App Store apps | **Not fixed.** iOS/iPadOS App Store wrapped bundles (tested with `Carrot4-mobile.app`, `Wrapper/Carrot4-mobile.app`) fail before process launch with `RBSRequestErrorDomain Code=5` / `NSPOSIXErrorDomain Code=153` (`Launchd job spawn failed`, `kern.unixnu_fairplay_diag` `last_unsupported_selector=0x89c`). This is not a GPU crash; native macOS apps and WebGL run on `NativeAdrenoMetal`. |
| Wi-Fi occasional post-boot high latency | **Workaround: reboot.** Observed 390–800 ms LAN RTT and ~130–150 KB/s throughput on 2.4 GHz even with all proxies disabled; rebooting the tablet restored normal Wi-Fi speed. |
| Keyboard backlight macOS UI / hotkeys | **Not wired.** WN8030 hardware backlight works via `keyboard-backlight=30` boot-arg and `kern.unixnu_kb_backlight` (`0..100`, adjustable via `scripts/sheng-ctl.sh`), but is not yet wired to macOS Control Center / brightness keys; sysctl reads `0` until first written at runtime, and the mic-mute LED is not synced. |
