#!/bin/sh
# Pictures of one stage: tools/look.sh <name> <arguments of the program>. Without window and sound.
n=$1; shift; cd "$(dirname "$0")/.."; mkdir -p test-results/$n; rm -f test-results/$n/*.png
CARGO_MANIFEST_DIR=$PWD timeout ${T:-110} ${E:-target/debug/HollowPyramid} --smoke --out test-results/$n "$@" > test-results/$n/log.txt 2>&1; echo "$n: exit $?"
grep -vE "INFO|ShadowLodOrigin" test-results/$n/log.txt | tail -${TAIL:-12} | cut -c1-300
