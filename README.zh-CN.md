<!-- SPDX-License-Identifier: BSD-2-Clause-Patent -->
<!-- Copyright (C) 2026 The YouNiXNU Project -->

<p align="center">
  <a href="README.md">English</a> | 简体中文
</p>

# YouNiXNU kebab

属于 [YouNiXNU](https://github.com/YouNiXNU/manifest)。OnePlus 8T（KB2000，SM8250），arm64，16K 页。

目标：**iPadOS 17.7.11（`21H461`）**（`uni_kebab-ipados17-reference`），XNU 10063.141.1。

SoC 仓库：[`chizuki67889/sm8250_common`](https://github.com/chizuki67889/sm8250_common)（`hardware/qcom/sm8250`；等待转入 YouNiXNU org）。

## 当前状态

- 手机当前可启动至 **SpringBoard**（iPadOS 17.7.11 / XNU 10063），UFS `userdata` 已用 `m userdata` 重建并恢复。
- 当前手机上的 boot image 是在 build PR 合并前建的（`build` `49ece72`、`kernel_common` `829e086`）；官方 manifest 现已 pin `build` `fe23ba0`、`kernel_common` `7e8e5f`。尚未用新 pin 重建并重刷 kernel/package。
- 物理 S3908 touch、GPU/Metal、Wi‑Fi、audio、cellular 仍未完成；启动触控为 synthetic HID。
- 仍使用旧 `UniXNU-kebab` hardware/package tree 作为 refactored build 的 legacy adapter。

## 发布与 PR

- Device repo：<https://github.com/chizuki67889/device_oneplus_kebab>
- 官方 build 修正 PR #2：已合并（<https://github.com/YouNiXNU/build/pull/2>，build pin `fe23ba0`）
- iPadOS 17 OS profile PR #2：待 review（<https://github.com/YouNiXNU/manifest/pull/2>）
- 本地 formal manifest branch：`chizuki67889/manifest` `kebab-formal`（`8c7beae`，含 profile 与官方 build pin）
- SoC repo：`chizuki67889/sm8250_common`（`9eafb4d`；等待 org 收錄）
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
