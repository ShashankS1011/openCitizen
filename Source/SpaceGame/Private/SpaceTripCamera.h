#pragma once

#include <algorithm>
#include <cmath>

namespace SpaceTripCamera
{
	// The ship must be moving smoothly for a moment. Permit a deliberate
	// bank, and require a stable bearing even if the hull is stationary.
	constexpr double Exposure = .72;
	enum class EHint { Hidden, Climb, Slow, Steady, Ready, Developing, Filed };
	enum class EView : int { Cabin, Town, Above, Stars, Count };

	struct FFrame
	{
		bool Airborne = false;
		bool LookingAtGuest = false;
		double HeightM = 0., SpeedMps = 0., TurnDegS = 0.;
	};

	inline EView FrameKind(const FFrame& F)
	{
		if (F.LookingAtGuest) { return EView::Cabin; }
		if (F.HeightM >= 45000.) { return EView::Stars; }
		if (F.HeightM >= 1800.) { return EView::Above; }
		return EView::Town;
	}

	struct FFocus
	{
		double Settled = 0.;
		EHint Hint = EHint::Hidden;
		bool Ready() const { return Hint==EHint::Ready; }

		void Update(const FFrame& Frame, double Dt, bool Capturing, bool Finished)
		{
			Hint = EHint::Hidden;
			if (Capturing) { Hint = EHint::Developing; }
			else if (Finished) { Hint = EHint::Filed; }
			else if (Frame.Airborne)
			{
				const double Limit = Frame.HeightM>=1800. ? 280. : 75.;
				if (Frame.HeightM<30.) { Hint=EHint::Climb; }
				else if (Frame.SpeedMps>Limit) { Hint=EHint::Slow; }
				else if (Dt>0. && Dt<.35 && std::abs(Frame.TurnDegS)<=8. &&
					std::isfinite(Frame.HeightM) && std::isfinite(Frame.SpeedMps))
				{
					Settled = std::min(Exposure, Settled + Dt);
					Hint = Settled>=Exposure ? EHint::Ready : EHint::Steady;
					return;
				}
				else { Hint=EHint::Steady; }
			}
			Settled = 0.;
		}
	};
}
