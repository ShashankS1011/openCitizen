#pragma once

#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"

// Fixed outfits for two existing sections of the waterfront. All objects are
// additive. The existing pier, public stair, berths and sailing routes remain
// the authoritative geometry. Only the three existing garden meshes have
// collision disabled, through the earlier MeridianCivic plant policy.
namespace SpaceMeridianHarbour
{
	using namespace SpacePlaceLayer;

	inline bool Apply(const FDoc& Report, const FString& Directory, bool bLamps)
	{
		FDoc Plan;
		FString Source, Schema;
		const FDoc *Line = nullptr, *Ferry = nullptr;
		const FRows *Traffic = nullptr, *Courses = nullptr, *Original = nullptr, *Hosts = nullptr;
		const FRows *Parts = nullptr, *Names = nullptr, *Rows = nullptr, *Required = nullptr, *Lights = nullptr;
		if (!Report || !Report->TryGetObjectField(TEXT("high_line"), Line) || !Line || !*Line
			|| !(*Line)->TryGetArrayField(TEXT("harbour_traffic"), Traffic) || Traffic->Num() != 6
			|| !(*Line)->TryGetObjectField(TEXT("scenic"), Ferry) || !Ferry || !*Ferry
			|| !(*Ferry)->TryGetArrayField(TEXT("departures"), Courses) || Courses->Num() != 2
			|| !Report->TryGetArrayField(TEXT("instances"), Original)
			|| !Report->TryGetArrayField(TEXT("block_part_ids"), Hosts)
			|| !FFileHelper::LoadFileToString(Source, *(Directory / TEXT("meridian_next_harbour_v1.json")))
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Source), Plan) || !Plan
			|| !Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("meridian_harbour_v1")
			|| !Plan->TryGetArrayField(TEXT("blocks"), Parts)
			|| !Plan->TryGetArrayField(TEXT("block_part_ids"), Names)
			|| !Plan->TryGetArrayField(TEXT("required"), Required)
			|| !Plan->TryGetArrayField(TEXT("lights"), Lights) || Lights->Num() != 9
			|| !Plan->TryGetArrayField(TEXT("instances"), Rows) || Rows->Num() != 48)
		{
			return false;
		}

		for (int32 Tile : {14, 17})
		{
			// The Tern House replacement and original east tile have identical
			// support walls, walkways and external deck. Check both positions.
			const FRows* Seat = nullptr;
			int32 Host = INDEX_NONE;
			if (!Original->IsValidIndex(Tile) || !(*Original)[Tile]->TryGetArray(Seat) || !Numbers(Seat, 6)
				|| !(*Seat)[0]->TryGetNumber(Host) || !Hosts->IsValidIndex(Host)
				|| (*Seat)[2]->AsNumber() != (Tile == 14 ? -450. : 450.) || (*Seat)[3]->AsNumber() != 450.
				|| (*Seat)[4]->AsNumber() != 0. || (*Seat)[5]->AsNumber() != 0.) { return false; }
			const FString Id = (*Hosts)[Host]->AsString();
			if (Id != FString::Printf(TEXT("meridian_next_chunk_%02d"), Tile)
				&& !(Tile == 17 && Id == TEXT("th01_pier"))) { return false; }
		}

		constexpr int32 Solids = 14;
		static constexpr const TCHAR* Kinds[] = {
			TEXT("hp38_steps"), TEXT("hp38_wing"), TEXT("hp38_tide"), TEXT("hp38_davit"),
			TEXT("hp38_hoist"), TEXT("hp38_canal"), TEXT("hp38_braces"), TEXT("hp38_return"),
			TEXT("hp38_keys"), TEXT("hp38_crest"), TEXT("hp38_forebay"), TEXT("hp38_seagate"),
			TEXT("hp38_littoral"), TEXT("hp38_shelf"),
			TEXT("cp36_plant_iris"), TEXT("cp36_plant_rush"), TEXT("cp36_plant_cascade")
		};
		constexpr int32 Count = UE_ARRAY_COUNT(Kinds);
		if (Parts->Num() != Count || Names->Num() != Count || Required->Num() != Solids) { return false; }
		for (int32 I = 0; I < Count; ++I)
		{
			const FString Id = Kinds[I];
			const FString Folder = I < Solids ? TEXT("MeridianHarbour") : TEXT("MeridianCivic");
			const FString Package = TEXT("/Game/Art/Modular/") + Folder + TEXT("/SM_") + Id;
			if ((*Names)[I]->AsString() != Id || (*Parts)[I]->AsString() != Package + TEXT(".SM_") + Id
				|| (I < Solids && ((*Required)[I]->AsString() != Package + TEXT("_c")
					|| Hosts->ContainsByPredicate([&Id](const auto& V) { return V->AsString() == Id; }))))
			{
				return false;
			}
		}

		// Do not append collision if boats have drifted into the new pieces. The
		// plan holds the lanes it was surveyed with. They follow the curve of the
		// sea, so a larger world lifts their far ends a little: that is allowed.
		constexpr double SideM = .05, HeightM = .5;
		const FRows* Lanes = nullptr;
		if (!Plan->TryGetArrayField(TEXT("lanes"), Lanes) || Lanes->Num() != Traffic->Num() + Courses->Num())
		{
			UE_LOG(LogTemp, Error, TEXT("[meridian-harbour] REFUSED: the plan has no surveyed lanes"));
			return false;
		}
		double Side = 0., Height = 0.;
		for (int32 I = 0; I < Lanes->Num(); ++I)
		{
			const FRows *Track = nullptr, *Survey = nullptr;
			if (I < Traffic->Num())
			{
				const FDoc* Entry = nullptr;
				if (!(*Traffic)[I]->TryGetObject(Entry) || !Entry || !*Entry || !(*Entry)->TryGetArrayField(TEXT("track"), Track)) { return false; }
			}
			else if (!(*Courses)[I - Traffic->Num()]->TryGetArray(Track)) { return false; }
			if (!Track || !(*Lanes)[I]->TryGetArray(Survey) || !Survey || Survey->Num() != Track->Num())
			{
				UE_LOG(LogTemp, Error, TEXT("[meridian-harbour] REFUSED: sailing lane %d has another number of points"), I);
				return false;
			}
			for (int32 J = 0; J < Track->Num(); ++J)
			{
				const FRows *A = nullptr, *B = nullptr;
				if (!(*Track)[J]->TryGetArray(A) || !Numbers(A, I < Traffic->Num() ? 3 : 4) || !(*Survey)[J]->TryGetArray(B) || !Numbers(B, 3)) { return false; }
				Side = FMath::Max(Side, FMath::Sqrt(FMath::Square((*A)[0]->AsNumber() - (*B)[0]->AsNumber()) + FMath::Square((*A)[1]->AsNumber() - (*B)[1]->AsNumber())));
				Height = FMath::Max(Height, FMath::Abs((*A)[2]->AsNumber() - (*B)[2]->AsNumber()));
			}
		}
		if (Side > SideM || Height > HeightM)
		{
			UE_LOG(LogTemp, Error, TEXT("[meridian-harbour] REFUSED: the sailing lanes moved %.2f m sideways, %.2f m in height"), Side, Height);
			return false;
		}

		// The pieces and lamps themselves are fixed. See harbour/kit.py.
		uint64 Key = 0xcbf29ce484222325ULL;
		auto Word = [&Key](int32 N) { Key = (Key ^ static_cast<uint32>(N)) * 0x100000001b3ULL; };
		auto Fold = [&Word](const FRows& List, int32 Width)
		{
			Word(List.Num());
			for (const auto& Item : List)
			{
				const FRows* Point = nullptr;
				if (!Item || !Item->TryGetArray(Point) || !Numbers(Point, Width)) { return false; }
				for (const auto& Coord : *Point)
				{
					const double Value = Coord->AsNumber();
					if (FMath::Abs(Value) > 5000.) { return false; }
					Word(FMath::RoundToInt(Value * 1.e5));
				}
			}
			return true;
		};
		if (!Fold(*Rows, 6)) { return false; }
		for (const auto& Item : *Lights)
		{
			const FRows* Panels = nullptr;
			const FDoc* Lamp = nullptr;
			bool bShadow = true;
			if (!Item || !Mark(Item, true) || !Item->AsObject()->TryGetArrayField(TEXT("panels"), Panels)
				|| Panels->Num() != 1 || !(*Panels)[0]->TryGetObject(Lamp) || !Lamp || !*Lamp
				|| !(*Lamp)->TryGetBoolField(TEXT("shadow"), bShadow) || bShadow) { return false; }
			const FRows Points{Item->AsObject()->TryGetField(TEXT("point")), (*Lamp)->TryGetField(TEXT("point"))};
			if (!Fold(Points, 3)) { return false; }
		}
		if (Key != 0x4068630440fbd122ULL)
		{
			UE_LOG(LogTemp, Error, TEXT("[meridian-harbour] REFUSED: the pieces or lamps of the plan were changed (%016llx)"), Key);
			return false;
		}

		FRows Blocks, Ids, Extra;
		if (!Resolve(Report, Plan, Solids, Blocks, Ids, Extra)) { return false; }
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Append(Report, TEXT("instances"), Extra);
		if (bLamps) { Append(Report, TEXT("lights"), *Lights); }
		UE_LOG(LogTemp, Display, TEXT("[meridian-harbour] %d paired meshes, %d instances including planting, %d lamps; lanes within %.2f m sideways, %.2f m in height"),
			Solids, Extra.Num(), bLamps ? Lights->Num() : 0, Side, Height);
		return true;
	}
}
