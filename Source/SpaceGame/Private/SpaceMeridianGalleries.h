#pragma once

#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"

// Opt-in detailing of the canal houses and the west court of Meridian NEXT.
// Stage a copy of the existing rows. If even one backing wall or footing has
// moved, retain the working street layout and leave all existing slots alone.
namespace SpaceMeridianGalleries
{
	using namespace SpacePlaceLayer;

	inline bool Apply(const FDoc& Report, const FString& Directory)
	{
		FDoc Plan;
		FString Source, Schema;
		int32 CivicStart = 0;
		const FRows *Original = nullptr, *Hosts = nullptr, *Anchors = nullptr, *Rows = nullptr;
		const FRows *Parts = nullptr, *Names = nullptr, *Required = nullptr, *Scales = nullptr;
		if (!Report || !Report->TryGetArrayField(TEXT("instances"), Original)
			|| !Report->TryGetArrayField(TEXT("block_part_ids"), Hosts)
			|| !FFileHelper::LoadFileToString(Source, *(Directory / TEXT("meridian_next_galleries_v1.json")))
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Source), Plan) || !Plan
			|| !Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("meridian_galleries_v1")
			|| !Plan->TryGetArrayField(TEXT("blocks"), Parts)
			|| !Plan->TryGetArrayField(TEXT("block_part_ids"), Names)
			|| !Plan->TryGetArrayField(TEXT("required"), Required)
			|| !Plan->TryGetArrayField(TEXT("survey"), Anchors) || Anchors->Num() != 34
			|| !Plan->TryGetArrayField(TEXT("instances"), Rows) || Rows->Num() != 475
			|| !Plan->TryGetArrayField(TEXT("scales"), Scales) || !Numbers(Scales, Rows->Num())
			|| !Plan->TryGetNumberField(TEXT("civic_start"), CivicStart) || CivicStart != 265)
		{
			return false;
		}

		// Pair each basin, ramp, tray, raised bed and quay with its own proxy.
		// The other mounts keep the original hull under the new details.
		constexpr int32 Solids = 8;
		static constexpr const TCHAR* Kinds[] = {
			TEXT("mg39_sun"), TEXT("mg39_lee"), TEXT("mg39_south"), TEXT("mg39_north"), TEXT("mg39_tray"),
			TEXT("mg39_rill"), TEXT("mg39_run"), TEXT("mg39_tide"), TEXT("mg39_v_rain"), TEXT("mg39_v_root"),
			TEXT("mg39_v_dial"), TEXT("mg39_v_post"), TEXT("mg39_v_helix"), TEXT("mg39_v_oriel"),
			TEXT("mg39_v_watch"), TEXT("mg39_v_loft"), TEXT("mg39_v_folio"), TEXT("mg39_v_basin"),
			TEXT("mg39_v_strand"), TEXT("mg39_v_maiden"), TEXT("mg39_v_mallow"), TEXT("mg39_v_mat"),
			TEXT("mg39_v_clover"), TEXT("mg39_v_quince"), TEXT("mg39_v_broom")
		};
		constexpr int32 Count = UE_ARRAY_COUNT(Kinds);
		if (Parts->Num() != Count || Names->Num() != Count || Required->Num() != Solids) { return false; }
		for (int32 I = 0; I < Count; ++I)
		{
			const FString Id = Kinds[I];
			const FString Package = TEXT("/Game/Art/Modular/MeridianGalleries/SM_") + Id;
			if (!(*Names)[I] || (*Names)[I]->AsString() != Id
				|| !(*Parts)[I] || (*Parts)[I]->AsString() != Package + TEXT(".SM_") + Id
				|| (I < Solids && (!(*Required)[I] || (*Required)[I]->AsString() != Package + TEXT("_c")))
				|| Hosts->ContainsByPredicate([&Id](const auto& V) { return V && V->AsString() == Id; }))
			{
				return false;
			}
		}

		// Match kit.fingerprint. Survey, replacements, parent indices, plant
		// scales and all local poses are a single layout with 10 μm precision.
		uint64 Key = 14695981039346656037ULL;
		auto Word = [&Key](double X)
		{
			if (!FMath::IsFinite(X) || FMath::Abs(X) > 150000.) { return false; }
			Key = (Key ^ static_cast<uint64>(FMath::RoundToInt64(X * 100000.))) * 1099511628211ULL;
			return true;
		};
		auto Fold = [&Word](const FRows& Values)
		{
			for (const auto& V : Values) { if (!Word(V->AsNumber())) { return false; } }
			return true;
		};
		Word(CivicStart);
		FRows Result = *Original;
		FRows WestBed;
		int32 Previous = INDEX_NONE;
		int32 Refit = 0;
		for (const auto& Anchor : *Anchors)
		{
			const FDoc* Edit = nullptr;
			const FRows *From = nullptr, *To = nullptr, *Old = nullptr;
			FString Part;
			int32 Host = INDEX_NONE, Slot = INDEX_NONE;
			if (!Anchor || !Anchor->TryGetObject(Edit) || !Edit || !*Edit
				|| !(*Edit)->TryGetNumberField(TEXT("host"), Host) || !Original->IsValidIndex(Host)
				|| Host <= Previous || !(*Edit)->TryGetStringField(TEXT("part"), Part) || Part.Len() > 96
				|| !(*Edit)->TryGetArrayField(TEXT("before"), From) || !(*Edit)->TryGetArrayField(TEXT("after"), To)
				|| !(*Original)[Host] || !(*Original)[Host]->TryGetArray(Old) || (!Numbers(Old, 6) && !Numbers(Old, 9))
				|| !Numbers(From, Old->Num()-2) || (!To->IsEmpty() && !Numbers(To, From->Num()))
				|| !(*Old)[0]->TryGetNumber(Slot) || !Hosts->IsValidIndex(Slot) || !(*Hosts)[Slot])
			{
				return false;
			}
			const FString Current = (*Hosts)[Slot]->AsString();
			// The hotel and the base east tile have the same external slab.
			if (Part != Current && !(Host == 17 && Current == TEXT("th01_pier"))) { return false; }
			for (int32 J = 0; J < From->Num(); ++J)
			{
				if (FMath::Abs((*Old)[J+2]->AsNumber() - (*From)[J]->AsNumber()) > 0.00001) { return false; }
			}
			Previous = Host;
			if (!Word(Host) || !Word(Part.Len())) { return false; }
			for (int32 J = 0; J < Part.Len(); ++J) { if (!Word(Part[J])) { return false; } }
			if (!Word(From->Num()) || !Fold(*From) || !Word(To->Num()) || !Fold(*To)) { return false; }
			if (To->IsEmpty()) { continue; }
			FRows Changed{(*Old)[0], (*Old)[1]};
			Changed.Append(*To);
			Result[Host] = MakeShared<FJsonValueArray>(MoveTemp(Changed));
			if (Host == 20633) { WestBed = *To; }
			++Refit;
		}
		for (int32 I = 0; I < Rows->Num(); ++I)
		{
			const FRows* Row = nullptr;
			const double Scale = (*Scales)[I]->AsNumber();
			if (!(*Rows)[I] || !(*Rows)[I]->TryGetArray(Row) || !Numbers(Row, 6)
				|| !Fold(*Row) || !Word(Scale) || Scale < 0.39 || Scale > 1.33) { return false; }
		}
		if (Key != 0x491aca8527dd2b5fULL || !Numbers(&WestBed, 4)) { return false; }

		// Appended rows have no fixed index. Locate them by part and exact
		// surveyed transform. The olive trim is optional, as is the entire
		// upper planting pass if the Civic court has not been installed.
		const auto Find = [Hosts](const TCHAR* Part)
		{
			return Hosts->IndexOfByPredicate([Part](const auto& V) { return V && V->AsString() == Part; });
		};
		const int32 Crown = Find(TEXT("mf01_olive"));
		const int32 Letter = Find(TEXT("sl01_letter"));
		const int32 StreetOlive = Find(TEXT("mkhs_sculpted_olive_tree_planter_3m"));
		const int32 Court = Find(TEXT("cp36_grove"));
		int32 Post = 0, Olive = 0, Planted = 0, Companion = 0;
		for (int32 I = 0; I < Original->Num(); ++I)
		{
			const FRows* Old = nullptr;
			int32 PartIndex = INDEX_NONE;
			if (!(*Original)[I] || !(*Original)[I]->TryGetArray(Old) || !Old || Old->IsEmpty()
				|| !(*Old)[0] || !(*Old)[0]->TryGetNumber(PartIndex) || PartIndex < 0) { return false; }
			if (PartIndex != Crown && PartIndex != Letter && PartIndex != StreetOlive && PartIndex != Court) { continue; }
			if (!Numbers(Old, 6) && !Numbers(Old, 9)) { return false; }
			auto At = [Old](double X, double Y, double Z, double Turn)
			{
				return (Old->Num() == 6 || ((*Old)[6]->AsNumber() == 0. && (*Old)[7]->AsNumber() == 0.
					&& (*Old)[8]->AsNumber() == 1.))
					&& FMath::Abs((*Old)[2]->AsNumber()-X) < 0.00001 && FMath::Abs((*Old)[3]->AsNumber()-Y) < 0.00001
					&& FMath::Abs((*Old)[4]->AsNumber()-Z) < 0.00001 && FMath::Abs((*Old)[5]->AsNumber()-Turn) < 0.00001;
			};
			if (PartIndex == Letter && At(-61.06, 348.5, 3.64, -90.)) { ++Post; }
			if (PartIndex == StreetOlive && At(-60.12, 337.262, 3.64, -31.)) { ++Olive; }
			if (PartIndex == Court && At(32.32, 343.28, 3.5, 0.)) { ++Planted; }
			if (PartIndex == Crown && At(-68.65, 285.76, 3.845, 270.))
			{
				FRows Moved{(*Old)[0], (*Old)[1]};
				Moved.Append(WestBed);
				Result[I] = MakeShared<FJsonValueArray>(MoveTemp(Moved));
				++Companion;
			}
		}
		if (Post != 1 || Olive != 1 || Planted != int32(Court != INDEX_NONE)
			|| Companion != int32(Crown != INDEX_NONE)) { return false; }

		FRows Blocks, Ids, Extra;
		if (!Resolve(Report, Plan, Solids, Blocks, Ids, Extra)) { return false; }
		const int32 Active = Planted ? Extra.Num() : CivicStart;
		Result.Reserve(Result.Num()+Active);
		for (int32 I = 0; I < Active; ++I)
		{
			if ((*Scales)[I]->AsNumber() == 1.) { Result.Add(Extra[I]); continue; }
			FRows Plant = Extra[I]->AsArray();
			Plant.Add(MakeShared<FJsonValueNumber>(0.));
			Plant.Add(MakeShared<FJsonValueNumber>(0.));
			Plant.Add((*Scales)[I]);
			Result.Add(MakeShared<FJsonValueArray>(MoveTemp(Plant)));
		}
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Report->SetArrayField(TEXT("instances"), MoveTemp(Result));
		UE_LOG(LogTemp, Display, TEXT("[meridian-galleries] west and east screens=6 refit=%d companion=%d court=%d placed=%d"),
			Refit, Companion, Planted, Active);
		return true;
	}
}
