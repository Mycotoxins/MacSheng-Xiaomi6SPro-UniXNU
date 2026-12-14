# macOS 27.3 known issues on sheng

[简体中文](macos27-known-issues.zh-CN.md) · [Integration and build notes](../integration/macos27/README.md)

Validated on a China-market 12 GiB Xiaomi Pad 6S Pro 12.4 (26C5035r) unless otherwise noted.

| Area | Status and limits |
| --- | --- |
| WeChat Input / WeType | **Not fixed.** Input-source registration alone does not resolve the problem in normal use; ordering or updating the candidate window triggers a ~6 s `WindowServer` `display 1` swap-fence timeout. |
| Apps browser | Third-party apps can appear in Spotlight search while missing from the Apps grid. They can still be opened from Finder's Applications folder. |
| Sleep and wake | System sleep and resume have not been validated. Display standby is not system sleep. AirDrop and ordinary Wi-Fi after sleep therefore remain untested. |
| AirDrop first pairing | iPhone-to-tablet transfer works. First-time pairing can stall at code confirmation. Reverse-direction transfer is not verified. |
| iPhone Mirroring | Not verified. It is separate from AirDrop and AirPlay. |
| Graphics | The app-specific fallbacks do not provide general HDR or Core Image shader compatibility. |
