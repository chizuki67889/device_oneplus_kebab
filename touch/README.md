# S3908 touch protocol module

`KebabTouchTcm.c` / `KebabTouchTcm.h` are the Synaptics TCM framing, payload,
report-program and report-decoder module for the SM8250 S3908 touch controller.
They are free of I2C, MMIO and kernel dependencies so the same source can be
host-tested and later synced into the kebab XNU 10063 touch driver.

The copy here imports the host-tested module from
[GFander/UniXNU-kebab](https://github.com/GFander/UniXNU-kebab) at commit
`afd09c53b5136f7e3b2e5ce7765b41be58978cd7` (`package/KebabTouchTcm.*`,
`package/KebabTouchTcmHostTests.c`; BSD-2-Clause-Patent). It is synced into the
kebab XNU 10063 kernel as `kebab_touch_tcm.c/h` by
`10063-kebab-touch-tcm.patch`; the driver patches and current bring-up results
are in [`PORTING.md`](PORTING.md). The 193 host checks pass; the remaining
bring-up issue is touch-report decoding, recorded in `PORTING.md`.

Run the host checks with:

```sh
device/oneplus/kebab/touch/tests/run-host-tests.sh
```
