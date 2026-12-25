#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/PackageName.h"

// Validation shared by the optional city layers.
// Each adds open links, player marks, standing residents and lamps in
// the same site coordinates. Validate the whole layer before insertion.
namespace SpacePlaceLayer
{
	using FRows = TArray<TSharedPtr<FJsonValue>>;
	using FDoc = TSharedPtr<FJsonObject>;

	inline bool Numbers(const FRows* Values, int32 Count)
	{
		if (!Values || Values->Num() != Count) { return false; }
		for (const auto& Value : *Values)
		{
			double X = 0.;
			if (!Value || !Value->TryGetNumber(X) || !FMath::IsFinite(X)) { return false; }
		}
		return true;
	}

	inline bool Mark(const TSharedPtr<FJsonValue>& Item, bool bLamp = false)
	{
		const FDoc* Info = nullptr;
		const FRows *At = nullptr, *Way = nullptr;
		return Item->TryGetObject(Info) && (*Info)->TryGetArrayField(TEXT("point"), At) && Numbers(At, 3)
			&& (*Info)->TryGetArrayField(bLamp ? TEXT("colour") : TEXT("facing"), Way) && Numbers(Way, 3);
	}

	inline bool CheckPeople(const FDoc& Plan, const FDoc& Report, const TCHAR* Prefix)
	{
		const FDoc *Current = nullptr, *New = nullptr;
		if (!Report->TryGetObjectField(TEXT("player_spots"), Current) || !Plan->TryGetObjectField(TEXT("player_spots"), New)) { return false; }
		for (const auto& Pair : (*New)->Values)
		{
			if ((*Current)->HasField(Pair.Key) || !FStringView(Pair.Key).StartsWith(Prefix) || !Mark(Pair.Value)) { return false; }
		}
		for (const auto& Item : Plan->GetArrayField(TEXT("npc_spots")))
		{
			if (!Mark(Item) || !Item->AsObject()->HasTypedField<EJson::String>(TEXT("role"))) { return false; }
		}
		for (const auto& Item : Plan->GetArrayField(TEXT("lights")))
		{
			if (!Mark(Item, true)) { return false; }
		}
		// Two-point passages join the walk graph without changing the loop
		// count, so the existing stroller sampling stride remains stable.
		for (const auto& Item : Plan->GetArrayField(TEXT("walk_paths")))
		{
			const FDoc* Info = nullptr;
			const FRows *Points = nullptr, *At = nullptr;
			if (!Item->TryGetObject(Info) || !(*Info)->TryGetArrayField(TEXT("points"), Points) || Points->Num() != 2) { return false; }
			for (const auto& Point : *Points)
			{
				if (!Point->TryGetArray(At) || !Numbers(At, 3)) { return false; }
			}
		}
		return true;
	}

	// Full package paths disambiguate the same-named Sundial and older
	// cocktail counters. Atlas Walk can already have imported the first.
	inline bool Resolve(const FDoc& Report, const FDoc& Plan, int32 RequiredPackages, FRows& Blocks, FRows& Ids, FRows& Rows)
	{
		const FRows *Required = nullptr, *Palettes = nullptr;
		const FRows& Parts = Plan->GetArrayField(TEXT("blocks"));
		const FRows& Names = Plan->GetArrayField(TEXT("block_part_ids"));
		Blocks = Report->GetArrayField(TEXT("blocks"));
		Ids = Report->GetArrayField(TEXT("block_part_ids"));
		if (Names.Num() != Parts.Num() || Ids.Num() != Blocks.Num()
			|| !Report->TryGetArrayField(TEXT("palette_names"), Palettes)
			|| !Plan->TryGetArrayField(TEXT("required"), Required) || Required->Num() != RequiredPackages)
		{
			return false;
		}
		for (const auto& Item : *Required)
		{
			FString Package;
			if (!Item->TryGetString(Package) || !Package.StartsWith(TEXT("/Game/Art/Modular/"))
				|| !FPackageName::DoesPackageExist(Package))
			{
				UE_LOG(LogTemp, Display, TEXT("[place-layer] missing %s"), *Package);
				return false;
			}
		}
		// Keep the first exact path, including when an earlier layer lists it
		// twice. Never compare short names or depend on table iteration order.
		TMap<FString, int32> ByPath;
		ByPath.Reserve(Blocks.Num() + Parts.Num());
		for (int32 I = 0; I < Blocks.Num(); ++I)
		{
			ByPath.FindOrAdd(Blocks[I]->AsString(), I);
		}
		Blocks.Reserve(Blocks.Num() + Parts.Num());
		Ids.Reserve(Ids.Num() + Parts.Num());
		FRows Remap;
		Remap.Reserve(Parts.Num());
		for (int32 I = 0; I < Parts.Num(); ++I)
		{
			FString Path, Id;
			if (!Parts[I]->TryGetString(Path) || !Names[I]->TryGetString(Id)
				|| !(Path.StartsWith(TEXT("/Game/Art/Modular/")) || Path.StartsWith(TEXT("/Game/BlackAlder/Geometry/SimpleWind/"))
					|| Path.StartsWith(TEXT("/Game/Planet/Wild/SM_Tree_")))
				|| !Path.EndsWith(TEXT(".SM_")+Id))
			{
				return false;
			}
			const int32 Index = ByPath.FindOrAdd(Path, Blocks.Num());
			if (Index == Blocks.Num())
			{
				if (!FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(Path))) { return false; }
				Blocks.Add(Parts[I]);
				Ids.Add(Names[I]);
			}
			// Each independent row can share the immutable number for its kind.
			Remap.Add(MakeShared<FJsonValueNumber>(Index));
		}
		const FRows& Instances = Plan->GetArrayField(TEXT("instances"));
		Rows.Reserve(Rows.Num() + Instances.Num());
		for (const auto& Entry : Instances)
		{
			const FRows* Row = nullptr;
			int32 Kind = INDEX_NONE, Palette = INDEX_NONE;
			// (Six numbers, or nine with pitch, roll and size.)
			if (!Entry->TryGetArray(Row) || !(Numbers(Row, 6) || Numbers(Row, 9)) || !(*Row)[0]->TryGetNumber(Kind)
				|| !Remap.IsValidIndex(Kind) || !(*Row)[1]->TryGetNumber(Palette) || !Palettes->IsValidIndex(Palette))
			{
				return false;
			}
			FRows Instance = *Row;
			Instance[0] = Remap[Kind];
			Rows.Add(MakeShared<FJsonValueArray>(MoveTemp(Instance)));
		}
		return true;
	}

	inline void Append(const FDoc& Target, const TCHAR* Field, const FRows& Added)
	{
		FRows Joined = Target->GetArrayField(Field);
		Joined.Append(Added);
		Target->SetArrayField(Field, MoveTemp(Joined));
	}

	inline void MergeMarkers(const FDoc& Report, const FDoc& Plan)
	{
		const FDoc& Markers = Report->GetObjectField(TEXT("player_spots"));
		for (const auto& Pair : Plan->GetObjectField(TEXT("player_spots"))->Values)
		{
			Markers->SetField(Pair.Key, Pair.Value);
		}
	}
}
