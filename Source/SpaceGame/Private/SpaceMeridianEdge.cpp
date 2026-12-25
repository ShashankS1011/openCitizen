#include "SpaceMeridianEdge.h"

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace SpaceMeridianEdge
{
	using namespace SpacePlaceLayer;

	namespace
	{
		struct FGone { FString Part; FVector At; };
		FDoc List;
		TArray<FGone> Drops;
		TSet<int32> Numbers_;
		bool bStands = false;

		// Until the pair is judged, the edge has to be asked for.
		bool Wanted()
		{
			return FParse::Param(FCommandLine::Get(), TEXT("MeridianEdge")) && !FParse::Param(FCommandLine::Get(), TEXT("PriorEdge"));
		}

		FIntPoint Cell(const FVector& At) { return FIntPoint(FMath::FloorToInt32(At.X), FMath::FloorToInt32(At.Y)); }
	}

	void Read(const FString& Directory, const TCHAR* Layout)
	{
		List.Reset(); Drops.Reset(); Numbers_.Reset(); bStands = false;
		if (!Wanted()) { return; }
		FString Text, Schema, For;
		if (!FFileHelper::LoadFileToString(Text, *(Directory / TEXT("meridian_next_edge_v1.json"))))
		{
			UE_LOG(LogTemp, Display, TEXT("[meridian-edge] no list for this city"));
			return;
		}
		FDoc Plan;
		const FRows *Any = nullptr, *Out = nullptr, *Names = nullptr;
		if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan) || !Plan
			|| !Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("meridian_edge_v1")
			|| !Plan->TryGetStringField(TEXT("layout"), For) || !Plan->TryGetArrayField(TEXT("blocks"), Any)
			|| !Plan->TryGetArrayField(TEXT("block_part_ids"), Any) || !Plan->TryGetArrayField(TEXT("instances"), Any)
			|| !Plan->TryGetArrayField(TEXT("walk_paths"), Any) || !Plan->TryGetArrayField(TEXT("gone_parts"), Names)
			|| !Plan->TryGetArrayField(TEXT("gone"), Out))
		{
			UE_LOG(LogTemp, Error, TEXT("[meridian-edge] REFUSED: the list cannot be read"));
			return;
		}
		if (!For.Equals(Layout, ESearchCase::IgnoreCase))
		{
			UE_LOG(LogTemp, Display, TEXT("[meridian-edge] the list belongs to another layout (%s)"), *For.Left(8));
			return;
		}
		// Each row: number in the layout (-1: a piece of the old city), part, north, west, up.
		Drops.Reserve(Out->Num());
		for (const auto& Item : *Out)
		{
			const FRows* Row = nullptr;
			if (!Item->TryGetArray(Row) || !Numbers(Row, 5) || !Names->IsValidIndex(static_cast<int32>((*Row)[1]->AsNumber())))
			{
				UE_LOG(LogTemp, Error, TEXT("[meridian-edge] REFUSED: a row is not whole"));
				Drops.Reset(); Numbers_.Reset();
				return;
			}
			const int32 Number = static_cast<int32>((*Row)[0]->AsNumber());
			if (Number >= 0) { Numbers_.Add(Number); }
			Drops.Add({(*Names)[static_cast<int32>((*Row)[1]->AsNumber())]->AsString(),
				FVector((*Row)[2]->AsNumber(), (*Row)[3]->AsNumber(), (*Row)[4]->AsNumber())});
		}
		List = Plan;
	}

	const TSet<int32>& Gone() { return Numbers_; }
	bool Stands() { return bStands || List.IsValid(); }

	void Apply(const FDoc& Report)
	{
		if (!List) { return; }
		const FDoc Plan = MoveTemp(List);
		List.Reset();
		FRows Blocks, Ids, Rows;
		const FRows* Placed = nullptr;
		if (!Report->TryGetArrayField(TEXT("instances"), Placed) || !Resolve(Report, Plan, 0, Blocks, Ids, Rows))
		{
			UE_LOG(LogTemp, Error, TEXT("[meridian-edge] REFUSED: a part is MISSING"));
			Numbers_.Reset();
			return;
		}
		// Earlier layers renumber the rows, so a piece is known by its part and its place.
		TMultiMap<FIntPoint, int32> At;
		At.Reserve(Drops.Num());
		for (int32 I = 0; I < Drops.Num(); ++I) { At.Add(Cell(Drops[I].At), I); }
		TBitArray<> Found(false, Drops.Num());
		FRows Kept;
		Kept.Reserve(Placed->Num() + Rows.Num());
		for (const auto& Item : *Placed)
		{
			const auto& Row = Item->AsArray();
			const FVector Where(Row[2]->AsNumber(), Row[3]->AsNumber(), Row[4]->AsNumber());
			const FIntPoint Here = Cell(Where);
			bool bOut = false;
			for (int32 X = -1; X <= 1 && !bOut; ++X)
			{
				for (int32 Y = -1; Y <= 1 && !bOut; ++Y)
				{
					for (auto It = At.CreateConstKeyIterator(Here + FIntPoint(X, Y)); It; ++It)
					{
						const FGone& Drop = Drops[It.Value()];
						if (Found[It.Value()] || !Where.Equals(Drop.At, .05) || Ids[static_cast<int32>(Row[0]->AsNumber())]->AsString() != Drop.Part) { continue; }
						Found[It.Value()] = true;
						bOut = true;
						break;
					}
				}
			}
			if (!bOut) { Kept.Add(Item); }
		}
		const int32 Lost = Drops.Num() - Found.CountSetBits();
		if (Lost * 50 > Drops.Num())
		{
			UE_LOG(LogTemp, Error, TEXT("[meridian-edge] REFUSED: %d of %d pieces to take away are not there"), Lost, Drops.Num());
			Numbers_.Reset();
			return;
		}
		for (int32 I = 0, Said = 0; I < Drops.Num() && Said < 6; ++I)
		{
			if (Found[I]) { continue; }
			++Said;
			UE_LOG(LogTemp, Display, TEXT("[meridian-edge] not there: %s at %.1f %.1f"), *Drops[I].Part, Drops[I].At.X, Drops[I].At.Y);
		}
		const int32 Added = Rows.Num();
		Kept.Append(MoveTemp(Rows));
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Report->SetArrayField(TEXT("instances"), MoveTemp(Kept));
		const FRows& Ways = Plan->GetArrayField(TEXT("walk_paths"));
		if (Report->HasTypedField<EJson::Array>(TEXT("walk_paths"))) { Append(Report, TEXT("walk_paths"), Ways); }
		bStands = true;
		UE_LOG(LogTemp, Display, TEXT("[meridian-edge] took %d pieces away (%d not found), added %d and %d ways"),
			Drops.Num() - Lost, Lost, Added, Ways.Num());
		Drops.Reset();
	}
}
