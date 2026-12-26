#pragma once

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"

// Small mends of the finished city: railings at open drops, fronts on bare
// walls and their lamps, all from parts the city already has. They only add.
// The list names the layout it was surveyed on, so an older or newer city
// never gets them by mistake. -NoMeridianMends leaves them out.
namespace SpaceMeridianMends
{
	using namespace SpacePlaceLayer;

	inline void Add(const FString& Directory, const TCHAR* Layout, const FDoc& Report)
	{
		if (FParse::Param(FCommandLine::Get(), TEXT("NoMeridianMends"))) { return; }
		FString Text, Schema, For;
		if (!FFileHelper::LoadFileToString(Text, *(Directory / TEXT("meridian_next_mends_v1.json"))))
		{
			UE_LOG(LogTemp, Display, TEXT("[meridian-mends] no list for this city"));
			return;
		}
		FDoc Plan;
		const FRows *Lamps = nullptr, *Any = nullptr;
		FRows Blocks, Ids, Rows;
		if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan) || !Plan
			|| !Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("meridian_mends_v1")
			|| !Plan->TryGetStringField(TEXT("layout"), For) || !Plan->TryGetArrayField(TEXT("lights"), Lamps)
			|| !Plan->TryGetArrayField(TEXT("blocks"), Any) || !Plan->TryGetArrayField(TEXT("block_part_ids"), Any)
			|| !Plan->TryGetArrayField(TEXT("instances"), Any))
		{
			UE_LOG(LogTemp, Error, TEXT("[meridian-mends] REFUSED: the list cannot be read"));
			return;
		}
		if (!For.Equals(Layout, ESearchCase::IgnoreCase))
		{
			UE_LOG(LogTemp, Display, TEXT("[meridian-mends] the list belongs to another layout (%s)"), *For.Left(8));
			return;
		}
		for (const auto& Lamp : *Lamps)
		{
			if (!Mark(Lamp, true)) { UE_LOG(LogTemp, Error, TEXT("[meridian-mends] REFUSED: a lamp is not whole")); return; }
		}
		if (!Resolve(Report, Plan, 0, Blocks, Ids, Rows))
		{
			UE_LOG(LogTemp, Error, TEXT("[meridian-mends] REFUSED: a part is MISSING"));
			return;
		}
		const int32 Count = Rows.Num();
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Append(Report, TEXT("instances"), Rows);
		if (Report->HasTypedField<EJson::Array>(TEXT("lights"))) { Append(Report, TEXT("lights"), *Lamps); }
		UE_LOG(LogTemp, Display, TEXT("[meridian-mends] added %d pieces and %d lamps"), Count, Lamps->Num());
	}
}
