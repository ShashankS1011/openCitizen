#pragma once

#include "SpaceBodyEase.h"

/** A captured runner lies far forward while they push off. Ours are at full speed after a third of a second, and still lay there at sixty degrees with the head
 * folded back to see where they went. How far the trunk leans goes by how much they really gain here; the rest is taken out of the back, and the face stays level.
 * The captured stop bows to forty-seven degrees over metres of braking; ours has stood for a third of a second by then. */
namespace SpaceBody
{
	struct FUpright
	{
		static constexpr double Pushes = 9./57.29578; // so much more while they push off
		bool bFresh = true, bTall = true; // (bTall: eighteen degrees at a steady sprint. At twenty-eight they still ran as if through a low door.)
		double Was = 0., Gains = 0., Back = 0., Halts = 0.; // cm/s; cm/s2, smoothed; rad taken out; how far a stop has come in

		static double LeanOf(const FPose& P) { const FV T = P.B[Neck1].T-P.B[Pelvis].T; return std::atan2(T.Y, std::max(1., T.Z)); }

		void Solve(FPose& P, const FInput& In, const bool bStop = false)
		{
			if (bFresh || In.Dt <= 0.f || In.Dt > .3f) { Was = In.Speed; Gains = Back = Halts = 0.; bFresh = false; }
			const double Dt = std::clamp(double(In.Dt), 0., .3);
			if (Dt <= 0.) { return; }
			Gains += (std::clamp((In.Speed-Was)/Dt, 0., 2500.)-Gains)*(1.-std::exp(-Dt/.08)); Was = In.Speed;
			const bool bOut = In.bDead || In.bOther || In.bAir;
			Halts = std::clamp(Halts+(bStop && !bOut ? Dt : -Dt)/.18, 0., 1.);
			const double Runs = bOut ? 0. : std::max(Ease(170., 380., double(In.Speed)), Ease(Halts))*(1.-Ease(In.Aim))*(1.-Ease(In.Cover))*(1.-Ease(In.Seated))*(1.-Ease(In.Kneel));
			const double Free = (bTall ? 11. : 20.)/57.29578, Most = (bTall ? 18. : 28.)/57.29578, More = Pushes*Ease(300., 1500., Gains), Over = LeanOf(P)-Free-More, Room = Most-Free;
			const double Wanted = Over > 0. ? (Over-Room*(1.-std::exp(-Over/Room)))*Runs : 0.;
			Back += (Wanted-Back)*(1.-std::exp(-Dt/(!bTall ? .045 : Wanted < Back ? .11 : .07)));
			if (Back < .002) { return; }
			// (Low in the back and high in it; the neck gives back what it no longer needs.)
			TurnFrom(P, Spine1, FQ::Of({Back*.6, 0., 0.})); TurnFrom(P, Spine3, FQ::Of({Back*.4, 0., 0.}));
			TurnFrom(P, Neck1, FQ::Of({-Back, 0., 0.}));
		}
	};
}
