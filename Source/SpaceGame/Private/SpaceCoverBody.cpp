#include "SpaceCoverBody.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace SpaceCoverBody
{
	bool LowAside() { static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorLowAside")); return !bPrior; }
	bool PriorBlindRifle() { static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorBlindRifle")); return bPrior; }

	FStance Stance(const bool bLow, const bool bOut, const double Side, const double HipCm, const int32 Way)
	{
		FStance Out;
		if (bLow)
		{
			// The left foot flat ahead, the right back on its toes with the knee down. It serves as they rise as well.
			const double Rise = FMath::Clamp((HipCm-50.)/34., 0., 1.);
			Out[0] = {23., -12., -.10, 0.};
			Out[1] = {-28., 11., .16, FMath::Lerp(1.05, .55, Rise)};
			if (Way == 1)
			{
				Out[0] = {-28., -11., -.16, FMath::Lerp(1.05, .55, Rise)};
				Out[1] = {23., 12., .12, 0.};
			}
			else if (Way == 2)
			{
				Out[0] = {9., -13., -.22, FMath::Lerp(.55, .05, Rise)};
				Out[1] = {-15., 13., .28, FMath::Lerp(.80, .45, Rise)};
			}
		}
		else if (bOut)
		{
			// Weight on the foot nearest the end.
			Out[0] = {Side > 0. ? 15. : 19., -13., -.12, 0.};
			Out[1] = {Side > 0. ? -10. : -17., 15., .55, Side > 0. ? 0. : .12};
		}
		else
		{
			Out[0] = {7., -11., -.16, 0.};
			Out[1] = {-9., 12., .30, 0.};
		}
		return Out;
	}

	bool FFeet::Advance(const double Dt, const FStance& Want, const FVector& AtCm, const FVector& Facing, const FVector& Up, TFunctionRef<bool(const FVector&, FVector&)> Floor, const FVector& HipsFace)
	{
		const FVector Right = (Up^Facing).GetSafeNormal();
		FFoot Goal[2];
		double Need[2];
		for (int32 I = 0; I < 2; ++I)
		{
			Goal[I].AtCm = AtCm+Facing*Want[I].Ahead+Right*Want[I].Right;
			Goal[I].Toe = FQuat(Up, Want[I].Toes).RotateVector(Facing);
			Goal[I].Heel = Want[I].Heel;
			// No further round than a hip turns out, or in, from where the body faces by now; the rest is another step once it has come about. (Out from
			// behind a wall the first foot was put down for where they would face in the end, all but backwards under hips that had not turned yet.)
			static const bool bPriorToes = FParse::Param(FCommandLine::Get(), TEXT("PriorToesAhead"));
			if (!bPriorToes && !HipsFace.IsNearlyZero())
			{
				const double Way = FMath::Atan2((HipsFace^Goal[I].Toe) | Up, HipsFace | Goal[I].Toe), Side = I == 0 ? -1. : 1.; // (the left foot turns out to the left)
				const double Out = Way*Side, Most = FMath::Clamp(Out, -.75, 1.35);
				if (Out != Most) { Goal[I].Toe = FQuat(Up, Most*Side).RotateVector(HipsFace).GetSafeNormal(); }
			}
		}
		if (!bSet) { Set(Goal[0], Goal[1]); }
		for (int32 I = 0; I < 2; ++I)
		{
			const double Off = FVector::VectorPlaneProject(Goal[I].AtCm-Foot[I].AtCm, Up).Size();
			const double Turned = FMath::Acos(FMath::Clamp(Goal[I].Toe | Foot[I].Toe, -1., 1.));
			// (Up a step with the rest of them: only ever sent for sideways, both boots stayed 20 cm under the place they stood on.)
			static const bool bPriorStepUp = FParse::Param(FCommandLine::Get(), TEXT("PriorStepUp"));
			const double High = FMath::Abs((Goal[I].AtCm-Foot[I].AtCm) | Up);
			Need[I] = Off/8.+Turned/.42+(!bPriorStepUp && High > 25. ? High/8. : 0.);
			// The heel comes up and down without the foot going anywhere.
			if (Going[I] < 0.) { Foot[I].Heel = FMath::FInterpTo(Foot[I].Heel, Goal[I].Heel, Dt, 9.); }
		}
		// The one further from where it should be goes first; the other waits until it is most of the way there.
		// (Sideways it is the foot on that side: with the other one first the legs crossed for a quarter of a second at every step to their right.)
		static const bool bPriorLead = FParse::Param(FCommandLine::Get(), TEXT("PriorLeadFoot"));
		const double Aside = .5*((Goal[0].AtCm-Foot[0].AtCm+Goal[1].AtCm-Foot[1].AtCm) | (Facing^Up));
		const int32 First = !bPriorLead && FMath::Abs(Aside) > 8. ? (Aside > 0. ? 0 : 1) : Need[0] >= Need[1] ? 0 : 1;
		// (Quicker, and closer after one another, the further they have been left behind: hips that come out at two metres a second had the last foot
		// at the end of its leg before its turn came, and dragged it.)
		static const bool bPriorQuick = FParse::Param(FCommandLine::Get(), TEXT("PriorQuickFeet"));
		const double Hurry = bPriorQuick ? 0. : FMath::SmoothStep(3., 7., FMath::Max(Need[0], Need[1]));
		for (const int32 I : {First, 1-First})
		{
			const bool bOther = Going[1-I] >= 0. && Going[1-I] < Long[1-I]*FMath::Lerp(.62, .42, Hurry);
			if (Going[I] < 0. && Need[I] > 1. && !bOther)
			{
				Going[I] = 0.;
				Long[I] = FMath::Lerp(.27, .20, Hurry);
				From[I] = Foot[I];
				To[I] = Goal[I];
				// (And no foot faster than five metres a second, however far it has to go.)
				static const bool bPriorShuffle = FParse::Param(FCommandLine::Get(), TEXT("PriorCoverShuffle"));
				if (!bPriorShuffle) { Long[I] = FMath::Clamp(FVector::Dist(From[I].AtCm, To[I].AtCm)/330., Long[I], .36); }
				FVector Ground;
				if (Floor(Goal[I].AtCm, Ground) && FMath::Abs((Ground-Goal[I].AtCm) | Up) < 24.) { To[I].AtCm = Ground; }
			}
		}
		for (int32 I = 0; I < 2; ++I)
		{
			if (Going[I] < 0.) { continue; }
			Going[I] += Dt;
			const double T = FMath::Clamp(Going[I]/Long[I], 0., 1.), Ease = T*T*(3.-2.*T);
			// Where it is going may still be moving in the first half of the step.
			if (T < .5) { To[I].AtCm += FVector::VectorPlaneProject(Goal[I].AtCm-To[I].AtCm, Up)*FMath::Min(1., Dt*14.); To[I].Toe = Goal[I].Toe; }
			Foot[I].AtCm = FMath::Lerp(From[I].AtCm, To[I].AtCm, Ease);
			// (Told nothing of that, and with half a turn to make, one foot went round to the left and the other to the right.)
			static const bool bPriorRound = FParse::Param(FCommandLine::Get(), TEXT("PriorFeetRound"));
			double Way = FMath::Atan2((From[I].Toe^To[I].Toe) | Up, From[I].Toe | To[I].Toe);
			if (!bPriorRound && FMath::Abs(Way) > 1.9 && FMath::Abs(Round) > .3 && Way*Round < 0.) { Way += Way < 0. ? 2.*UE_DOUBLE_PI : -2.*UE_DOUBLE_PI; }
			Foot[I].Toe = bPriorRound ? FQuat::Slerp(FQuat::Identity, FQuat::FindBetweenNormals(From[I].Toe, To[I].Toe), Ease).RotateVector(From[I].Toe) : FQuat(Up, Way*Ease).RotateVector(From[I].Toe);
			const double Far = FVector::Dist(From[I].AtCm, To[I].AtCm);
			Foot[I].Lift = FMath::Sin(UE_PI*Ease)*FMath::Clamp(3.+Far*.12, 3., 9.);
			Foot[I].Heel = FMath::Lerp(From[I].Heel, To[I].Heel, Ease)+.45*FMath::Sin(UE_PI*FMath::Min(1., T*1.5))*(1.-T);
			if (T >= 1.) { Going[I] = -1.; Foot[I] = To[I]; Foot[I].Lift = 0.; }
		}
		return Going[0] >= 0. || Going[1] >= 0.;
	}
}
