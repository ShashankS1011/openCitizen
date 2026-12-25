#!/bin/bash
# Builds Tools/planet_lab/lab.cpp with PlanetCore when anything changed, then runs it. A .jpg name is converted.
renice -n 15 -p $$ >/dev/null # (the Mac is shared)
set -e
cd "$(dirname "$0")/../.."
# FULL=1: the worlds at their full size (PlanetSizes.h).
if [ -n "$FULL" ]; then BIG=_full; SIZE=-DSPACE_FULL_SIZE_WORLDS=1; fi
BIN=Intermediate/Standalone/planet_lab$BIG; OBJ=Intermediate/Standalone/lab_obj$BIG; mkdir -p $OBJ
FLAGS="$SIZE -std=c++20 -O3 -Wall -Wextra -fno-exceptions -fno-rtti -ISource/PlanetCore/Public -ISource/PlanetCore/Private/Core"
# (An ARM Mac multiplies and adds in one rounding. Without the same on x86 the old drainage comes out otherwise in places.)
[ "$(uname -m)" = x86_64 ] && FLAGS="$FLAGS -mfma -ffp-contract=on"
NEWEST=$(ls -t Source/PlanetCore/Public/*.h Source/PlanetCore/Private/Core/*.h Source/PlanetCore/Private/Core/*.inl Tools/planet_lab/*.h 2>/dev/null | head -1)
PIDS=()
for F in Source/PlanetCore/Private/Core/*.cpp Tools/planet_lab/lab.cpp; do
  case $F in *Weather*|*Cloud*) continue;; esac # the sky's; not needed here
  O=$OBJ/$(basename "$F" .cpp).o
  if [ ! -f "$O" ] || [ "$F" -nt "$O" ] || [ "$NEWEST" -nt "$O" ]; then clang++ $FLAGS -c "$F" -o "$O" & PIDS+=($!); REDO=1; fi
done
for P in "${PIDS[@]}"; do wait $P; done
[ -n "$REDO" ] || [ ! -f $BIN ] && clang++ $OBJ/*.o -o $BIN
[ $# -gt 0 ] || exit 0
OUT=$3
if [[ "$OUT" == *.jpg ]]; then
  $BIN "$1" "$2" "$OUT.ppm" "${@:4}"
  PY=/Library/Frameworks/Python.framework/Versions/3.12/bin/python3; [ -x $PY ] || PY=python3.12 # (Mac; build server)
  $PY -c "import sys;from PIL import Image;Image.open(sys.argv[1]).save(sys.argv[2],quality=88)" "$OUT.ppm" "$OUT"; rm "$OUT.ppm"
else $BIN "$@"; fi
