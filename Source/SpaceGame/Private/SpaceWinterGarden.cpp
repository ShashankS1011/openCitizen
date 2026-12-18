#include "SpaceWinterGarden.h"

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"

namespace SpaceWinterGarden
{
	using SpacePlaceLayer::FDoc;
	using SpacePlaceLayer::FRows;
	using SpacePlaceLayer::Numbers;

	static bool Check(const FDoc& Report, const FDoc& Plan, int32 ConcordCount)
	{
		const FRows* Staff = nullptr;
		if (!Plan || !Report->TryGetArrayField(TEXT("npc_spots"), Staff) || ConcordCount < 0 || Staff->Num() < ConcordCount
			|| !Report->HasTypedField<EJson::Object>(TEXT("high_line"))) { return false; }
		for (const TCHAR* Key : {TEXT("blocks"), TEXT("block_part_ids"), TEXT("instances"), TEXT("lights"),
			TEXT("walk_paths"), TEXT("npc_spots")})
		{
			const FRows* Values = nullptr;
			if (!Plan->TryGetArrayField(Key, Values) || Values->IsEmpty() || !Report->HasTypedField<EJson::Array>(Key))
			{
				return false;
			}
		}
		return SpacePlaceLayer::CheckPeople(Plan, Report, TEXT("garden_"));
	}

	static void Extend(const FDoc& Report, const FDoc& Plan, int32 ConcordCount)
	{
		for (const TCHAR* Key : {TEXT("walk_paths"), TEXT("lights")})
		{
			SpacePlaceLayer::Append(Report, Key, Plan->GetArrayField(Key));
		}
		SpacePlaceLayer::MergeMarkers(Report, Plan);
		FRows Staff = Report->GetArrayField(TEXT("npc_spots"));
		Staff.Insert(Plan->GetArrayField(TEXT("npc_spots")), Staff.Num()-ConcordCount);
		Report->SetArrayField(TEXT("npc_spots"), MoveTemp(Staff));
	}

	static bool Matches(const FRows& A, const FRows& B, int32 Offset = 0)
	{
		if (A.Num() != Offset+B.Num()) { return false; }
		for (int32 I=0; I<B.Num(); ++I)
		{
			if (FMath::Abs(A[Offset+I]->AsNumber()-B[I]->AsNumber()) > .005) { return false; }
		}
		return true;
	}

	static bool Fit(const FDoc& Report, const FDoc& Plan, const FRows& Extra, FRows& Instances, FRows& Lights)
	{
		const FRows *Facades = nullptr, *Source = nullptr, *Anchor = nullptr, *Position = nullptr;
		const FRows& Ids = Report->GetArrayField(TEXT("block_part_ids"));
		Instances = Report->GetArrayField(TEXT("instances"));
		int32 Greenhouse = INDEX_NONE;
		if (!Plan->TryGetArrayField(TEXT("facades"), Facades) || Facades->Num() != 7
			|| !Plan->TryGetArrayField(TEXT("anchor"), Anchor) || !Numbers(Anchor, 4)
			|| !Instances.IsValidIndex(121) || !Instances[121]->TryGetArray(Source) || !Numbers(Source, 6)
			|| !Matches(*Source, *Anchor, 2) || !(*Source)[0]->TryGetNumber(Greenhouse) || !Ids.IsValidIndex(Greenhouse)
			|| Ids[Greenhouse]->AsString() != TEXT("cdi2_botanical_greenhouse_tower_32m")) { return false; }
		// Preserve indices for persistent doors and interior rows. A stale
		// origin or asset is grounds to leave the entire prior city intact.
		TSet<int32> Fitted;
		for (const auto& Entry : *Facades)
		{
			const FDoc* Spec = nullptr;
			int32 Lot = INDEX_NONE, Replacement = INDEX_NONE, Kind = INDEX_NONE;
			FString Previous;
			if (!Entry->TryGetObject(Spec) || !(*Spec)->TryGetNumberField(TEXT("host"), Lot)
				|| !(*Spec)->TryGetNumberField(TEXT("entry"), Replacement)
				|| !(*Spec)->TryGetStringField(TEXT("was"), Previous)
				|| !(*Spec)->TryGetArrayField(TEXT("origin"), Position) || !Numbers(Position, 4)
				|| !Instances.IsValidIndex(Lot) || !Instances[Lot]->TryGetArray(Source) || !Numbers(Source, 6)
				|| !(*Source)[0]->TryGetNumber(Kind) || !Ids.IsValidIndex(Kind) || Previous != Ids[Kind]->AsString()
				|| !Matches(*Source, *Position, 2) || !Extra.IsValidIndex(Replacement) || Fitted.Contains(Replacement)
				|| (Lot != 13342 && !Matches(Extra[Replacement]->AsArray(), *Position, 2))) { return false; }
			Fitted.Add(Replacement);
			Instances[Lot] = Extra[Replacement];
		}
		for (int32 I=0; I<Extra.Num(); ++I)
		{
			if (!Fitted.Contains(I)) { Instances.Add(Extra[I]); }
		}
		// The old pole stood directly in the conservatory entrance. Move
		// its light with it, retaining the same identifier and power.
		Lights = Report->GetArrayField(TEXT("lights"));
		const FDoc *Lamp = nullptr, *Edit = nullptr;
		const FRows *Moved = nullptr;
		int32 Index = INDEX_NONE;
		if (!Plan->TryGetObjectField(TEXT("sidelight"), Edit) || !(*Edit)->TryGetNumberField(TEXT("index"), Index)
			|| !Lights.IsValidIndex(Index) || !Lights[Index]->TryGetObject(Lamp)
			|| !(*Lamp)->TryGetArrayField(TEXT("point"), Source) || !Numbers(Source, 3)
			|| !(*Edit)->TryGetArrayField(TEXT("was"), Position) || !Numbers(Position, 3) || !Matches(*Source, *Position)
			|| !(*Edit)->TryGetArrayField(TEXT("point"), Moved) || !Numbers(Moved, 3)) { return false; }
		FDoc Adjusted = MakeShared<FJsonObject>();
		Adjusted->Values = (*Lamp)->Values;
		Adjusted->SetArrayField(TEXT("point"), *Moved);
		Lights[Index] = MakeShared<FJsonValueObject>(Adjusted);
		return true;
	}

	static int32 Platforms(const FDoc& Report, const FDoc& Plan, int32 ConcordCount)
	{
		if (!FParse::Param(FCommandLine::Get(), TEXT("MeridianStreetcars"))) { return 0; }
		const FDoc *Part = nullptr, *Service = nullptr;
		const FRows *Route = nullptr, *Stops = nullptr;
		FRows Blocks, Ids, Extra;
		if (!Plan->TryGetObjectField(TEXT("street"), Part) || !Check(Report, *Part, ConcordCount)
			|| !(*Part)->TryGetObjectField(TEXT("service"), Service)
			|| !(*Service)->TryGetArrayField(TEXT("track"), Route) || Route->Num() != 673
			|| !(*Service)->TryGetArrayField(TEXT("stops"), Stops) || Stops->Num() != 4
			|| !SpacePlaceLayer::Resolve(Report, *Part, 20, Blocks, Ids, Extra)) { return 0; }
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		SpacePlaceLayer::Append(Report, TEXT("instances"), Extra);
		Report->GetObjectField(TEXT("high_line"))->SetObjectField(TEXT("streetcars"), *Service);
		Extend(Report,*Part,ConcordCount);
		return (*Part)->GetArrayField(TEXT("npc_spots")).Num();
	}

	int32 Apply(const FString& Name, const FString& Folder, const FDoc& Report, int32 ConcordCount)
	{
		if (Name != TEXT("meridian_next_v2") || FParse::Param(FCommandLine::Get(), TEXT("LegacyWinterGarden"))) { return 0; }
		FString Text, Schema, Version, Target;
		FDoc Plan;
		FRows Blocks, Ids, Extra, Instances, Lights;
		const FRows *Lifts = nullptr, *Landings = nullptr;
		const FDoc* Cabin = nullptr;
		double Seed = 0., Expected = 0.;
		const FString Source = FPaths::Combine(Folder, TEXT("meridian_next_winter_garden_v1.json"));
		if (!FFileHelper::LoadFileToString(Text, *Source)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan)
			|| !Check(Report, Plan, ConcordCount) || !Plan->TryGetStringField(TEXT("schema"), Schema)
			|| Schema != TEXT("winter_garden_v1") || !Plan->TryGetNumberField(TEXT("base_seed"), Expected)
			|| !Report->TryGetNumberField(TEXT("seed"), Seed) || Expected != Seed
			|| !Plan->TryGetStringField(TEXT("base_version"), Target)
			|| !Report->TryGetStringField(TEXT("version"), Version) || Version != Target
			|| !Plan->TryGetArrayField(TEXT("elevators"), Lifts) || Lifts->Num() != 1 || !(*Lifts)[0]->TryGetObject(Cabin)
			|| !(*Cabin)->TryGetArrayField(TEXT("stops"), Landings) || Landings->Num() != 3
			|| !SpacePlaceLayer::Resolve(Report, Plan, 38, Blocks, Ids, Extra)
			|| !Fit(Report, Plan, Extra, Instances, Lights))
		{
			UE_LOG(LogTemp, Display, TEXT("[garden] Optional layer unavailable, retaining the botanical tower."));
			return 0;
		}
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Report->SetArrayField(TEXT("instances"), MoveTemp(Instances));
		Report->SetArrayField(TEXT("lights"), MoveTemp(Lights));
		if (Report->HasTypedField<EJson::Array>(TEXT("elevators"))) { SpacePlaceLayer::Append(Report, TEXT("elevators"), *Lifts); }
		else { Report->SetArrayField(TEXT("elevators"), *Lifts); }
		Extend(Report,Plan,ConcordCount);
		const int32 Residents = Plan->GetArrayField(TEXT("npc_spots")).Num();
		const int32 Passengers = Platforms(Report,Plan,ConcordCount);
		UE_LOG(LogTemp, Display, TEXT("[garden] 6 waterfront towers, 3 levels, %d residents, %d commuters"), Residents, Passengers);
		return Residents + Passengers;
	}
}
