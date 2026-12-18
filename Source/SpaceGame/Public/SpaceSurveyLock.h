#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace SpaceSurvey
{
	// Survey prices are agreed at the guild counter. A second reading is
	// worth more because it captures change along a transect.
	constexpr int FirstPay = 110;
	constexpr int PairPay = 185;
	constexpr double TransectM = 80.;
	constexpr double DwellSec = 1.12;
	constexpr double RaiseSec = .34;
	constexpr double MaxTerrainRangeM = 18.;

	constexpr int Payout(int Count, int Filed)
	{
		if (Count < 0 || Count > 2 || Filed < 0 || Filed >= Count) { return 0; }
		return (Filed == 0 ? FirstPay : 0) + (Count == 2 ? PairPay : 0);
	}

	inline bool IsNewReading(int Count, double SeparationM)
	{
		return std::isfinite(SeparationM) && SeparationM >= 0.
			&& (Count == 0 || (Count == 1 && SeparationM >= TransectM));
	}

	/** Only one event per press. Losing the target or moving the read
	 * head breaks the lock. A long frame never completes a scan on its own. */
	struct FLock
	{
		std::uint32_t Target = 0;
		double Seconds = 0.;
		bool bLatched = false;
		bool bMoved = false;

		double Fill() const { return Seconds / DwellSec; }
		bool Advance(double Dt, bool bPressed, std::uint32_t Id, double DriftM, double ToleranceM)
		{
			if (!bPressed) { *this = {}; return false; }
			if (bLatched) { return false; }
			if (!Id || !std::isfinite(DriftM) || DriftM > ToleranceM || Target != Id)
			{
				bMoved = Seconds > .08;
				Target = Id;
				Seconds = 0.;
				return false;
			}
			if (!(Dt > 0.)) { return false; }
			Seconds = std::min(DwellSec,Seconds + std::min(.10,Dt));
			if (Seconds >= .18) { bMoved = false; }
			bLatched = Seconds >= DwellSec;
			return bLatched;
		}
	};
}
