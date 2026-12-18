#include "SpaceMeridianWindward.h"

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpacePlaceLayer.h"

namespace SpaceMeridianWindward
{
	using namespace SpacePlaceLayer;

	static constexpr const TCHAR* Kit = TEXT("/Game/Art/Modular/MeridianWindward/SM_");
	static constexpr const TCHAR* Glass = TEXT("MI_PBR_ArchGlass_CurtainWall");
	static constexpr const TCHAR* Material = TEXT("/Game/Materials/PBR/MeridianBays/M_MeridianBay.M_MeridianBay");

	struct FProfile
	{
		const TCHAR* Part;
		const TCHAR* Id;
	};

	static constexpr FProfile Profiles[] = {
		{TEXT("mc6_curved_louver_wing_92m"), TEXT("mw37_wing")},
		{TEXT("mc6_bevel_hood_monolith_130m"), TEXT("mw37_cape")},
		{TEXT("mc6_hooded_slate_slab_155m"), TEXT("mw37_slate")},
		{TEXT("mc6_cornice_pilaster_tower_175m"), TEXT("mw37_crown")},
		{TEXT("mc6_arcology_biodome_96m"), TEXT("mw37_garden")},
		{TEXT("mc6_cornice_pilaster_slim_145m"), TEXT("mw37_sister")},
		{TEXT("cdi2_artdeco_residential_crescent_32m"), TEXT("mw37_crescent")},
		{TEXT("cdi2_artdeco_residential_crescent_32m"), TEXT("mw37_loggia")},
		{TEXT("cdi2_artdeco_residential_crescent_32m"), TEXT("mw37_oriel")}
	};
	static constexpr int32 Home = 6;
	static constexpr int32 Kinds = UE_ARRAY_COUNT(Profiles);
	static_assert(Kinds == Home + 3);

	// Use the original address ordinal, independent of how many optional
	// kits, residents or views are loaded. Earlier swaps retain this row.
	static int32 Variation(int32 Address)
	{
		const uint32 N = uint32(Address) * 2654435761u;
		return int32((N ^ (N >> 16u)) % 3u);
	}

	static bool Attach(const FDoc& Report)
	{
		const FRows *Blocks = nullptr, *Parts = nullptr, *Hosts = nullptr;
		if (!Report || !Report->TryGetArrayField(TEXT("blocks"), Blocks)
			|| !Report->TryGetArrayField(TEXT("block_part_ids"), Parts)
			|| !Report->TryGetArrayField(TEXT("instances"), Hosts) || Parts->Num() != Blocks->Num())
		{
			return false;
		}

		TMap<int32, int32> Templates;
		for (int32 B = 0; B < Parts->Num(); ++B)
		{
			FString Id, Path;
			if (!(*Parts)[B]->TryGetString(Id) || !(*Blocks)[B]->TryGetString(Path)
				|| Id.StartsWith(TEXT("mw37_")) || Path.StartsWith(Kit)) { return false; }
			for (int32 K = 0; K <= Home; ++K)
			{
				if (Id != Profiles[K].Part) { continue; }
				const FString Suffix = TEXT("/SM_") + Id + TEXT(".SM_") + Id;
				const FString Original = K == Home ? TEXT("/Game/Art/Modular/city_diversity_interiors_kit_w2")
					: TEXT("/Game/Art/Modular/megacity_v6");
				if (Path == Original + Suffix || (K == Home && Path == TEXT("/Game/Art/Modular/MeridianHomes") + Suffix))
				{
					Templates.Add(B, K);
				}
			}
		}
		if (Templates.IsEmpty()) { return false; }

		FRows Objects = *Blocks;
		FRows Ids = *Parts;
		for (const FProfile& Profile : Profiles)
		{
			const FString Package = FString(Kit) + Profile.Id;
			if (!FPackageName::DoesPackageExist(Package)) { return false; }
			Objects.Add(MakeShared<FJsonValueString>(Package + TEXT(".SM_") + Profile.Id));
			Ids.Add(MakeShared<FJsonValueString>(Profile.Id));
		}
		FRows Extra;
		int32 Homes = 0;
		for (int32 Address = 0; Address < Hosts->Num(); ++Address)
		{
			const FRows* Row = nullptr;
			int32 B = INDEX_NONE;
			if (!(*Hosts)[Address]->TryGetArray(Row) || Row->Num() != 6 || !(*Row)[0]->TryGetNumber(B)) { continue; }
			const int32* Match = Templates.Find(B);
			if (!Match || !Numbers(Row, 6) || (*Row)[0]->AsNumber() != double(B)) { continue; }
			const bool bHome = *Match == Home;
			const int32 Part = *Match + (bHome ? Variation(Address) : 0);
			FRows Copy = *Row;
			Copy[0] = MakeShared<FJsonValueNumber>(Blocks->Num() + Part);
			Extra.Add(MakeShared<FJsonValueArray>(MoveTemp(Copy)));
			Homes += bHome ? 1 : 0;
		}
		if (Extra.IsEmpty()) { return false; }
		const int32 Towers = Extra.Num() - Homes;
		FRows Instances = *Hosts;
		Instances.Append(MoveTemp(Extra));
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Objects));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Report->SetArrayField(TEXT("instances"), MoveTemp(Instances));
		UE_LOG(LogTemp, Display, TEXT("[windward] %d towers and %d homes dressed in %d profiles"), Towers, Homes, Kinds);
		return true;
	}

	void Apply(const FString& Name, const FDoc& Report)
	{
		if (Name == TEXT("meridian_next_v2") && FParse::Param(FCommandLine::Get(), TEXT("MeridianWindward"))
			&& !Attach(Report))
		{
			UE_LOG(LogTemp, Display, TEXT("[windward] No eligible hosts or incomplete kit. Keeping existing city."));
		}
	}

	void Configure(UHierarchicalInstancedStaticMeshComponent& Shapes)
	{
		// Buildings retain their walkable hulls, navigation and distance fields.
		Shapes.SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Shapes.SetCanEverAffectNavigation(false);
		Shapes.bAffectDistanceFieldLighting = false;
		FitBays(Shapes);
	}

	void FitBays(UHierarchicalInstancedStaticMeshComponent& Shapes)
	{
		if (FParse::Param(FCommandLine::Get(), TEXT("NoMeridianBays"))) { return; }
		const UStaticMesh* Mesh = Shapes.GetStaticMesh();
		if (!Mesh) { return; }
		const TArray<FStaticMaterial>& Slots = Mesh->GetStaticMaterials();
		for (int32 I = 0; I < Slots.Num(); ++I)
		{
			const UMaterialInterface* Source = Slots[I].MaterialInterface.Get();
			if (!Source || Source->GetName() != Glass) { continue; }
			if (auto* Bay = LoadObject<UMaterialInterface>(nullptr, Material))
			{
				float Radiance = 0.f;
				if (FParse::Value(FCommandLine::Get(), TEXT("MeridianRoomNits="), Radiance)
					&& FMath::IsFinite(Radiance))
				{
					if (UMaterialInstanceDynamic* Instance = UMaterialInstanceDynamic::Create(Bay, &Shapes))
					{
						Instance->SetScalarParameterValue(TEXT("RoomRadiance"), FMath::Clamp(Radiance, 0.f, 2400.f));
						Bay = Instance;
					}
				}
				Shapes.SetMaterial(I, Bay);
				return;
			}
			break;
		}
		UE_LOG(LogTemp, Warning, TEXT("[windward] %s retaining conventional glazing"), *Mesh->GetName());
	}
}
