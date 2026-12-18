#!/bin/bash
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"
work="${1:-$src/../../../Intermediate/Flight/grasscards27/tool}"
mkdir -p "$work"
cd "$work"
export TMPDIR="$PWD"
flags=(-std=c++20 -O3 -Wall -Wextra -Werror -Wfloat-conversion -Wshadow -fno-rtti -fno-exceptions -fno-fast-math -ffp-contract=off -fPIC)
case "$(uname)" in
    Darwin) flags+=(-dynamiclib) ;;
    *) flags+=(-shared) ;;
esac
clang++ "${flags[@]}" "$src/angles.cpp" -o cards_native.so
