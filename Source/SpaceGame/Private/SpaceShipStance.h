#pragma once

#include "CoreMinimal.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

/**
 * What of a fighter meets solid things, as a few boxes instead of one round all of her: each foot, the body between the legs and
 * the wings above. The one box reached down to her feet across her whole span: standing beside a row of solar panels a Kestrel hung
 * 1.6 m up, on top of them. Metres: ahead, right, up from her origin (kestrel3_gear.LEGS, shrike3_gear; lowest points of the hulls).
 */
namespace SpaceShipStance
{
	struct FStance
	{
		TArray<FVector> Feet;
		double FootM = .35;         // half a foot's width
		FBox Body, Wings;
	};

	inline const FStance* Of(const FString& Ship)
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorWideLanding"));
		static const FStance Kestrel{{{10.2, -3.8, 0.}, {-4.6, -3.8, 0.}, {-3.8, 4.8, 0.}, {5.8, 4.8, 0.}}, .40,
			FBox(FVector(-15.2, -4.9, -.55), FVector(15.9, 7., 5.4)), FBox(FVector(-15.2, -10.8, .02), FVector(12., 18.1, 5.4))};
		static const FStance Shrike{{{3.75, 0., 0.}, {-3.05, -1.76, 0.}, {-3.05, 1.76, 0.}}, .28,
			FBox(FVector(-8.8, -3., -.44), FVector(6., 3., 2.)), FBox(FVector(-8.8, -7.7, -.06), FVector(1.5, 7.7, 2.))};
		return bPrior ? nullptr : Ship == TEXT("kestrel_v7") ? &Kestrel : Ship == TEXT("shrike_v7") ? &Shrike : nullptr;
	}

	/** Her boxes with the feet so far below her origin. */
	inline TArray<FBox, TInlineAllocator<6>> Boxes(const FStance& Stance, const double StandM)
	{
		TArray<FBox, TInlineAllocator<6>> Out{Stance.Body, Stance.Wings};
		if (StandM > -Stance.Body.Min.Z + .1)
		{
			for (const FVector& Foot : Stance.Feet)
			{
				Out.Emplace(FVector(Foot.X - Stance.FootM, Foot.Y - Stance.FootM, -StandM), FVector(Foot.X + Stance.FootM, Foot.Y + Stance.FootM, Stance.Body.Min.Z + .1));
			}
		}
		return Out;
	}
}
