#include "SpaceSaffronMarket.h"

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"

namespace SpaceSaffronMarket
{
	using SpacePlaceLayer::FDoc;
	using SpacePlaceLayer::FRows;
	using SpacePlaceLayer::Numbers;

	static void FitStationWindows(const FDoc& Report, FRows& Blocks)
	{
		// The station retains the separate glass, sill, floor and door
		// controls. Only the three opaque spans meeting the kiosks get
		// the frame with its trim terminated at the shop opening.
		const FString Path = TEXT("/Game/Art/Modular/SaffronMarket/SM_sm01_shopfront");
		const FRows *Source = nullptr, *Parts = nullptr;
		if (!FPackageName::DoesPackageExist(Path) || !FPackageName::DoesPackageExist(Path+TEXT("_c"))
			|| !Report->TryGetArrayField(TEXT("instances"), Source) || !Report->TryGetArrayField(TEXT("block_part_ids"), Parts)
			|| Parts->Num() != Blocks.Num()) { return; }
		const auto Find = [Parts](const TCHAR* Kind)
		{
			return Parts->IndexOfByPredicate([Kind](const auto& P) { return P->AsString() == Kind; });
		};
		const int32 Gallery = Find(TEXT("od01_gallery"));
		const int32 Tea = Find(TEXT("od01_tea"));
		const int32 Mail = Find(TEXT("od01_post"));
		if (Gallery < 0 || Tea < 0 || Mail < 0) { return; }
		TArray<double> Shops;
		for (const auto& Value : *Source)
		{
			const FRows* Row = nullptr;
			if (!Value->TryGetArray(Row) || Row->Num() < 6) { return; }
			const double Kind = (*Row)[0]->AsNumber();
			if ((Kind == Tea || Kind == Mail) && FMath::Abs((*Row)[3]->AsNumber()-68.) < .01)
			{
				Shops.Add((*Row)[2]->AsNumber());
			}
		}
		if (Shops.Num() != 2) { return; }
		int32 Changed = 0;
		FRows Rows = *Source;
		for (auto& Value : Rows)
		{
			const FRows& Row = Value->AsArray();
			if (Row[0]->AsNumber() != Gallery || FMath::Abs(Row[3]->AsNumber()-74.) > .01
				|| !Shops.ContainsByPredicate([&Row](double X) { return FMath::Abs(X-Row[2]->AsNumber()) < 6.1; })) { continue; }
			FRows NewRow = Row;
			NewRow[0] = MakeShared<FJsonValueNumber>(Blocks.Num());
			Value = MakeShared<FJsonValueArray>(MoveTemp(NewRow));
			++Changed;
		}
		if (Changed != 3) { return; }
		FRows Names = *Parts;
		Names.Add(MakeShared<FJsonValueString>(TEXT("sm01_shopfront")));
		Blocks.Add(MakeShared<FJsonValueString>(Path+TEXT(".SM_sm01_shopfront")));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Names));
		Report->SetArrayField(TEXT("instances"), MoveTemp(Rows));
	}

	void OpenCounters(const FString& Name, const FDoc& Report)
	{
		if ((Name != TEXT("meridian_next_v2") && Name != TEXT("orbit_highport") && Name != TEXT("orbit_anchorage"))
			|| FParse::Param(FCommandLine::Get(), TEXT("LegacySaffron"))) { return; }
		const FRows* Paths = nullptr;
		const FString Open = TEXT("/Game/Art/Modular/SaffronMarket/SM_sm01_counter");
		if (!Report->TryGetArrayField(TEXT("blocks"), Paths) || !FPackageName::DoesPackageExist(Open)
			|| !FPackageName::DoesPackageExist(Open+TEXT("_c"))) { return; }
		const FString Previous = TEXT("/Game/Art/Modular/OrbitalDecks/SM_mkhs_upscale_cocktail_bar_4m.SM_mkhs_upscale_cocktail_bar_4m");
		FRows Blocks = *Paths;
		if (Name.StartsWith(TEXT("orbit_"))) { FitStationWindows(Report, Blocks); }
		for (auto& Entry : Blocks)
		{
			FString Path;
			if (Entry->TryGetString(Path) && Path == Previous)
			{
				// Keep the original interaction definition ID for the furniture.
				// Build recognises the installed asset and skips just the middle seat.
				Entry = MakeShared<FJsonValueString>(Open+TEXT(".SM_sm01_counter"));
			}
		}
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
	}

	static bool Matches(const FDoc& Report, const FDoc& Plan, int32 Terrace)
	{
		FString Schema, Name, Base;
		int32 Seed = 0, Expected = 0, Original = 0;
		if (!Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("saffron_market_v1")
			|| !Plan->TryGetStringField(TEXT("base_version"), Base) || !Report->TryGetStringField(TEXT("version"), Name)
			|| Name != Base || !Report->TryGetNumberField(TEXT("seed"), Seed)
			|| !Plan->TryGetNumberField(TEXT("base_seed"), Expected) || Seed != Expected
			|| !Report->TryGetNumberField(TEXT("seeded_staff_count"), Original) || Original != 141)
		{
			return false;
		}
		for (const TCHAR* Key : {TEXT("blocks"), TEXT("block_part_ids"), TEXT("instances"),
			TEXT("npc_spots"), TEXT("walk_paths"), TEXT("lights")})
		{
			const FRows *Host = nullptr, *Added = nullptr;
			if (!Report->TryGetArrayField(Key, Host) || Host->IsEmpty()
				|| !Plan->TryGetArrayField(Key, Added) || Added->IsEmpty()) { return false; }
		}
		const FDoc* Transit = nullptr;
		const FRows *Fares = nullptr, *Added = nullptr;
		const int32 Existing = Report->GetArrayField(TEXT("npc_spots")).Num()-Terrace;
		if ((Existing != 149 && Existing != 170)
			|| !Report->TryGetObjectField(TEXT("high_line"), Transit)
			|| !(*Transit)->TryGetArrayField(TEXT("transfers"), Fares)
			|| !Plan->TryGetArrayField(TEXT("transfers"), Added) || Added->Num() != 2) { return false; }
		for (const auto& Entry : *Added)
		{
			const FDoc* Link = nullptr;
			if (!Entry->TryGetObject(Link) || !(*Link)->HasTypedField<EJson::String>(TEXT("label"))) { return false; }
			for (const TCHAR* Key : {TEXT("reader"), TEXT("arrival"), TEXT("heading")})
			{
				const FRows* At = nullptr;
				if (!(*Link)->TryGetArrayField(Key, At) || !Numbers(At,3)) { return false; }
			}
		}
		return SpacePlaceLayer::CheckPeople(Plan, Report, TEXT("saffron_"));
	}

	static bool FitCounters(const FDoc& Report, const FDoc& Plan, FRows& Staff)
	{
		const FRows* Edits = nullptr;
		if (!Plan->TryGetArrayField(TEXT("staff_updates"), Edits) || Edits->Num() != 2) { return false; }
		Staff = Report->GetArrayField(TEXT("npc_spots"));
		for (int32 J = 0; J < 2; ++J)
		{
			const FDoc *Edit = nullptr, *Old = nullptr, *New = nullptr;
			const FRows *A = nullptr, *B = nullptr;
			FString Role, NewRole;
			int32 Slot = INDEX_NONE;
			if (!(*Edits)[J]->TryGetObject(Edit) || !(*Edit)->TryGetNumberField(TEXT("index"), Slot)
				|| Slot != (J == 0 ? 70 : 83) || !Staff.IsValidIndex(Slot) || !Staff[Slot]->TryGetObject(Old)
				|| !(*Old)->TryGetStringField(TEXT("role"), Role)
				|| !(*Old)->TryGetArrayField(TEXT("point"), A) || !Numbers(A,3)
				|| !(*Edit)->TryGetArrayField(TEXT("previous"), B) || !Numbers(B,3)
				|| !(*Edit)->TryGetObjectField(TEXT("replacement"), New)
				|| !(*New)->TryGetStringField(TEXT("role"), NewRole) || Role != NewRole
				|| !SpacePlaceLayer::Mark((*Edit)->GetField<EJson::Object>(TEXT("replacement"))))
			{
				return false;
			}
			for (int32 I = 0; I < 3; ++I)
			{
				if (FMath::Abs((*A)[I]->AsNumber()-(*B)[I]->AsNumber()) > .011) { return false; }
			}
			Staff[Slot] = MakeShared<FJsonValueObject>(*New);
		}
		return true;
	}

	static int32 QuayService(const FDoc& Report, const FDoc& Plan, int32 ConcordCount)
	{
		const FDoc* Details = nullptr;
		if (!Plan->TryGetObjectField(TEXT("quay_service"), Details)) { return 0; }
		for (const TCHAR* Key : {TEXT("blocks"), TEXT("block_part_ids"), TEXT("instances"),
			TEXT("npc_spots"), TEXT("walk_paths"), TEXT("lights")})
		{
			const FRows* Values = nullptr;
			if (!(*Details)->TryGetArrayField(Key, Values) || Values->IsEmpty()) { return 0; }
		}
		FRows Blocks, Ids, Rows;
		if (!SpacePlaceLayer::CheckPeople(*Details, Report, TEXT("parcels_"))
			|| !SpacePlaceLayer::Resolve(Report, *Details, 11, Blocks, Ids, Rows)) { return 0; }
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		SpacePlaceLayer::Append(Report, TEXT("instances"), Rows);
		for (const TCHAR* Key : {TEXT("walk_paths"), TEXT("lights")})
		{
			SpacePlaceLayer::Append(Report, Key, (*Details)->GetArrayField(Key));
		}
		FRows Staff = Report->GetArrayField(TEXT("npc_spots"));
		const FRows& Added = (*Details)->GetArrayField(TEXT("npc_spots"));
		Staff.Insert(Added, Staff.Num()-ConcordCount);
		Report->SetArrayField(TEXT("npc_spots"), MoveTemp(Staff));
		UE_LOG(LogTemp, Display, TEXT("[saffron] Capital Quay service, %d residents and %d instances"), Added.Num(), Rows.Num());
		return Added.Num();
	}

	int32 Apply(const FString& Name, const FString& Folder, const FDoc& Report, int32 ConcordCount)
	{
		if (Name != TEXT("meridian_next_v2") || FParse::Param(FCommandLine::Get(), TEXT("LegacySaffron"))) { return 0; }
		FString Text;
		FDoc Plan;
		FRows Blocks, Ids, Rows, Staff;
		const FString Source = FPaths::Combine(Folder, TEXT("meridian_next_saffron_v1.json"));
		if (!FFileHelper::LoadFileToString(Text, *Source)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan) || !Plan
			|| !Matches(Report, Plan, ConcordCount) || !FitCounters(Report, Plan, Staff)
			|| !SpacePlaceLayer::Resolve(Report, Plan, 49, Blocks, Ids, Rows))
		{
			UE_LOG(LogTemp, Display, TEXT("[saffron] optional layer unavailable, retaining original stops"));
			return 0;
		}
		const bool bCapital = Staff.Num()-ConcordCount == 170;
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		SpacePlaceLayer::Append(Report, TEXT("instances"), Rows);
		for (const TCHAR* Key : {TEXT("walk_paths"), TEXT("lights")})
		{
			SpacePlaceLayer::Append(Report, Key, Plan->GetArrayField(Key));
		}
		SpacePlaceLayer::Append(Report->GetObjectField(TEXT("high_line")), TEXT("transfers"), Plan->GetArrayField(TEXT("transfers")));
		SpacePlaceLayer::MergeMarkers(Report, Plan);
		const FRows& Added = Plan->GetArrayField(TEXT("npc_spots"));
		Staff.Insert(Added, Staff.Num()-ConcordCount);
		Report->SetArrayField(TEXT("npc_spots"), MoveTemp(Staff));
		UE_LOG(LogTemp, Display, TEXT("[saffron] Neon Market ready, %d residents and %d instances"), Added.Num(), Rows.Num());
		return Added.Num() + (bCapital ? QuayService(Report, Plan, ConcordCount) : 0);
	}
}
