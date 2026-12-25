// How large the worlds are. Every other place that needs a radius takes it from here.
#pragma once

namespace planet
{
// Star Citizen's Nyx I, which the owner wants ours to match, has a radius of 1000 km.
// The land, its baked stamps and the settlements have to move together, world by world. The switch moves Arden and Kharis, whose
// land is baked for it; the others keep the size they were built at until it is their turn.
#ifndef SPACE_FULL_SIZE_WORLDS
#define SPACE_FULL_SIZE_WORLDS 1
#endif
#if SPACE_FULL_SIZE_WORLDS
inline constexpr double kArdenRadiusM = 1000000., kKharisRadiusM = 1000000., kPelagosRadiusM = 510000., kVesperRadiusM = 210000., kCinderRadiusM = 260000.;
#else
inline constexpr double kArdenRadiusM = 640000., kKharisRadiusM = 380000., kPelagosRadiusM = 510000., kVesperRadiusM = 210000., kCinderRadiusM = 260000.;
#endif
// The ground of a world without a sea is built this much lower than its listed radius, or its basins would lie at the mean
// level. Whoever makes such a world's terrain takes the second number, never the first.
inline constexpr double kDesertDropM = 450., kVolcanicDropM = 2500.;
inline constexpr double kKharisGroundM = kKharisRadiusM - kDesertDropM, kCinderGroundM = kCinderRadiusM - kVolcanicDropM;
}
