#!/usr/bin/env python3
"""Kebab prelink entrypoint: real XnuPrelink plus the legacy final fixes.

The old kebab final kernel was built with two post-prelink adaptations:
the SmUfsPlatformWatchdog owner policy in the sandbox policy segment, and
the AppleARMCPU IONameMatch change from cpu to xpu in the prelinked info.
This wrapper runs the real XnuPrelink tool, applies the watchdog policy only
when the linked board watchdog symbols are present (the bootstrap reference
does not have the archive yet), then applies the xpu personality change and
updates kernel.json's candidate_sha256.  It is used for both the bootstrap
reference and the final prelink by products.toml's prelink.tool.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def _find_arg(args: list[str], flag: str) -> tuple[int, str]:
    for index, value in enumerate(args):
        if value == flag:
            if index + 1 >= len(args):
                raise SystemExit(f"{flag} needs a value")
            return index, args[index + 1]
        if value.startswith(flag + "="):
            return index, value.split("=", 1)[1]
    raise SystemExit(f"missing {flag}")


def _set_arg(args: list[str], flag: str, new_value: str) -> list[str]:
    index = _find_arg(args, flag)[0]
    out = list(args)
    if out[index] == flag:
        out[index + 1] = new_value
    else:
        out[index] = f"{flag}={new_value}"
    return out


def _find_legacy_tree(kernel: Path) -> Path:
    for parent in (kernel.parent, *kernel.parent.parents):
        if (parent / "kits" / "XnuPrelink" / "emit_prelink.py").is_file() and (
            parent / "scripts" / "adapt-sm8250-watchdog-policy.py"
        ).is_file():
            return parent
    raise SystemExit(f"cannot locate the kernel legacy tree above {kernel}")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _apply_xpu_patch(kernel_path: Path, plan_path: Path, prelink_dir: Path) -> str:
    sys.path.insert(0, str(prelink_dir))
    from native_prelink import backed_offset, macho

    kernel = bytearray(kernel_path.read_bytes())
    image = macho(bytes(kernel))
    segment = next((s for s in image["segments"] if s["name"] == "__PRELINK_INFO"), None)
    if segment is None:
        raise SystemExit("prelinked kernel has no __PRELINK_INFO segment")
    offset = backed_offset(image["segments"], segment["va"], segment["filesize"], len(kernel))
    xml = bytes(kernel[offset:offset + segment["filesize"]]).decode("utf-8")
    key = "<key>AppleARMCPU</key>"
    start = xml.find(key)
    if start < 0:
        raise SystemExit("AppleARMCPU personality not found in __PRELINK_INFO")
    end = xml.find("</dict>", start)
    if end < 0:
        raise SystemExit("unterminated AppleARMCPU personality in __PRELINK_INFO")
    window = xml[start:end]
    old = "<key>IONameMatch</key><string>cpu</string>"
    new = "<key>IONameMatch</key><string>xpu</string>"
    if window.count(old) != 1:
        raise SystemExit("AppleARMCPU IONameMatch cpu value is not unique")
    patched = xml[:start] + window.replace(old, new, 1) + xml[end:]
    if len(patched) != len(xml):
        raise SystemExit("xpu personality patch changed the prelink XML length")
    kernel[offset:offset + segment["filesize"]] = patched.encode("utf-8")
    kernel_path.write_bytes(kernel)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan["candidate_sha256"] = hashlib.sha256(kernel).hexdigest()
    plan_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    return plan["candidate_sha256"]


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    kernel_arg = _find_arg(args, "--kernel")[1]
    kernel = Path(kernel_arg).resolve()
    legacy_tree = _find_legacy_tree(kernel)
    prelink_dir = legacy_tree / "kits" / "XnuPrelink"
    real_tool = prelink_dir / "emit_prelink.py"
    adapt_tool = legacy_tree / "scripts" / "adapt-sm8250-watchdog-policy.py"
    if not real_tool.is_file() or not adapt_tool.is_file():
        raise SystemExit("legacy XnuPrelink tools are missing")
    output = Path(_find_arg(args, "--output")[1]).resolve()
    prelinked_arg = _find_arg(args, "--prelinked")[1]
    if output.parent.is_symlink():
        raise SystemExit("refusing a symlinked prelink output directory")
    output.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix=".kebab-prelink-", dir=str(output.parent)) as temp_dir:
        temp = Path(temp_dir)
        real_out = temp / "real.macho"
        real_args = _set_arg(args, "--output", str(real_out))
        subprocess.run([sys.executable, "-B", str(real_tool), *real_args], check=True, cwd=legacy_tree)
        real_json = real_out.with_suffix(".json")
        if not real_out.is_file() or not real_json.is_file():
            raise SystemExit("real XnuPrelink did not produce kernel.macho and kernel.json")

        sys.path.insert(0, str(prelink_dir))
        from native_prelink import exports, macho

        native = real_out
        plan_path = real_json
        native_bytes = native.read_bytes()
        image = macho(native_bytes)
        names = {name for _va, symbols in exports(native_bytes, image).items() for name in symbols}
        if "__ZTV21SmUfsPlatformWatchdog" in names and "_native_smufs_watchdog_prepare" in names:
            adapted = temp / "adapted.macho"
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(adapt_tool),
                    "--kernel",
                    str(native),
                    "--plan",
                    str(plan_path),
                    "--kernelcache",
                    str(Path(prelinked_arg)),
                    "--prelink",
                    str(prelink_dir),
                    "--output",
                    str(adapted),
                ],
                check=True,
                cwd=legacy_tree,
            )
            native = adapted
            plan_path = adapted.with_suffix(".json")
            if not native.is_file() or not plan_path.is_file():
                raise SystemExit("watchdog owner-policy adaptation produced no kernel/plan")
            print("kebab prelink: applied SmUfsPlatformWatchdog owner policy")
        else:
            print("kebab prelink: bootstrap reference; watchdog owner policy skipped")

        # The xpu personality change is applied after the watchdog policy;
        # both the kernel and its prelink plan are updated together.
        final_sha = _apply_xpu_patch(native, plan_path, prelink_dir)
        if not native.is_file():
            raise SystemExit("adapted prelink kernel missing")
        os.replace(native, output) if native.parent == output.parent else shutil.copyfile(native, output)
        final_json = output.with_suffix(".json")
        shutil.copyfile(plan_path, final_json)
        real_map = real_out.with_suffix(".map.json")
        if real_map.is_file():
            shutil.copyfile(real_map, output.with_suffix(".map.json"))
        print(f"kebab prelink: AppleARMCPU xpu personality applied; candidate_sha256 {final_sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
