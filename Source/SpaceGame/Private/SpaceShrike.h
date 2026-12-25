#pragma once

#include "CoreMinimal.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "SpaceWyvernSecond.h"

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

	/** The Kestrel in layered armour (build_kestrel3.py) has a folder of her own with the same names in it; all of it or none. -PriorKestrel2 shows the square one. */
	inline bool ArmouredKestrel()
	{
		static const bool bThird = !FParse::Param(FCommandLine::Get(), TEXT("PriorKestrel2")) && FPackageName::DoesPackageExist(TEXT("/Game/Art/Ships/V7/Kestrel/Third/SM_kestrel_refit_hull_static"))
			&& FPackageName::DoesPackageExist(TEXT("/Game/Art/Ships/V7/Kestrel/Third/SM_kestrel_refit_glass"));
		return bThird;
	}

	/** The Shrike in fitted plates (build_shrike3.py), in the same way. (Her hull is imported last.) -PriorShrike2 shows the rebuilt one. */
	inline bool ArmouredShrike()
	{
		static const bool bThird = !FParse::Param(FCommandLine::Get(), TEXT("PriorShrike2")) && FPackageName::DoesPackageExist(TEXT("/Game/Art/Ships/V7/Shrike/Third/SM_shrike_refit_hull_static"))
			&& FPackageName::DoesPackageExist(TEXT("/Game/Art/Ships/V7/Shrike/Third/SM_shrike_refit_canopy_glass"));
		return bThird;
	}

	/** The first Shrike's legs only slide up and stood out of the top of her wings in flight: once they are up they are not drawn. -PriorShrikeLegs draws them.
	 *  The Kestrel's do the same, and one stood between the pilot's pedals. Her belly is closed over all four. */
	inline bool HidesLeg(const FString& ShipId, const FString& Category, const double Gear)
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorShrikeLegs"));
		return !bPrior && Gear < .02 && Category == TEXT("gear_strut") && ((ShipId.StartsWith(TEXT("shrike")) && !ArmouredShrike()) || (ShipId.StartsWith(TEXT("kestrel")) && ArmouredKestrel()));
	}

	/** The rebuilt mesh for a package of a first ship, or the package as it came. */
	inline FString Fresh(const FString& Package)
	{
		if (Package.StartsWith(TEXT("/Game/Art/Ships/V7/Wyvern/"))) { return wyvern2::Newer(Package); }
		for (const FRebuilt& Ship : Yard)
		{
			if (!Package.StartsWith(Ship.Root))
			{
				continue;
			}
			FString Name = FPackageName::GetShortName(Package);
			if (Package.Contains(TEXT("/Refit/")) || Package.Contains(TEXT("/Third/")) || !Name.RemoveFromStart(Ship.Old) || FParse::Param(FCommandLine::Get(), Ship.Prior))
			{
				return Package;
			}
			// The canopy is a frame now, with the glass as a layer of its own that the part loader finds by its name.
			if (Name == TEXT("canopy_glass"))
			{
				Name = TEXT("canopy");
			}
			if ((ArmouredKestrel() && FCString::Strstr(Ship.Root, TEXT("/Kestrel/"))) || (ArmouredShrike() && FCString::Strstr(Ship.Root, TEXT("/Shrike/"))))
			{
				const FString Third = FString(Ship.Root) + TEXT("Third/") + Ship.New + Name;
				if (FPackageName::DoesPackageExist(Third)) { return Third; }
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
	// With their new insides (fighter3_nest.py) the glass is a fifth larger; the numbers of GLASS in shrike_cockpit.py before ScreenScale (cm).
	constexpr double LargeWideCm = 41.28, LargeHighCm = 26.72, LargeOutCm = 3.65, LargeDownCm = 1.59;

	/** Whether this hull has the new insides: frame, glass, chair and grips belong together, so it goes by a paint that came in with them. */
	inline bool LargeGlass(const FString& HullPackage)
	{
		static const bool bShrike = FPackageName::DoesPackageExist(TEXT("/Game/Art/Ships/V7/Shrike/Third/MI_Sh3_Trim"));
		static const bool bKestrel = FPackageName::DoesPackageExist(TEXT("/Game/Art/Ships/V7/Kestrel/Third/MI_Ks3_Trim"));
		return (bShrike && HullPackage.StartsWith(TEXT("/Game/Art/Ships/V7/Shrike/Third/"))) || (bKestrel && HullPackage.StartsWith(TEXT("/Game/Art/Ships/V7/Kestrel/Third/")));
	}

	/** Where the second person of a two-seater looks from (cm): their displays are live as well. The same place as in kestrel_square_report.py. */
	inline bool SecondEye(const FString& HullPackage, FVector& EyeCm)
	{
		if (!(HullPackage.StartsWith(TEXT("/Game/Art/Ships/V7/Kestrel/Refit/")) || HullPackage.StartsWith(TEXT("/Game/Art/Ships/V7/Kestrel/Third/"))) || FParse::Param(FCommandLine::Get(), TEXT("PriorRearDisplays"))) { return false; }
		EyeCm = FVector(722., -380., 176.);
		return true;
	}

	inline FTransform Screen(const FTransform& Usual, const FVector& EyeCm)
	{
		const FVector From = EyeCm + ScreensFrom;
		return FTransform(Usual.GetRotation(), EyeCm + ScreensTo + (Usual.GetLocation() - From) * ScreenScale, FVector(ScreenScale));
	}
}
