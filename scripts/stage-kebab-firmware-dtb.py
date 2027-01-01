#!/usr/bin/env python3
"""Stage the OnePlus 8T live DTB into the package firmware cache.

The legacy kebab firmware preflight reads .cache/firmware/live.dtb from the
package legacy tree.  The package runner isolates that cache, so copy the
workspace live DTB (staged as kebab-assets/live.dtb in the legacy device)
there before the legacy preflight runs.

The refactored package runner otherwise passes its own format-2
dtb/hardware.dtb to the legacy bootimg step.  The kebab boot image requires the
phone's live tree instead; move that build-only DTB aside so bootimg falls back
to board.toml's [bootimg] dtb, which the legacy preflight fills with live.dtb.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import sys
from pathlib import Path

EXPECTED_SHA256 = "8ba6ed34b8396102eac4d95769c56317aece50cf95b69cd3d98aa8353b27f293"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    device = os.environ.get("UNIXNU_DEVICE")
    if not device:
        print("UNIXNU_DEVICE is not set", file=sys.stderr)
        return 2
    source = Path(device) / "kebab-assets" / "live.dtb"
    if not source.is_file():
        print(f"{source} is missing; place the live kebab DTB in device/oneplus/kebab/.cache/firmware/live.dtb", file=sys.stderr)
        return 1
    digest = sha256(source)
    if digest != EXPECTED_SHA256:
        print(f"{source}: wrong live DTB sha256 {digest}, expected {EXPECTED_SHA256}", file=sys.stderr)
        return 1
    target = Path.cwd() / ".cache" / "firmware" / "live.dtb"
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.is_file() or sha256(target) != digest:
        shutil.copyfile(source, target)
        print(f"kebab live DTB staged: {target} (sha256 {digest})")
    else:
        print(f"kebab live DTB already staged: {target}")
    # The new build's format-2 hardware.dtb feeds the ADT, not ABL's firmware
    # FDT.  The package runner would pass it to bootimg if it remains here;
    # keep it as a backup and let the old board's live-DTB path win.
    out_dir = Path.cwd().parents[1]
    hardware = out_dir / "dtb" / "hardware.dtb"
    if hardware.is_file():
        backup = hardware.with_name("hardware.dtb.adt-backup")
        if backup.exists():
            backup.unlink()
        hardware.replace(backup)
        print(f"new-build ADT DTB moved aside for the live firmware FDT: {backup}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
