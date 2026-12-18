#pragma once

#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceOutpostViews.h"

namespace SpaceFrontierSurvey
{
	using SpaceOutpostViews::FLocation;
	using SpaceOutpostViews::FFrame;

	inline constexpr int32 First = 430;
	inline const FLocation Locations[] = {
		// The lift against open sky, then the exposed street return and pressure cart.
		{TEXT("world_frosthold"), FSpaceSystem::Hale,
			{{178, 55, 31}, {111, 0, 10}, 72.f},
			{{40.4, 2.3, .06}, {57.2, -2.2, 3.78}, 76.f}},
		// Look over the rain square to both condensers. Leave sky around the monument.
		{TEXT("world_tidewatch"), FSpaceSystem::Pelagos,
			{{10, 48, 37}, {68, -6, 9}, 74.f},
			{{27, -2.27, .06}, {49, 3, 6.8}, 82.f}},
		// Look back across the reflector to the field, then through the real double lock.
		{TEXT("tycho"), FSpaceSystem::Moon,
			{{-98, 136, 63}, {0, 49, 4}, 77.f},
			{{-24, 60, .06}, {-21, 46, 2.8}, 66.f}}
	};

	inline bool IsShot(const int32 Id) { return Id >= First && Id < First + 6; }

	inline const FLocation& Location(const int32 Id)
	{
		return Locations[(Id - First) / 2];
	}

	inline FFrame Street(const FLocation& Place, const ASpaceSite& Site)
	{
		// Keep precisely the same lens with and without the layer. Report a blocked
		// sight line instead of nudging a camera to hide geometry in front of it.
		const FVector Eye = Site.ToWorld(Place.Street.AnchorM) + Site.GetActorUpVector() * 166.;
		FFrame View{Eye, Site.ToWorld(Place.Street.SubjectM), Place.Street.HorizontalDegrees};
		FHitResult Hit;
		const FVector End = Eye + (View.AimCm-Eye).GetSafeNormal()*3000.;
		const FCollisionQueryParams Query(SCENE_QUERY_STAT(FrontierLens), true);
		View.SightM = Site.GetWorld()->LineTraceSingleByChannel(Hit, Eye, End, ECC_Visibility, Query)
			? Hit.Distance * .01 : 30.;
		return View;
	}

	inline bool Verify(const ASpaceSite& Site, const int32 Id, FString& Note)
	{
		struct FInventory { int32 Groups; int32 Placements; int32 Solids; };
		constexpr FInventory Expected[] = {{25, 126, 80}, {24, 97, 65}, {19, 60, 37}};
		const auto& Demand = Expected[(Id-First)/2];
		const FName Mark(TEXT("FrontierWorksV1"));
		const bool bRequested = FParse::Param(FCommandLine::Get(), TEXT("FrontierWorks"));
		const bool bFitted = Site.ActorHasTag(Mark);
		TInlineComponentArray<UInstancedStaticMeshComponent*> Groups;
		Site.GetComponents(Groups);
		FInventory Live{};
		bool bIntact = Site.SiteName() == Location(Id).Asset;
		for (const auto* Group : Groups)
		{
			if (!Group || !Group->ComponentHasTag(Mark)) { continue; }
			bIntact &= Group->IsRegistered() && Group->IsVisible() && Group->GetStaticMesh()
				&& Group->GetStaticMesh()->GetPathName().StartsWith(TEXT("/Game/Art/Modular/FrontierWorks/SM_fw01_"));
			++Live.Groups;
			Live.Placements += Group->GetInstanceCount();
			if (Group->GetCollisionEnabled() != ECollisionEnabled::NoCollision)
			{ Live.Solids += Group->GetInstanceCount(); }
		}
		Note += FString::Printf(TEXT(" requested=%d fitted=%d groups=%d placements=%d solids=%d"),
			bRequested, bFitted, Live.Groups, Live.Placements, Live.Solids);
		return bIntact && bRequested == bFitted && (bFitted
			? Live.Groups == Demand.Groups && Live.Placements == Demand.Placements && Live.Solids == Demand.Solids
			: Live.Groups == 0);
	}
}
