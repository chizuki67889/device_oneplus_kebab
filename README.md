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
| L5 package build | Verified (seeded builds) | `m package` passes with both the 512 MiB (build15) and 256 MiB (build16) Data seeds; build16 (current `unixnu.local.toml`) emits `boot.img` `05f9c61e...`, `payload.img` `5451cf87...`, `kernel.macho` `d67aedaf...`, FD `828e10c0...`, payload seed `d8f62a8b...`; build15 emits `boot.img` `c7aa7a0c...`, `payload.img` `ee04395a...`, FD `d4b60957...`, payload seed `6113eb2a...` |
| L5 UEFI firmware | Known-good recovered; new rebuilds nondeterministic | Old FD `267c9dfd...` recovered; both old and new FD samples loaded the new payload and printed XNU screen logs, so the FD is not the current boot blocker. Repeated/clean rebuilds still produce different FDs (`8a68f8e9...`, `102a0828...`, `dd7c30e9...`, `d4b60957...`, `828e10c0...`); reproducible rebuild remains open |
| L5 package/boot | Hardware tests failing; XNU screen log only | 512 and 256 MiB seed images reach the XNU screen log but never enumerate 1209:0001 and fall to 900E (512 about 40 s; 256 stays on XNU log for over 60 s then also falls). The old pre-noreset backup kernel with 256 seed also falls to 900E. Stock `boot_a` was restored after each test and the phone is back on stock ColorOS; hardware testing is paused at the user's request. Root cause is still the new kernel/current touch source or the new payload/ADT/trust cache. Old `7effbe` source and old kernel `d0787ff9` remain missing; see the package result test log |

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

The seeded `m package` builds are:

- build16 (current `unixnu.local.toml`, 256 MiB seed): `boot.img` SHA-256
  `05f9c61e851a2cdbec456bb2f74efd5368fbda3ef3654fa4784b5abc18b91744`,
  `payload.img` `5451cf875639e677bce1e9972cb0aef40162ee1b1dba478e2fb48fc72be58d72`,
  `kernel.macho` `d67aedafe77aa189cdbd74dcf61a7c32a95417f0f5b62ae458a06f6d16ea0835`,
  rebuilt firmware FD `828e10c08eb4e70b56eb9c44fa5b7e57e9b317d4e13b8e6f2e6c5c5b6f33fe8e`,
  payload data seed `d8f62a8b...`
- build15 (512 MiB seed, previous `unixnu.local.toml`): `boot.img`
  `c7aa7a0c8b3740df3e9a5650055c865ab7235a3e0ed0d6e6b68819cae6b85d17`,
  `payload.img` `ee04395ab15a98567ed817bf24780249cf94da88b6de9008d5595e9c1b3e6b55`,
  rebuilt firmware FD `d4b6095785b743d5cbf1863130e40198b7201b2f116f158d819c3fa484ca498f`,
  payload data seed `6113eb2a...`

The UEFI firmware rebuild is not bit-reproducible.  Clean or repeated builds of
the same pinned UEFI source and the same pinned `SOURCE_DATE_EPOCH` produced
FDs `8a68f8e9...`, `102a0828...`, `dd7c30e9...`, `d4b60957...` and
`828e10c0...`; the embedded `Dec 29 2026`/`03:45:14` strings stay pinned, so
this is not the usual build-time embedding.  The legacy kebab notes already
recorded FD hash variation with no UEFI source change; the remaining cause
(likely LTO/PE debug/build-order nondeterminism) is not isolated yet.  Both the
old validated FD and the rebuilt FD samples successfully loaded the new
payload and printed an XNU screen log, so the FD is not the current boot
blocker; reproducible firmware rebuild is still open.

The old port's hardware-validated final image used FD `267c9dfd...` and kernel
`d0787ff9...`.  That exact FD survived in the ignored old checkout
`Mu-Silicium/Build/kebabPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd` and was copied
to `.cache/inputs/SILICIUM_UEFI.267c9dfd.fd`.  The old final image, old kernel
`d0787ff9...`, old 512 MiB seed and old touch source `7effbe...` were not
recovered.

Hardware boot tests (only `boot_a` was written; the stock backup is
`.cache/images/stock-boot_a.original.img`, SHA-256 `cb4e546f...`, and was
restored after each failure):

- `kebab-boot-512seed-known-good-fd.img` (SHA-256 `3e283c05...`; old FD,
  new kernel, 512 MiB apfs-tool seed): reached the XNU screen log, never
  enumerated the 1209:0001 console, and fell to 900E in about 40 s.
- the build15 package `boot.img` (`c7aa7a0c...`; rebuilt FD, new kernel,
  512 MiB seed): same result.
- `kebab-boot-256seed-oldfd.img` (SHA-256 `d43c67ad...`; old FD, new kernel,
  256 MiB seed): reached the XNU screen log and stayed there for more than
  60 s, but also never enumerated 1209:0001 and eventually fell to 900E.
- `kebab-boot-oldkernel-2f59d394-256seed-oldfd.img` (SHA-256 `197160d5...`;
  old pre-noreset backup kernel, 256 MiB seed): fell to 900E in about 40 s.
  This backup kernel is not a clean control against the current payload/ADT.

Read-only EDL dumps after the failures (`abl_log`, `kernel_log`, `logdump`,
`logfs`) contained only stock Qualcomm ABL/UEFI messages and the stock Android
kernel log; no XNU/KEBAB/panic record was persisted.  The XNU output was only
visible on the phone screen; its last lines have not been captured yet.  The
phone was restored to stock `boot_a` from
`.cache/images/stock-boot_a.original.img` and is back on stock ColorOS; hardware
testing is paused at the user's request.

The 512 MiB apfs-tool-grown seed is strongly suspected of causing the earlier
900E; the 256 MiB seed gets further but still fails.  Remaining suspects are
the new kernel d67aedaf and its current touch source (`0445e5...`), or the new
payload/ADT/trust cache.  The old final kernel d0787ff9 used the missing
`7effbe...` touch source.

The current public source is in the legacy checkout
`external/unixnu-kebab`; its 312-commit history and the public GitHub
`UniXNU-kebab` remote only contain `package/NativeHidInput.cpp` at `0445e5...`
(commit `8a80469`).  Public `chizuki67889/UniXNU` has the current
`drivers/ShengHidInput/NativeHidInput.cpp` at `0445e5...` and an older
`drivers/NativeHidInput/NativeHidInput.cpp` at `76d89912...`; `7effbe...` is
not in public history, and neither repo has releases.  The old `7effbe...`
source, old kernel `d0787ff9...`, old final image and old 512 MiB seed are
therefore still needed from an old workspace or other backup for a clean
old-kernel comparison.

The next useful evidence is the last XNU screen-log lines from the 256 MiB seed
test (or a new run with a photo), or a backup of the old `7effbe...` touch
source, old kernel `d0787ff9...`, old final image or old workspace.  The 512 MiB
apfs-tool seed is the first suspect for the earlier 900E; the 256 MiB seed gets
further but does not boot, and the new kernel/current touch source and the new
payload/ADT/trust cache remain suspects.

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

The old host artifacts `analysis/16k-normal-fw-noreset-3edcb524-boot.img` and
`analysis/kebab-data-seed.dbr` are not present.  A read-only EDL recovery of
the phone found that `boot_a` and `boot_b` are stock ColorOS 14.0.0.602 boot
images (SHA-256 `cb4e546f...`), not the old build18 image; `vm-system_a` holds
an old KEBABESP payload volume (kernel.macho + ADT, no seed) and
`vm-system_b` is empty.  The old 512 MiB Data seed was therefore not
recoverable from the phone or the available host/Windows/WSL files.  The old
validated UEFI FD `267c9dfd...` was found separately in the old
`Mu-Silicium/Build` checkout and was used by the diagnostic images.  The old
final image, old kernel `d0787ff9...`, old touch source `7effbe...` and old
seed were not recovered.

For this build a replacement Data seed was prepared on Linux from the public
`UniXNU-sirius` 21H461 release (tag `data-seed-256mib`, asset
`sirius-data-seed-256mib.tar.gz.enc`; see
<https://github.com/dddqmmx/UniXNU-sirius/releases/tag/data-seed-256mib>).  The
asset is encrypted with the passphrase published in that repository's workflow:

- source raw APFS seed: 256 MiB, original 21H461 factory `/private/var`
  (39 files, 611,715 bytes), original volume UUID
  `34EA89AE-A15A-48BF-8B4D-D6430EC25ED6`, no owner keybag, no personal data;
- the 256 MiB variant changed all three APFS `APSB` volume superblocks to the
  kernel's hardcoded `3CA97C2F-4BAD-44DE-95A3-786B5FBA8D36` with the Fletcher64
  checksums recomputed, then DarwinBoot's `packed_ramdisk.pack` produced the
  DBRDISK1 seed (`logical=256 MiB`, encoded 1,028,224 bytes, SHA-256
  `d8f62a8b09984507d6d32d237fec482106ab7215e4d450b9a7243f06e654cef7`).  It is
  installed in the ignored `.cache/inputs/kebab-data-seed-256.dbr` and is named
  by the current `unixnu.local.toml` (build16);
- a 512 MiB variant was also prepared with the Linux `NSSpiral/libdmg-apfs`
  `apfs-tool`: `grow 512m` produced 131072 blocks (536,870,912 bytes), with
  content preserved and `apfs-tool verify` passing; after the same UUID/checksum
  change, `packed_ramdisk.pack` produced `logical=512 MiB`, encoded 1,061,008
  bytes, SHA-256
  `6113eb2a7d0969e20157836f2272351cdfd3ac8c43eb98eadc0d9cc89bc6e99c`.  It is
  in `.cache/inputs/kebab-data-seed-512.dbr` and was used by build15, but the
  512 MiB hardware tests fell to 900E in about 40 s, so the apfs-tool grow is
  suspect and this variant is not the current input.

The kernel still uses the hardcoded UUID in
`patches/xnu-10063/10063-kebab-owner-data-mount.patch`, so no kernel rebuild
was needed.  The old seed and final image were 512 MiB/`3edcb524...` but were
not recoverable from the phone, host/Windows/WSL files or the public GitHub
history; the replacement 256 MiB seed preserves the original 21H461 factory
`/private/var` content and volume UUID, but the hardware tests show that even
this seed does not yet boot cleanly.  The 512 MiB apfs-tool variant is the
first suspect for the earlier 900E; the 256 MiB seed gets further but still
fails.  The upstream-supported generator remains the macOS `hdiutil` workflow
(`ye3912/apfs` or UniXNU's `scripts/make-data-seed.py`), and a proper 512 MiB
seed or the old 512 MiB seed is still needed to match the old final image.

The Linux XNU toolchain is installed by `external/unixnu/scripts/linux/setup-toolchain.py`
to `/opt/unixnu-linux`. The product's legacy adapter exports `CLT_PREFIX` and the
other XNU 10063 build variables; the shell `PATH` must include the prefix bin
directories and `/usr/bin/xcrun`.

## Licensing

BSD-2-Clause-Patent. Imported XNU patches and board files preserve their
original licenses.
