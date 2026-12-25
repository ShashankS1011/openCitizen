#!/bin/bash
# bake.sh <world> [cells]: works out a planet's natural country and puts the map beside its stamps.
set -e
cd "$(dirname "$0")/../.."
bash Tools/planet_lab/lab.sh; [ -n "$FULL" ] && { BIG=_full; SIZE=-DSPACE_FULL_SIZE_WORLDS=1; }
OBJ=Intermediate/Standalone/lab_obj$BIG; B=Intermediate/Standalone/planet_bake$BIG
[ "$(uname -m)" = x86_64 ] && FMA="-mfma -ffp-contract=on"
clang++ $FMA $SIZE -std=c++20 -O3 -Wall -Wextra -fno-exceptions -fno-rtti -ISource/PlanetCore/Public Tools/planet_lab/bake.cpp $(ls $OBJ/*.o | grep -v '/lab\.o$') -o $B
time $B "$1" "Content/Terrain/Stamps/$1/$1$BIG.pnat" $2
