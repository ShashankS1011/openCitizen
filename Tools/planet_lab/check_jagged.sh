#!/bin/bash
# No rows of teeth on steep ground, on the patches that the game really draws (lab.cpp, mode "jagged").
# The check must also still see the teeth of the land as it was before December 22, or it is worth nothing.
cd "$(dirname "$0")/../.."
# The land's own files come with the private assets (Docs/SETUP.md): without them there is nothing to look at, and that is said.
for WORLD in arden kharis; do
  [ -e Content/Terrain/Stamps/$WORLD/$WORLD.pnat ] && [ -e Content/Terrain/Stamps/$WORLD/${WORLD}_stamps_manifest.json ] || { echo "steep ground: NOT CHECKED, the land files of $WORLD are not here"; exit 0; }
done
bash Tools/planet_lab/lab.sh || exit 1
LAB=Intermediate/Standalone/planet_lab
# (Kharis' walls are cut by joints on purpose and come closer to a saw (0.032 at 16.016 159.649, a notch
# beside a pool in a gorge, looked at and found clean). Its older land came to little more, so there the check
# guards against new teeth only.)
for WORLD in arden kharis; do
  LIMIT=0.022; [ $WORLD = kharis ] && LIMIT=0.035
  for PLACES in 0 1 2 5; do
    TABLE=$($LAB $WORLD jagged $LIMIT 0.03 $PLACES) || { echo "$TABLE"; echo "FAIL jagged ground: $WORLD, places $PLACES"; exit 1; }
  done
done
case "$TABLE" in *"no baked country"*) echo "$TABLE"; exit 0;; esac
if LAB_STAIRS=1 $LAB arden jagged > /dev/null; then echo "FAIL the check for jagged ground no longer sees teeth"; exit 1; fi
# Nor does the land tear: walks over 1500 km of each world's mountains, asked for so coarsely that no cliff rises more than this in a metre.
for WORLD in arden kharis; do
  TABLE=$($LAB $WORLD jumps 60 18) || { echo "$TABLE"; echo "FAIL a tear in the ground: $WORLD"; exit 1; }
done
echo "steep ground: no rows of teeth, no tears"
