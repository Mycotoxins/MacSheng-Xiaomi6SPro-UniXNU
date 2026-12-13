# UniXNU sheng

[English](README.md)

这个分支为小米平板6S Pro 12.4（`sheng`，骁龙8 Gen 2）提供系统移植支持。主要验证对象是国行12GiB机型，运行macOS 27.3（`26C5035r`）。构建入口也提供其他系统配置，可以通过`--os 17|26|27`选择。

## 相对于上游的改动

以下以[上游`UniXNU/UniXNU-sheng`](https://github.com/UniXNU/UniXNU-sheng)的`639d6a0`为对照。

| 子系统 | 改动与验证 |
| --- | --- |
| 内存 | 国行12GiB机型的高地址内存窗口扩到10GiB。[配套UEFI修复](https://github.com/lvmixj/uefi-sheng/commit/54b23397f7fb41c590f22d7f6891f1584f42fe77)保留访问会发生异常的地址范围。真机识别到11.408GiB可用内存。 |
| 触摸屏 | 合入Novatek触控的共模干扰过滤和HID抬手事件重试，显示器从待机唤醒时会检查触控控制器。 |
| 小米焦点触控笔 | 合入[上游PR #163](https://github.com/UniXNU/UniXNU-sheng/pull/163)，支持M80p的磁吸配对、蓝牙压感和按键，以及macOS状态应用。真机记录到非零压感，用户确认可以使用。详见[焦点笔说明](scripts/pen/README.md)。 |
| 小米键盘盖 | macOS支持轻点点击和三指手势。启动时会合并同一轮认证中的重复请求。此前实测登录界面出现后约100秒才响应，修复后缩短到10秒以内。 |
| 显示与电源 | 合入[上游PR #183](https://github.com/UniXNU/UniXNU-sheng/pull/183)的显示待机和功耗调优，并包含本分支的充电和CPU改动。 |

## 构建与启动

把设备仓库、UniXNU核心仓库和配套UEFI仓库放在同一级目录。按[英文构建说明](README.md#build)准备对应的固件、系统镜像和自己的设备种子，再从本仓库运行`package.sh`。国行12GiB构建需要配套的[UEFI内存修复](https://github.com/lvmixj/uefi-sheng/commit/54b23397f7fb41c590f22d7f6891f1584f42fe77)。

启动镜像需要与已安装的macOS根卷及Data种子配套。设备专用镜像内嵌设备种子，保存在本地。替换启动镜像时，可先用Fastboot临时启动并验证；已安装的macOS在更换配套`boot.img`时无需重写`userdata`。

## 代码与验证

- [board.toml](board.toml)保存设备和各系统版本的配置。
- [package/](package/)保存设备驱动和策略，[scripts/](scripts/)保存构建与检查工具。
- [porting.toml](porting.toml)记录各子系统的验收证据和范围。
