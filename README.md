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
| L4 kernel | Verified | `m kernel` passes (bootstrap, 20 archives, link, prelink); final kernel SHA-256 `d67aedaf...`, with the legacy watchdog owner policy and AppleARMCPU xpu personality |
| L5 package config | Verified | `m --dry-run package` and real `m package` pass; firmware-preflight, kernel staging, payload, firmware and boot image are wired |
| L5 package build | Verified | `m package` emits `boot.img` (12,296,192 B, SHA-256 `049a901d...`), `payload.img` (64 MiB, SHA-256 `380e478e...`), `kernel.macho` (`d67aedaf...`) and `package.manifest.json` |
| L5 package/boot | Image built; hardware blocked on Data seed | `payload.json` has `trust_cache_sha256=7416ca4f...` but `data_ramdisk_sha256=null`; the image will stop at `KEBAB INIT: no Data seed`; platform seed is supplied via `UNIXNU_UNIQUE_CHIP_ID` and is not stored |

The live device tree is `kebab.dtb` at the workspace root (SHA-256
`8ba6ed34b8396102eac4d95769c56317aece50cf95b69cd3d98aa8353b27f293`); it has
been copied to `.cache/firmware/live.dtb` (ignored by Git).

The package preflight replaces `dtb/hardware.dtb` with that live tree before
bootimg, because the OnePlus 8T ABL needs the phone's firmware FDT.  The
1,841-byte format-2 ADT output is preserved as
`dtb/hardware.dtb.adt-backup`; rerun `m dtb` to regenerate the ADT output.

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
# m package requires a non-zero 8-hex platform seed; it is not stored in git.
UNIXNU_UNIQUE_CHIP_ID=YOURSEED m package
```

The package build in this workspace used the legacy development seed from the
restored touch report; use the repository's real `UNIXNU_UNIQUE_CHIP_ID`
secret when the original platform identity is required.

### Fresh-tree legacy build wrapper

The legacy `build-xnu-4k-baseline.sh` writes its owner-data mode stamp into
`build/xnu/ios-obj/DEVELOPMENT_ARM64_KEBAB/` before XNU creates that
directory, and it maintains its other mode stamps under the
`DEVELOPMENT_ARM64_BCM2837` name.  It only aliases that name to KEBAB at the
end of the build, so a fresh refactored tree leaves a real BCM2837 directory
and stale KEBAB objects are not invalidated.  `scripts/kebab-xnu-build.sh`
pre-creates KEBAB, replaces any real BCM2837 directory with a symlink to it,
and then delegates to the original script; both `bootstrap_command` and
`link_command` use the wrapper.

The new top-level iPadOS profile inherits the OS config fragment, which sets
`CONFIG_XNU_SOURCE_MOCKFS=y`; the old kebab board omitted that fragment.  The
kebab defconfig now sets `CONFIG_XNU_SOURCE_MOCKFS=n` to match the old
effective configuration and avoid requiring the mockfs fixture archive.
`bootstrap_command` and `link_command` use the wrapper.

`ShengUfs` includes `VerifiedBlockPolicy.h` from `VirtioMmioBlock`, which the
legacy framework pulled in through its component dependency closure.  The
refactored product mirrors that closure by selecting `VirtioMmioBlock` and
`VerifiedRoot`; `local_manifests/kebab-kernel.xml` pins VirtioMmioBlock at
`4e1013eb`.

The legacy archive scripts also read the decompressed 21H461 kernelcache from
`.cache/firmware/kernelcache.macho/kernelcache.release.ipad7.decompressed`.
The refactored prelink step fetches it later, into `out/ipsw/21H461/`; the
pre-archive script `scripts/stage-kebab-kernelcache.py` fetches it with the
same legacy helper if needed, checks SHA-256 `f18b4df8...`, and stages the
legacy-tree copy before the archives run.

The watchdog/display archive helpers additionally read a prelinked reference at
`out/.../kernel/kernel/kernel.macho` and `kernel.json`; the legacy workflow
kept that reference from the earlier kernel build.  The same pre-archive script
now runs `kits/XnuPrelink/emit_prelink.py` on the bootstrap raw kernel with the
product's prelink slide/roots/early-security settings and stages that reference
before the archives.  The refactored final prelink runs later and replaces it
with the kernel that includes the archives.

`products.toml` points `prelink.tool` at `scripts/kebab-emit-prelink.py`, which
wraps the real `kits/XnuPrelink/emit_prelink.py`.  It applies the old kernel
post-build steps that the refactored adapter does not otherwise run:
- when the linked `SmUfsPlatformWatchdog` symbols are present, it runs
  `scripts/adapt-sm8250-watchdog-policy.py` (the owner-policy segment change);
- it changes the AppleARMCPU `IONameMatch` from `cpu` to `xpu` in the prelinked
  `__PRELINK_INFO` and updates `kernel.json` `candidate_sha256`.

The bootstrap reference prelink skips the watchdog policy (its archive has not
been built yet) but still receives the xpu personality change; the archive
scripts and the watchdog archive use that updated reference/plan.  The final
prelink runs after the archives and applies both adaptations.

In this workspace the verified refactored build emits
`out/uni_kebab-ipados17/global__reference/kernel/obj/kernel.macho`
(SHA-256 `d67aedafe77aa189cdbd74dcf61a7c32a95417f0f5b62ae458a06f6d16ea0835`);
its `kernel.json` `candidate_sha256` matches, and the plan carries the
`board_owner_watchdog_policy` receipt.

`scripts/build-sm8250-touch-hid.py` overrides the legacy touch helper to accept
the current repository `NativeHidInput.cpp` hash `0445e5...` as well as the old
workspace's `7effbe...` source.  Both sources pass the helper's 21H461
instruction/ABI checks and compile.

The legacy boot image needs the kebab `unixnu-bootimg-dtb.patch` for ABL's
header-v2 DTB field (the upstream legacy bootimg only appends the tree to the
kernel).  The package preflight `scripts/apply-kebab-bootimg-patch.py` applies
the patch from the legacy kebab device's `docs/patches/` to the staged
legacy-tree `scripts/unixnu/bootimg.py` before bootimg runs.

The package preflight `scripts/stage-kebab-firmware-dtb.py` first preserves the
ADT DTB as `dtb/hardware.dtb.adt-backup` and then puts the live DTB at
`dtb/hardware.dtb`, so the refactored bootimg path carries ABL's firmware FDT.

### Package result (this workspace)

- `boot.img`: 12,296,192 bytes, SHA-256
  `049a901d7d398cab3fe386b63c355565ac2eeb8c945c1111b83a7a1e9a1b3413`
- `payload.img`: 67,108,864 bytes, SHA-256
  `380e478e3dd0fcd11f74a7e82e7d7777881e749b171445191ba4c9f957b8543f`
- `kernel.macho`: 47,841,280 bytes, SHA-256
  `d67aedafe77aa189cdbd74dcf61a7c32a95417f0f5b62ae458a06f6d16ea0835`
- `boot.json`: header version 2, live DTB `8ba6ed34...`, firmware FD
  `4401c5f8fa67e4a9ce8dfb093a61411f3579c95aa0ff73b62c8897174a1641c5`
- `payload.json`: trust cache `7416ca4f...`, `data_ramdisk_sha256=null`,
  `hardware_tested=false`

The old port's hardware-validated final image had firmware FD `267c9dfd...`
and kernel `d0787ff9...`; this refactor build's FD and kernel differ (host
clang 23 / current repository touch source), so hardware boot is still
unvalidated.

### Package host compiler

The Linux XNU CLT `clang` on the kernel PATH targets arm64e-apple-macos; EDK2
BaseTools and the UEFI CLANGPDB target are host tools and cannot use it for
glibc headers.  The workspace additionally installed the Fedora multilib
headers (`glibc-devel.i686`, `libstdc++-devel.i686`) for the 32-bit BaseTools
utilities.  `products.toml` package.extra_env pins the firmware build to the
Fedora host compiler (`CC=/usr/bin/gcc`, `CLANG_BIN=/usr/bin/`) and puts
host `/usr/bin` binutils ahead of the XNU CLT `as`/`ld` shims in `PATH`; the PATH uses only system paths so the package manifest hygiene check sees no workspace/username path
(the XNU CLT assembler is an Apple-target clang wrapper and rejects GNU
assembler flags).  The kernel adapter retains `/opt/unixnu-linux`'s XNU
toolchain.

## Local payload inputs

The refactored package runner deliberately does not pass the legacy
`--trust-cache` / `--data-ramdisk` flags by itself.  The legacy `unixnu`
payload step reads them from `unixnu.local.toml` at the temporary legacy-tree
root; `products.toml` stages the repository-local file there with
`package.symlink_maps`.

Copy `unixnu.local.toml.example` to the ignored `unixnu.local.toml` and set
absolute paths:

```toml
[build]
trust_cache = "/absolute/path/to/21H461-trustcache.bundle"
data_ramdisk = "/absolute/path/to/kebab-data-seed.dbr"
```

The trust cache bundle can be regenerated on Linux from only the IPSW
trust-cache members:

```sh
python3 scripts/regenerate-trustcache.py
```

The script uses the legacy `unixnu` range reader to fetch only the two trust
components and verifies the fixed module hashes.  The resulting 61,356-byte
bundle has SHA-256
`7416ca4f8377146626bb284e2133c76bee6cb4e3ee0af5d648b186235a7323a7`; its two
unchanged modules match `da88460e...` and `d121ba89...` from the old kebab
port.

The Data seed is not in this checkout.  It must be an APFS Data seed whose
volume UUID matches the hardcoded UUID in
`patches/xnu-10063/10063-kebab-owner-data-mount.patch`
(`3CA97C2F-4BAD-44DE-95A3-786B5FBA8D36`).  A seed built with a different UUID
requires changing that patch and rebuilding the kernel; a package without a
Data seed will still build but stops at `KEBAB INIT: no Data seed` on hardware.

The old kebab seed was built from the public iPadOS 17 OS image with
`ye3912/apfs` (a macOS `hdiutil` workflow).  The workflow artifact is not
mirrored here, so the old kebab port also keeps the seed out of git.  Two ways
to supply one later are:

- run the `ye3912/apfs` workflow or a macOS host to build a new 21H461 seed,
  then update the UUID in the kebab owner-data-mount patch; or
- recover the old seed from the payload of the last flashed boot image (the
  phone's `boot_a` still holds the build18 image), which requires an explicit
  partition dump and user approval.

The Linux XNU toolchain is installed by `external/unixnu/scripts/linux/setup-toolchain.py`
to `/opt/unixnu-linux`. The product's legacy adapter exports `CLT_PREFIX` and the
other XNU 10063 build variables; the shell `PATH` must include the prefix bin
directories and `/usr/bin/xcrun`.

## Licensing

BSD-2-Clause-Patent. Imported XNU patches and board files preserve their
original licenses.
