#pragma once

#include "SpaceBodyNeck.h"

// Nobody stands about with their head in their neck. An act that has them look up a little, over a stand that leans back already, over a glance at something
// high: each was small, and somebody in the lane stared at the ceiling for eight seconds. A look up is a moment; held for longer than that, with nothing up
// there, the chin comes down. No engine types: see SpaceBodyRig.h.
namespace SpaceBody
{
	struct FChin
	{
		static constexpr double Most = 12., After = 1., Hands = 24.; // degrees back of upright; seconds; cm
		double Up = 0.;     // how far up the thing is that they look at, degrees; 0 with nothing there
		double Held = 0., On = 0., Gave = 0.;

		static double Back(const FPose& P, FV* Axis = nullptr)
		{
			FV Tall; const double Is = FNeck::TurnOf(P, Tall);
			const FV Left = (P.B[Of(Upper, 0)].T-P.B[Of(Upper, 1)].T).Across(Tall).Unit({1., 0., 0.}), Ahead = Tall.Cross(Left)*std::cos(Is)-Left*std::sin(Is);
			const FV Flat = FV{Ahead.X, Ahead.Y, 0.}.Unit({0., 1., 0.}), Crown = P.B[Head].R.Turn({1., 0., 0.});
			if (Axis) { *Axis = FV{0., 0., 1.}.Cross(Flat); }
			return -57.29578*std::atan2(Crown.Dot(Flat), Crown.Z);
		}

		void Solve(FPose& P, const FInput& In)
		{
			const double Dt = std::clamp(double(In.Dt), 0., .1);
			if (In.bDead || In.bOther || In.bAir || In.bOwnEyes) { Held = On = Gave = 0.; return; }
			const bool bUpright = In.Armed < .1f && In.Seated < .1f && In.Kneel < .1f && In.Cover < .1f && P.B[Spine5].R.Turn({1., 0., 0.}).Z > .8;
			FV Axis; const double Is = Back(P, &Axis);
			// (Drinking, yawning, on a call: a hand is up there.)
			const FV Face = P.B[Head].At({9., 6., 0.}); double Near = 999.;
			for (int S = 0; S < 2; ++S) { Near = std::min(Near, (P.B[Of(Hand, S)].T-Face).Size()); }
			const double Limit = Most+std::max(0., Up), Over = Is-Limit;
			const bool bHolds = bUpright && Over > 0. && Near > Hands;
			Held = bHolds ? Held+Dt : std::max(0., Held-(Over < -3. ? 2. : .5)*Dt);
			Held = std::min(Held, After+.6);
			// (Down in half a second, like somebody who has seen enough; and let go of as slowly.)
			On += std::clamp((Held > After && bUpright && Near > Hands ? 1. : 0.)-On, -1.6*Dt, 2.*Dt);
			Gave += (Ease(On)*std::max(0., Over)-Gave)*(1.-std::exp(-9.*Dt));
			// (Somebody who looks down by themselves is not pushed on.)
			Gave = std::min(Gave, std::max(0., Over+1.));
			if (Gave < .05) { return; }
			// (In shares from the lowest joint up, as a neck bends.)
			static const double Share[3] = {.36, .68, 1.}; static const int Bones[3] = {Neck1, Neck2, Head};
			FX Own[3]; FQ Was[3]; for (int I = 0; I < 3; ++I) { Own[I] = P.B[Bones[I]-1].To(P.B[Bones[I]]); Was[I] = P.B[Bones[I]].R; }
			for (int I = 0; I < 3; ++I) { FX& B = P.B[Bones[I]]; B.T = P.B[Bones[I]-1].At(Own[I].T); B.R = (FQ::Of(Axis*(Gave/57.29578*Share[I]))*Was[I]).Unit(); }
		}
	};
}
