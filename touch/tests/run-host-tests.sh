#!/bin/sh
# Run the S3908 TCM protocol host tests (no kernel dependencies).
set -eu
ROOT=$(CDPATH= cd -- "$(dirname "$0")/../.." && pwd)
CC=${CC:-cc}
OUT=${OUT:-/tmp/kebab-touch-tcm-host-tests}
"$CC" -std=c11 -O1 -Wall -Wextra -I"$ROOT/touch" \
    "$ROOT/touch/KebabTouchTcm.c" \
    "$ROOT/touch/tests/KebabTouchTcmHostTests.c" \
    -o "$OUT"
"$OUT"
