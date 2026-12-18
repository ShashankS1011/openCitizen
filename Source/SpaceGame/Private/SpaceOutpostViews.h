#pragma once

#include "CoreMinimal.h"
#include "Engine/World.h"
#include "PlanetActor.h"
#include "SpaceSite.h"
#include "SpaceSystem.h"

// Static, editorial cameras for -AutoQASuite=outpost_views. All coordinates
// are metres in the place report, including +Y on a reflected modular kit.
// Use the same ToWorld transform as the actual buildings and walking routes.
namespace SpaceOutpostViews
{
	struct FLens
	{
		FVector AnchorM; // camera for the approach, feet for the street
		FVector SubjectM;
		float HorizontalDegrees;
	};

	struct FLocation
	{
		const TCHAR* Asset;
		int32 PlanetId;
		FLens Approach;
		FLens Street;
	};

	inline constexpr int32 FirstId = 352;
	inline const FLocation Locations[] = {
		// Cross the two landing aprons toward the valley, then follow the
		// open side of the bazaar toward the brass sculpture and pavilion.
		{TEXT("arden_town_valehaven"), FSpaceSystem::Home,
			{{-195, 104, 70}, {7, -14, 11}, 67.f},
			{{-9.5, 11, 0}, {1, 53, 5.5}, 68.f}},
		// Across the caldera and bridges. Leave room for the entire command
		// crown over its forecourt, with banners and fins on either side.
		{TEXT("cinder_obsidian_v1"), FSpaceSystem::Cinder,
			{{-345, -790, 271}, {-45, 82, 44}, 72.f},
			{{-30, 273, 34}, {14, 350, 57}, 78.f}},
		// East shoulder of the fjord, then look along the curved thermal
		// arcade. The illuminated canopies lead to the research quarter.
		{TEXT("vesper_frostveil_v1"), FSpaceSystem::Vesper,
			{{521, -675, 244}, {26, 120, 49}, 71.f},
			{{-17, 80, 18}, {21, 95, 22}, 72.f}},
		// Frosthold's long industrial spine and the reverse walk to the pad.
		{TEXT("world_frosthold"), FSpaceSystem::Hale,
			{{-67, -151, 56}, {38, 0, 10}, 65.f},
			{{61, -2.8, .06}, {25, 3.1, 3.55}, 66.f}},
		// Look back from above the tanks and across the wet square.
		{TEXT("world_tidewatch"), FSpaceSystem::Pelagos,
			{{131, 178, 80}, {71, 0, 25}, 69.f},
			{{19.6, 2.2, .06}, {44, -4.6, 3.1}, 72.f}},
		// The paired boarding tubes point to the buried drum on Pale.
		// Turn in from the airlock to see the dome, mast and tank farm.
		{TEXT("tycho"), FSpaceSystem::Moon,
			{{-234, 145, 82}, {0, -10, 10}, 63.f},
			{{-33, 64.5, .06}, {45, 46, 9.8}, 84.f}},
		// Follow the caravan route past the gate to the shaded cantina.
		{TEXT("kharis_loc_06"), FSpaceSystem::Kharis,
			{{107, -91, 42}, {15, -1, 8}, 64.f},
			{{-5.3, -12, .1}, {3, 17, 4.1}, 75.f}}
	};

	struct FFrame
	{
		FVector EyeCm;
		FVector AimCm;
		float Fov;
		double RiseM = 0.;
		double OffsetM = 0.;
		double SightM = 0.;
	};

	inline FFrame Frame(const FLocation& Location, bool bStreet, const ASpaceSite& Site, const APlanetActor& Body)
	{
		const FLens& Lens = bStreet ? Location.Street : Location.Approach;
		const FVector Anchor = Site.ToWorld(Lens.AnchorM);
		const FVector Up = Site.GetActorUpVector();
		FFrame View{Anchor, Site.ToWorld(Lens.SubjectM), Lens.HorizontalDegrees};
		if (!bStreet)
		{
			// Outside the graded area a crest can cut across the foreground.
			// Sample the host planet directly, before visible tiles stream in.
			for (int32 I = 0; I <= 8; ++I)
			{
				const double Along = I * .1;
				const double Gap = Body.HeightAboveGroundM(FMath::Lerp(Anchor, View.AimCm, Along));
				View.RiseM = FMath::Max(View.RiseM, 10. - Gap / (1. - Along));
			}
			View.EyeCm += Up * (100. * View.RiseM);
			View.SightM = FVector::Distance(View.AimCm, View.EyeCm) * .01;
			return View;
		}

		// Only move sideways if a rail, post or nearby wall spoils the
		// composition. Keep the authored subject fixed. Each check runs
		// once on setup, outside the measured or captured frames.
		const UWorld* World = Site.GetWorld();
		const FCollisionQueryParams Query(SCENE_QUERY_STAT(OutpostLens), true);
		const FVector Across = FVector::CrossProduct(Up, View.AimCm - Anchor).GetSafeNormal();
		double Best = -DBL_MAX;
		for (double Offset : {0., 1.25, -1.25, 2.5, -2.5})
		{
			const FVector Feet = Anchor + Across * (100. * Offset);
			double Rise = FMath::Max(0., -Body.HeightAboveGroundM(Feet));
			FHitResult Hit;
			if (World->LineTraceSingleByChannel(Hit, Feet + Up * 90., Feet - Up * 80., ECC_Visibility, Query)
				&& FVector::DotProduct(Hit.ImpactNormal, Up) > .8)
			{
				Rise = FMath::Max(Rise, FVector::DotProduct(Hit.ImpactPoint - Feet, Up) * .01);
			}
			const FVector Eye = Feet + Up * ((1.66 + Rise) * 100.);
			const FVector Forward = (View.AimCm - Eye).GetSafeNormal();
			const FVector Right = FVector::CrossProduct(Up, Forward).GetSafeNormal();
			double Sight = 0.;
			double Score = -FMath::Abs(Offset);
			for (double Pan : {0., -.31, .31, -.62, .62})
			{
				const FVector Tip = Eye + (Forward + Right * Pan).GetSafeNormal() * 3000.;
				const double Clear = World->LineTraceSingleByChannel(Hit, Eye, Tip, ECC_Visibility, Query)
					? Hit.Distance * .01 : 30.;
				if (Pan == 0.) { Sight = Clear; }
				Score += FMath::Min(Clear, 12.) * (Pan == 0. ? 3. : 1.);
				if (Clear < 2.5) { Score -= 30.; }
			}
			if (Score > Best)
			{
				Best = Score;
				View.EyeCm = Eye;
				View.RiseM = Rise;
				View.OffsetM = Offset;
				View.SightM = Sight;
			}
			if (Offset == 0. && Sight >= 12. && Score >= 62.) { break; }
		}
		return View;
	}
}
