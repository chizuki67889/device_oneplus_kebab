#!/usr/bin/env python3
"""Regenerate the pinned iPadOS 17.7.11 (21H461) trust-cache bundle.

The legacy kebab payload needs the two unchanged Apple trust modules as one
DarwinBoot version-2 bundle.  They are fetched directly from the public IPSW
with the legacy unixnu range reader, so the whole 6.8 GiB IPSW is not needed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

DEVICE_REPO = Path(__file__).resolve().parents[1]
DEFAULT_WORKSPACE = DEVICE_REPO.parents[2]
EXPECTED_MODULES = (
    "da88460e6e513438d5307e5c526f76497a74754476a24da29f239f0c90120fc2",
    "d121ba89167e03aafd00fa687c30cd8ebc4ccafd10c1408adb2ba3de12403651",
)
EXPECTED_BUNDLE_SHA256 = "7416ca4f8377146626bb284e2133c76bee6cb4e3ee0af5d648b186235a7323a7"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
    parser.add_argument("--device", type=Path, help="legacy kebab device checkout")
    parser.add_argument("--soc", type=Path, help="SM8250 SoC checkout")
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_WORKSPACE / ".kebab-proprietary" / "inputs" / "21H461-trustcache.bundle",
    )
    args = parser.parse_args()

    workspace = args.workspace.expanduser().resolve()
    old_root = workspace / "external" / "unixnu"
    device = (args.device or workspace / "external" / "unixnu-kebab").expanduser().resolve()
    soc = (args.soc or workspace / "hardware" / "qcom" / "sm8250").expanduser().resolve()
    unixnu = old_root / "unixnu"
    bundler = old_root / "scripts" / "bundle-ipsw-trust.py"
    for label, path in (("legacy unixnu", unixnu), ("trust bundler", bundler), ("device", device), ("SoC", soc)):
        if not path.exists():
            print(f"{label} missing: {path}", file=sys.stderr)
            return 2

    cmd = [
        sys.executable,
        str(unixnu),
        "ipsw",
        "fetch",
        "StaticTrustCache",
        "Cryptex1,SystemTrustCache",
        "-D",
        str(device),
        "--os",
        "17",
        "--local-module",
        f"soc:sm8250={soc}",
        "--out",
        str(workspace / "out"),
    ]
    subprocess.run(cmd, cwd=old_root, check=True)

    cache = workspace / "out" / "ipsw" / "21H461"
    static = cache / "044-76040-038.dmg.trustcache"
    system = cache / "044-76034-038.dmg.trustcache"
    for path in (static, system):
        if not path.is_file():
            print(f"IPSW trust component missing after fetch: {path}", file=sys.stderr)
            return 1

    out = args.out.expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(bundler), str(out), str(static), str(system)], check=True)
    report = json.loads(out.with_name(out.name + ".json").read_text(encoding="utf-8"))
    if tuple(report["modules_sha256"]) != EXPECTED_MODULES:
        print(
            "unexpected trust modules: " + ", ".join(report["modules_sha256"]),
            file=sys.stderr,
        )
        return 1
    if sha256(out) != EXPECTED_BUNDLE_SHA256:
        print(f"unexpected trust bundle sha256: {sha256(out)}", file=sys.stderr)
        return 1
    print(f"trust cache bundle ready: {out} (sha256 {EXPECTED_BUNDLE_SHA256})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
