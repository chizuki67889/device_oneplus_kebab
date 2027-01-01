# S3908 touch protocol module

`KebabTouchTcm.c` / `KebabTouchTcm.h` are the Synaptics TCM framing, payload,
report-program and report-decoder module for the SM8250 S3908 touch controller.
They are free of I2C, MMIO and kernel dependencies so the same source can be
host-tested and later synced into the kebab XNU 10063 touch driver.

The copy here imports the host-tested module from
[GFander/UniXNU-kebab](https://github.com/GFander/UniXNU-kebab) at commit
`afd09c53b5136f7e3b2e5ce7765b41be58978cd7` (`package/KebabTouchTcm.*`,
`package/KebabTouchTcmHostTests.c`; BSD-2-Clause-Patent). The module is not yet
wired into the kernel build.

Run the host checks with:

```sh
device/oneplus/kebab/touch/tests/run-host-tests.sh
```
