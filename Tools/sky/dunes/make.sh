#!/bin/bash
# make.sh <empty work folder>: the four dune fields of Kharis, 4 km square, wrapping round, wind towards +x. About four minutes.
# dunes.cpp lays them out with moving grains, blow.cpp gives them crests and slip faces. (name)G.f32, metres, are the results; SourceAssets/Dunes holds them as 16 bit.
H=$(cd "$(dirname "$0")" && pwd); cd "$1" || exit 1; for t in dunes blow view; do clang++ -std=c++20 -O3 -ffast-math -w "$H/$t.cpp" -o $t || exit 1; done
bash "$H/grow.sh" trans 36 0 1 1; bash "$H/grow.sh" barchan 9 0 1 2; bash "$H/grow.sh" linear 24 110 2 3; bash "$H/grow.sh" star 34 120 3 4
bash "$H/finish.sh" trans 50 2 120 1.4 12 .15 .25 100 40; bash "$H/finish.sh" barchan 0 1 260 .8 12 .05 .2 80 12
bash "$H/finish.sh" linear 110 2 140 .8 14 .12 .25 120 35; bash "$H/finish.sh" star 120 3 130 .8 12 .10 .25 90 70
