#!/usr/bin/env bash
# The legacy kebab build script writes mode stamps into the KEBAB object
# directory before XNU's installhdrs pass creates it.  A fresh refactored
# legacy tree has no such directory, so create it before delegating to the
# original script used by both the bootstrap and link passes.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "$ROOT/build/xnu/ios-obj/DEVELOPMENT_ARM64_KEBAB"
exec bash "$ROOT/scripts/build-xnu-4k-baseline.sh" "$@"
