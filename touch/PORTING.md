# S3908 physical touch reconstruction

The original kebab XNU 10063 touch implementation was lost during the workspace
migration. This branch reconstructs it from the surviving references.

## References

| Source | Commit | What it supplies |
| --- | --- | --- |
| [GFander/UniXNU-kebab](https://github.com/GFander/UniXNU-kebab) | `afd09c53` | kebab iOS 16/XNU 8796 working S3908 TCM protocol; `KebabTouchTcm.c/.h`; host tests; `kebab_touch.c` driver logic |
| [ye3912/unixnu-oneplus-8-pro](https://github.com/ye3912/unixnu-oneplus-8-pro) | `c986bfc0` | iPadOS 17/XNU 10063 4K `Sm8250TouchBoard/Power/Probe/Events/Hid` and `GeniI2c` source for this XNU generation |
| `GEMINI-TOUCH-REPORT-20261229.md` / `GEMINI-TOUCH-SOLUTION-20261229.md` | local analysis | Lost 10063 file names, verified fixes, and test history |

## Restored so far

- `KebabTouchTcm.c/.h` and `KebabTouchTcmHostTests.c` from GFander.
- Host tests: 193 checks, 0 failures.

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

## Next steps

1. Port 8 Pro's board/power/GeniI2c/HID base to the current UCK10063 kebab tree
   with the 16 KiB fixes above.
2. Replace the 8 Pro probe path with the GFander S3908 TCM driver, adapting the
   API to XNU10063 and the 8 Pro board/geni interfaces.
3. Add boot-arg/HID gating so synthetic HID remains the fallback.
4. Build kernel/package and verify physical touch on the phone.
