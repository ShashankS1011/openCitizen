// Optional upright-height, depth-sheared card model from slant.py.
// Offset along the local tangent towards eye by (pivot-z)*k*group.width.
// z, pivot and offsets are in unscaled card metres. Valid up to ~10 deg.
#pragma once

namespace planet::grass::cards {
struct Slant { float k, pivot; };
inline constexpr Slant byElevation[3][8] = {
    { // WildGrassVlkhcbxia
        {1.770f,0.143f},
        {3.094f,0.147f},
        {4.066f,0.153f},
        {4.659f,0.165f},
        {5.045f,0.173f},
        {5.263f,0.178f},
        {5.418f,0.183f},
        {5.521f,0.188f},
    },
    { // RoughMeadowGrassSkfjj
        {0.174f,0.385f},
        {0.294f,0.482f},
        {0.413f,0.510f},
        {0.471f,0.520f},
        {0.544f,0.550f},
        {0.609f,0.551f},
        {0.695f,0.550f},
        {0.772f,0.559f},
    },
    { // WildGrassVczndjqja
        {2.592f,0.329f},
        {2.737f,0.374f},
        {2.713f,0.406f},
        {2.653f,0.427f},
        {2.685f,0.438f},
        {2.691f,0.446f},
        {2.672f,0.453f},
        {2.676f,0.457f},
    },
};
} // namespace planet::grass::cards
