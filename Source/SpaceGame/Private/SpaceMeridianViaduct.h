#pragma once

#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"

// One opt-in layer over the existing Meridian NEXT beams. It appends visual
// instances only. Neither the tracks nor the original bodies are replaced.
namespace SpaceMeridianViaduct
{
	using namespace SpacePlaceLayer;

	inline bool Apply(const FDoc& Report, const FString& Directory)
	{
		FDoc Plan;
		FString Source, Schema;
		const FDoc* High = nullptr;
		const FRows *Parts = nullptr, *Names = nullptr, *Rows = nullptr, *Slopes = nullptr;
		const FRows *Lines = nullptr, *Original = nullptr, *Hosts = nullptr;
		if (!Report || !Report->TryGetObjectField(TEXT("high_line"), High) || !High || !*High
			|| !(*High)->TryGetArrayField(TEXT("lines"), Lines) || Lines->Num() != 6
			|| !Report->TryGetArrayField(TEXT("instances"), Original)
			|| !Report->TryGetArrayField(TEXT("block_part_ids"), Hosts)
			|| !FFileHelper::LoadFileToString(Source, *(Directory / TEXT("meridian_next_viaduct_v1.json")))
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Source), Plan) || !Plan
			|| !Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("meridian_viaduct_v1")
			|| !Plan->TryGetArrayField(TEXT("blocks"), Parts)
			|| !Plan->TryGetArrayField(TEXT("block_part_ids"), Names)
			|| !Plan->TryGetArrayField(TEXT("instances"), Rows) || Rows->Num() != 1519
			|| !Plan->TryGetArrayField(TEXT("slopes"), Slopes) || !Numbers(Slopes, Rows->Num()))
		{
			return false;
		}

		static constexpr int32 Tiles[] = {7, 11, 12, 14, 15, 17, 18, 21, 22, 25, 26};
		static constexpr const TCHAR* Pieces[] = {
			TEXT("band"), TEXT("breather"), TEXT("court"), TEXT("seat"), TEXT("crown"), TEXT("return"),
			TEXT("corridor"), TEXT("foundry"), TEXT("estuary")
		};
		constexpr int32 Skins = UE_ARRAY_COUNT(Tiles);
		constexpr int32 Count = Skins + UE_ARRAY_COUNT(Pieces);
		if (Parts->Num() != Count || Names->Num() != Count) { return false; }
		for (int32 I = 0; I < Count; ++I)
		{
			const FString Id = I < Skins ? FString::Printf(TEXT("hv37_skin%02d"), Tiles[I])
				: FString(TEXT("hv37_")) + Pieces[I-Skins];
			const FString Package = TEXT("/Game/Art/Modular/MeridianViaduct/SM_") + Id;
			if ((*Names)[I]->AsString() != Id || (*Parts)[I]->AsString() != Package + TEXT(".SM_") + Id
				|| Hosts->ContainsByPredicate([&Id](const auto& Item) { return Item->AsString() == Id; }))
			{
				return false;
			}
		}

		// Both deck geometry and placement must match this survey. Fold the
		// integer coordinates, not raw JSON bytes, so cooking, whitespace and
		// platform newline conventions are immaterial. See viaduct/kit.py.
		uint64 Key = 0xcbf29ce484222325ULL;
		auto Word = [&Key](int32 N) { Key = (Key ^ static_cast<uint32>(N)) * 0x100000001b3ULL; };
		auto Position = [&Word](const FRows& Values, int32 Start)
		{
			for (int32 Axis = Start; Axis < Start+3; ++Axis)
			{
				const double Metres = Values[Axis]->AsNumber();
				if (FMath::Abs(Metres) > 5000.) { return false; }
				Word(FMath::RoundToInt(Metres * 1000.));
			}
			return true;
		};
		for (const auto& Item : *Lines)
		{
			const FDoc* Line = nullptr;
			const FRows* Track = nullptr;
			bool bLoop = false;
			if (!Item->TryGetObject(Line) || !Line || !*Line || !(*Line)->TryGetArrayField(TEXT("track"), Track)
				|| !(*Line)->TryGetBoolField(TEXT("closed"), bLoop)) { return false; }
			Word(Track->Num());
			Word(bLoop ? 1 : 0);
			for (const auto& V : *Track)
			{
				const FRows* At = nullptr;
				if (!V->TryGetArray(At) || !Numbers(At, 3) || !Position(*At, 0)) { return false; }
			}
		}
		FRows Blocks, Ids, Extra;
		if (!Resolve(Report, Plan, 0, Blocks, Ids, Extra)) { return false; }
		for (int32 I = 0; I < Extra.Num(); ++I)
		{
			const FRows& Row = (*Rows)[I]->AsArray();
			const double Local = Row[0]->AsNumber();
			const double Yaw = Row[5]->AsNumber();
			const double Pitch = (*Slopes)[I]->AsNumber();
			if (Local < 0. || Local >= Count || Local != static_cast<int32>(Local) || Row[1]->AsNumber() != 0.
				|| FMath::Abs(Yaw) > 180. || FMath::Abs(Pitch) > 4.4) { return false; }
			Word(static_cast<int32>(Local));
			if (!Position(Row, 2)) { return false; }
			Word(FMath::RoundToInt(Yaw * 1.e6));
			Word(FMath::RoundToInt(Pitch * 1.e6));
			if (I < Skins)
			{
				// W06 can have the Tern House pier or the original tile. They
				// share the same structural rail and its original transform.
				const int32 Tile = Tiles[I];
				const FRows* Seat = nullptr;
				int32 Host = INDEX_NONE;
				if (!Original->IsValidIndex(Tile) || !(*Original)[Tile]->TryGetArray(Seat) || !Numbers(Seat, 6)
					|| !(*Seat)[0]->TryGetNumber(Host) || !Hosts->IsValidIndex(Host)) { return false; }
				const FString Id = (*Hosts)[Host]->AsString();
				if (Id != FString::Printf(TEXT("meridian_next_chunk_%02d"), Tile)
					&& !(Tile == 17 && Id == TEXT("th01_pier"))) { return false; }
				for (int32 Axis = 2; Axis < 6; ++Axis)
				{
					if (FMath::Abs((*Seat)[Axis]->AsNumber() - Row[Axis]->AsNumber()) > .0001) { return false; }
				}
			}
			if (Pitch != 0.)
			{
				FRows Tilted = Extra[I]->AsArray();
				Tilted.Add((*Slopes)[I]);
				Extra[I] = MakeShared<FJsonValueArray>(MoveTemp(Tilted));
			}
		}
		if (Key != 0xce555717dbcfcaa5ULL) { return false; }
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Append(Report, TEXT("instances"), Extra);
		UE_LOG(LogTemp, Display, TEXT("[meridian-viaduct] %d tiles, %d meshes, %d visual instances"),
			Skins, Count, Extra.Num());
		return true;
	}
}
