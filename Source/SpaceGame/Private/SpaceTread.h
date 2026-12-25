#pragma once

#include <algorithm>
#include <cmath>

/**
 * What a step is to somebody walking: a tread with the next one up or down within half a foot of it. Heights in cm over the place asked about.
 * No engine types, so that Tools/tests/stair_treads.cpp can walk flights of 15, 18 and 21 cm with it.
 */
namespace SpaceTread
{
	/** The highest riser taken in one stride. (The legs' own survey of a flight, SpaceGroundProfile.h, reads risers up to 23 cm.) */
	inline constexpr double MaxRise = 23.;
	/** Nosings, grooves and worn edges: still the same tread. */
	inline constexpr double Level = 4.;
	/** From here up a thing before the shins is no riser any more: at a run the third one is felt as well. */
	inline constexpr double Shins = 3.*MaxRise+2.;

	/** The floor felt for on four sides of a foot. */
	struct FFoot
	{
		int Same = 0, Up = 0, Down = 0;
		void Put(double Z)
		{
			if (std::abs(Z) <= Level) { ++Same; }
			else if (std::abs(Z) <= MaxRise) { ++(Z > 0. ? Up : Down); }
		}
		/** Half the foot on one tread and the rest on its neighbours; or, on a narrow tread met at a slant, one neighbour above and one below. (The top of a rail or a bollard has neither.) */
		bool Holds() const { return Same+Up+Down >= 3 && (Same >= 2 || (Up > 0 && Down > 0)); }
	};

	/** Do steps lead up to what is in the way, its top TopCm over the feet and AwayCm off? Floor(cm ahead, height out): false where there is none. */
	template<class FFloor>
	bool LeadsUp(double TopCm, double AwayCm, FFloor&& Floor)
	{
		if (TopCm > Shins) { return false; }
		double Last = 0.;
		int Risers = 0;
		for (double Ahead = 6.; Ahead <= AwayCm+14.; Ahead += 6.)
		{
			double Z = 0.;
			if (!Floor(Ahead, Z) || Z-Last > MaxRise || Last-Z > Level) { return false; }
			if (Z-Last > Level) { ++Risers; }
			Last = Z;
			if (Ahead >= AwayCm && Risers > 0 && Last >= TopCm-Level) { return true; }
		}
		return false;
	}

	/** Two risers the same way within a stride before and behind: a flight, and no kerb. */
	template<class FFloor>
	bool Flight(FFloor&& Floor)
	{
		double Last = 0.;
		int Up = 0, Down = 0;
		bool bAny = false;
		for (double Along = -48.; Along <= 48.; Along += 6.)
		{
			double Z = 0.;
			if (!Floor(Along, Z)) { bAny = false; continue; }
			if (bAny && std::abs(Z-Last) > Level && std::abs(Z-Last) <= MaxRise) { ++(Z > Last ? Up : Down); }
			Last = Z;
			bAny = true;
		}
		return std::max(Up, Down) >= 2 && std::min(Up, Down) == 0;
	}
}
