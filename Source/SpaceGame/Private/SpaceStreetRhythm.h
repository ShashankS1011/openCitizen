#pragma once

#include <algorithm>
#include <cmath>

// The allotted time for a turn comes from the actual performance, including
// the speaker's pitch, or from their silent phoneme track when audio is off.
namespace SpaceStreet
{
	// Neighbours share a break window. Randomly expiring one of two
	// posts during it can leave the other talking to an empty chair.
	inline bool SharedBreak(double Hour)
	{
		return (Hour >= 7.5 && Hour < 11.) || (Hour >= 14.5 && Hour < 17.) || (Hour >= 19. && Hour < 21.);
	}

	struct FTurn
	{
		static constexpr int Lines = 4;
		double Elapsed = 0.;
		double Length = 0.;
		double Blocked = 0.;
		int Line = -1;
		bool Finished = false;

		int Speaker() const { return Line < 0 ? 0 : Line & 1; }
		bool Talking() const { return !Finished && Line >= 0 && Elapsed < Length; }
		bool KnowsBoth() const { return Line > 1 || (Line == 1 && Elapsed >= std::min(.70, Length*.45)); }
		// Allow a passerby to briefly break the sightline. A closed door
		// or a sustained absence cuts the exchange short.
		bool Visible(bool Clear, double Dt)
		{
			Blocked = Clear ? 0. : Blocked + std::max(0., Dt);
			return Blocked < .48;
		}

		// True once per line start. The caller sets Length before the
		// next update. Never skip a whole turn because of a long frame.
		bool Advance(double Dt)
		{
			if (Finished || !std::isfinite(Dt) || Dt <= 0.) { return false; }
			Elapsed += Dt;
			const double Gap = Line < 0 ? .56 : Line == Lines-1 ? 1.24 : Line == 2 ? .18 : .34;
			if (Elapsed < Length + Gap || Blocked > 0.) { return false; }
			if (Line == Lines-1) { Finished = true; return false; }
			Elapsed = Length = 0.;
			++Line;
			return true;
		}

		// The listener nods once on the last stressed syllable, with a
		// slight delay. Quieter on a question they are about to answer.
		double Response() const
		{
			if (Line < 0 || Finished || Length < .45) { return 0.; }
			const double Phase = std::clamp((Elapsed - Length + .33)/.49, 0., 1.);
			const double Wave = std::sin(Phase*3.141592653589793);
			return Wave*Wave * (Line == 2 ? .54 : .88);
		}
	};

	inline double PairCost(double NearCm, double FarCm, double GapCm, double VerticalGap,
		double FaceA, double FaceB, bool PinnedA, bool PinnedB, bool SameTable)
	{
		if (!(NearCm >= 0. && NearCm <= 630. && FarCm <= 795. && GapCm >= 82. &&
			GapCm < 336. && std::abs(VerticalGap) < 67. && FaceA > (PinnedA ? .22 : -.66) &&
			FaceB > (PinnedB ? .22 : -.66))) { return -1.; }
		return NearCm + .29*FarCm + .34*std::abs(GapCm-165.) + 50.*(2.-FaceA-FaceB)
			+ (SameTable ? 0. : 180.);
	}
}

