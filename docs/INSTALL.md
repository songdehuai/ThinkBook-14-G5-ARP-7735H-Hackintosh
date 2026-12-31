# 从空白机到日常引导

## 安全边界

- 先做独立数据备份，保存当前能启动的 U 盘或完整 EFI，准备 USB 鼠标和另一台可读写 FAT 分区的电脑。不要覆盖唯一能启动的副本。
- 本机固件为 LECN21WW。先核对 21HY、7735H、680M 和实际触摸板。使用 UEFI 和集成显卡。实测配置的 OpenCore SecureBootModel 为 Disabled，固件的 Secure Boot 是单独的设置。
- 安装版 `csr-active-config` 为 `00000000`。准备版、日常版和轮询版保留本机测试时的 `6f020000`，降低多项 SIP 保护，允许加载未签名内核组件。这是本机实测条件，未确定最小必要权限。没有接受相关风险时请停在安装版。
- 脚本只在项目的 `local/` 下生成文件。不会联网、分区、挂载磁盘、安装驱动或更新 BIOS。请自己核对目标磁盘。不要把任何示例盘号当作自己的目标。
- 切换身份可能触发账户重新验证。先完成启动测试再考虑登录个人服务。不要使用公开分享或其他设备上的三码。

## 1 · 离线组装

在装有 Python 3.9 或更高版本的电脑上打开项目根目录。把[两个上游 ZIP](COMPONENTS.md) 放入下载目录，保留原文件名。以下示例使用 macOS 终端。

```sh
BASE="$HOME/Downloads/Mechrevo-Wujie14Pro-7840HS-780M-EFI.zip"
GPU="$HOME/Downloads/Radeonized-2.0.1.zip"
shasum -a 256 "$BASE" "$GPU"
```

用 [GenSMBIOS](https://github.com/corpnewt/GenSMBIOS) 或 OpenCore 的 macserial 为 `MacBookPro16,1` 生成本机序列号和 MLB。输入时不显示字符。脚本仅做格式检查，自动创建 UUID 与固定的本地管理 ROM。保存好自己的 `local/identity.plist`。

```sh
python3 scripts/build.py identity
python3 scripts/build.py install --base "$BASE"
python3 scripts/build.py prepare --base "$BASE"
python3 scripts/build.py daily --base "$BASE" --gpu "$GPU"
python3 scripts/build.py polling --base "$BASE" --gpu "$GPU"
# 可选，触摸板低延迟实验版
python3 scripts/build.py poll8 --base "$BASE" --gpu "$GPU"
```

结果分别位于 `local/安装目标名/EFI`，例如 `local/daily/EFI`。工具拒绝覆盖现有输出。重新构建前，将对应旧输出移到安全位置，保留身份文件。只做结构检查时可以跳过 identity，给构建命令附加 `--blank`，输出目录会带 `-blank`，不要拿空身份版本日常使用。

## 2 · USB 先行

1. 使用自己取得的完整安装器，按 [Apple 的安装介质说明](https://support.apple.com/zh-cn/101578) 准备独立 U 盘。制作安装器可能清空所选卷，先备份。本仓库只处理引导部分。
2. 确认目标是可启动的 USB EFI 分区，完整备份已有 EFI。将 `local/install/EFI` 作为分区根目录下的 EFI。核对 `EFI/BOOT/bootx64.efi`、`EFI/OC/OpenCore.efi` 与 `EFI/OC/config.plist`，防止多套一层 EFI。
3. 开机按 F12 选择 U 盘，进入安装器。安装过程中继续用 USB 引导，按进度选择目标盘的安装阶段，最后进入已装系统。初次进入桌面图形缓慢是本机观察到的现象。
4. 出现禁止符号时先看是否有 `Still waiting for root device`。核对 XhciNudge 是否启用、启动参数是否生效，再检查 USB 枚举与安装介质完整性。禁止符号本身无法定位原因。

## 3 · 配对安装 Radeonized

保留安装版救援盘。用另一份 USB EFI 测试以下步骤，始终选择已安装的系统。

1. 先使用 `local/prepare/EFI` 引导，运行 `csrutil status` 了解当前保护状态。此时 EFI 尚未启用 RembrandtGPU。
2. 阅读 [Radeonized v2.0.1 发布说明](https://github.com/FranciumOS-org/Radeonized/releases/tag/v2.0.1) 与包内的 `README-INSTALL.md`。使用该版本的 Radeonize 工具备份并安装系统端 RBAMDFramebuffer.kext，完成辅助内核集合重建。保留上游生成的恢复备份。出现错误就停止，不能只凭文件存在判断成功。
3. 换为 `local/polling/EFI`，或使用 `local/daily/EFI` 对照 GPIO。本地组装已经把同版本 RembrandtGPU.kext 放在 Lilu 之后，无需重复注入。先只接内屏，不合盖。确认普通轮询可用后，再按[触摸板测试说明](TRACKPAD.md)试用 `local/poll8/EFI`。
4. 进桌面后分别核对显示输出、两部分驱动和触摸板模式。以下命令只读取状态。输出可能含设备信息，不要原样上传。

```sh
system_profiler SPDisplaysDataType
kmutil showloaded | grep -i rembrandt
ioreg -r -c IOAccelerator -w0 | grep 'class IOAccelerator'
ioreg -r -n TPD0 -l -w0 | grep 'Interrupt Mode'
```

实测能看到 Metal 3 和两项 rembrandtgpu 扩展。触摸板在 daily 下报告 GPIO，在 polling 下报告 Polling。另用窗口拖动、网页滚动、静止几秒后首次移动指针、按压和多指手势交叉验证。若白字后黑屏，先退回安装版。切换 EFI 无法移除已写入系统的驱动，要恢复系统端请使用 Radeonize 的备份还原流程。

## 4 · 内屏与触摸板

- 内屏参数为 `rbgpufbatymb=32`、`-rbgpufbhidpi` 和 `-rbgpunoextdisp`。先在系统设置中选择 1440 × 900，确认物理像素仍为 2880 × 1800。
- 如需比对缩放模式，可用 Xcode 命令行工具编译仓库内的只读查询与限时试用程序。默认仅列出模式。仅连接内屏并在本机终端执行 `--try`，20 秒内输入 y 回车保留当前会话的显示模式，超时尝试恢复。
- ELAN0662 的 GPIO 中断资源由本机固件提供。ACPI 补丁仅匹配长度 68213、OEM Table ID 为 `CB-01` 后接三个空格的 DSDT。它调整六处 TPOS 条件并保留 THPD 型号选择。其他 BIOS 若未命中，先检查本机 DSDT，避免去掉匹配限制或盲目套引脚号。

```sh
mkdir -p local
clang -arch x86_64 scripts/panel.c -framework CoreGraphics -framework CoreFoundation -o local/panel
./local/panel
./local/panel --try
```

## 5 · 转入内置 SSD 与回退

先验证从 USB 冷启动两次。检查触摸板、网络、蓝牙、声音、屏幕亮度和摄像头。保留可用的 USB 救援盘。

```sh
diskutil info /
diskutil apfs list
diskutil list physical
```

从当前系统的 APFS 容器追踪到 Physical Store，再找同一物理 GPT 盘上的唯一 EFI 分区。本机旧脚本误将缺失的 Whole 字段解释为非 GPT，通过物理分区表与分区归属复核后解决。遇到多个物理存储、目标不明或 EFI 缺失就停止，不要抹盘。

确认磁盘型号和容量，挂载目标 EFI，将原 EFI 完整复制到另一个介质并核对备份。只替换目标中的 `EFI/OC` 和 `EFI/BOOT/BOOTX64.EFI`，保留其他引导目录。已有通用启动文件可能服务于其他系统，替换前先确认能恢复。比对文件，卸载，关机拔 U 盘，再用 F12 选择内置 SSD。启动失败时从保留的 USB 引导，重新定位同一 EFI 并恢复原文件。无需修改分区表。
