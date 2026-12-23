#pragma once

#include "CoreMinimal.h"
#include "EngineUtils.h"
#include "SpaceBattle.h"
#include "SpaceShip.h"
#include "SpaceWarship.h"

/** How much of the view the ships in it take, for the eye of somebody in a cabin: a sunlit hull close by is far brighter than the cabin. */
namespace SpaceShipMeter
{
	/** 0: none worth looking at. 1: one fills a good part of the window. Own is the ship the eye sits in. */
	inline double InView(const UWorld* World, const FVector& Eye, const FVector& Forward, const AActor* Own)
	{
		double Most = 0.;
		const auto Look = [&](const AActor* Ship)
		{
			if (!Ship || Ship == Own || Ship->IsHidden()) { return; }
			const FVector To = Ship->GetActorLocation() - Eye;
			const double Far = To.Size();
			if (Far < 100. || Far > 1.2e6) { return; }      // (12 km: a frigate is a speck there)
			FVector Middle, Half;
			Ship->GetActorBounds(true, Middle, Half);
			const double Wide = FMath::Min(Half.GetMax(), 40000.) / Far;      // half the angle, about
			const double Off = FMath::Acos(FMath::Clamp(To.Dot(Forward) / Far, -1., 1.)) - Wide;
			Most = FMath::Max(Most, FMath::SmoothStep(.02, .12, Wide) * (1. - FMath::SmoothStep(.55, .95, Off)));
		};
		for (TActorIterator<ASpaceWarship> It(World); It; ++It) { Look(*It); }
		for (TActorIterator<ASpaceRaider> It(World); It; ++It) { Look(*It); }
		for (TActorIterator<ASpaceShip> It(World); It; ++It) { Look(*It); }
		return Most;
	}
}
