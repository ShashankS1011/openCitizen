#include "SpaceConcord.h"

#include "SpacePlaceLayer.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace SpaceConcord
{
	using SpacePlaceLayer::FDoc;
	using SpacePlaceLayer::FRows;
	using SpacePlaceLayer::Numbers;

	static bool MatchAnchor(const TSharedPtr<FJsonValue>& Value, const FRows& Parts, const FRows& Rows)
	{
		const FDoc* Anchor = nullptr;
		const FRows *Expected = nullptr, *Found = nullptr;
		int32 Slot = INDEX_NONE, Kind = INDEX_NONE;
		FString Part;
		if (!Value->TryGetObject(Anchor) || !(*Anchor)->TryGetNumberField(TEXT("index"), Slot)
			|| !(*Anchor)->TryGetStringField(TEXT("part"), Part)
			|| !(*Anchor)->TryGetArrayField(TEXT("row"), Expected) || !Numbers(Expected, 6)
			|| !Rows.IsValidIndex(Slot) || !Rows[Slot]->TryGetArray(Found) || !Numbers(Found, 6)
			|| !(*Found)[0]->TryGetNumber(Kind) || !Parts.IsValidIndex(Kind) || Parts[Kind]->AsString() != Part)
		{
			return false;
		}
		for (int32 I = 0; I < 6; ++I)
		{
			if (FMath::Abs((*Found)[I]->AsNumber()-(*Expected)[I]->AsNumber()) > .001) { return false; }
		}
		return true;
	}

	static bool MatchBase(const FDoc& Plan, const FDoc& Report, int32& Offset)
	{
		const FDoc* Source = nullptr;
		const FRows *Anchors = nullptr, *Parts = nullptr, *Rows = nullptr;
		FString Schema, Version, BaseVersion;
		int32 Seed = 0, BaseSeed = 0;
		if (!Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("concord_v1")
			|| !Plan->TryGetObjectField(TEXT("source"), Source)
			|| !(*Source)->TryGetStringField(TEXT("version"), Version) || !Report->TryGetStringField(TEXT("version"), BaseVersion)
			|| Version != BaseVersion || !(*Source)->TryGetNumberField(TEXT("seed"), Seed)
			|| !Report->TryGetNumberField(TEXT("seed"), BaseSeed) || Seed != BaseSeed
			|| !(*Source)->TryGetArrayField(TEXT("anchors"), Anchors) || Anchors->Num() != 3
			|| !Report->TryGetArrayField(TEXT("instances"), Rows) || !Report->TryGetArrayField(TEXT("block_part_ids"), Parts))
		{
			return false;
		}
		for (const auto& Anchor : *Anchors)
		{
			if (!MatchAnchor(Anchor, *Parts, *Rows)) { return false; }
		}
		for (const TCHAR* Key : {TEXT("blocks"), TEXT("instances"), TEXT("npc_spots"), TEXT("walk_paths"), TEXT("lights")})
		{
			int32 Size = INDEX_NONE;
			const FRows *Input = nullptr, *Added = nullptr;
			if (!(*Source)->TryGetNumberField(Key, Size) || !Report->TryGetArrayField(Key, Input) || Size != Input->Num()
				|| !Plan->TryGetArrayField(Key, Added) || Added->IsEmpty())
			{
				return false;
			}
		}
		Offset = Parts->Num();
		return Offset == Report->GetArrayField(TEXT("blocks")).Num();
	}

	static bool CheckKit(const FDoc& Plan, int32 Offset)
	{
		const FRows *Names = nullptr, *Pairs = nullptr;
		const FRows& Blocks = Plan->GetArrayField(TEXT("blocks"));
		if (!Plan->TryGetArrayField(TEXT("block_part_ids"), Names) || Names->Num() != Blocks.Num() || Blocks.Num() != 6
			|| !Plan->TryGetArrayField(TEXT("collision_packages"), Pairs) || Pairs->Num() != 4)
		{
			return false;
		}
		for (int32 I = 0; I < Blocks.Num(); ++I)
		{
			const FString Id = (*Names)[I]->AsString();
			const FString Folder = Id == TEXT("mkhs_upscale_cocktail_bar_4m") ? TEXT("OrbitalDecks") : TEXT("Concord");
			const FString Package = FString::Printf(TEXT("/Game/Art/Modular/%s/SM_%s"), *Folder, *Id);
			if (FPackageName::ObjectPathToPackageName(Blocks[I]->AsString()) != Package || !FPackageName::DoesPackageExist(Package))
			{
				UE_LOG(LogTemp, Display, TEXT("[concord] missing %s"), *Package);
				return false;
			}
		}
		for (const auto& Pair : *Pairs)
		{
			if (!FPackageName::DoesPackageExist(Pair->AsString())) { return false; }
		}
		for (const auto& Value : Plan->GetArrayField(TEXT("instances")))
		{
			const FRows* Row = nullptr;
			int32 Kind = INDEX_NONE;
			if (!Value->TryGetArray(Row) || !Numbers(Row, 6) || !(*Row)[0]->TryGetNumber(Kind)
				|| Kind < 0 || Kind >= Offset + Names->Num())
			{
				return false;
			}
		}
		return true;
	}

	int32 Apply(const FString& Name, const FString& Folder, const FDoc& Report)
	{
		if (Name != TEXT("meridian_next_v2") || FParse::Param(FCommandLine::Get(), TEXT("LegacyConcord"))) { return 0; }
		FString Text;
		FDoc Plan;
		int32 Offset = 0;
		const FString Source = FPaths::Combine(Folder, TEXT("meridian_next_concord_v1.json"));
		if (!FFileHelper::LoadFileToString(Text, *Source)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan) || !Plan
			|| !MatchBase(Plan, Report, Offset) || !CheckKit(Plan, Offset) || !SpacePlaceLayer::CheckPeople(Plan, Report, TEXT("concord_")))
		{
			UE_LOG(LogTemp, Display, TEXT("[concord] optional layer unavailable, retaining NEXT plazas"));
			return 0;
		}
		// No changes to the source report before every dependency is resolved.
		for (const TCHAR* Key : {TEXT("blocks"), TEXT("block_part_ids"), TEXT("instances"), TEXT("npc_spots"), TEXT("walk_paths"), TEXT("lights")})
		{
			SpacePlaceLayer::Append(Report, Key, Plan->GetArrayField(Key));
		}
		SpacePlaceLayer::MergeMarkers(Report, Plan);
		const int32 Count = Plan->GetArrayField(TEXT("npc_spots")).Num();
		UE_LOG(LogTemp, Display, TEXT("[concord] Atlas Walk live, %d instances, %d additional residents"),
			Plan->GetArrayField(TEXT("instances")).Num(), Count);
		return Count;
	}
}

