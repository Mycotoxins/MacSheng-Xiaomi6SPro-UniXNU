# sheng macOS 27.3 已知问题

[English](macos27-known-issues.md) · [集成与构建记录（英文）](../integration/macos27/README.md)

除非特别说明，测试机为国行 12 GiB 小米平板 6S Pro 12.4，系统构建号为 `26C5035r`。

| 项目 | 现状与限制 |
| --- | --- |
| 微信输入法 | **未修复。** 补齐输入源登记仍不能解决日常使用中的问题；弹出或更新候选窗会触发 `WindowServer` `display 1` 约 6 秒的显示 fence 超时导致全局卡顿。 |
| Apps 网格 | 第三方应用可以通过 Spotlight 搜到，但仍可能不显示在 Apps 网格。可从 Finder 的「应用程序」打开。 |
| 系统睡眠与唤醒 | 系统睡眠和恢复尚未验证，熄屏待机不等同于系统睡眠。睡眠后的普通 Wi-Fi 和隔空投送还没测。 |
| 隔空投送首次配对 | iPhone 向平板传输文件可用。首次配对可能卡在验证码确认，反向传输尚未验证。 |
| iPhone 镜像 | 尚未验证。它与隔空投送、隔空播放是不同功能。 |
| 图形 | 补丁只针对特定应用，不提供通用 HDR 或 Core Image 着色器兼容性。 |
| Safari 视频播放 | **未修复。** 当前构建未启用硬件视频解码（Venus/Iris/AppleAVD，`check-video-platform.py` 仅为主机寄存器模拟），叠加 FairPlay/EME 限制，Safari 实机播放视频失败。 |
| iOS/iPadOS App Store 封装应用 | **未修复。** App Store 下载的 iOS 封装包（以 `Carrot4-mobile.app` / `Wrapper/` 实测）在拉起阶段即报错 `RBSRequestErrorDomain Code=5` / `NSPOSIXErrorDomain Code=153`（`Launchd job spawn failed`，`kern.unixnu_fairplay_diag` 记录 `last_unsupported_selector=0x89c`），并非 GPU 崩溃；原生 macOS 应用与 WebGL 均正常跑在 `NativeAdrenoMetal` 上。 |
| Wi‑Fi 开机偶发高延迟 | **规避：重启恢复。** 实测单次启动后即使关闭全部代理仍出现 2.4 GHz 下 390–800 ms 局域网延迟与约 130–150 KB/s 吞吐，重启平板后恢复正常上网。 |
