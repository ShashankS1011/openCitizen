#!/bin/bash
# more/run.sh <name> [arguments]: builds one of these small measurements with the lab's object files and runs it. FULL=1: the worlds at full size.
cd "$(dirname "$0")/../../.."; bash Tools/planet_lab/lab.sh || exit 1
[ -n "$FULL" ] && { BIG=_full; SIZE=-DSPACE_FULL_SIZE_WORLDS=1; }
O=Intermediate/Standalone; [ "$(uname -m)" = x86_64 ] && FMA="-mfma -ffp-contract=on"; clang++ $FMA $SIZE -std=c++20 -O3 -Wall -Wextra -fno-exceptions -fno-rtti -ISource/PlanetCore/Public -ISource/PlanetCore/Private/Core Tools/planet_lab/more/$1.cpp $O/lab_obj$BIG/Planet*.o -o $O/more_$1 && nice -n 15 $O/more_$1 "${@:2}"
