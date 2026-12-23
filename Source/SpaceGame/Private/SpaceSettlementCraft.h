#pragma once

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "UObject/StrongObjectPtr.h"

// Several prop kits reused the two-metre aerospace panel for every kind
// of metal. Use the actual turned and sand-cast profiles on their small
// fittings. Shared mesh defaults, hulls and all moving craft stay intact.
struct FSpaceSettlementCraft
{
	using FLook=TStrongObjectPtr<UMaterialInterface>;
	TMap<FName,FLook> Alloys, Glazes;
	int32 Metals=0, Ceramics=0;

	static TSharedPtr<FSpaceSettlementCraft> For(const FString& Name)
	{
		if ((Name!=TEXT("meridian_next_v2") && Name!=TEXT("mos_karran_v2"))
			|| !FParse::Param(FCommandLine::Get(),TEXT("CraftFinishes"))) { return nullptr; }
		auto Set=MakeShared<FSpaceSettlementCraft>();
		auto Add=[](TMap<FName,FLook>& Table, const TCHAR* Old, const TCHAR* New)
		{
			const FString Package=FString(TEXT("/Game/Materials/PBR/SettlementCraft/MI_Craft_"))+New;
			if (!FPackageName::DoesPackageExist(Package)) { return; }
			const FString Asset=Package+TEXT(".")+FPackageName::GetShortName(Package);
			auto* Surface=LoadObject<UMaterialInterface>(nullptr,*Asset);
			if (Surface && Surface->GetMaterial())
			{
				Table.Add(FName(*(FString(TEXT("MI_PBR_"))+Old)),FLook(Surface));
			}
		};
		for (const TCHAR* Key : {TEXT("CopperBrass"),TEXT("AnodizedBronze"),TEXT("BrushedTitanium"),
			TEXT("ChromePolished"),TEXT("BrushedSteel"),TEXT("CastIronDark"),TEXT("ForgedGunmetal")})
		{
			Add(Set->Alloys,Key,Key);
		}
		Add(Set->Glazes,TEXT("GlazedCeramicWhite"),TEXT("GlazedCeramicWhite"));
		Add(Set->Glazes,TEXT("SCHull_AurelianChalk"),TEXT("AurelianSlip"));
		Add(Set->Glazes,TEXT("SCHull_PolarisBlue"),TEXT("DeepBlue"));
		Add(Set->Glazes,TEXT("TerracottaPot"),TEXT("BrickSlip"));
		if (Set->Alloys.Num()!=7 || Set->Glazes.Num()!=4)
		{
			UE_LOG(LogTemp, Warning, TEXT("[craft-finish] Incomplete set at %s. Keeping source materials"),*Name);
			return nullptr;
		}
		return Set;
	}

	void Fit(UStaticMeshComponent& Component)
	{
		const UStaticMesh* Mesh=Component.GetStaticMesh();
		if (!Mesh) { return; }
		const FString Package=Mesh->GetOutermost()->GetName();
		const bool bCase=Package.StartsWith(TEXT("/Game/Art/Modular/MeridianShops/SM_ms01_case_"));
		const bool bHall=Package.StartsWith(TEXT("/Game/Art/Modular/MeridianShops/SM_ms01_hall_"));
		const bool bType=Package.StartsWith(TEXT("/Game/Art/Modular/KharisType/"))
			|| Package.StartsWith(TEXT("/Game/Art/Modular/KharisQuiet/"));
		const bool bKarris=bType || Package.StartsWith(TEXT("/Game/Art/Modular/KharisStreet/"))
			|| Package.StartsWith(TEXT("/Game/Art/Modular/KharisFacades/"))
			|| Package.StartsWith(TEXT("/Game/Art/Modular/KharisCraft/"))
			|| Package.StartsWith(TEXT("/Game/Art/Modular/KharisSouk/"));
		if (!bCase && !bHall && !bKarris && !Package.StartsWith(TEXT("/Game/Art/Modular/MeridianReading/"))
			&& !Package.StartsWith(TEXT("/Game/Art/Modular/MeridianHomes/"))) { return; }
		for (int32 I=0; I<Component.GetNumMaterials(); ++I)
		{
			// Refinish new metal and ceramic only. The scales already
			// belonged to KharisCraft so keep their finish as well.
			if (bType && !Package.EndsWith(TEXT("SM_ky01_dates"))
				&& Mesh->GetStaticMaterials().IsValidIndex(I)
				&& Mesh->GetStaticMaterials()[I].MaterialSlotName.ToString().StartsWith(TEXT("Host_"))) { continue; }
			const UMaterialInterface* Current=Component.GetMaterial(I);
			if (!Current) { continue; }
			const FName Slot=Current->GetFName();
			if (const auto* Metal=Alloys.Find(Slot))
			{
				Component.SetMaterial(I,Metal->Get());
				++Metals;
			}
			else if (bCase || (bKarris && (Slot==TEXT("MI_PBR_TerracottaPot") || Slot==TEXT("MI_PBR_GlazedCeramicWhite"))))
			{
				if (const auto* Glaze=Glazes.Find(Slot))
				{
					Component.SetMaterial(I,Glaze->Get());
					++Ceramics;
				}
			}
		}
	}
};
