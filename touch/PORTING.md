# S3908 physical touch reconstruction

The original kebab XNU 10063 touch implementation was lost during the workspace
migration. It was recovered from the development session log and integrated as
the five `10063-kebab-touch-*` patches; this document records the reconstruction
and the current bring-up state.

## References

| Source | Commit | What it supplies |
| --- | --- | --- |
| [GFander/UniXNU-kebab](https://github.com/GFander/UniXNU-kebab) | `afd09c53` | kebab iOS 16/XNU 8796 working S3908 TCM protocol; `KebabTouchTcm.c/.h`; host tests; `kebab_touch.c` driver logic |
| [ye3912/unixnu-oneplus-8-pro](https://github.com/ye3912/unixnu-oneplus-8-pro) | `c986bfc0` | iPadOS 17/XNU 10063 4K `Sm8250TouchBoard/Power/Probe/Events/Hid` and `GeniI2c` source for this XNU generation |
| `GEMINI-TOUCH-REPORT-20261229.md` / `GEMINI-TOUCH-SOLUTION-20261229.md` | local analysis | Lost 10063 file names, verified fixes, and test history |

## Restored so far

- `KebabTouchTcm.c/.h` and `KebabTouchTcmHostTests.c` from GFander.
- Host tests: 193 checks, 0 failures.
- The five recovered kernel patches are integrated in the device branch; the
  kernel/package build passes and the boot bring-up reaches HID polling. See
  the bring-up result below.

## Lost 10063 patch composition

The lost tree used five device patches:

- `10063-kebab-touch-geni.patch`
- `10063-kebab-touch-power.patch`
- `10063-kebab-touch-tcm.patch`
- `10063-kebab-touch-s3908.patch`
- `10063-kebab-touch-start.patch`

The expected source files were `GeniI2c.c/.h`, `Sm8250TouchPower.c`,
`Sm8250TouchBoard.c`, `Sm8250TouchS3908.c`, `kebab_tcm_wire.h`, and the
`KebabTouchTcm` package module.

The 8 Pro stack provides `Sm8250TouchBoard.c`, `Sm8250TouchPower.c`,
`Sm8250TouchProbe.c/.h`, `Sm8250TouchEvents.c`, `GeniI2c.c/.h`,
`Sm8250TouchHid.cpp`, and `Sm8250TouchFrame.h` for XNU10063. A dry-run of its
six touch patches on the current prepared kebab tree shows:

- `sm8250-touch-probe-r38`: `bsd_init.c` hook conflicts; other files apply.
- `sm8250-touch-power-r39` onward: require `KebabRpmhVrm.c` and the earlier
  touch files; `bsd/conf/files` also conflicts.
- The 8 Pro stack does not contain GFander's S3908/TCM protocol or the lost
  `Sm8250TouchS3908.c`; it cannot simply replace the kebab driver.

## Required fixes from the touch solution

- `Sm8250TouchPower.c`: page-align all `ml_io_map_unmappable()` / `ml_io_unmap()`
  windows for the 16 KiB kernel; use kebab rail addresses `ldoa13=0x40c00`,
  `ldoc1=0x42f00`.
- `Sm8250TouchBoard.c`: reset timings `IOSleep(15)` after power and
  `IOSleep(200)` after reset release.
- `Sm8250TouchS3908.c`: handle `KEBAB_TCM_REPORT_IDENTIFY` reconfiguration;
  avoid idle zero-contact publishes.
- `10063-kebab-usb-console-sink.patch`: suppress nested console output while
  panic is active (already present in device patches; apply the reported fix).
- Keep `KebabTouchTcm` program-based TCM path; do not switch to Salami's
  TouchComm v1 blob.

## Resolution (2027-01-02)

Physical touch, long-press, edge swipe/slide unlock, multi-touch, and
power/volume keys are verified on the final image. The 10063 firmware's 0x11
touch report is a **7-byte header** (`a5 03` plus 5 bytes) followed by
**N × 7-byte records**; each record has a 2-byte prefix and the 5-byte 40-bit
contact at record offset +2. Payload lengths 7/14/21/28/35/42 correspond to
N=0..5. The driver uses this layout by default. The old 5-byte-only decoder
only aligned with occasional multi-finger reports, which is why single-finger
touch appeared impossible and multi-finger input sometimes worked.

- Final kernel SHA-256:
  `3c241e0629514b44c12ba0e47804ec07e8c52337cdb0b63f67f81132077aec5e`
- Final boot image SHA-256:
  `6319d57f1a2f0168f4d88322fa5889593fd09f0d12bed54e4e750a931a086005`
- Boot args: only `sm8250-touch-hardware=1` is required. `0x05` enable-report
  and the style-2 report layout are driver defaults (the removed
  enable-report/report-style boot flags are no longer needed);
  `sm8250-touch-dump=1` is optional diagnostics and is off in the final image.
- Operator confirmed touch, long-press, edge swipe/slide unlock, multi-touch,
  volume and power all normal with acceptable latency; the capture shows HID
  down/up events with valid coordinates, `TOUCH44 HID report status=0`, and
  Consumer Control reports for the keys.
- Long-press fix: 14/21/28-byte reports with records but no active contact
  while a finger is held are treated as pending empty reports. The next active
  report cancels the pending state; the clean 7-byte release or an 80 ms
  timeout releases the contact, so a hold no longer becomes short taps.
- Power/volume producer: PM8150 PON `0x0810` and GPIO6/7
  `0xc510`/`0xc610` are read through the retained SPMI mapping, debounced over
  two samples, and published through the existing HID Consumer report 2 bits
  1 (power), 2 (volume up), and 3 (volume down). The dead package
  `sm8250_keys_start` stub was removed.
- `0x25` GET_REPORT_CONFIG still returns only empty status on this firmware;
  the driver limits that readback to four attempts, retries with the unpadded
  13-byte report program, and then accepts 40 bits/contact without readback.
  `0x05` enable report is always sent.
- The queued identify report can have a quirky payload, but app info confirms
  application mode and touch proceeds. Occasional `invalid msg` lines with an
  `a5 03` header still occur in the report stream without stopping touch.
- Cleanup: removed the legacy one-shot reader, report-style 0/1 paths,
  enable-report/report-style boot flags, and the package key-start stub.
- Logs:
  - `analysis/kebab-touch-keys-longpress-20270102.log` (verbose key/long-press
    validation)
  - `analysis/kebab-touch-final-clean-20270102.log` (final no-dump image)
  - `analysis/kebab-touch-style2-success-20270102.log` and
    `analysis/kebab-touch-final-boot-20270102.log` (earlier successful touches)
  - `analysis/kebab-touch-program-boot-20270101.log` and
    `analysis/kebab-touch-vendor-boot-20270101.log` (historical failures)
- Keep the synthetic HID path as the fallback when
  `sm8250-touch-hardware=1` is absent.


## 2027-01-01 physical bring-up result (historical)

- Recovered the pre-refactor driver from the DSH session log and integrated it as
  the five `10063-kebab-touch-*` patches. The 51-patch XNU build (49 device +
  2 SoC) and package build completed successfully.
- Kernel SHA-256: `719fd7d6d1e13addcec8b40fb773afe67d57b6b7b6e03ef3d9e11b6f284b7785`.
- With `sm8250-touch-hardware=1`, the driver reached:
  - clocks, both rails, pins and GENI ready;
  - identify `s3908-15.0.0`, application mode;
  - app info 1079x2399, 10 objects, report config max 128;
  - report program accepted at 40 bits/contact with z;
  - HID device started and polling for reports.
- Physical touch is still ineffective. The controller sends 28-byte touch
  reports. `kebab_tcm_decode_report()` decodes five 40-bit objects and finds
  24 trailing bits with non-zero data, so `s3908_report()` discards them
  (`truncated_nonzero`). The occasional reports that do pass produce
  impossible coordinates (for example x=4000 for a 1079-wide sensor).
- Vendor fallback (`sm8250-touch-vendor=1`) was tested and did not work:
  command `0x25` (get report config) returned empty status and the controller
  produced no usable vendor reports. The repository was returned to the
  program-based path; the phone currently runs that temporary vendor-mode boot
  image (`d61d83b2...`) until the next flash.
- Captures:
  - `analysis/kebab-touch-program-boot-20270101.log` (program path)
  - `analysis/kebab-touch-vendor-boot-20270101.log` (vendor diagnostic)
  - `analysis/capture-kebab-usb.py` (requires `LOG!`; scans all `ttyACM*`)
- Boot artifacts tested:
  - `a2198ef7...` program path with hardware=1 (driver ran; touch decode failed)
  - `d61d83b2...` vendor+dump diagnostic (currently flashed)
  - old working synthetic boot backup: `31e7d582...`
- Next: obtain the raw 28-byte report bytes (add a bounded raw dump or compare
  against GFander's working hardware reports), determine whether the three
  extra bytes are a header/timestamp or the controller is still using a
  32-bit layout, fix the report program/decoder, rebuild kernel/package, and
  retest physical touch.
