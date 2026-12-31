# 依赖与校验值

## 两个输入文件

| 文件 | 来源 |
| --- | --- |
| `Mechrevo-Wujie14Pro-7840HS-780M-EFI.zip` | bbbbrt 的 [mechrevo-wujie14pro-7840hs-780m-hackintosh-efi](https://github.com/search?q=mechrevo-wujie14pro-7840hs-780m-hackintosh-efi&type=repositories) 项目，取 `release/` 内的同名文件。下载整个仓库时，请先解开外层压缩包。 |
| `Radeonized-2.0.1.zip` | [FranciumOS-org / Radeonized v2.0.1](https://github.com/FranciumOS-org/Radeonized/releases/tag/v2.0.1) 的手动安装包。离线安装器 `Radeonize-2.0.1-offline.dmg` 另用于安装系统组件。 |

机械革命项目的来源快照为 `d631f900a4eb36012ab6ba247eb48122b8600c3c`。仓库名链接指向 GitHub 搜索，原始远程地址尚未独立核实。用以下 SHA-256 与本次实测输入比对。它们只能确认文件一致性，无法代替来源审查。

```text
5634eb9c604d8e419491645a620312d62dc6d2df917b1ff4b2912271d2a900a9  Mechrevo-Wujie14Pro-7840HS-780M-EFI.zip
d66cbd916cafcf4c2adaae37dedc1aab6a1d688d6ceb44ed1a4579a56e62848a  Radeonized-2.0.1.zip
44d224518a3e659f6b44bca9500d18781cd285913a6d9ed7c6d24fdb921f6c81  Radeonize-2.0.1-offline.dmg
```

构建脚本只读取本地 ZIP。它忽略上游 config.plist 及并列备份，使用本仓库模板。日常版与两种轮询版只从显卡 ZIP 中取 RembrandtGPU.kext。版本或摘要不符时会停止，不要直接删除校验。机器的固件、CPU、显示器分辨率不同，即使摘要相同也不能保证启动。

## 驱动清单

| 组件 | 版本或作用 |
| --- | --- |
| [OpenCorePkg](https://github.com/acidanthera/OpenCorePkg) / [AMD Vanilla](https://github.com/AMD-OSX/AMD_Vanilla) | 引导与 AMD 内核补丁，按 8 物理核心配置 |
| [Lilu](https://github.com/acidanthera/Lilu) / [VirtualSMC](https://github.com/acidanthera/VirtualSMC) | 1.7.2 / 1.3.8，含电池插件 |
| [RestrictEvents](https://github.com/acidanthera/RestrictEvents) | 1.1.6，CPU 名称 |
| [Radeonized](https://github.com/FranciumOS-org/Radeonized) | 2.0.1，两个组件必须匹配 |
| [XhciNudge](https://github.com/MonkaKokosowa/XhciNudge) | 1.0.0，配合 USB 安装 |
| [VoodooI2C](https://github.com/VoodooI2C/VoodooI2C) / [VoodooI2CHID](https://github.com/VoodooI2C/VoodooI2CHID) | I²C 2.9.1，触摸板与 GPIO |
| [VoodooPS2](https://github.com/acidanthera/VoodooPS2) / [BrightnessKeys](https://github.com/acidanthera/BrightnessKeys) | 键盘与亮度键 |
| [ForbiddenItlwm / BTLEAdvFixup](https://github.com/retropineaple/ForbiddenItlwm) | Wi-Fi 与蓝牙配套修复 |
| [IntelBluetoothFirmware](https://github.com/emulatorchen/IntelBluetoothFirmware) / [BlueToolFixup](https://github.com/acidanthera/BrcmPatchRAM) | 固件 2.5.2 与蓝牙兼容 |
| VoodooHDA_BL | 3.7.1，来自基础包。定制构建来源及再分发许可仍待核实 |

完整加载列表与顺序以各配置的 `Kernel → Add → Enabled` 为准。基础包中的 PhxBringup、MechrevoFan 等保留在本地构建目录，但没有启用。不要对成品目录直接执行全量启用。

## poll8 额外检查

低延迟版在构建时还会核对 VoodooI2CHID 的两个文件，并要求目标指令只出现一次。以下是第三方驱动文件的 SHA-256，不含设备标识。

```text
41265cdd66c939f776e825491b436eee4a4766e36ce766ea7e37776dc04d8f9a  VoodooI2CHID.kext/Contents/MacOS/VoodooI2CHID
fc0299fce00c4d0e054ba3501f28a773c4cf3dc4d4684ae10fe4584b010b8f25  VoodooI2CHID.kext/Contents/Info.plist
```

校验逻辑见 [poll8.py](../scripts/poll8.py)。更换驱动前请先切回普通轮询。不要把此补丁直接套到其他版本上。

## 许可和来源

本项目仅分享配置改动、复现记录和本地工具。上游配置的授权声明保留在 [UPSTREAM-LICENSE](UPSTREAM-LICENSE)。其末尾所指的第三方声明位于原项目。构建产物含独立许可的组件及个人标识，不应直接作为公开附件。
