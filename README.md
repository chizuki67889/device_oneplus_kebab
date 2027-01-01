# YouNiXNU OnePlus 8T (kebab)

Part of [YouNiXNU](https://github.com/YouNiXNU). OnePlus 8T (KB2000, SM8250),
arm64, 16 KiB pages.

**Target:** iPadOS 17.7.11 (`21H461`), XNU `10063.141.1`, with the legacy
`chizuki67889/UniXNU-kebab` hardware/package tree wrapped by the refactored
YouNiXNU build flow.

## Status (2027-01-01)

| Stage | State | Notes |
| --- | --- | --- |
| L1 config | Verified | `lunch uni_kebab-ipados17-reference`; `m nothing` |
| L2 source/patch tree | Verified | `m kernel-prep`; XNU 10063.141.1; SM8250 SoC 2 patches + 44 kebab device patches |
| L3 DTB/ADT | Verified | `m dtb`; 1,841-byte hardware DTB, 22-node normalized ADT |
| L4 kernel | Pending | Linux XNU toolchain install and the final legacy-adapter kernel build are in progress |
| L5 package config | Verified (dry-run) | `m --dry-run package` plans firmware-preflight, kernel staging, payload, firmware and boot image; UEFI/EDK2 pins staged |
| L5 package/boot | Pending | Real firmware/package build and hardware boot still to be run |

The live device tree is `kebab.dtb` at the workspace root (SHA-256
`8ba6ed34b8396102eac4d95769c56317aece50cf95b69cd3d98aa8353b27f293`); it has
been copied to `.cache/firmware/live.dtb` (ignored by Git).

## Layout

| Path | Contents |
| --- | --- |
| `device.toml` | Device identity, SM8250 platform path, 16 KiB page size |
| `BoardConfig.toml` | Boot args, kernel target, DTB/ADT config, partition layout |
| `products.toml` | `uni_kebab` product, legacy adapter, component/archive order, prelink |
| `adt/ipados17.toml` | iPadOS 17 ADT/payload identity |
| `configs/kebab_defconfig` | XNU 10063 kernel defconfig |
| `patches/xnu-10063/` | 44 legacy kebab device patches and their ordered series |
| `local_manifests/kebab-kernel.xml` | Pinned legacy kebab/SoC/UEFI, XNU 10063, Apple references, UniXNU drivers/kits |

The legacy kebab build keeps its own `KEBAB` machine configuration in its
overlay `scripts/build-xnu-4k-baseline.sh`; the new adapter's `make_args` omit
`MACHINE_CONFIGS` so that legacy script is not overridden by the refactored
adapter's BCM2837 constant.

## Build

The refactored workspace is initialized with the YouNiXNU manifest. The
iPadOS 17 top-level OS profile is currently a workspace-local profile and
must be contributed to `YouNiXNU/manifest` before it can be an official
target.

```sh
export PATH=/opt/unixnu-linux/CommandLineTools/usr/bin:/opt/unixnu-linux/XcodeDefault.xctoolchain/usr/bin:/opt/unixnu-linux/bin:$PATH
source build/envsetup.sh
lunch uni_kebab-ipados17-reference
m nothing
m dtb
m kernel-prep
m kernel
m --dry-run package
m package
```

The Linux XNU toolchain is installed by `external/unixnu/scripts/linux/setup-toolchain.py`
to `/opt/unixnu-linux`. The product's legacy adapter exports `CLT_PREFIX` and the
other XNU 10063 build variables; the shell `PATH` must include the prefix bin
directories and `/usr/bin/xcrun`.

## Licensing

BSD-2-Clause-Patent. Imported XNU patches and board files preserve their
original licenses.
