#include "SpaceSiteEnamels.h"

#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

bool FSpaceSiteEnamels::FPair::Load(const FString& Region)
{
	auto FindPlate = [&Region](const TCHAR* Layout)
	{
		const FString Key = FString::Printf(TEXT("MI_Enamel_%s_%s"), *Region, Layout);
		const FString Path = FString::Printf(TEXT("/Game/Materials/PBR/Enamels/%s.%s"), *Key, *Key);
		return LoadObject<UMaterialInterface>(nullptr, *Path);
	};
	Field.Reset(FindPlate(TEXT("Field")));
	Urban.Reset(FindPlate(TEXT("Urban")));
	return Field.IsValid() && Urban.IsValid();
}

TSharedPtr<FSpaceSiteEnamels> FSpaceSiteEnamels::Select(const FString& Name, const TSharedPtr<FJsonObject>& Report)
{
	static const bool bEnabled = FParse::Param(FCommandLine::Get(), TEXT("SiteEnamels"));
	if (!bEnabled || !Report.IsValid()) { return nullptr; }
	bool bOrbit = false;
	FString Kind;
	Report->TryGetBoolField(TEXT("in_orbit"), bOrbit);
	Report->TryGetStringField(TEXT("kind"), Kind);
	if (bOrbit || Kind == TEXT("station") || Name == TEXT("station") || Name == TEXT("anchorage")
		|| Name.StartsWith(TEXT("orbit_")) || Name.StartsWith(TEXT("v6_mega_"))) { return nullptr; }

	const bool bMeridian = Name.StartsWith(TEXT("meridian_"));
	const bool bKarris = Name.StartsWith(TEXT("mos_karran_"));
	const bool bOutpost = Name.Contains(TEXT("_loc_")) || Name.Contains(TEXT("_town_")) || Kind == TEXT("outpost");
	if (!bMeridian && !bKarris && !bOutpost) { return nullptr; }

	auto Set = MakeShared<FSpaceSiteEnamels>();
	if (bMeridian) { Set->Collection = TEXT("Port"); }
	else if (bKarris) { Set->Collection = TEXT("Dune"); }
	if (!Set->Service.Load(TEXT("Service")) || (!Set->Collection.IsEmpty() && !Set->Local.Load(Set->Collection)))
	{
		UE_LOG(LogTemp, Warning, TEXT("[site-enamel] Incomplete collection for %s. Retaining original plates."), *Name);
		return nullptr;
	}
	return Set;
}

namespace
{
	bool IsPlantOrEquipment(const UStaticMesh& Mesh)
	{
		const FString Name = Mesh.GetName().ToLower();
		// Keep handling marks on freight, field plant and service points.
		static const TCHAR* const Tokens[] = {
			TEXT("sm_rf3_"), TEXT("sm_cg1_"), TEXT("sm_mkh_"), TEXT("sm_indc_"),
			TEXT("_steam_"), TEXT("_grate_"), TEXT("_condenser_"), TEXT("_scrubber_"),
			TEXT("_breaker_"), TEXT("_dumpster_"), TEXT("_container_"), TEXT("_cargo_"),
			TEXT("_crate_"), TEXT("_warehouse_"), TEXT("_repair_"), TEXT("_garage_"),
			TEXT("_emergency_"), TEXT("_cistern_"), TEXT("_locker_"), TEXT("_starport_pad_"),
			TEXT("_power_"), TEXT("_hydraulic_"), TEXT("_gantry_"), TEXT("_cryo_")
		};
		for (const TCHAR* Token : Tokens)
		{
			if (Name.Contains(Token, ESearchCase::CaseSensitive)) { return true; }
		}
		return false;
	}
}

void FSpaceSiteEnamels::Fit(UStaticMeshComponent& Part)
{
	const UStaticMesh* Mesh = Part.GetStaticMesh();
	if (!Mesh) { return; }
	static const FName FieldName(TEXT("MI_PBR_SignagePlate"));
	static const FName UrbanName(TEXT("MI_PBR_UrbanSignagePlate"));
	const FPair* Pair = nullptr;
	const int32 Count = Part.GetNumMaterials();
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const UMaterialInterface* Current = Part.GetMaterial(Index);
		if (!Current) { continue; }
		const FName Slot = Current->GetFName();
		const bool bUrban = Slot == UrbanName;
		if (!bUrban && Slot != FieldName) { continue; }
		if (!Pair) { Pair = Collection.IsEmpty() || IsPlantOrEquipment(*Mesh) ? &Service : &Local; }
		// Override only this component, before registration. The same asset
		// may be in use simultaneously at an orbital site and both cities.
		Part.SetMaterial(Index, bUrban ? Pair->Urban.Get() : Pair->Field.Get());
		if (Pair == &Service) { ++ServiceCount; }
		else { ++LocalCount; }
	}
}

void FSpaceSiteEnamels::Describe(const FString& Name) const
{
	if (ServiceCount || LocalCount || !Collection.IsEmpty())
	{
		UE_LOG(LogTemp, Display, TEXT("[site-enamel] %s local=%d service=%d component slots"),
			*Name, LocalCount, ServiceCount);
	}
}
