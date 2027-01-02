<!-- SPDX-License-Identifier: BSD-2-Clause-Patent -->
<!-- Copyright (C) 2026 The YouNiXNU Project -->

<p align="center">
  <a href="README.md">English</a> | 简体中文
</p>

# YouNiXNU kebab

属于 [YouNiXNU](https://github.com/YouNiXNU/manifest)。OnePlus 8T（KB2000，SM8250），arm64，16K 页。

目标：**iPadOS 17.7.11（`21H461`）**（`uni_kebab-ipados17-reference`），XNU 10063.141.1。

SoC 仓库：[`chizuki67889/sm8250_common`](https://github.com/chizuki67889/sm8250_common)（`hardware/qcom/sm8250`；等待转入 YouNiXNU org）。

Kernel base：`kernel/common`（UCK `uck-10063`，base `9b7036a`，XNU 10063.141.1）；保留 org 标准的 `legacy_adapter` build scripts（与 `device_xiaomi_sheng`、`device_nothing_pong` 相同）。

## 当前状态

- 手机当前可启动至 **SpringBoard**（iPadOS 17.7.11 / XNU 10063），UFS `userdata` 已用 `m userdata` 重建并恢复。
- Native UCK kernel/package/userdata 已重建完成（kernel `a7f895dc...`、boot `31e7d582...`、payload `01a4dd35...`、userdata `f7c29dc9...`）；新 boot 存于 `.kebab-proprietary/images/kebab-boot-uck10063-512clean-newfd.img`，并已在 S3908 触控工作中刷入实测。
- **S3908 物理触控与按鍵已可用**：pre-refactor driver 已从开发 session 恢复，整合为五个 `10063-kebab-touch-*` patches（设备 patch 44+5=49，SoC 2 个；最终 kernel `3c241e06...`、boot `6319d57f...`）。boot log 确认 clocks、rails、pins、GENI、app info、HID startup、report polling 都成功；最终 image 已由操作者确认触控、长按、edge swipe/slide unlock、多指、volume、power 全部正常，延迟可接受。
- 10063 firmware 的 touch report 是 **7-byte header（`a5 03` + 5 bytes）+ N 个 7-byte records**，每个 record 前 2 bytes 前缀、后 5 bytes 是 40-bit contact；payload 长度 7/14/21/28/35/42 对应 N=0..5，driver 现在默认使用这个 layout（不再需要 report-style boot arg）。`0x25` GET_REPORT_CONFIG 在这版 firmware 只回 empty status（最多试 4 次），driver 会用未补零的 13-byte program 重试；`0x05` enable report 总是送出（不再需要 enable-report boot arg）。最终 touch boot arg 只保留 `sm8250-touch-hardware=1`，`sm8250-touch-dump=1` 仅供诊断。
- 长按问题已修正：14/21/28-byte report 偶尔会有 record 但没有 active contact，driver 会把它记为 pending；下一个 active report 会取消，只有真正的 7-byte release 或 80ms timeout 才会 release，因此不再拆成多次短按。Power/volume 由 kernel 读取 PM8150 PON `0x0810` 与 GPIO6/7 `0xc510`/`0xc610`，两次 sample debounce 后经既有 Consumer Control report 2 的 bit1/2/3 送给 HID。
- `sm8250-touch-vendor=1` 是先前失败的诊断，不在当前路径。手机目前跑最终 boot `6319d57f...`，旧 synthetic boot 备份为 `31e7d582...`。
- GPU/Metal、Wi‑Fi、audio、cellular 仍未完成；`sheng-touch-hid=1` / `sm8250-synth-swipe=1` 保留为未启用硬件触控时的 fallback。触控详情见 `touch/PORTING.md`；成功日志见 `analysis/kebab-touch-keys-longpress-20270102.log` 与 `analysis/kebab-touch-final-clean-20270102.log`，历史日志见 `analysis/kebab-touch-style2-success-20270102.log`、`analysis/kebab-touch-final-boot-20270102.log`、`analysis/kebab-touch-program-boot-20270101.log`、`analysis/kebab-touch-vendor-boot-20270101.log`。
- 仍使用旧 `UniXNU-kebab` hardware/package tree 作为 refactored build 的 legacy adapter。

## 发布与 PR

- Device repo：<https://github.com/chizuki67889/device_oneplus_kebab>
- 官方 build 修正 PR #2：已合并（<https://github.com/YouNiXNU/build/pull/2>，build pin `fe23ba0`）
- iPadOS 17 OS profile PR #2：待 review（<https://github.com/YouNiXNU/manifest/pull/2>）
- Native UCK manifest branch：`chizuki67889/manifest` `kebab-uck`（`e8b0234`，含 `ipados17` profile、官方 build pin `fe23ba0` 与 `kernel_common` `uck-10063` base `9b7036a`）
- `uck-10063` branch：<https://github.com/chizuki67889/kernel_common/tree/uck-10063>（base tree 与 Apple `xnu-10063.141.1` 相同；等待 YouNiXNU org 建 branch）
- S3908 触控分支：`port/s3908-touch`（此 device repo 与 `chizuki67889/UniXNU-kebab`，已 push，未开 PR）
- SoC repo：`chizuki67889/sm8250_common`（`0acf422`；等待 org 收錄）
- 仓库目前仍在 `chizuki67889` 下；local manifests 暂时使用 `remote="chizuki"`，转入 YouNiXNU org 后切换为 `younixnu`。

## 构建入口

```sh
export PATH=/opt/unixnu-linux/CommandLineTools/usr/bin:/opt/unixnu-linux/XcodeDefault.xctoolchain/usr/bin:/opt/unixnu-linux/bin:$PATH
source build/envsetup.sh
lunch uni_kebab-ipados17-reference
m nothing
m dtb
m kernel-prep
m kernel
m userdata --dry-run
m userdata
m --dry-run package
# m package 需要非零 8-hex platform seed；不在 Git 中保存。
UNIXNU_UNIQUE_CHIP_ID=YOURSEED m package
```

完整启动过程、状态记录与 userdata 细节见 [English README](README.md)。

## 许可证

BSD-2-Clause-Patent。见 [LICENSE](LICENSE)。引入的 device patches 保留原始许可证。
