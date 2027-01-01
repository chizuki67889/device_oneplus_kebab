#!/usr/bin/env python3
"""Bridge the refactored IPSW kernelcache cache into the legacy kebab build tree.

The legacy kebab archive scripts still read the decompressed 21H461 kernelcache
from .cache/firmware/kernelcache.macho/kernelcache.release.ipad7.decompressed.
The refactored kernel step fetches it later, into out/ipsw/21H461/.  Fetch it
with the legacy unixnu helper (the same range reader used by the refactored
step) and make the legacy tree copy before the archives run.
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

KERNELCACHE_SHA256 = "f18b4df865405f2a287b84977d7aca745e056d656d9fc9df1662970ce2969de7"
LEGACY_NAME = "kernelcache.release.ipad7.decompressed"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def find_workspace(start: Path) -> Path | None:
    for parent in (start, *start.parents):
        if (parent / "build" / "envsetup.sh").is_file() and (parent / "external" / "unixnu").is_dir():
            return parent
    return None


def main() -> int:
    tree = Path.cwd().resolve()
    workspace = find_workspace(tree)
    if workspace is None:
        print("cannot locate the YouNiXNU workspace above the legacy tree", file=sys.stderr)
        return 2
    legacy_device = tree.parent / "legacy-device"
    if not (legacy_device / "board.toml").is_file():
        legacy_device = workspace / "external" / "unixnu-kebab"
    cache = workspace / "out" / "ipsw" / "21H461" / "kernelcache.decompressed"
    if not cache.is_file() or sha256(cache) != KERNELCACHE_SHA256:
        old = workspace / "external" / "unixnu" / "unixnu"
        cmd = [
            sys.executable,
            str(old),
            "ipsw",
            "fetch",
            "KernelCache",
            "-D",
            str(legacy_device),
            "--os",
            "17",
            "--local-module",
            f"soc:sm8250={workspace / 'hardware' / 'qcom' / 'sm8250'}",
            "--out",
            str(workspace / "out"),
        ]
        subprocess.run(cmd, cwd=old.parent, check=True)
    if not cache.is_file() or sha256(cache) != KERNELCACHE_SHA256:
        print(f"wrong or missing 21H461 kernelcache: {cache}", file=sys.stderr)
        return 1
    destination = tree / ".cache" / "firmware" / "kernelcache.macho" / LEGACY_NAME
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.is_file() or sha256(destination) != KERNELCACHE_SHA256:
        shutil.copyfile(cache, destination)
    print(f"kernelcache staged for legacy archives: {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
