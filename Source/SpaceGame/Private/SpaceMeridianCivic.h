#pragma once

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"

// No roster, services or navigation edits. Commit all the parts
// together, including the collision companions, or keep the previous court.
namespace SpaceMeridianCivic
{
	using namespace SpacePlaceLayer;

	inline bool Apply(const FDoc& Report, const FString& Directory, const FRows& Frame)
	{
		FDoc Plan;
		FString Source, Schema;
		const FRows *Parts = nullptr, *Names = nullptr, *Required = nullptr, *Rows = nullptr, *Scales = nullptr;
		if (!FFileHelper::LoadFileToString(Source, *(Directory / TEXT("meridian_next_civic_v1.json")))
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Source), Plan) || !Plan
			|| !Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("meridian_civic_v1")
			|| !Plan->TryGetArrayField(TEXT("blocks"), Parts)
			|| !Plan->TryGetArrayField(TEXT("block_part_ids"), Names)
			|| !Plan->TryGetArrayField(TEXT("required"), Required)
			|| !Plan->TryGetArrayField(TEXT("instances"), Rows)
			|| !Plan->TryGetArrayField(TEXT("scales"), Scales)) { return false; }

		// Only this set of surveyed trees, flower beds and full-scale solids
		// can occupy the mounts. The existing linden keeps its native ID and
		// automatically follows the canopy option, including its old proxy.
		constexpr int32 Solids = 9;
		static constexpr const TCHAR* Kinds[] = {
			TEXT("cp36_flight"), TEXT("cp36_tide"), TEXT("cp36_eaves"), TEXT("cp36_portal"), TEXT("cp36_dome"),
			TEXT("cp36_sails"), TEXT("cp36_grove"), TEXT("cp36_room"), TEXT("cp36_return"),
			TEXT("cp36_plant_iris"), TEXT("cp36_plant_bay"), TEXT("cp36_plant_rush"), TEXT("cp36_plant_cascade"),
			TEXT("meridian_next_linden")
		};
		constexpr int32 Count = UE_ARRAY_COUNT(Kinds);
		if (Parts->Num() != Count || Names->Num() != Count || Required->Num() != Solids
			|| Rows->Num() != 209 || !Numbers(Scales, Rows->Num())) { return false; }
		for (int32 Index = 0; Index < Count; ++Index)
		{
			const FString Id = Kinds[Index];
			const FString Folder = Index == Count - 1 ? TEXT("meridian_next_ground_kit") : TEXT("MeridianCivic");
			const FString Package = TEXT("/Game/Art/Modular/") + Folder + TEXT("/SM_") + Id;
			if ((*Names)[Index]->AsString() != Id || (*Parts)[Index]->AsString() != Package + TEXT(".SM_") + Id
				|| (Index < Solids && (*Required)[Index]->AsString() != Package + TEXT("_c"))) { return false; }
		}

		FRows Blocks, Ids, Extra;
		if (!Resolve(Report, Plan, Solids, Blocks, Ids, Extra)) { return false; }
		int32 Seen[Count] = {};
		for (int32 Index = 0; Index < Extra.Num(); ++Index)
		{
			const FRows& Local = (*Rows)[Index]->AsArray();
			const int32 Kind = static_cast<int32>(Local[0]->AsNumber());
			const double Scale = (*Scales)[Index]->AsNumber();
			if (Kind < 0 || Kind >= Count || Local[0]->AsNumber() != Kind
				|| Local[1]->AsNumber() != Frame[1]->AsNumber()) { return false; }
			++Seen[Kind];
			if (Kind < Solids)
			{
				if (Scale != 1. || Seen[Kind] != 1) { return false; }
				for (int32 Axis = 2; Axis < 6; ++Axis)
				{
					if (FMath::Abs(Local[Axis]->AsNumber() - Frame[Axis]->AsNumber()) > .0001) { return false; }
				}
				continue;
			}
			const double X = FMath::Abs(Local[2]->AsNumber() - Frame[2]->AsNumber());
			const double Y = Local[3]->AsNumber() - Frame[3]->AsNumber();
			const double Z = Local[4]->AsNumber() - Frame[4]->AsNumber();
			if (X < 16. || X > 65. || Y < -49. || Y > 42. || Z < 4. || Z > 7. || Scale < .7 || Scale > 1.62)
			{
				return false;
			}
			FRows Planted = Extra[Index]->AsArray();
			Planted.Add(MakeShared<FJsonValueNumber>(0.));
			Planted.Add(MakeShared<FJsonValueNumber>(0.));
			Planted.Add((*Scales)[Index]);
			Extra[Index] = MakeShared<FJsonValueArray>(MoveTemp(Planted));
		}
		for (int32 Value : Seen)
		{
			if (!Value) { return false; }
		}
		// Older layers can still install the full court. Only activate the
		// new lighting as a group and only in the corresponding building.
		if (FParse::Param(FCommandLine::Get(), TEXT("CivicLamps")))
		{
			const FRows* Lamps = nullptr;
			bool bFitted = Plan->TryGetArrayField(TEXT("lights"), Lamps) && Lamps->Num() == 19;
			if (bFitted)
			{
				for (const auto& Light : *Lamps)
				{
					const FRows* Bank = nullptr;
					if (!Mark(Light, true) || !Light->AsObject()->TryGetArrayField(TEXT("panels"), Bank)
						|| Bank->Num() != 1 || (*Bank)[0]->Type != EJson::Object)
					{
						bFitted = false;
						break;
					}
				}
			}
			if (bFitted)
			{
				Append(Report, TEXT("lights"), *Lamps);
				UE_LOG(LogTemp, Display, TEXT("[meridian-civic] fitted %d chamber and portico panels"), Lamps->Num());
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("[meridian-civic] incomplete light bank, retained original lighting"));
			}
		}
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Append(Report, TEXT("instances"), Extra);
		UE_LOG(LogTemp, Display, TEXT("[meridian-civic] Capitol solids=%d plants=%d trees=%d"), Solids,
			Extra.Num() - Solids - Seen[Count-1], Seen[Count-1]);
		return true;
	}
}
