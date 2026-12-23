#pragma once

#include "CoreMinimal.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"

// Rebuilt ships: new skin, glass and cockpit around the first engines, bays, cabins and gear
// (Tools/blender/ships_v7/build_*_refit.py). Their meshes stand beside the first ones, so a part that has not
// been rebuilt, or -PriorShrike and the like, falls back to the mesh the report names.
namespace shrike
{
	struct FRebuilt
	{
		const TCHAR* Root;
		const TCHAR* Old;
		const TCHAR* New;
		const TCHAR* Prior;
	};
	inline constexpr FRebuilt Yard[] = {
		{TEXT("/Game/Art/Ships/V7/Shrike/"), TEXT("SM_shrike_v7_"), TEXT("SM_shrike_refit_"), TEXT("PriorShrike")},
		{TEXT("/Game/Art/Ships/V7/Kestrel/"), TEXT("SM_kestrel_v7_"), TEXT("SM_kestrel_refit_"), TEXT("PriorKestrel")},
		{TEXT("/Game/Art/Ships/V7/Nightjar/"), TEXT("SM_nightjar_v7_"), TEXT("SM_nightjar_refit_"), TEXT("PriorNightjar")},
		{TEXT("/Game/Art/Ships/V7/Halcyon/"), TEXT("SM_halcyon_v7_"), TEXT("SM_halcyon_refit_"), TEXT("PriorHalcyon")},
		{TEXT("/Game/Art/Ships/V7/Sovereign/"), TEXT("SM_sovereign_v7_"), TEXT("SM_sovereign_refit_"), TEXT("PriorSovereign")},
		{TEXT("/Game/Art/Ships/V7/Foundry/"), TEXT("SM_foundry_v7_"), TEXT("SM_foundry_refit_"), TEXT("PriorFoundry")},
		{TEXT("/Game/Art/Ships/V7/Bastion/"), TEXT("SM_bastion_v7_"), TEXT("SM_bastion_refit_"), TEXT("PriorBastion")},
	};

	/** The rebuilt mesh for a package of a first ship, or the package as it came. */
	inline FString Fresh(const FString& Package)
	{
		for (const FRebuilt& Ship : Yard)
		{
			if (!Package.StartsWith(Ship.Root))
			{
				continue;
			}
			FString Name = FPackageName::GetShortName(Package);
			if (Package.Contains(TEXT("/Refit/")) || !Name.RemoveFromStart(Ship.Old) || FParse::Param(FCommandLine::Get(), Ship.Prior))
			{
				return Package;
			}
			// The canopy is a frame now, with the glass as a layer of its own that the part loader finds by its name.
			if (Name == TEXT("canopy_glass"))
			{
				Name = TEXT("canopy");
			}
			const FString Better = FString(Ship.Root) + TEXT("Refit/") + Ship.New + Name;
			return FPackageName::DoesPackageExist(Better) ? Better : Package;
		}
		return Package;
	}

	/** Whether a hull, by package, is one of the rebuilt ones. */
	inline bool IsFresh(const FString& Package)
	{
		for (const FRebuilt& Ship : Yard)
		{
			if (FPackageName::GetShortName(Package).StartsWith(Ship.New))
			{
				return true;
			}
		}
		return false;
	}

	// Their two displays stand as a pair, smaller and a hand further off than in the other ships, under the
	// glare shield. shrike_cockpit.py builds the housings with the same numbers (from the pilot's eye, cm).
	constexpr double ScreenScale = .78;
	inline const FVector ScreensFrom(66., 0., -25.);
	inline const FVector ScreensTo(79., 0., -32.5);

	inline FTransform Screen(const FTransform& Usual, const FVector& EyeCm)
	{
		const FVector From = EyeCm + ScreensFrom;
		return FTransform(Usual.GetRotation(), EyeCm + ScreensTo + (Usual.GetLocation() - From) * ScreenScale, FVector(ScreenScale));
	}
}
