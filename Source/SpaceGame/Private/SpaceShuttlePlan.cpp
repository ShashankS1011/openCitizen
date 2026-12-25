#include "SpaceShuttlePlan.h"

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"
#include "SpaceMeridianChoice.h"
#include "SpacePlaceSum.h"

namespace SpaceShuttlePlan
{
	using SpacePlaceLayer::FDoc;
	using SpacePlaceLayer::FRows;
	using SpacePlaceLayer::Numbers;

	static bool Read(const FString& Folder, int32 Port, FDoc& Doc)
	{
		const FString Place = Port ? TEXT("meridian_next_capital_quay_v1") : TEXT("orbit_highport");
		const TCHAR* File = Port ? TEXT("meridian_next_starling_post_v1.json") : TEXT("highport_starling_post_v1.json");
		FString Text, Version, Host, Expected;
		int32 Side = INDEX_NONE;
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToString(Text, *FPaths::Combine(Folder,File))
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Doc) || !Doc
			|| !Doc->TryGetStringField(TEXT("schema"),Version) || Version!=TEXT("starling_post_v1")
			|| !Doc->TryGetNumberField(TEXT("port"),Side) || Side!=Port
			|| !Doc->TryGetStringField(TEXT("host"),Host) || Place!=Host
			|| !Doc->TryGetStringField(TEXT("host_sha1"),Expected) || Expected.Len()!=40
			|| !FFileHelper::LoadFileToArray(Bytes,*FPaths::Combine(Folder,Place+TEXT(".json"))))
		{
			return false;
		}
		if (!SpacePlaceSum::Same(TEXT("the Starling Post"),Place+TEXT(".json"),Bytes,Expected)) { return false; }
		for (const TCHAR* Key : {TEXT("blocks"),TEXT("block_part_ids"),TEXT("instances"),TEXT("npc_spots"),
			TEXT("walk_paths"),TEXT("lights"),TEXT("required")})
		{
			const FRows* Rows = nullptr;
			if (!Doc->TryGetArrayField(Key,Rows) || Rows->IsEmpty()) { return false; }
		}
		return Doc->GetArrayField(TEXT("required")).Num()==26
			&& Doc->GetArrayField(TEXT("npc_spots")).Num()==5
			&& Doc->GetArrayField(TEXT("instances")).Num()==15;
	}

	// A station without a cooked hull collider can appear complete yet
	// leave a hole at the new exit. Keep the original facade in that case.
	static bool CollisionPresent()
	{
		for (const TCHAR* Module : {TEXT("transfer"),TEXT("lantern"),TEXT("orbit"),TEXT("quay"),
			TEXT("skylark"),TEXT("gate"),TEXT("office"),TEXT("deck"),TEXT("press"),TEXT("loft"),
			TEXT("planet"),TEXT("mural")})
		{
			const FString Path=FString::Printf(TEXT("/Game/Art/Modular/StarlingPost/SM_sp01_%s_c"),Module);
			if (!FPackageName::DoesPackageExist(Path))
			{
				UE_LOG(LogTemp,Display,TEXT("[starling] missing %s"),*Path);
				return false;
			}
		}
		return true;
	}

	static bool SwapBay(const FDoc& Plan, const FDoc& Report, const TCHAR* Old, const TCHAR* New, FRows& Blocks, FRows& Ids)
	{
		const FDoc *Bay=nullptr,*Piece=nullptr;
		FString Source,Target,Kind;
		const FRows* Where=nullptr;
		if (!Plan->TryGetObjectField(TEXT("bay"),Bay) || !(*Bay)->TryGetObjectField(Old,Piece)
			|| !(*Piece)->TryGetStringField(TEXT("source"),Source) || !(*Piece)->TryGetStringField(TEXT("target"),Target)
			|| !(*Piece)->TryGetStringField(TEXT("kind"),Kind) || Kind!=New
			|| Target!=FString::Printf(TEXT("/Game/Art/Modular/StarlingPost/SM_%s.SM_%s"),New,New)
			|| !FPackageName::DoesPackageExist(FPackageName::ObjectPathToPackageName(Target))
			|| !(*Piece)->TryGetArrayField(TEXT("instance"),Where) || !Numbers(Where,4))
		{
			return false;
		}
		// A bay replacement is safe only for the one host instance for
		// which the new opening and counter sightlines were measured.
		int32 Slot=INDEX_NONE;
		for (int I=0; I<Ids.Num(); ++I)
		{
			if (Ids[I]->AsString()==Old && Blocks[I]->AsString()==Source)
			{
				if (Slot!=INDEX_NONE) { return false; }
				Slot=I;
			}
		}
		if (Slot==INDEX_NONE) { return false; }
		int32 Count=0;
		for (const auto& Instance : Report->GetArrayField(TEXT("instances")))
		{
			const FRows* Row=nullptr;
			int32 Index=INDEX_NONE;
			if (!Instance->TryGetArray(Row) || Row->Num()<6 || !(*Row)[0]->TryGetNumber(Index)) { return false; }
			if (Index!=Slot) { continue; }
			if (Row->Num()!=6 && (Row->Num()!=9 || FMath::Abs((*Row)[6]->AsNumber())>.001
				|| FMath::Abs((*Row)[7]->AsNumber())>.001 || FMath::Abs((*Row)[8]->AsNumber()-1.)>.001)) { return false; }
			for (int I=0; I<4; ++I)
			{
				if (FMath::Abs((*Row)[I+2]->AsNumber()-(*Where)[I]->AsNumber())>.001) { return false; }
			}
			++Count;
		}
		if (Count!=1) { return false; }
		Blocks[Slot]=MakeShared<FJsonValueString>(Target);
		Ids[Slot]=MakeShared<FJsonValueString>(Kind);
		return true;
	}

	int32 Apply(const FString& Name,const FString& Folder,const FDoc& Report,int32 Terrace)
	{
		const int32 Port=Name==TEXT("orbit_highport") ? 0 : Name==TEXT("meridian_next_v2") ? 1 : INDEX_NONE;
		const TCHAR* Cmd=FCommandLine::Get();
		if (Port<0 || !SpaceMeridianChoice::Next() || !FParse::Param(Cmd,TEXT("StarlingPost"))
			|| FParse::Param(Cmd,TEXT("LegacyCapitalQuay")) || FParse::Param(Cmd,TEXT("LegacyOrbitalDecks")))
		{
			return 0;
		}
		FDoc Plan,Other;
		FRows Blocks,Ids,Rows;
		const FRows *People=nullptr;
		const FString From=Port ? TEXT("cq01_pavilion") : TEXT("od01_transfer");
		const FString To=Port ? TEXT("sp01_lantern") : TEXT("sp01_transfer");
		if (!Read(Folder,Port,Plan) || !Read(Folder,1-Port,Other) || !CollisionPresent()
			|| !Report->TryGetArrayField(TEXT("npc_spots"),People) || Terrace<0 || Terrace>People->Num()
			|| !SpacePlaceLayer::CheckPeople(Plan,Report,TEXT("starling_"))
			|| !SpacePlaceLayer::Resolve(Report,Plan,26,Blocks,Ids,Rows)
			|| !SwapBay(Plan,Report,*From,*To,Blocks,Ids)
			|| !SwapBay(Plan,Report,*(From+TEXT("_glass")),*(To+TEXT("_glass")),Blocks,Ids))
		{
			UE_LOG(LogTemp, Error, TEXT("[places] REFUSED the Starling Post at %s: host or kit mismatch at one of its two ports. The original transfer stays."),*Name);
			return 0;
		}
		FRows Staff=*People;
		const FRows& Added=Plan->GetArrayField(TEXT("npc_spots"));
		Staff.Insert(Added,Staff.Num()-Terrace);
		Report->SetArrayField(TEXT("npc_spots"),MoveTemp(Staff));
		Report->SetArrayField(TEXT("blocks"),MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"),MoveTemp(Ids));
		SpacePlaceLayer::Append(Report,TEXT("instances"),Rows);
		for (const TCHAR* Key : {TEXT("walk_paths"),TEXT("lights")})
		{
			SpacePlaceLayer::Append(Report,Key,Plan->GetArrayField(Key));
		}
		SpacePlaceLayer::MergeMarkers(Report,Plan);
		UE_LOG(LogTemp,Display,TEXT("[starling] %s public hall, %d staff, %d instances, %d links"),
			*Name,Added.Num(),Rows.Num(),Plan->GetArrayField(TEXT("walk_paths")).Num());
		return Added.Num();
	}
}

