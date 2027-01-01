#!/usr/bin/env python3
"""Prepare legacy kebab archive inputs before the archive steps run.

The legacy kebab archive scripts still read the decompressed 21H461 kernelcache
from .cache/firmware/kernelcache.macho/kernelcache.release.ipad7.decompressed
and the watchdog/display helpers also read a prelinked reference at
out/.../kernel/kernel/kernel.macho plus kernel.json.  The refactored kernel
step normally fetches/prelinks both only after the archives, so this
pre-archive script bridges the legacy cache and creates the bootstrap
reference with the same XnuPrelink tool and product configuration.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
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


def load_kebab_release(workspace: Path) -> tuple[dict, dict]:
    repo = workspace / "device" / "oneplus" / "kebab"
    with (repo / "products.toml").open("rb") as stream:
        document = tomllib.load(stream)
    products = document.get("product") or []
    if isinstance(products, dict):
        products = [products]
    for product in products:
        for release in (product.get("releases") or {}).values():
            if isinstance(release, dict) and isinstance(release.get("prelink"), dict):
                return product, release
    raise SystemExit("no kebab product release with a prelink table found")


def ensure_kernelcache(workspace: Path, legacy_device: Path) -> Path:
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
        raise SystemExit(f"wrong or missing 21H461 kernelcache: {cache}")
    return cache


def build_bootstrap_prelink_reference(tree: Path, workspace: Path, release: dict, kernelcache: Path) -> None:
    prelink = release["prelink"]
    tool = tree / str(prelink["tool"])
    raw_rel = prelink.get("kernel") or release.get("legacy_adapter", {}).get("raw_kernel_output")
    if not raw_rel:
        raise SystemExit("prelink release has no raw kernel path")
    raw = tree / str(raw_rel)
    if not raw.is_file():
        raise SystemExit(f"bootstrap raw kernel missing for prelink reference: {raw}")
    if not tool.is_file():
        raise SystemExit(f"prelink tool missing: {tool}")

    with (workspace / "device" / "oneplus" / "kebab" / "device.toml").open("rb") as stream:
        device = tomllib.load(stream)
    page_size = int((device.get("device") or {}).get("page_size") or 16384)
    roots = [str(root) for root in prelink.get("roots") or []]
    if not roots:
        raise SystemExit("prelink release has no roots")

    kernel_obj = tree.parent / "kernel"
    kernel_obj.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=str(kernel_obj), prefix=".prelink-ref-") as tmp_dir:
        tmp = Path(tmp_dir)
        candidate = tmp / "kernel.macho"
        cmd = [
            sys.executable,
            "-B",
            str(tool),
            "--kernel",
            str(raw),
            "--prelinked",
            str(kernelcache),
            f"--slide={prelink.get('slide', '0')}",
        ]
        for root in roots:
            cmd += ["--root", root]
        if prelink.get("early_security_init"):
            cmd += ["--early-security-init", str(prelink["early_security_init"])]
        extra_args = [str(arg) for arg in prelink.get("extra_args") or []]
        if not any(arg == "--page-size" or arg.startswith("--page-size=") for arg in extra_args):
            extra_args += ["--page-size", str(page_size)]
        cmd += extra_args
        cmd += ["--output", str(candidate)]
        subprocess.run(cmd, cwd=tree, check=True)
        if not candidate.is_file() or not (tmp / "kernel.json").is_file():
            raise SystemExit("bootstrap prelink did not produce kernel.macho and kernel.json")
        os.replace(candidate, kernel_obj / "kernel.macho")
        os.replace(tmp / "kernel.json", kernel_obj / "kernel.json")
        if (tmp / "kernel.map.json").is_file():
            os.replace(tmp / "kernel.map.json", kernel_obj / "kernel.map.json")
    print(f"bootstrap prelink reference staged: {kernel_obj / 'kernel.macho'}")


def main() -> int:
    tree = Path.cwd().resolve()
    workspace = find_workspace(tree)
    if workspace is None:
        print("cannot locate the YouNiXNU workspace above the legacy tree", file=sys.stderr)
        return 2
    legacy_device = tree.parent / "legacy-device"
    if not (legacy_device / "board.toml").is_file():
        legacy_device = workspace / "external" / "unixnu-kebab"

    kernelcache = ensure_kernelcache(workspace, legacy_device)
    destination = tree / ".cache" / "firmware" / "kernelcache.macho" / LEGACY_NAME
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.is_file() or sha256(destination) != KERNELCACHE_SHA256:
        shutil.copyfile(kernelcache, destination)
        print(f"kernelcache staged for legacy archives: {destination}")

    _product, release = load_kebab_release(workspace)
    build_bootstrap_prelink_reference(tree, workspace, release, kernelcache)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
