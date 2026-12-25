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
 * The third (build_wyvern3.py) puts layered armour, new gear, ramp and turret round the same rooms and glass; -PriorWyvern2 leaves it out.
 */
namespace wyvern2
{
	inline constexpr const TCHAR* Root = TEXT("/Game/Art/Ships/V7/Wyvern/Second/SM_wyvern2_");
	inline constexpr const TCHAR* Third = TEXT("/Game/Art/Ships/V7/Wyvern/Third/SM_wyvern3_");
	inline constexpr const TCHAR* First = TEXT("/Game/Art/Ships/V7/Wyvern/Refit/SM_wyvern_v7_refit_");

	inline bool Chosen()
	{
		static const bool bNew = !FParse::Param(FCommandLine::Get(), TEXT("PriorWyvern")) && !FParse::Param(FCommandLine::Get(), TEXT("NoWyvernRefit"))
			&& FPackageName::DoesPackageExist(FString(Root) + TEXT("hull_static")) && FPackageName::DoesPackageExist(FString(Root) + TEXT("glass"));
		return bNew;
	}

	/** Whether she wears the armour of the third ship. All of it or none: gear and turret are cut to her hull. */
	inline bool Armoured()
	{
		static const bool bThird = Chosen() && !FParse::Param(FCommandLine::Get(), TEXT("PriorWyvern2"))
			&& FPackageName::DoesPackageExist(FString(Third) + TEXT("hull_static")) && FPackageName::DoesPackageExist(FString(Third) + TEXT("ramp_main"))
			&& FPackageName::DoesPackageExist(FString(Third) + TEXT("landing_yoke"));
		return bThird;
	}

	/** For a part or turret that the ship's report names: its armoured version, or the package as it came. */
	inline FString Newer(const FString& Package)
	{
		if (!Package.StartsWith(TEXT("/Game/Art/Ships/V7/Wyvern/")) || !Armoured()) { return Package; }
		FString Name = FPackageName::GetShortName(Package);
		if (!Name.RemoveFromStart(TEXT("SM_wyvern_v7_"))) { return Package; }
		if (Name.StartsWith(TEXT("ramp_piston_"))) { Name = TEXT("ramp_strut"); }
		Name.ReplaceInline(TEXT("turret_dorsal_remote_"), TEXT("turret_"));
		static const TCHAR* const Made[] = {TEXT("ramp_main"), TEXT("ramp_strut"), TEXT("turret_base"), TEXT("turret_guns")};
		for (const TCHAR* Part : Made)
		{
			// (The old turret has a lens as a layer of glass; under this name there is none, so it stays away.)
			if (Name == Part || Name == FString(Part) + TEXT("_glass")) { return FString(Third) + Name; }
		}
		return Package;
	}

	/** The package of a part by its short name: the new one where there is one. */
	inline FString Package(const TCHAR* Part)
	{
		if (Armoured() && FPackageName::DoesPackageExist(FString(Third) + Part)) { return FString(Third) + Part; }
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
		UMaterialInterface* Dark = LoadObject<UMaterialInterface>(nullptr, Armoured() ? TEXT("/Game/Art/Ships/V7/Wyvern/Third/MI_Wy3_Graphite.MI_Wy3_Graphite") : TEXT("/Game/Art/Ships/V7/Wyvern/Second/MI_Wy2_Graphite.MI_Wy2_Graphite"));
		for (int32 Slot = 0; Dark && Slot < Part->GetNumMaterials(); ++Slot)
		{
			const UMaterialInterface* Was = Part->GetMaterial(Slot);
			if (Was && Was->GetFName() == TEXT("MI_Wyv_Wave")) { Part->SetMaterial(Slot, Dark); }
		}
	}

	inline const FLinearColor WarmWhite(1.f, .87f, .70f);

	/** One lamp without its paint is one dark lamp, not a reason to take down the instrument it belongs to: said by name, and on. */
	inline void Bound(const bool bFound, const TCHAR* Piece, const TCHAR* Lamp, const TCHAR* Paint)
	{
		if (!bFound) { UE_LOG(LogTemp, Warning, TEXT("[Wyvern] %s: its lamp '%s' has no paint %s and stays dark"), Piece, Lamp, Paint); }
	}

	// The armoured ship's plain rooms (wyvern3_hold.py) have been imported. Until then nothing inside changes; -PriorInside keeps the old colours and lamps.
	inline bool Calm()
	{
		static const bool bCalm = !FParse::Param(FCommandLine::Get(), TEXT("PriorInside"))
			&& FPackageName::DoesPackageExist(TEXT("/Game/Art/Ships/V7/Wyvern/Third/MI_Wy3_CalmGraphite"));
		return bCalm && Armoured();
	}

	/** Her dash with the larger displays came in with the same import: frame and glass belong together, so this has no switch of its own. */
	inline bool LargeGlass()
	{
		static const bool bThere = FPackageName::DoesPackageExist(TEXT("/Game/Art/Ships/V7/Wyvern/Third/MI_Wy3_CalmGraphite"));
		return bThere && Armoured();
	}

	/**
	 * What the first ship left standing in the armoured one's rooms (racks, cases, desk, chair, instruments) takes the greys of her dash:
	 * no teal, copper or orange inside. Lamps and screens keep theirs. These meshes know nothing of wear, so their paints ask for none
	 * (import_wyvern3.py, "Calm").
	 */
	inline void Inside(UMeshComponent* Part)
	{
		if (!Part || !Calm()) { return; }
		static const TMap<FString, FString> Tones = {{TEXT("Wave"), TEXT("Slate")}, {TEXT("Keel"), TEXT("Slate")}, {TEXT("Slate"), TEXT("Dusk")}, {TEXT("Graphite"), TEXT("Slate")}, {TEXT("Gunblue"), TEXT("Graphite")},
			{TEXT("Ceramic"), TEXT("Dusk")}, {TEXT("Seal"), TEXT("Graphite")}, {TEXT("Carbon"), TEXT("Slate")}, {TEXT("Bronze"), TEXT("Fastener")}, {TEXT("Burnish"), TEXT("Fastener")}, {TEXT("Copper"), TEXT("Gun")}, {TEXT("Cinnabar"), TEXT("Guard")}};
		static const TMap<FString, FString> Cloth = {{TEXT("Clay"), TEXT("Wool")}, {TEXT("Oilskin"), TEXT("Fold")}, {TEXT("Flax"), TEXT("Linen")}, {TEXT("Canvas"), TEXT("Sheet")}};
		for (int32 Slot = 0; Slot < Part->GetNumMaterials(); ++Slot)
		{
			const UMaterialInterface* Was = Part->GetMaterial(Slot);
			if (!Was) { continue; }
			FString Name = Was->GetName(), Path;
			if (Name == TEXT("M_WyvernSaddle")) { Path = TEXT("/Game/Art/Ships/V7/Wyvern/Third/MI_Wy3_Leather"); }
			else
			{
				if (!Name.RemoveFromStart(TEXT("MI_Wyv_"))) { continue; }
				if (!Name.RemoveFromStart(TEXT("Hab"))) { Name.RemoveFromStart(TEXT("Worn_")); }
				if (const FString* Tone = Tones.Find(Name)) { Path = TEXT("/Game/Art/Ships/V7/Wyvern/Third/MI_Wy3_Calm") + *Tone; }
				else if (const FString* Weave = Cloth.Find(Name)) { Path = TEXT("/Game/Art/Ships/V7/Wyvern/Third/MI_Wy3_Calm") + *Weave; }
				else { continue; }
			}
			if (!FPackageName::DoesPackageExist(Path)) { continue; }
			if (UMaterialInterface* New = LoadObject<UMaterialInterface>(nullptr, *(Path + TEXT(".") + FPackageName::GetShortName(Path)))) { Part->SetMaterial(Slot, New); }
		}
	}

	// The line the airbrakes turn on (build_wyvern2.py writes it to report.json; Y mirrored for the other side).
	inline const FVector HingeCm(-440.1, 516.9, 166.2);
	inline const FVector HingeAxis(-.4058, .9027, -.1428);
}
