#include "SpaceKharisSouk.h"

#include "Components/PointLightComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"
#include "SpaceSite.h"

namespace SpaceSoukPlan
{
	using SpacePlaceLayer::FDoc;
	using SpacePlaceLayer::FRows;
	constexpr int32 ModuleCount = 20;
	constexpr int32 PanelCount = 5;
	constexpr const TCHAR* Exchange = TEXT("medina_souk_exchange");
	constexpr const TCHAR* Ice = TEXT("medina_souk_ice");

	// This job replaces structural masonry. Reject a stale interior roster
	// or missing collision companion before exposing any of the five holes.
	static bool Read(const FString& Name, const FDoc& Report, FDoc& Plan)
	{
		const FString Manifest = FSpaceCityInteriorManifest::ResolveSidecarPath(Name);
		if (!Manifest.EndsWith(TEXT("mos_karran_medina_v1_interior_manifest_v2.json"))) { return false; }
		const FString Path = FPaths::GetPath(Manifest) / TEXT("mos_karran_souk_v1.json");
		FString Text, Schema, Site, Expected;
		int32 Seed = 0, Version = 0;
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToString(Text, *Path)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan) || !Plan
			|| !Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("mos_karran_souk_v1")
			|| !Plan->TryGetStringField(TEXT("site"), Site) || Site != Name
			|| !Report->TryGetNumberField(TEXT("seed"), Seed)
			|| !Plan->TryGetNumberField(TEXT("base_seed"), Version) || Seed != Version
			|| !Plan->TryGetStringField(TEXT("interiors_sha1"), Expected)
			|| !FFileHelper::LoadFileToArray(Bytes, *Manifest)) { return false; }
		FSHAHash Actual;
		FSHA1::HashBuffer(Bytes.GetData(), Bytes.Num(), Actual.Hash);
		if (!Actual.ToString().Equals(Expected, ESearchCase::IgnoreCase)) { return false; }
		for (const TCHAR* Key : {TEXT("instances"), TEXT("blocks"), TEXT("block_part_ids"), TEXT("required")})
		{
			const FRows* Values = nullptr;
			if (!Plan->TryGetArrayField(Key, Values) || Values->Num() != ModuleCount) { return false; }
		}
		for (const TCHAR* Key : {TEXT("walk_paths"), TEXT("npc_spots"), TEXT("lights"), TEXT("full_shells")})
		{
			if (!Plan->HasTypedField<EJson::Array>(Key)) { return false; }
		}
		if (!Report->HasTypedField<EJson::Array>(TEXT("walk_paths")) ||
			!Plan->GetArrayField(TEXT("npc_spots")).IsEmpty() || !Plan->GetArrayField(TEXT("lights")).IsEmpty()
			|| !SpacePlaceLayer::CheckPeople(Plan, Report, TEXT("souk_"))) { return false; }
		TSet<FString> Unique;
		for (int32 I = 0; I < ModuleCount; ++I)
		{
			FString Id, PathName, Package;
			if (!Plan->GetArrayField(TEXT("block_part_ids"))[I]->TryGetString(Id)
				|| !Plan->GetArrayField(TEXT("required"))[I]->TryGetString(Package)
				|| !Plan->GetArrayField(TEXT("blocks"))[I]->TryGetString(PathName)
				|| Unique.Contains(Id) || !Id.StartsWith(TEXT("ks01_"))
				|| Package != TEXT("/Game/Art/Modular/KharisSouk/SM_") + Id
				|| PathName != Package + TEXT(".SM_") + Id
				|| !FPackageName::DoesPackageExist(Package + TEXT("_c"))) { return false; }
			Unique.Add(Id);
		}
		return true;
	}

	static bool Splice(const FDoc& Plan, const FRows& Parts, const FRows& More, FRows& Rows)
	{
		const FRows *Cuts = nullptr, *Supports = nullptr;
		if (!Plan->TryGetArrayField(TEXT("cuts"), Cuts) || Cuts->Num() != PanelCount
			|| !Plan->TryGetArrayField(TEXT("supports"), Supports) || Supports->Num() != 6
			|| More.Num() != ModuleCount) { return false; }
		const int32 Seats[] = {2169, 23636, 2164, 23640, 2175, 2161, 23634, 2173, 2177, 23650, 56289};
		const TCHAR* Panels[] = {TEXT("ks01_exchange"), TEXT("ks01_ice"), TEXT("ks01_link"),
			TEXT("ks01_return"), TEXT("ks01_sky")};
		int32 I = 0;
		for (const FRows* Group : {Cuts, Supports})
		{
			for (const auto& V : *Group)
			{
				const FDoc* Edit = nullptr;
				const FRows *Before = nullptr, *Actual = nullptr;
				int32 Index, Part;
				FString Id;
				if (!V->TryGetObject(Edit) || !(*Edit)->TryGetNumberField(TEXT("index"), Index)
					|| Index != Seats[I] || !Rows.IsValidIndex(Index) || !Rows[Index]->TryGetArray(Actual)
					|| !(*Edit)->TryGetArrayField(TEXT("original"), Before)
					|| (Actual->Num() != 6 && Actual->Num() != 9)
					|| !SpacePlaceLayer::Numbers(Before, Actual->Num())
					|| !(*Actual)[0]->TryGetNumber(Part) || !Parts.IsValidIndex(Part)
					|| !(*Edit)->TryGetStringField(TEXT("old_id"), Id) || Parts[Part]->AsString() != Id) { return false; }
				for (int32 J = 0; J < Actual->Num(); ++J)
				{
					double Value;
					if (!(*Actual)[J]->TryGetNumber(Value) ||
						FMath::Abs(Value - (*Before)[J]->AsNumber()) > .002) { return false; }
				}
				if (Group == Cuts)
				{
					int32 Entry, Target;
					const FRows* Next = nullptr;
					if (Id != TEXT("fs_wall_adobe_4m") || !(*Edit)->TryGetNumberField(TEXT("entry"), Entry)
						|| Entry != I || !More[Entry]->TryGetArray(Next) || !SpacePlaceLayer::Numbers(Next, 6)
						|| !(*Next)[0]->TryGetNumber(Target) || !Parts.IsValidIndex(Target)
						|| Parts[Target]->AsString() != Panels[I]) { return false; }
					for (int32 J = 2; J <= 5; ++J)
					{
						if (FMath::Abs((*Next)[J]->AsNumber() - (*Actual)[J]->AsNumber()) > .018) { return false; }
					}
					Rows[Index] = More[Entry];
				}
				++I;
			}
		}
		for (int32 J = PanelCount; J < More.Num(); ++J) { Rows.Add(More[J]); }
		return true;
	}
}

TSharedPtr<FSpaceKharisSouk> FSpaceKharisSouk::Apply(const FString& Name, const TSharedPtr<FJsonObject>& Report)
{
	if (Name != TEXT("mos_karran_v2") || !FParse::Param(FCommandLine::Get(), TEXT("KharisSouk"))) { return {}; }
	using namespace SpaceSoukPlan;
	FDoc Plan;
	FRows Blocks, Parts, More;
	FSpaceCityInteriorManifest Extra;
	FString Problem;
	if (!Read(Name, Report, Plan) || !Extra.LoadFromJsonObject(Plan, &Problem) || Extra.Buildings.Num() != 2
		|| !SpacePlaceLayer::Resolve(Report, Plan, ModuleCount, Blocks, Parts, More))
	{
		UE_LOG(LogTemp, Display, TEXT("[souk] Incomplete kit or stale rooms. Leaving the old houses in place. %s"), *Problem);
		return {};
	}
	int32 Mask = 0;
	for (const auto& Unit : Extra.Buildings)
	{
		const bool bFirst = Unit.BuildingId == SpaceSoukPlan::Exchange;
		const FVector Anchor = bFirst ? FVector(-209.902,-1.493,8.36) : FVector(-212.20605,-10.40879,7.83);
		if (!Fitted(Unit) || !Unit.LocalOriginM.Equals(Anchor, .002) || !Unit.bFullShell
			|| Unit.Rooms.Num() != (bFirst ? 4 : 3) || Unit.Props.Num() != (bFirst ? 6 : 5)) { return {}; }
		Mask |= bFirst ? 1 : 2;
	}
	FRows Rows = Report->GetArrayField(TEXT("instances"));
	if (Mask != 3 || !Splice(Plan, Parts, More, Rows))
	{
		UE_LOG(LogTemp, Display, TEXT("[souk] Host masonry or roof changed. Leaving the old houses in place."));
		return {};
	}
	auto House = MakeShared<FSpaceKharisSouk>();
	House->Rooms = MoveTemp(Extra.Buildings);
	Report->SetArrayField(TEXT("instances"), MoveTemp(Rows));
	Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
	Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Parts));
	SpacePlaceLayer::Append(Report, TEXT("walk_paths"), Plan->GetArrayField(TEXT("walk_paths")));
	SpacePlaceLayer::MergeMarkers(Report, Plan);
	UE_LOG(LogTemp, Display, TEXT("[souk] Fitted %d modules, %d new openings, %d links, 2 existing houses"),
		More.Num(), PanelCount, Plan->GetArrayField(TEXT("walk_paths")).Num());
	return House;
}

bool FSpaceKharisSouk::Fitted(const FSpaceCityBuildingInterior& Unit)
{
	return (Unit.BuildingId == SpaceSoukPlan::Exchange && Unit.ShellPartId == TEXT("ks01_exchange")) ||
		(Unit.BuildingId == SpaceSoukPlan::Ice && Unit.ShellPartId == TEXT("ks01_ice"));
}

void FSpaceKharisSouk::Furnish(FSpaceCityInteriorManifest& City) const
{
	if (City.CityId != TEXT("mos_karran_medina_v1")) { return; }
	for (const auto& Unit : Rooms)
	{
		if (City.FindBuildingById(Unit.BuildingId)) { return; }
	}
	// Keep every original building index and smart-object owner.
	City.Buildings.Append(Rooms);
	City.TotalShells += Rooms.Num();
	City.FullShellCount += Rooms.Num();
	City.TotalUnits = City.Buildings.Num();
	for (const auto& Room : Rooms) { City.TotalFurnitureProps += Room.Props.Num(); }
	City.BuildSpatialGrid();
	UE_LOG(LogTemp, Display, TEXT("[souk] Added seven spaces with 11 streamed fixtures, %d buildings now"), City.TotalUnits);
}

void FSpaceKharisSouk::Stream(ASpaceSite& Site, const FSpaceCityBuildingInterior& Unit, double Scale,
	TArray<TWeakObjectPtr<USceneComponent>>& Spawned)
{
	// These are close task lights. Only one broad practical per building
	// casts shadows. Put each source below the opaque shade, never inside it.
	auto Light = [&](const FVector& P, FLinearColor Tint, float Lm, float RadiusM, bool bCast)
	{
		auto* Bulb = NewObject<UPointLightComponent>(&Site);
		Bulb->SetupAttachment(Site.GetRootComponent());
		Bulb->SetMobility(EComponentMobility::Movable);
		Bulb->SetRelativeLocation(ASpaceSite::SiteLocalCm(Unit.BuildingLocalToSiteM(P), true));
		Bulb->SetIntensityUnits(ELightUnits::Lumens);
		Bulb->SetIntensity(static_cast<float>(Scale * Lm));
		Bulb->SetLightColor(Tint);
		Bulb->SetAttenuationRadius(RadiusM*100.f);
		Bulb->SetSourceRadius(19.f);
		Bulb->SetCastShadows(bCast);
		Bulb->SetAffectTranslucentLighting(false);
		Bulb->SetVolumetricScatteringIntensity(0.f);
		Bulb->MaxDrawDistance = 2240.f;
		Bulb->MaxDistanceFadeRange = 572.f;
		Bulb->RegisterComponent();
		Spawned.Add(Bulb);
	};
	const FLinearColor Amber(1.f,.758f,.497f);
	if (Unit.BuildingId == SpaceSoukPlan::Exchange)
	{
		Light({-2.802,1.521,1.944}, Amber, 4250.f, 4.68f, true);
		Light({3.104,1.626,1.972}, FLinearColor(1.f,.801f,.641f), 2820.f, 3.62f, false);
		Light({-4.,-2.,5.615}, Amber, 1940.f, 3.14f, false);
		Light({-1.275,-2.725,2.292}, Amber, 1260.f, 2.77f, false);
	}
	else
	{
		Light({-1.004,1.636,2.088}, FLinearColor(.721f,.873f,1.f), 3550.f, 4.06f, true);
		Light({1.496,-1.728,2.401}, Amber, 2170.f, 3.29f, false);
	}
}
