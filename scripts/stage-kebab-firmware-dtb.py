#!/usr/bin/env python3
"""Stage the OnePlus 8T live DTB into the package firmware cache.

The legacy kebab firmware preflight reads .cache/firmware/live.dtb from the
package legacy tree.  The package runner isolates that cache, so copy the
workspace live DTB (staged as kebab-assets/live.dtb in the legacy device)
there before the legacy preflight runs.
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
