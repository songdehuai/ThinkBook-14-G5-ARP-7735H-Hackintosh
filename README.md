# ThinkBook 14+ 2023 锐龙版 · macOS Tahoe

**ThinkBook 14 G5+ ARP（21HY） · Ryzen 7 7735H · Radeon 680M**

记录一台联想笔记本从 USB 安装、内屏点亮，到 Metal 3、HiDPI 和触摸板延迟排查的适配过程。实测系统为 macOS Tahoe 26.7.3（25G342），BIOS 为 LECN21WW。7840HS / 780M 属于另一套显卡方案，请先核对 CPU 和显卡设备 ID。

[安装与回退](docs/INSTALL.md) · [触摸板对照测试](docs/TRACKPAD.md) · [依赖与校验值](docs/COMPONENTS.md) · [安装配置](profiles/install.plist) · [日常配置](profiles/daily.plist)

> [!IMPORTANT]
> 仓库提供脱敏模板和离线组装工具。下载仓库后还需要两个上游 ZIP 和自己的机型标识。请先用备用 U 盘启动，保留原引导。日常版沿用实测机的宽松 SIP 设置，涉及第三方内核扩展，阅读[安全说明](docs/INSTALL.md#安全边界)后再决定是否使用。

## 实测结果

| 部件 | 本机结果 | 验证依据 |
| --- | --- | --- |
| CPU / 引导 | 8 核 16 线程 · OpenCore 1.0.8 | 能完成安装，V8 已写入内置 SSD |
| Radeon 680M（1002:1681） | Metal 3，系统报告 1 GB 显存 | IOAccelerator 与 RembrandtGPUPeer 已加载 |
| 内屏 | 2880 × 1800，90 Hz，亮度可调 | 1440 × 900 真 2× HiDPI |
| ELAN0662 触摸板 | 移动、按压、双指滚动、多指手势正常 | GPIO 初期跟手，使用一段时间后出现延迟。常规轮询短测较稳定 |
| 键盘、摄像头 | 正常 | 实机操作与预览 |
| Realtek ALC257 | 播放正常 | 扬声器与耳机设备均枚举，内置麦克风待测 |
| Intel 无线网与蓝牙 | 正常 | Wi-Fi 可联网，蓝牙已实测 |
| 外接显示器 | 当前关闭 | 日常配置含 `-rbgpunoextdisp` |
| 睡眠唤醒、视频编解码、读卡器、有线网络、隔空投送 | 待测 | 未包含试验性的有线网卡和读卡器配置 |

**建议先用 `polling` 建立对照。** 本机用 GPIO 时曾出现抬手后指针仍在追赶，外接鼠标正常。新增的 `poll8` 已通过离线组装与配置回退测试，实机响应和续航待验证。未验证系统升级、其他 BIOS 版本或其他触摸板批次。

## 选择配置

| 构建目标 | 场景 | 显卡插件 | 触摸板 |
| --- | --- | --- | --- |
| `install` | 启动安装器和初次进入桌面 | 不加载 | 未加联想补丁，建议备 USB 鼠标 |
| `prepare` | 安装显卡系统组件前的过渡阶段 | 不加载 | 同安装版 |
| `daily` | 已安装配套系统组件后的日常启动 | 2.0.1 | 自动选择，本机为 GPIO |
| `polling` | 建议先测，亦可用来回退 | 2.0.1 | 常规轮询，空闲 50 ms |
| `poll8` | 实验选项，改善停顿后首次触摸 | 2.0.1 | 空闲 8 ms，活跃 2 ms |

安装与日常模板分别存放在 `profiles/`。工具由安装模板派生准备版，由日常模板派生两种轮询版。已有 EFI 可直接从备份[生成切换配置](docs/TRACKPAD.md)，无需重新生成三码。

## 复现关键改动

1. **安装中出现禁止符号**。本机已枚举 U 盘，但停在 `Still waiting for root device`。换端口无效，启用 XhciNudge 并保留 `xhcinudge=1` 后安装成功。
2. **进入桌面只有 19 MB 显存**。替换原项目的 Phoenix 显卡方案，配对使用 RembrandtGPU 和 RBAMDFramebuffer。前者在 EFI，后者在系统辅助内核集合里。
3. **内屏停在启动白字**。本机增加 `rbgpufbatymb=32` 后进入桌面。该参数用于这里的内屏方案，不能用来设定 BIOS 的 UMA 显存容量。
4. **触摸板可见但有延迟**。先用限定 DSDT 的补丁让固件按 THPD 选择型号，再移除 `-vi2c-force-polling`，本机报告从 Polling 变为 GPIO。
5. **系统出现 7840HS 名称**。原配置的 `revcpuname` 写死了 CPU 文本。已改为 7735H 与 680M，保留 `MacBookPro16,1`，关闭原机器的风扇驱动。

详细操作见 [从空白机到日常引导](docs/INSTALL.md)。运行 `python3 scripts/check.py` 可以在 Git 克隆目录内检查公开文件、五种配置和九种模式切换。

## 分享前检查

模板中序列号与 MLB 留空，UUID 与 ROM 全零。请勿公开 `local/`、成品 EFI、原始 ACPI、SysReport、NVRAM、系统信息截图或启动日志。提交前先检查暂存差异，再运行检查脚本。CI 只能在上传后检查，不能撤销已经公开的内容。

配置改编自 bbbbrt 的机械革命无界 14 Pro 项目。保留[原始授权声明](docs/UPSTREAM-LICENSE)，第三方组件归各自作者所有。项目不含 macOS 镜像或第三方驱动二进制。
