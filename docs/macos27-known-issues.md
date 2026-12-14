# macOS 27.3 known issues on sheng

[简体中文](macos27-known-issues.zh-CN.md) · [Integration and build notes](../integration/macos27/README.md)

Validated on a China-market 12 GiB Xiaomi Pad 6S Pro 12.4 (26C5035r) unless otherwise noted.

| Area | Status and limits |
| --- | --- |
| WeChat Input / WeType | **Not fixed.** A controlled registration and text-field test passed, but the reported problem persists in normal use. The helper is diagnostic only. |
| Apps browser | Non-Apple apps can be found through Spotlight text search and opened normally, but are missing from the Apps grid in the reported setup. Both the standard index and the Apps scanner recognize the affected apps. Restarting the Spotlight GUI service refreshed its app index; appearance in the grid was not verified. Finder's Applications folder remains available. |
| Sleep and wake | System sleep and resume have not been validated. Display standby is not system sleep. AirDrop and ordinary Wi-Fi after sleep therefore remain untested. |
| AirDrop first pairing | An iPhone-to-tablet file transfer succeeded. One initial code confirmation stalled and a retry succeeded. First pairing on a fresh peer and other transfer directions are not yet qualified. |
| App Store | End-to-end sign-in, download and installation are not verified. |
| iPhone Mirroring | Not verified. It is separate from AirDrop and AirPlay. |
| Graphics | The qualified app-specific fallbacks are not general HDR or Core Image shader compatibility. Weather passed on a temporary image; it was not permanently flashed during qualification. |
