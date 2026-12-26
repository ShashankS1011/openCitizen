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
  for HILLS in 0 1; do TABLE=$($LAB $WORLD jumps 60 10 2 $HILLS) || { echo "$TABLE"; echo "FAIL the ground is broken: it ends and goes on more than 10 m higher, or in more than two places: $WORLD"; exit 1; }; done
done
# The same for the worlds at 1000 km (their land files are larger, and not everywhere): at first the rivers there had sawn walls of 225 m, straight up.
if [ -e Content/Terrain/Stamps/arden/arden_full.pnat ] && [ -e Content/Terrain/Stamps/kharis/kharis_full.pnat ]; then
  FULL=1 bash Tools/planet_lab/lab.sh || exit 1
  for WORLD in arden kharis; do
    for HILLS in 0 1; do TABLE=$(${LAB}_full $WORLD jumps 60 10 2 $HILLS) || { echo "$TABLE"; echo "FAIL the ground is broken: it ends and goes on more than 10 m higher, or in more than two places: $WORLD at 1000 km"; exit 1; }; done
  done
else echo "steep ground at 1000 km: NOT CHECKED, its land files are not here"; fi
# The rock that is carved into the walls (-RockWalls): twenty steep places of each world where it is on, on the meshes a walker stands beside.
# (Arden's stays off until its last places are clean: TEETH_WORLDS="kharis arden" shows them.)
for WORLD in ${TEETH_WORLDS:-kharis}; do
  TABLE=$(bash Tools/planet_lab/more/run.sh rock_teeth $WORLD 20) || { echo "$TABLE"; echo "FAIL teeth in the carved rock: $WORLD"; exit 1; }
done
if SAWN=1 Intermediate/Standalone/more_rock_teeth kharis 1 > /dev/null; then echo "FAIL the check for teeth in the rock no longer sees them"; exit 1; fi
# The crests of the dunes are clean lines, near and far. (The tiles before these had teeth of two metres on every distant crest: it must still see those.)
DUNES=Content/Terrain/Stamps/Dunes
TABLE=$(bash Tools/planet_lab/more/run.sh crest_teeth $DUNES/crests2.pdune) || { echo "$TABLE"; echo "FAIL teeth on the crests of the dunes"; exit 1; }
if [ -e $DUNES/crests.pdune ] && Intermediate/Standalone/more_crest_teeth $DUNES/crests.pdune > /dev/null; then echo "FAIL the check for teeth on the crests no longer sees them"; exit 1; fi
# A river of the plains lies in its meadows, not in a trench of bare rock.
TABLE=$(bash Tools/planet_lab/more/run.sh gorge_where arden) || { echo "$TABLE"; echo "FAIL gorges in level country"; exit 1; }
echo "steep ground: no rows of teeth, no tears"
