<!-- SPDX-License-Identifier: BSD-2-Clause-Patent -->
<!-- Copyright (C) 2026 The YouNiXNU Project -->

<p align="center">
  English | <a href="README.zh-CN.md">简体中文</a>
</p>

# YouNiXNU kebab

Part of [YouNiXNU](https://github.com/YouNiXNU/manifest). OnePlus 8T (KB2000,
SM8250), arm64, 16K pages.

Target: **iPadOS 17.7.11 (`21H461`)** (`uni_kebab-ipados17-reference`), XNU
10063.141.1.

SoC repository: [`chizuki67889/sm8250_common`](https://github.com/chizuki67889/sm8250_common)
(`hardware/qcom/sm8250`; YouNiXNU org adoption pending).

Kernel base: `kernel/common` (UCK `uck-10063`, base `9b7036a`, XNU 10063.141.1).
The org-standard `legacy_adapter` build scripts remain, matching
`device_xiaomi_sheng` and `device_nothing_pong`.

## Publication

- Device repository: <https://github.com/chizuki67889/device_oneplus_kebab>
- Partial-block VerifiedRoot fix PR #2: merged into `YouNiXNU/build`
  (<https://github.com/YouNiXNU/build/pull/2>; official build pin `fe23ba0`).
- iPadOS 17 OS profile PR: <https://github.com/YouNiXNU/manifest/pull/2>
- Native UCK manifest branch: `chizuki67889/manifest` `kebab-uck`
  (`e8b0234`; ipados17 profile, official build pin `fe23ba0`, and
  `kernel_common` pinned to the `uck-10063` base `9b7036a`)
- `uck-10063` branch: <https://github.com/chizuki67889/kernel_common/tree/uck-10063>
  (base tree identical to Apple `xnu-10063.141.1`; YouNiXNU org branch pending)
- S3908 touch recovery branch: `port/s3908-touch` in this device repository and
  `chizuki67889/UniXNU-kebab` (pushed, no PR opened).
- `sm8250_common` SoC repository: <https://github.com/chizuki67889/sm8250_common>
  (`0acf422`; aligned with the YouNiXNU org SoC common layout)
- The repositories remain under `chizuki67889` until the YouNiXNU org transfer;
  the local manifests keep `remote="chizuki"` for now and carry the switch note.

## S3908 physical touch status (2027-01-02)

The pre-refactor S3908 driver was recovered from the development session and
integrated on the `port/s3908-touch` branch as five `10063-kebab-touch-*`
patches (44 base kebab patches + 5 = 49; 51 effective with the two SoC
patches). The branch is pushed in this repository and in
`chizuki67889/UniXNU-kebab`; no PR has been opened.

Kernel and package builds pass. The final touch kernel SHA-256 is
`3c241e0629514b44c12ba0e47804ec07e8c52337cdb0b63f67f81132077aec5e` and
the final boot image is `6319d57f1a2f0168f4d88322fa5889593fd09f0d12bed54e4e750a931a086005`.
With only `sm8250-touch-hardware=1` (the enable-report and report-style
settings are now driver defaults; the final image leaves diagnostic dump off)
the driver reaches clocks, both rails, pins, GENI, app info (1079x2399,
10 objects), HID startup, report polling and **working physical touch,
long-press, edge swipe/slide unlock, multi-touch, and power/volume keys**.
The operator confirmed the final image with acceptable latency; captures show
HID down/up events with valid coordinates, `TOUCH44 HID report status=0`, and
Consumer Control button reports for power/volume.

The 10063 firmware's touch report payload is a 7-byte header (`a5 03` plus
5 bytes) followed by N 7-byte records; each record has a 2-byte prefix and
the 5-byte 40-bit contact at record offset +2. Payload lengths
7/14/21/28/35/42 are N=0..5. The driver implements this layout by default.
The earlier 5-byte-only decoder only aligned by accident with some
multi-finger reports, which is why touch appeared to require multiple
fingers. The `0x25` GET_REPORT_CONFIG readback returns only empty status on
this firmware (the driver now makes four attempts per program); it retries
with the unpadded 13-byte report program and accepts 40 bits/contact without
readback. `0x05` enable report is always sent. The queued identify report can
show a quirky payload, but app info confirms application mode and touch
proceeds.

The 14/21/28-byte reports occasionally carry records but no active point while
a finger is held; those are treated as pending empty reports. The next active
report cancels the pending state, while the clean 7-byte release or an 80 ms
timeout releases the contact, fixing the long-press-turns-into-short-taps
problem. Power and volume keys are read from PM8150 PON (`0x0810`) and
GPIO6/7 (`0xc510`/`0xc610`, active low) through the retained SPMI mapping,
debounced over two samples, and published as HID Consumer report 2 bits
1 (power), 2 (volume up), and 3 (volume down). The package's old empty
`sm8250_keys_start` stub was removed because the kernel now owns the producer.

The `sm8250-touch-vendor=1` diagnostic was tested earlier and failed:
command `0x25` returned only empty status. It is not the current path.
The final image does not enable `sm8250-touch-dump=1`; that flag remains
available for diagnostics. The phone is running the final image above; the
old synthetic boot backup is `31e7d582...`.

See `touch/PORTING.md`, `analysis/kebab-touch-keys-longpress-20270102.log`,
`analysis/kebab-touch-final-clean-20270102.log`,
`analysis/kebab-touch-style2-success-20270102.log`,
`analysis/kebab-touch-final-boot-20270102.log`,
`analysis/kebab-touch-program-boot-20270101.log`,
`analysis/kebab-touch-vendor-boot-20270101.log`, and
`analysis/capture-kebab-usb.py`. The USB console only releases logs after the
host sends `LOG!`; the capture helper scans all `ttyACM*` nodes.

## Boot result: UFS userdata restored after the stock ColorOS wipe (2027-01-01)

The 2026-12-29 baseline booted because its UFS `userdata` held the Apple
OS/SystemOS windows plus the SHNGROOT VerifiedRoot manifest. Booting stock
ColorOS after restoring `boot_a` reformatted that partition. Since then the
M0/M1/M1b/M2 and standard package tests all fail in the same place:
`IOKitBSDInit returned 0` followed by `UFS ROOT FAILURE: root manifest
rejected` (`manifest=1`, no manifest magic). The Data seed is a separate RAM
volume and cannot restore this. A photo of the standard-package XNU screen
confirmed the panic; the failure is not an ADT chip-id or seed problem.

The missing YouNiXNU-docs step is `m userdata`. The platform was moved from
the Jan-1 pins (build `d423d0e`, external/unixnu `061e9f2`) to the current
YouNiXNU pins (manifest `c84a5a7`, build `49ece72`, external/unixnu
`042e974`), which provide `build/bin/uni-legacy-userdata` and `m userdata`.
This device now declares `[product.releases.ipados17.userdata]` with the
OS/SystemOS vroot objects and the legacy 217 GiB kebab userdata geometry.
`userdata-root.img` was built and verified: 9,457,106,944 bytes, SHA-256
`f7c29dc9ce667c4f9d4199fbf322028e41686edaf0075869d3fdc2b22689775d`;
OS `e5634d...`, SystemOS `b4908c...`, OS.vroot `5f14cb...`,
SystemOS.vroot `e3cbe5...`. It was flashed to `userdata` on 2027-01-01
after explicit authorization; `boot_a` kept the standard base-kernel/new-FD
image `3483cd8e...`. The kernel passed the former root-manifest failure,
enumerated `1209:0001`, and the operator confirmed **SpringBoard**. The
`UFS ROOT FAILURE` is resolved. The current-pin kernel was then rebuilt
(SHA-256 `2b3515df...`, 13m36s) and the current-pin package rebuilt
(kernel `2b3515df...`, payload `78a53611...`, boot `4d036fdb...`, FD
`bda861a4...`, clean 512 seed `c75ce61c...`); that current-pin `boot_a`
also reached **SpringBoard**. At that checkpoint the phone ran the current-pin
boot image over the same restored userdata. The prior working boot image
`3483cd8e...` remains saved in `.kebab-proprietary/images/`.

The build at `49ece72` had a vroot-hash step that incorrectly required the OS
raw image size to be a multiple of 4096. This was fixed by PR #2 and is now
part of official `YouNiXNU/build` (`fe23ba0`). This iPadOS 17 OS image (6,077,580,800
bytes) has a 1,536-byte tail; the signed Apple table has 1,483,785 entries
and hashes that tail as its actual bytes. A local fix is in
`build/uni/legacy_userdata.py` and was merged as
<https://github.com/YouNiXNU/build/pull/2>; the developer-workspace patch is
`analysis/younixnu-build-userdata-partial-block.patch`. The correct OS table
was also verified from the old `OS.vroot`.
The M1/M1b early-USB diagnostics are preserved off main on the published
`diagnostic/m1-early-usb` branch (commit `103c870`).

Local boot verification and formal provenance are complete. With the local
native manifest (`chizuki67889/manifest@kebab-uck`, official build pin
`fe23ba0`, UCK `uck-10063` base, published device repository), `m nothing` reports `workspace_clean=true`,
`pins_matched=true`, `all_manifest_repos_present=true`,
`has_local_overrides=false`, `has_manifest_overrides=false`, and
`formal_acceptance_eligible=true`. The device repository is published, the
`ipados17` profile is in manifest PR #2, and the partial-block vroot fix is merged in
`YouNiXNU/build` PR #2. The build PR is merged (official build pin `fe23ba0`); official
YouNiXNU acceptance/release still waits for the profile PR, device/SoC
onboarding, and upstream review. The current target uses the
`global:reference` variant, which the release policy treats as the
non-release migration baseline.

## Native UCK build (2027-01-01)

The native UCK rebuild completed with `kernel_common` on the `uck-10063` base
(`9b7036a`) and the local `kebab-uck` manifest branch:

- kernel: `a7f895dc9509448ee5cba4f4f9c26dd477048aff5f6429452274eee7141c23da`
- package `boot.img`: `31e7d582328c6799598556c58ab03f5b7338cbe5a73e1974a0d9f8682a9808d6`
- package `payload.img`: `01a4dd357fb6592c1cae85c5b535df2787909d56b1b16e59a930a1c823a08af2`
- `userdata-root.img`: `f7c29dc9ce667c4f9d4199fbf322028e41686edaf0075869d3fdc2b22689775d`

The new boot image is saved as
`.kebab-proprietary/images/kebab-boot-uck10063-512clean-newfd.img`. That UCK
boot was subsequently flashed during the S3908 bring-up; the last flashed image
is the temporary vendor-diagnostic touch boot `d61d83b2...`, and the baseline
remains available for rollback (see the S3908 status section above).

Apple inputs, private stock backups, test images, and EDL tools remain
outside the declared repositories in the workspace `.kebab-proprietary/`
directory. Only the small live firmware DTB (`firmware/live.dtb`) and the
local payload path configuration (`unixnu.local.toml`) are tracked in this
repository.

## Build status (2027-01-01 baseline)

The S3908 touch branch adds five patches (49 device patches total); its build
and current phone state are in the section above. The rows below record the
non-touch baseline.

| Stage | State | Notes |
| --- | --- | --- |
| L1 config | Verified | `lunch uni_kebab-ipados17-reference`; `m nothing` |
| L2 source/patch tree | Verified | `m kernel-prep`; XNU 10063.141.1; SM8250 SoC 2 patches + 44 base kebab device patches (49 with the S3908 touch branch; see above) |
| L3 DTB/ADT | Verified | `m dtb`; 1,841-byte hardware DTB, 22-node normalized ADT |
| L4 kernel | Verified | `m kernel` passes (bootstrap, 20 archives, link, prelink); final kernel SHA-256 `d67aedaf...`, with the legacy watchdog owner policy and AppleARMCPU xpu personality |
| L5 package config | Verified | `m --dry-run package` and real `m package` pass; firmware-preflight, kernel staging, payload, firmware and boot image are wired |
| L5 package build | Verified (clean/seeded builds) | Build17 (current `unixnu.local.toml`, clean empty 512 MiB seed) emits `boot.img` `7a36485a...`, `payload.img` `d24c53eb...`, `kernel.macho` `d67aedaf...`, FD `a07fcb3e...`, payload seed `c75ce61c...`; M0 no-seed package emits `boot.img` `0e27b802...`, `payload.img` `75478aed...`; historical build15 (512 apfs-tool) and build16 (256) outputs remain in the test log below |
| L5 UEFI firmware | Known-good recovered; new rebuilds nondeterministic | Old FD `267c9dfd...` recovered; old and new FD samples loaded the new payload and printed XNU screen logs, so the FD is not the current boot blocker. Repeated/clean rebuilds still produce different FDs (`8a68f8e9...`, `102a0828...`, `dd7c30e9...`, `d4b60957...`, `828e10c0...`, `a07fcb3e...`); reproducible rebuild remains open |
| L5 package/boot | Boot verified (SpringBoard) | After stock ColorOS destroyed the UFS root, M0/M1/M1b/M2 and the standard package all failed at `UFS ROOT FAILURE: root manifest rejected`; the clean 512 seed could not replace the UFS root. Rebuilding `userdata-root.img` with the verified Apple OS/SystemOS windows and vroot tables and flashing it restored the root. Both the standard image and the rebuilt current-pin kernel/package image booted to SpringBoard with a 1209 USB console. Previous rows describe pre-userdata pins. |

The live device tree is frozen as `firmware/live.dtb` in this repository
(SHA-256 `8ba6ed34b8396102eac4d95769c56317aece50cf95b69cd3d98aa8353b27f293`);
the workspace root `kebab.dtb` is a copy.  This is the phone's small firmware
FDT used by the ABL; Apple images and the stock boot backup remain outside
Git under the workspace `.kebab-proprietary/` directory.

The package preflight replaces `dtb/hardware.dtb` with that live tree before
bootimg, because the OnePlus 8T ABL needs the phone's firmware FDT.  The
1,841-byte format-2 ADT output is preserved as
`dtb/hardware.dtb.adt-backup`; rerun `m dtb` to regenerate the ADT output.

## Layout

| Path | Contents |
| --- | --- |
| `device.toml` | Device identity, SM8250 platform path, 16 KiB page size |
| `BoardConfig.toml` | Boot args, kernel target, DTB/ADT config, partition layout |
| `products.toml` | `uni_kebab` product, legacy adapter, component/archive order, prelink, package, userdata |
| `adt/ipados17.toml` | iPadOS 17 ADT/payload identity |
| `configs/kebab_defconfig` | XNU 10063 kernel defconfig |
| `patches/xnu-10063/` | 44 legacy kebab device patches and their ordered series |
| `local_manifests/kebab.xml` | L1-L3 device/SoC/XNU manifest |
| `local_manifests/kebab-kernel.xml` | Pinned legacy kebab/SoC/UEFI, XNU 10063, Apple references, UniXNU drivers/kits |

The legacy kebab build keeps its own `KEBAB` machine configuration in its
overlay `scripts/build-xnu-4k-baseline.sh`; the new adapter's `make_args` omit
`MACHINE_CONFIGS` so that legacy script is not overridden by the refactored
adapter's BCM2837 constant.

## Build

The native UCK target uses the local `chizuki67889/manifest` `kebab-uck`
branch. It combines the upstream manifest, the `ipados17` profile from PR #2,
the official `YouNiXNU/build` pin (`fe23ba0`), and `kernel_common` pinned to
the fork's `uck-10063` base (`9b7036a`). Official YouNiXNU main still pins
`uck-12377`; the `uck-10063` branch and the manifest pin are pending org
adoption.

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
# m package requires a non-zero 8-hex platform seed; it is not stored in git.
UNIXNU_UNIQUE_CHIP_ID=YOURSEED m package
```

`m userdata` fetches the pinned IPSW components `OS` and
`Cryptex1,SystemOS` and writes `userdata/userdata-root.img`; flashing it to
the `userdata` partition recreates the UFS root. This is destructive to the
current ColorOS userdata. The platform pins must be the current YouNiXNU manifest (`build` `fe23ba0` /
`external/unixnu` `042e974`); `kernel_common` must be the native `uck-10063`
branch for this target. The older Jan-1 build pin has no `m userdata` support.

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
workspace's `7effbe...` hash.  The two are the same C++ logic: the old hash is
exactly the current 20,809-byte file converted from LF to CRLF (21,129 bytes),
verified in this workspace.  Both pass the helper's 21H461 instruction/ABI
checks and compile; there is no missing `NativeHidInput.cpp` source. The S3908
kernel driver is a separate asset and is covered by the S3908 status section.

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

- build16 (diagnostic 256 MiB seed, no longer current): `boot.img` SHA-256
  `05f9c61e851a2cdbec456bb2f74efd5368fbda3ef3654fa4784b5abc18b91744`,
  `payload.img` `5451cf875639e677bce1e9972cb0aef40162ee1b1dba478e2fb48fc72be58d72`,
  `kernel.macho` `d67aedafe77aa189cdbd74dcf61a7c32a95417f0f5b62ae458a06f6d16ea0835`,
  rebuilt firmware FD `828e10c08eb4e70b56eb9c44fa5b7e57e9b317d4e13b8e6f2e6c5c5b6f33fe8e`,
  payload data seed `d8f62a8b...`
- build17 (current `unixnu.local.toml`, clean empty 512 MiB seed): `boot.img`
  `7a36485a326c34dee1a8ebf33012e143134be12b7683d79ff7ffa11522edcd37`,
  `payload.img` `d24c53ebd151b05ad1ffe122f4ac5baf4ec712ef0c9e0f289b492ed6fc11bcce`,
  rebuilt firmware FD `a07fcb3eb925fee6b448a01d6c655365634934d81f236764b8c5215e64d56a7f`,
  payload data seed `c75ce61c...`
- build15 (512 MiB seed, previous `unixnu.local.toml`): `boot.img`
  `c7aa7a0c8b3740df3e9a5650055c865ab7235a3e0ed0d6e6b68819cae6b85d17`,
  `payload.img` `ee04395ab15a98567ed817bf24780249cf94da88b6de9008d5595e9c1b3e6b55`,
  rebuilt firmware FD `d4b6095785b743d5cbf1863130e40198b7201b2f116f158d819c3fa484ca498f`,
  payload data seed `6113eb2a...`

The UEFI firmware rebuild is not bit-reproducible.  Clean or repeated builds of
the same pinned UEFI source and the same pinned `SOURCE_DATE_EPOCH` produced
FDs `8a68f8e9...`, `102a0828...`, `dd7c30e9...`, `d4b60957...`, `828e10c0...`
and `a07fcb3e...`; the embedded `Dec 29 2026`/`03:45:14` strings stay pinned, so
this is not the usual build-time embedding.  The legacy kebab notes already
recorded FD hash variation with no UEFI source change; the remaining cause
(likely LTO/PE debug/build-order nondeterminism) is not isolated yet.  Both the
old validated FD and the rebuilt FD samples successfully loaded the new
payload and printed an XNU screen log, so the FD is not the current boot
blocker; reproducible firmware rebuild is still open.

Clean 512 MiB seed and M0/M2 images (2027-01-01):

- `7effbe160d96074738f94f0fe7f223e1203d968cd840a0b6b9e4a88a3fb4711a` is not a
  missing `NativeHidInput.cpp` source: it is exactly the current 20,809-byte
  `package/NativeHidInput.cpp` (`0445e5...`) with CRLF instead of LF (21,129
  bytes, identical C++). The old `NativeHidInput.cpp` search is closed; the
  S3908 kernel driver was recovered separately on 2027-01-02.
- The 2026-12-29 successful baseline's Data seed was an **empty** 512 MiB APFS
  volume, not the public sirius seed with 39 files: its log shows
  `largest xid 1`, `smfree 130632/131072`, `volname Data`, `vol-uuid 3CA97C2F...`,
  then `var copy dirs=165 files=39` from the read-only OS `/private/var`
  skeleton. Importing the 39 factory files into the seed is therefore not the
  old baseline and was not used.
- The clean seed was built with `apfs-tool create 512m -n Data -i` from
  `/tmp/libdmg-apfs/build/apfs-tool`, with no `addall`. Raw APFS: 131072
  blocks, 512 MiB, volume `Data`, empty (`smfree 130632`), `newest_mounted_version
  0`, `fq[0]=fq[1]=0`; only the APSB volume UUID was changed to `3CA97C2F...`
  with its Fletcher64 checksum (raw SHA-256 `8384318d...`). Packed DBRDISK1:
  logical 512 MiB (header `logical=536870912`), encoded 106,608 bytes,
  SHA-256 `c75ce61cf6a12449135c7ea3dd505ec08e37cf74216a9587ad275ff46d074882`; file
  `.kebab-proprietary/inputs/kebab-data-seed-512-clean.dbr`; current `unixnu.local.toml`.
- M0 no-seed image: `kebab-boot-M0-noseed-oldfd.img`, SHA-256
  `417bd02e31dc84488652d083308d00be0648391b1a6e70d67501227b59d0f9ac`. Old FD
  `267c9dfd...`, new kernel `d67aedaf...`, live DTB, trust cache, **no**
  `scratch-data.img`, no `initrd`, ADT has only `TrustCache` (no
  `PackedRAMDisk`).
- M2 clean-512 image: `kebab-boot-M2-512clean-oldfd.img`, SHA-256
  `6be9be025c6c6c12a4e111a81cac409d99cde97f321327d8279729e3d9ff5802`. Old FD
  `267c9dfd...`, new kernel `d67aedaf...`, live DTB, trust cache, clean empty
  512 MiB seed `c75ce61c...` (106,608 bytes, logical 512 MiB), ADT has
  `PackedRAMDisk` + `TrustCache`, `unixnu.toml` has `initrd`.
- M0 was flashed and produced no 1209 console and no 900E (stuck at the XNU
  screen log); the phone was restored to stock ColorOS.  M2 has not been
  flashed; the M1 early-USB diagnostic kernel is being built from
  `patches/xnu-10063/10063-kebab-early-usb.patch` (SHA `0ba2c627...`).

The old port's hardware-validated final image used FD `267c9dfd...` and kernel
`d0787ff9...`.  That exact FD survived in the ignored old checkout
`Mu-Silicium/Build/kebabPkg/DEBUG_CLANGPDB/FV/SILICIUM_UEFI.fd` and was copied
to `.kebab-proprietary/inputs/SILICIUM_UEFI.267c9dfd.fd`.  The old final image, old kernel
`d0787ff9...` and old 512 MiB seed were not recovered; the old
`NativeHidInput.cpp` source is not missing (it is the CRLF form of the current
source above). The S3908 kernel driver is covered by the status section above.

Hardware boot tests (only `boot_a` was written; the stock backup is
`.kebab-proprietary/images/stock-boot_a.original.img`, SHA-256 `cb4e546f...`, and was
restored after each failure):

- `kebab-boot-M0-noseed-oldfd.img` (SHA-256 `417bd02e...`; no seed, old FD,
  new kernel): no 1209 console, no 900E; stuck at the XNU screen log.  This is
  Gemini's case B, so the failure is before `kebab_usb_start()`; the seed is
  not the sole cause.  M1 early-USB is the next diagnostic.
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
`.kebab-proprietary/images/stock-boot_a.original.img` and is back on stock ColorOS; hardware
testing was paused at the user's request.  M0 no-seed was subsequently tested
without producing the USB console and the phone was restored to stock again;
M1 early-USB is the next diagnostic, while M2 remains untested.

The previous public 256 MiB seed and apfs-tool-grown 512 MiB seed both carried
files and inconsistent APFS metadata (macOS 26 source, checkpoint/free-queue
residues); the successful baseline's Data seed was empty.  The clean empty
512 MiB seed and M0/M2 images above now supersede those diagnostic seeds.
Hardware results are pending; M0 tests the new kernel/payload/trust cache with
no seed, M2 tests the clean 512 MiB seed.

The current public source is in the legacy checkout
`external/unixnu-kebab`; its 312-commit history and the public GitHub
`UniXNU-kebab` remote only contain `package/NativeHidInput.cpp` at `0445e5...`
(commit `8a80469`).  Public `chizuki67889/UniXNU` has the current
`drivers/ShengHidInput/NativeHidInput.cpp` at `0445e5...` and an older
`drivers/NativeHidInput/NativeHidInput.cpp` at `76d89912...`; `7effbe...` is
not a second implementation but the CRLF form of `0445e5...`; neither repo has
releases.  The old kernel `d0787ff9...`, old final image and old 512 MiB seed
are still needed from an old workspace or other backup for a clean old-kernel
comparison.

The next useful evidence is the M0/M2 boot results (USB console or XNU screen
log), and M1 early-USB diagnostics only if M0 still lacks the console; an old
kernel `d0787ff9...`, old final image or old 512 MiB seed remains useful.  The
old `7effbe...` source no longer needs to be searched for.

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
root; `products.toml` stages the tracked device `unixnu.local.toml` there
with `package.symlink_maps`.

The current workspace config is tracked as `unixnu.local.toml` and points at
`.kebab-proprietary/inputs/`. For a new checkout, copy
`unixnu.local.toml.example` to `unixnu.local.toml` and set absolute paths:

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
final image, old kernel `d0787ff9...` and old 512 MiB seed are still missing;
the old `NativeHidInput.cpp` source is not missing (`7effbe...` is the CRLF
form of the current `0445e5...` source).

The successful 2026-12-29 baseline's Data seed was an **empty** 512 MiB APFS
volume: its log shows `largest xid 1`, `smfree 130632/131072`, `volname Data`,
`vol-uuid 3CA97C2F...`, then `var copy dirs=165 files=39` from the read-only OS
`/private/var` skeleton.  The current seed follows that structure:

- created from scratch with `apfs-tool create 512m -n Data -i` (no `addall`),
  then the single APSB volume UUID was changed to `3CA97C2F-...` with its
  Fletcher64 checksum; raw APFS: 131072 blocks / 512 MiB, empty
  (`smfree 130632`), `newest_mounted_version 0`, `fq[0]=fq[1]=0`, raw SHA-256
  `8384318d55d2179c75a5a43aa5254492d586e7d0953e18967cf3c9bed775ed1e`;
- packed DBRDISK1: logical 512 MiB (header `logical=536870912`), encoded
  106,608 bytes, SHA-256
  `c75ce61cf6a12449135c7ea3dd505ec08e37cf74216a9587ad275ff46d074882`; installed in
  `.kebab-proprietary/inputs/kebab-data-seed-512-clean.dbr` and named by the current
  `unixnu.local.toml`.

The earlier diagnostic seeds — the public `UniXNU-sirius` 21H461 256 MiB seed
(`d8f62a8b...`, build16) and its apfs-tool-grown 512 MiB variant (`6113eb2a...`,
build15) — carried the 39 factory files and inconsistent APFS metadata
(macOS 26 `newfs_apfs`, checkpoint/free-queue residues); they are deprecated
and not current.  The old final 512 MiB seed, old final image `3edcb524...` and
old kernel `d0787ff9...` remain missing.  If the clean Linux seed is rejected
by XNU `apfs-2236`, the upstream macOS `hdiutil` workflow
(`ye3912/apfs` or UniXNU's `scripts/make-data-seed.py`) remains the fallback.

The kernel still uses the hardcoded UUID in
`patches/xnu-10063/10063-kebab-owner-data-mount.patch`, so no kernel rebuild
was needed.

The Linux XNU toolchain is installed by `external/unixnu/scripts/linux/setup-toolchain.py`
to `/opt/unixnu-linux`. The product's legacy adapter exports `CLT_PREFIX` and the
other XNU 10063 build variables; the shell `PATH` must include the prefix bin
directories and `/usr/bin/xcrun`.

## Licensing

BSD-2-Clause-Patent. Imported XNU patches and board files preserve their
original licenses.

## License

BSD-2-Clause-Patent. See [LICENSE](LICENSE). Imported device patches retain their original licenses.
