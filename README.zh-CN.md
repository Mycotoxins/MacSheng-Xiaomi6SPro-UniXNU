# UniXNU sheng

[English](README.md)

为搭载高通SM8550的小米平板6S Pro 12.4（代号`sheng`）提供设备支持。设备配置选用[UniXNU-sm8550-common](https://github.com/UniXNU/UniXNU-sm8550-common)。同一分支可以构建所有系统配置，通过`--os 17|26|27`选择目标。目前主要维护27系列配置。

本分支主要面向运行macOS 27.3（`26C5035r`）的国行12GiB机型。下文以上游[`UniXNU/UniXNU-sheng`](https://github.com/UniXNU/UniXNU-sheng)的`639d6a0`版本为对照。

## 本分支的改动

| 子系统 | 改动 |
| --- | --- |
| 内存 | 将12GiB机型的高地址内存窗口扩展到10GiB。[配套UEFI修复](https://github.com/lvmixj/uefi-sheng/commit/54b23397f7fb41c590f22d7f6891f1584f42fe77)保留访问时会触发异常的地址范围。一台12GiB平板报告了11.408GiB可用内存。 |
| 触摸屏 | 集成Novatek触控的共模干扰防护和HID抬手事件重试。屏幕从待机唤醒时会检查触控控制器。 |
| 焦点触控笔 | 合入[上游PR #163](https://github.com/UniXNU/UniXNU-sheng/pull/163)，为小米焦点触控笔M80p提供磁吸配对、BLE压感和按键输入，以及macOS状态应用。平板报告了非零压感，用户确认触控笔可以输入。详见[触控笔指南](scripts/pen/README.md)。 |
| 键盘盖 | 为macOS加入轻点点击和三指手势。启动时会合并首轮握手期间收到的重复认证请求。在受测平板上，键盘盖从登录界面出现到可以响应的时间由约100秒降至10秒以内。 |
| 电源与显示 | 合入[上游PR #183](https://github.com/UniXNU/UniXNU-sheng/pull/183)的显示待机和功耗调优，并包含本分支的充电和CPU改动。 |

启动镜像必须与已安装的macOS根卷及其Data种子配套。请使用匹配的UEFI和你自己的构建输入。设备专用镜像包含平台种子，保存在此公开分支之外。[移植记录](porting.toml)列出了各子系统的证据和测试范围。

## 目录结构

| 路径 | 内容 |
| --- | --- |
| `porting.toml` | 子系统的输入、发现、证据和验收标准 |
| `board.toml` | 设备配置和组件选择 |
| `feeds.toml` | 固定版本的SoC源码 |
| `configs/sheng_defconfig` | 设备内核设置 |
| `dts/sheng.dts` | 内存、CPU选择和外设配置 |
| `patches/xnu/series` | 板级补丁 |
| `proprietary-files.txt` | 固件输入路径 |
| `package/` | 设备策略、显示、输入和诊断 |
| `scripts/` | 设备构建与检查工具 |

`Adreno740`和`AdrenoMetal`实现GPU支持。共享的GMU、命令数据库和GPU SMMU操作位于SoC仓库的`Sm8550Platform`组件中。`sheng`提供GPU资源投票、签名的ZAP固件、预留内存和显示集成。GPU初始化使用已准备好的平台构建产物。硬件DTS包含GPU资源，ADT使用`unixnu,adt-name`导出节点。

`ShengUfs`包含设备的存储和持久化策略。`ShengHidInput`和`ShengNovatekTouch`负责输入集成。`QcomGeniSpi`提供共享SPI控制器接口。`Ath12kWifi`通过板级PCIe、MSI、DMA及网络接口提供Wi-Fi协议栈。载荷卷大小为208MiB。设备选择sRGB显示属性并请求120Hz显示时序。

## 开发记录

每次修改子系统时，请维护[porting.toml](porting.toml)。它记录硬件、配置、操作步骤、发现、证据和验收标准。[设备页面](https://unixnu.com/devices/sheng)会呈现这份记录。维护者和智能体遵循[同一份指南](https://unixnu.com/porting/records)。必需的`Porting record`持续集成检查会验证记录结构、组件覆盖情况，以及代码变更是否附有更新的发现或证据。

本仓库维护ShengUfs、ShengHidInput、ShengNovatekTouch和ShengPreflight子模块。共享组件来自所选配置及UniXNU组件目录。修改存储资源或策略前，请先阅读[UFS指南](https://unixnu.com/porting/ufs)。

## 构建

在本设备仓库中执行一条命令即可完成依赖准备、构建前检查、补丁应用、内核编译、打包、固件构建、载荷与启动镜像生成，以及清单生成。

```sh
UNIXNU_UNIQUE_CHIP_ID=<8 hex digits> scripts/package.sh --os 27 --uefi ../uefi-sheng
```

- 固件输入来自`board.toml`的`[firmware.image]`固定的官方Fastboot归档。构建前检查会使用并发HTTP分段请求下载归档，只保留移植所需的输入，随后删除归档，并在固件仓库的检出目录中生成固件卷构建所需的`Binaries/sheng`模块。提取出的固件不存入任何仓库。
- `UNIXNU_UNIQUE_CHIP_ID`是设备的平台种子，由8位十六进制数字组成。它会嵌入镜像，不存入任何仓库。
- 内核缓存、信任缓存和系统卷来自系统配置固定的IPSW。生成的GPU头文件来自系统配置固定的源码。
- 构建产物位于UniXNU检出目录下的`out/sheng/<profile>/<config>/`，包括`boot/boot.img`、`payload/payload.img`、`kernel/kernel.macho`和`package.manifest.json`。
- `--check`在依赖准备、构建前检查及补丁应用后停止。若源码已在本地固定版本，`--no-deps`可跳过获取源码。

有关固定构建步骤、`board.toml`配置项和构建过程中的验证，请参阅[打包脚本](https://unixnu.com/porting/packaging)页面。
