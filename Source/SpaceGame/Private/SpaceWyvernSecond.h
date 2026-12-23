#pragma once

#include "CoreMinimal.h"
#include "Components/MeshComponent.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"

/**
 * The second Wyvern (Tools/blender/ships_v7/build_wyvern2.py): a new outside around the first one's rooms, ramp, gear and bays.
 * Its meshes stand beside the first ones; what has not been made anew still comes from the refit. -PriorWyvern shows the first ship.
 */
namespace wyvern2
{
	inline constexpr const TCHAR* Root = TEXT("/Game/Art/Ships/V7/Wyvern/Second/SM_wyvern2_");
	inline constexpr const TCHAR* First = TEXT("/Game/Art/Ships/V7/Wyvern/Refit/SM_wyvern_v7_refit_");

	inline bool Chosen()
	{
		static const bool bNew = !FParse::Param(FCommandLine::Get(), TEXT("PriorWyvern")) && !FParse::Param(FCommandLine::Get(), TEXT("NoWyvernRefit"))
			&& FPackageName::DoesPackageExist(FString(Root) + TEXT("hull_static")) && FPackageName::DoesPackageExist(FString(Root) + TEXT("glass"));
		return bNew;
	}

	/** The package of a part by its short name: the new one where there is one. */
	inline FString Package(const TCHAR* Part)
	{
		const FString Better = FString(Root) + Part;
		return Chosen() && FPackageName::DoesPackageExist(Better) ? Better : FString(First) + Part;
	}

	/** The canopy glass that belongs to a hull's glass package. */
	inline FString Glass(const FString& Usual)
	{
		return Chosen() && Usual == TEXT("/Game/Art/Ships/V7/Wyvern/SM_wyvern_v7_glass") ? FString(Root) + TEXT("glass") : Usual;
	}

	/** Parts kept from the first ship wear its teal on their outside; beside the new hull they take her dark paint. */
	inline void Repaint(UMeshComponent* Part)
	{
		if (!Part || !Chosen()) { return; }
		UMaterialInterface* Dark = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Art/Ships/V7/Wyvern/Second/MI_Wy2_Graphite.MI_Wy2_Graphite"));
		for (int32 Slot = 0; Dark && Slot < Part->GetNumMaterials(); ++Slot)
		{
			const UMaterialInterface* Was = Part->GetMaterial(Slot);
			if (Was && Was->GetFName() == TEXT("MI_Wyv_Wave")) { Part->SetMaterial(Slot, Dark); }
		}
	}

	// The line the airbrakes turn on (build_wyvern2.py writes it to report.json; Y mirrored for the other side).
	inline const FVector HingeCm(-440.1, 516.9, 166.2);
	inline const FVector HingeAxis(-.4058, .9027, -.1428);
}
