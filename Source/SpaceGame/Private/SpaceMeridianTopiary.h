#pragma once

#include "CoreMinimal.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "UObject/StrongObjectPtr.h"

namespace SpaceMeridianTopiary
{
	// Use the sculpted trees only with the populated district layout.
	inline constexpr bool bPreferredForFullDistricts = true;

	inline bool Requested(bool bFullDistricts)
	{
		return !FParse::Param(FCommandLine::Get(),TEXT("NoMeridianTopiary"))
			&& (FParse::Param(FCommandLine::Get(),TEXT("MeridianTopiary"))
				|| (bPreferredForFullDistricts && bFullDistricts));
	}

	struct FSpecies
	{
		const TCHAR* Folder;
		const TCHAR* Part;
		int32 Count;
		int32 Slots;
		int32 Leaves;
		int32 Trunks;
	};

	inline constexpr FSpecies Species[] = {
		{ TEXT("MicroKitHighSociety"), TEXT("mkhs_sculpted_olive_tree_planter_3m"), 3, 10, 1, 1 },
		{ TEXT("MicroKitUrbanStreetscape"), TEXT("mkst_tree_grate_planter_bed_4m"), 3, 16, 2, 1 },
		{ TEXT("MicroKitFrontier"), TEXT("mkf_sculpted_planter_tree"), 3, 9, 2, 1 },
		{ TEXT("MicroKitLivingCivic"), TEXT("mkl_potted_palm_planter"), 3, 10, 2, 1 },
		{ TEXT("MicroKitFrontier"), TEXT("mkf_civic_planter_bench_4m"), 2, 15, 2, 1 },
		{ TEXT("MicroKitLivingCivic"), TEXT("mkl_atrium_planter_bench_4m"), 2, 11, 2, 0 },
		{ TEXT("MicroKitUrbanStreetscape"), TEXT("mkst_terraced_flowerbed_divider_6m"), 2, 17, 3, 0 },
	};

	inline bool IsReady(UStaticMesh* Mesh, const FSpecies& Spec)
	{
		if (!Mesh || !Mesh->GetBodySetup() || !Mesh->HasValidNaniteData()
			|| Mesh->GetStaticMaterials().Num()!=Spec.Slots)
		{
			return false;
		}
		int32 Leaves = 0, Trunks = 0;
		for (int32 I=0; I<Spec.Slots; ++I)
		{
			const UMaterialInterface* Finish = Mesh->GetMaterial(I);
			if (!Finish) { return false; }
			const FName Material = Finish->GetFName();
			if (Material==TEXT("MI_MeridianFoliage")) { ++Leaves; }
			if (Material==TEXT("MI_MeridianBark")) { ++Trunks; }
		}
		return Leaves==Spec.Leaves && Trunks==Spec.Trunks;
	}

	struct FCollection
	{
		struct FRange { int32 First = 0; int32 Count = 0; };
		TArray<FRange> Blocks;
		TArray<TStrongObjectPtr<UStaticMesh>> Growth;

		void Prepare(const TArray<TSharedPtr<FJsonValue>>& Names)
		{
			Blocks.SetNum(Names.Num());
			for (const FSpecies& Spec : Species)
			{
				const FString Name = FString(TEXT("SM_"))+Spec.Part;
				const FString Source = FString(TEXT("/Game/Art/Modular/"))+Spec.Folder+TEXT("/")+Name+TEXT(".")+Name;
				// The winter garden, street and quay layers can all refer
				// to another index for precisely the same planted module.
				TArray<int32,TInlineAllocator<6>> Matches;
				for (int32 B=0; B<Names.Num(); ++B)
				{
					if (Names[B].IsValid() && Names[B]->AsString()==Source) { Matches.Add(B); }
				}
				if (Matches.IsEmpty()) { continue; }

				const int32 First = Growth.Num();
				for (int32 I=0; I<Spec.Count; ++I)
				{
					const FString Package = FString::Printf(TEXT("/Game/Art/Modular/MeridianTopiary/Graft%d/%s"),I,*Name);
					UStaticMesh* Mesh = FPackageName::DoesPackageExist(Package)
						? LoadObject<UStaticMesh>(nullptr,*(Package+TEXT(".")+Name)) : nullptr;
					if (!IsReady(Mesh,Spec))
					{
						UE_LOG(LogTemp,Warning,TEXT("[meridian-topiary] missing or incomplete %s, retaining %s"),*Package,*Source);
						Growth.SetNum(First);
						break;
					}
					Growth.Emplace(Mesh);
				}
				for (const int32 B : Matches) { Blocks[B] = { First, Growth.Num()-First }; }
			}
			UE_LOG(LogTemp,Display,TEXT("[meridian-topiary] ready=%d"),Growth.Num());
		}

		// Virtual block numbers exist solely in the two HISM maps. The gameplay
		// row, prop identity, weather palette, calibration and seat IDs stay native.
		int32 Kind(int32 Block, int32 Palette, const TArray<TSharedPtr<FJsonValue>>& Row) const
		{
			if (Blocks.IsValidIndex(Block) && Blocks[Block].Count)
			{
				const FRange& Range = Blocks[Block];
				// Stable at centimetre resolution even if a different tape is
				// appended or an unrelated rule removes an earlier placement.
				const uint32 X = static_cast<uint32>(FMath::RoundToInt(Row[2]->AsNumber()*100.));
				const uint32 Y = static_cast<uint32>(FMath::RoundToInt(Row[3]->AsNumber()*100.));
				const uint32 Z = static_cast<uint32>(FMath::RoundToInt(Row[4]->AsNumber()*100.));
				uint32 Seed = X*0x9e3779b9u ^ Y*0x85ebca6bu ^ Z*0xc2b2ae35u;
				Seed ^= Seed>>16;
				Seed *= 0x7feb352du;
				Seed ^= Seed>>15;
				Block = Blocks.Num()+Range.First+static_cast<int32>(Seed%static_cast<uint32>(Range.Count));
			}
			return Block*1000+Palette;
		}

		UStaticMesh* Get(int32 KindKey) const
		{
			const int32 I = KindKey/1000-Blocks.Num();
			return Growth.IsValidIndex(I) ? Growth[I].Get() : nullptr;
		}

		void Inspect(int32 KindKey, const UHierarchicalInstancedStaticMeshComponent& Group, FVector Scale) const
		{
			const UStaticMesh* Mesh = Get(KindKey);
			if (!Mesh) { return; }
			int32 Replaced = 0;
			for (int32 I=0; I<Mesh->GetStaticMaterials().Num(); ++I)
			{
				if (Group.GetMaterial(I)!=Mesh->GetMaterial(I)) { ++Replaced; }
			}
			UE_LOG(LogTemp, Display, TEXT("[meridian-topiary] %s nanite=%d overridden=%d calibrated=%s collision=%d"),
				*Mesh->GetPathName(),Group.HasValidNaniteData(),Replaced,*Scale.ToString(),
				static_cast<int32>(Group.GetCollisionEnabled()));
		}
	};
}
