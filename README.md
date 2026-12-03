# K80 Pro / POCO F7 Ultra touch unlock

为 `miro` 指定国际版 HyperOS 构建两个互斥的 Magisk 触控模块：**游戏档 240** 和 **游戏增强档 480（THP）**。现包含 **OS4.0.3.0.XOMMIXM**。

实机来自国行 Redmi K80 Pro 刷国际版 ROM；零售 POCO F7 Ultra 未单独验证，不适用于小米平板。需要已解锁 Bootloader 和可用的 Magisk root。本项目不提供 root 或启动镜像。

**480 表示该控制档下测得约 480 Hz 的 THP 处理后事件上报，尚不能证明触控芯片以 480 Hz 物理扫描。** 不修改显示刷新率，不是 2560 Hz 瞬时采样解锁，也不保证所有应用始终达到目标速率。

## 支持范围

- `OS3.0.302.0.WOMMIXM`
- `OS3.0.303.0.WOMMIXM`
- `OS4.0.1.0.XOMMIXM`
- `OS4.0.3.0.XOMMIXM`

[profiles.json](profiles.json) 锁定完整 ROM、FocalTech 驱动、xiaomi_touch 驱动和厂商触控 HAL 的 SHA-256。安装与启动均检查。OTA 后不符会自动停用，其他 OS4 小版本也不能直接套用。

## 构建

电脑需要 Python 3，以及支持 AArch64 Linux 汇编目标的 Clang。macOS 可使用已安装的 Apple Clang；不需要 Android SDK/NDK 或第三方 Python 包。

```sh
python3 build.py --profile OS4.0.3.0.XOMMIXM --mode 480
# 若要构建 240 档，单独生成另一个包：
python3 build.py --profile OS4.0.3.0.XOMMIXM --mode 240
```

输出为 `build/K80Pro-Touch-<模式>-<ROM>.zip`，可用 `--output` 改为新路径、`--clang` 指定编译器；已有文件不会覆盖。构建不下载、不连接手机。四个 ARM64 工具从本仓库独立汇编源码生成；拒绝含未解析重定位的目标文件。

在 Magisk 中从本地安装**其中一个**包，再正常重启。安装前停用另一个触控模块并重启，避免旧进程仍在运行；不要同时暂存安装两档。安装和运行检查会阻止另一档已启用时启动，但不能识别第三方模块或所有系统功能的冲突。

## 两档如何工作

| 控制项 | 游戏档 240 | 增强档 480 |
| --- | --- | --- |
| 模块 ID | k80_touch_game | k80_touch_super |
| 内核 Touch_Game_Mode | 1 | 1 |
| HAL force-high，mode 1116 | 1 | 0 |
| HAL Game，mode 0 | 不额外设置 | 1 |
| HAL Super Report，mode 202 | 不额外设置 | 1 |
| 已测事件中位间隔 | 约 4.17 ms | 约 2.08 ms |

该机型配置中普通档 IC/THP 为 135/135，游戏档为 240/240，增强档为 240/480；force-high 路径将 IC/THP 设为 240/240。因此 480 档需要关闭 force-high，再启用 HAL 游戏和增强开关。只写内核游戏标记的早期尝试约 136 Hz，不能作为 240 档成功的证据。

详见 [接口与实测记录](docs/validation.md)。源码没有厂商驱动、HAL 或固件，使用现有接口，不写触控固件、寄存器或电源参数。

## 状态、退出与局限

服务每 5 秒重申控制状态。状态 `ACTIVE_CONTROL_PROFILE_480` 或 `240` 表示命令执行和内核标记检查通过，**不是实时频率计**；期间系统游戏功能、应用或其他模块仍可能覆盖状态。启用可能增加功耗，尚无受控功耗差值数据。

```sh
adb shell "su -c 'cat /data/adb/modules/k80_touch_super/status'"
```

240 档将路径中的 `k80_touch_super` 改为 `k80_touch_game`。模块页“操作”会停用当前档，服务通常在 7 秒内尝试恢复：还原启动时读到的内核游戏标记，关闭 force-high，以及增强档设置的 HAL Game/Super。HAL 原始状态未保存；正常重启可让系统重新建立默认状态。

也可停用或卸载模块后正常重启；ADB/root 可用时：

```sh
adb shell "su -c 'touch /data/adb/modules/k80_touch_super/disable'"
adb reboot
```

公开服务版本为 `1.3-source`：保留已实测的控制序列，修复 HAL 设置失败却被内核标记成功掩盖的问题，连续 3 轮失败后停用。此失败处理已离线模拟验证；下表 OS4 实机数据来自此前 v1.2 服务，**尚未对公开 v1.3-source 服务另做实机验证**。安装 root 模块存在启动或触控异常风险；保存工作并保留恢复途径。

## 验证与许可证

OS4.0.3.0 已验证 480 档启用和重启后恢复，并保留三项组件的完整哈希检查。该版本尚未重新采集触控事件。OS4.0.1.0 连续滑动测得中位间隔 **2.083 ms（约 480.08 Hz）**；OS3 的 240 和 480 档数据、统计限制、离线测试方法见 [validation.md](docs/validation.md)。工具重建结果与本地已实测版本逐字节一致；不公开原始输入事件记录。

```sh
python3 -m unittest discover -s tests -v
```

独立源码与文档采用 [MIT](LICENSE)，见 [NOTICE](NOTICE)。仓库不发布厂商组件、安装 ZIP、设备转储或个人数据。

相关项目：[Wi-Fi 6 GHz 解锁](https://github.com/XZLYxz/k80-pro-poco-f7ultra-6ghz-unlock)。
