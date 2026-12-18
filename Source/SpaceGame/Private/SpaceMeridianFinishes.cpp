#include "SpaceMeridianFinishes.h"

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"
#include "SpaceMeridianArchive.h"

namespace SpaceMeridianFinishes
{
	using namespace SpacePlaceLayer;

	static constexpr int32 ModuleCount = 19;

	static bool Check(const FDoc& Plan, const FDoc& Report, const FString& Name)
	{
		FString Schema,Site;
		if (!Plan || !Report || !Plan->TryGetStringField(TEXT("schema"),Schema) || Schema!=TEXT("meridian_finishes_v1")
			|| !Plan->TryGetStringField(TEXT("site"),Site) || Site!=Name) { return false; }
		for (const TCHAR* Key : {TEXT("blocks"), TEXT("block_part_ids"), TEXT("instances"), TEXT("lights")})
		{
			const FRows *From=nullptr, *To=nullptr;
			if (!Plan->TryGetArrayField(Key,From) || From->IsEmpty() || !Report->TryGetArrayField(Key,To)) { return false; }
		}
		const FRows& Modules = Plan->GetArrayField(TEXT("blocks"));
		const FRows& Names = Plan->GetArrayField(TEXT("block_part_ids"));
		if (Modules.Num()!=ModuleCount || Names.Num()!=ModuleCount) { return false; }
		TSet<FString> Seen;
		for (int32 I=0; I<ModuleCount; ++I)
		{
			FString Id,Path;
			if (!Names[I]->TryGetString(Id) || !Id.StartsWith(TEXT("mf01_")) || Seen.Contains(Id)
				|| !Modules[I]->TryGetString(Path)
				|| Path!=TEXT("/Game/Art/Modular/MeridianFinishes/SM_")+Id+TEXT(".SM_")+Id) { return false; }
			Seen.Add(Id);
		}
		for (const auto& Item : Plan->GetArrayField(TEXT("lights")))
		{
			if (!Mark(Item,true)) { return false; }
		}
		return true;
	}

	// Optional comparison of existing emitters. Keep a placement, its beam
	// and its output together. A partial or stale survey leaves the whole
	// original lighting layout intact, including any reordered fixture list.
	static bool TryCaseLights(const FString& Directory, const FDoc& Report)
	{
		FString Source,Schema,Site;
		FDoc Trial;
		const FRows* Pairs=nullptr;
		if (!FFileHelper::LoadFileToString(Source,*(Directory/TEXT("meridian_next_case_lights_v1.json")))
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Source),Trial) || !Trial
			|| !Trial->TryGetStringField(TEXT("schema"),Schema) || Schema!=TEXT("case_lights_v1")
			|| !Trial->TryGetStringField(TEXT("site"),Site) || Site!=TEXT("meridian_next_v2")
			|| !Trial->TryGetArrayField(TEXT("pairs"),Pairs) || Pairs->Num()!=17)
		{
			return false;
		}
		const FRows& Original=Report->GetArrayField(TEXT("lights"));
		FRows Candidate=Original;
		for (const auto& Entry : *Pairs)
		{
			const FRows* Pair=nullptr;
			if (!Entry || !Entry->TryGetArray(Pair) || Pair->Num()!=2 || !(*Pair)[0] || !(*Pair)[1] ||
				!Mark((*Pair)[0],true) || !Mark((*Pair)[1],true)) { return false; }
			const auto& Before=(*Pair)[0];
			const auto& After=(*Pair)[1];
			FString Kind,NextKind;
			const FRows* Panels=nullptr;
			if (!Before->AsObject()->TryGetStringField(TEXT("kind"),Kind)
				|| (Kind!=TEXT("street") && Kind!=TEXT("street_reading") && Kind!=TEXT("meridian_fixture"))
				|| !After->AsObject()->TryGetStringField(TEXT("kind"),NextKind) || NextKind!=Kind
				|| !After->AsObject()->TryGetArrayField(TEXT("panels"),Panels) || Panels->Num()!=1) { return false; }
			int32 Found=INDEX_NONE;
			for (int32 I=0; I<Original.Num(); ++I)
			{
				if (!Original[I] || *Original[I]!=*Before) { continue; }
				if (Found!=INDEX_NONE) { return false; }
				Found=I;
			}
			if (Found==INDEX_NONE || Candidate[Found]!=Original[Found]) { return false; }
			Candidate[Found]=After;
		}
		Report->SetArrayField(TEXT("lights"),MoveTemp(Candidate));
		return true;
	}

	void Apply(const FString& Name, const FString& Directory, const FDoc& Report)
	{
		if (Name!=TEXT("meridian_next_v2") || FParse::Param(FCommandLine::Get(),TEXT("NoMeridianFinishes"))) { return; }
		FString Text;
		FDoc Plan;
		FRows Blocks,Ids,Extra;
		if (!FFileHelper::LoadFileToString(Text,*(Directory/TEXT("meridian_next_finishes_v1.json")))
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Plan)
			|| !Check(Plan,Report,Name) || !Resolve(Report,Plan,ModuleCount,Blocks,Ids,Extra))
		{
			UE_LOG(LogTemp, Display, TEXT("[meridian-finishes] Incomplete finishes, keeping the host streets"));
			return;
		}
		const auto& Lamps=Plan->GetArrayField(TEXT("lights"));
		Report->SetArrayField(TEXT("blocks"),MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"),MoveTemp(Ids));
		Append(Report,TEXT("instances"),Extra);
		Append(Report,TEXT("lights"),Lamps);
		if (FParse::Param(FCommandLine::Get(),TEXT("CityCaseLights")))
		{
			const bool bInstalled=!FParse::Param(FCommandLine::Get(),TEXT("PriorStationLighting"))
				&& TryCaseLights(Directory,Report);
			UE_LOG(LogTemp,Display,TEXT("[case-lights] %s"),bInstalled ? TEXT("17 fitted") : TEXT("unchanged"));
		}
		SpaceMeridianArchive::Apply(Directory, Report);
		UE_LOG(LogTemp,Display,TEXT("[meridian-finishes] %d modules, %d fittings, %d lamps"),
			ModuleCount,Extra.Num(),Lamps.Num());
	}
}
