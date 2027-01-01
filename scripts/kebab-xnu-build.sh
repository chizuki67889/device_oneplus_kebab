#!/usr/bin/env bash
# The legacy kebab build script writes mode stamps into the KEBAB object
# directory before XNU's installhdrs pass creates it.  A fresh refactored
# legacy tree has no such directory, so create it before delegating to the
# original script used by both the bootstrap and link passes.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
KOBJ="$ROOT/build/xnu/ios-obj/DEVELOPMENT_ARM64_KEBAB"
BCM="$ROOT/build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837"
mkdir -p "$KOBJ"
# The legacy script maintains its mode stamps under the BCM2837 object path,
# and only creates the KEBAB alias at the end.  A fresh refactored tree has a
# real BCM2837 directory there, so make it point at KEBAB before the stamps
# run; otherwise stale KEBAB objects are not invalidated.
if [ -e "$BCM" ] && [ ! -L "$BCM" ]; then
  rm -rf "$BCM"
fi
ln -sfn "$KOBJ" "$BCM"
exec bash "$ROOT/scripts/build-xnu-4k-baseline.sh" "$@"
