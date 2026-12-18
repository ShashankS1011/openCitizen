#include "SpaceMeridianArchive.h"

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"
#include "SpaceMeridianReading.h"

namespace SpaceMeridianArchive
{
	using namespace SpacePlaceLayer;

	FString AssetPath(int32 Index)
	{
		check(Index >= 0 && Index < Count);
		return FString::Printf(TEXT("/Game/Art/Modular/MeridianFinishes/Archive/SM_%s.SM_%s"),
			Modules[Index], Modules[Index]);
	}

	static bool AtLibrary(const FRows* Row)
	{
		return Numbers(Row, 6) && (*Row)[1]->AsNumber() == 0. &&
			FVector((*Row)[2]->AsNumber(), (*Row)[3]->AsNumber(), (*Row)[4]->AsNumber()).Equals(Datum(), .0001) &&
			FMath::Abs((*Row)[5]->AsNumber()) < .0001;
	}

	// A valid NEXT map can still be using the old pavilion, or be missing a
	// companion layer. Require one exact host for the table, press and rails.
	static bool Fitted(const FDoc& Report)
	{
		const FRows& Names = Report->GetArrayField(TEXT("block_part_ids"));
		TSet<int32> Anchors;
		for (const TCHAR* Host : {TEXT("sl01_pavilion"), TEXT("sl01_pavilion_glass"), TEXT("sl01_library"),
			TEXT("mf01_reading"), TEXT("mf01_canopy"), TEXT("mf01_portico")})
		{
			const int32 Index = Names.IndexOfByPredicate([Host](const auto& V) { return V->AsString() == Host; });
			if (Index == INDEX_NONE) { return false; }
			Anchors.Add(Index);
		}
		TSet<int32> Seen;
		for (const auto& Item : Report->GetArrayField(TEXT("instances")))
		{
			const FRows* Row = nullptr;
			int32 Index = INDEX_NONE;
			if (!Item->TryGetArray(Row) || Row->IsEmpty() || !(*Row)[0]->TryGetNumber(Index) ||
				!Anchors.Contains(Index)) { continue; }
			if (Seen.Contains(Index) || !AtLibrary(Row)) { return false; }
			Seen.Add(Index);
		}
		return Seen.Num() == Anchors.Num();
	}

	static bool Ready(const FDoc& Plan)
	{
		FString Schema, Site;
		if (!Plan || !Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("meridian_archive_v1") ||
			!Plan->TryGetStringField(TEXT("site"), Site) || Site != TEXT("meridian_next_v2")) { return false; }
		const FRows *Blocks = nullptr, *Ids = nullptr, *Rows = nullptr, *Packages = nullptr, *Lamps = nullptr;
		if (!Plan->TryGetArrayField(TEXT("blocks"), Blocks) || Blocks->Num() != Count ||
			!Plan->TryGetArrayField(TEXT("block_part_ids"), Ids) || Ids->Num() != Count ||
			!Plan->TryGetArrayField(TEXT("instances"), Rows) || Rows->Num() != Count ||
			!Plan->TryGetArrayField(TEXT("required"), Packages) || Packages->Num() != Count ||
			!Plan->TryGetArrayField(TEXT("lights"), Lamps) || Lamps->Num() != 4) { return false; }
		for (int32 I = 0; I < Count; ++I)
		{
			FString Path, Id, Package;
			const FRows* Row = nullptr;
			if (!(*Ids)[I]->TryGetString(Id) || Id != Modules[I] ||
				!(*Blocks)[I]->TryGetString(Path) || Path != AssetPath(I) ||
				!(*Packages)[I]->TryGetString(Package) || Package != FPackageName::ObjectPathToPackageName(Path) ||
				!(*Rows)[I]->TryGetArray(Row) || !AtLibrary(Row) || (*Row)[0]->AsNumber() != I) { return false; }
		}
		for (const auto& Light : *Lamps)
		{
			if (!Mark(Light, true)) { return false; }
		}
		return true;
	}

	void Apply(const FString& Directory, const FDoc& Report)
	{
		const bool bReading = FParse::Param(FCommandLine::Get(), TEXT("MeridianReading"));
		if (!bReading && !FParse::Param(FCommandLine::Get(), TEXT("MeridianArchive"))) { return; }
		FString Source;
		FDoc Plan;
		FRows Blocks, Ids, Extra;
		if (!FFileHelper::LoadFileToString(Source, *(Directory / TEXT("meridian_next_archive_v1.json"))) ||
			!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Source), Plan) ||
			!Ready(Plan) || !Fitted(Report) ||
			!Resolve(Report, Plan, Count, Blocks, Ids, Extra) ||
			Ids.Num() != Count + Report->GetArrayField(TEXT("block_part_ids")).Num())
		{
			UE_LOG(LogTemp, Warning, TEXT("[meridian-archive] Incomplete or unfitted layer, retaining existing library"));
			return;
		}
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		Append(Report, TEXT("instances"), Extra);
		Append(Report, TEXT("lights"), Plan->GetArrayField(TEXT("lights")));
		UE_LOG(LogTemp, Display, TEXT("[meridian-archive] %d fitted modules, %d positions, 4 practical lights"),
			Count, Extra.Num());
		if (bReading) { SpaceMeridianReading::Apply(Directory, Report); }
	}
}
