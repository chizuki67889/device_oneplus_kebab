#!/usr/bin/env python3
"""Apply the kebab boot-image header-v2 DTB fix to the legacy package tree.

The upstream legacy bootimg appends the tree to the kernel but does not pass
--dtb to mkbootimg for header version 2; the OnePlus 8T ABL rejects an empty
header DTB field.  The legacy kebab device carries the needed patch; the old
packaging workflow applied it to the UniXNU checkout.  Apply it idempotently
to the staged legacy-tree scripts/unixnu/bootimg.py before bootimg runs.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def main() -> int:
    device = os.environ.get("UNIXNU_DEVICE")
    if not device:
        print("UNIXNU_DEVICE is not set", file=sys.stderr)
        return 2
    patch = Path(device) / "docs" / "patches" / "unixnu-bootimg-dtb.patch"
    if not patch.is_file():
        print(f"kebab bootimg patch missing: {patch}", file=sys.stderr)
        return 1
    reverse = subprocess.run(
        ["git", "apply", "--reverse", "--check", str(patch)],
        capture_output=True,
        text=True,
    )
    if reverse.returncode == 0:
        print("kebab bootimg header-v2 DTB patch already applied")
        return 0
    forward = subprocess.run(
        ["git", "apply", "--check", str(patch)],
        capture_output=True,
        text=True,
    )
    if forward.returncode != 0:
        print(
            f"kebab bootimg patch does not apply:\n{forward.stderr}",
            file=sys.stderr,
        )
        return 1
    subprocess.run(["git", "apply", str(patch)], check=True)
    print("kebab bootimg header-v2 DTB patch applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
