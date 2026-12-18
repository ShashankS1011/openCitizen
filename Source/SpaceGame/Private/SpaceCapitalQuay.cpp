#include "SpaceCapitalQuay.h"

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"

namespace SpaceCapitalQuay
{
	using SpacePlaceLayer::FDoc;
	using SpacePlaceLayer::FRows;
	using SpacePlaceLayer::Numbers;

	static bool Vector(const FDoc& Doc, const TCHAR* Key, int32 Count = 3)
	{
		const FRows* Value = nullptr;
		return Doc->TryGetArrayField(Key, Value) && Numbers(Value, Count);
	}

	static bool SamePosition(const FDoc& A, const TCHAR* KeyA, const FDoc& B, const TCHAR* KeyB, double Tolerance)
	{
		if (!Vector(A, KeyA) || !Vector(B, KeyB)) { return false; }
		const auto& Left = A->GetArrayField(KeyA);
		const auto& Right = B->GetArrayField(KeyB);
		for (int32 I = 0; I < 3; ++I)
		{
			if (FMath::Abs(Left[I]->AsNumber()-Right[I]->AsNumber()) > Tolerance) { return false; }
		}
		return true;
	}

	// The descent from the original pad crosses the foot of the new
	// staircase. Splice both directions of that same walk onto the boardwalk
	// junction while preserving its station, endpoints and population stride.
	static bool PrepareCorner(const FDoc& Report, const FDoc& Plan, FDoc& Walk, FRows& Points)
	{
		const FDoc* Change = nullptr;
		const FRows *Turn = nullptr, *Replacement = nullptr;
		FString WalkName;
		if (!Plan->TryGetObjectField(TEXT("detour"), Change) || !(*Change)->TryGetStringField(TEXT("walk"), WalkName)
			|| WalkName != TEXT("ferry_4") || !(*Change)->TryGetArrayField(TEXT("turn"), Turn) || Turn->Num()!=3
			|| !(*Change)->TryGetArrayField(TEXT("replacement"), Replacement) || !Numbers(Replacement, 3))
		{
			return false;
		}
		for (const auto& Existing : Report->GetArrayField(TEXT("walk_paths")))
		{
			const FDoc* Path = nullptr;
			FString Title;
			if (!Existing->TryGetObject(Path) || !(*Path)->TryGetStringField(TEXT("name"), Title) || Title != WalkName) { continue; }
			const FRows* Steps = nullptr;
			bool bLoop = false;
			if (Walk || !(*Path)->TryGetBoolField(TEXT("closed"), bLoop) || !bLoop
				|| !(*Path)->TryGetArrayField(TEXT("points"), Steps) || Steps->Num() < 35)
			{
				return false;
			}
			Points = *Steps;
			for (int32 I = 0; I < 3; ++I)
			{
				const FRows *A = nullptr, *B = nullptr, *Expected = nullptr;
				if (!Points[28+I]->TryGetArray(A) || !Numbers(A,3) || !Points[34-I]->TryGetArray(B) || !Numbers(B,3)
					|| !(*Turn)[I]->TryGetArray(Expected) || !Numbers(Expected,3))
				{
					return false;
				}
				for (int32 J = 0; J < 3; ++J)
				{
					const double Coordinate = (*Expected)[J]->AsNumber();
					if (FMath::Abs((*A)[J]->AsNumber()-Coordinate)>.001 || FMath::Abs((*B)[J]->AsNumber()-Coordinate)>.001)
					{
						return false;
					}
				}
			}
			Walk = *Path;
			Points[29] = Points[33] = MakeShared<FJsonValueArray>(*Replacement);
		}
		return Walk.IsValid();
	}

	static bool Matches(const FDoc& Report, const FDoc& Plan, int32 ConcordCount)
	{
		FString Schema, Version, Host;
		int32 Seed = 0, BaseSeed = 0, OriginalStaff = 0;
		if (!Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("capital_quay_v1")
			|| !Plan->TryGetStringField(TEXT("base_version"), Version) || !Report->TryGetStringField(TEXT("version"), Host)
			|| Host != Version || !Plan->TryGetNumberField(TEXT("base_seed"), BaseSeed)
			|| !Report->TryGetNumberField(TEXT("seed"), Seed) || Seed != BaseSeed
			|| !Report->TryGetNumberField(TEXT("seeded_staff_count"), OriginalStaff)
			|| OriginalStaff != 141 || Report->HasField(TEXT("elevators")))
		{
			return false;
		}
		for (const TCHAR* Key : {TEXT("blocks"), TEXT("block_part_ids"), TEXT("pads"), TEXT("instances"),
			TEXT("npc_spots"), TEXT("walk_paths"), TEXT("lights")})
		{
			const FRows *Existing = nullptr, *Added = nullptr;
			if (!Report->TryGetArrayField(Key, Existing) || Existing->IsEmpty()
				|| !Plan->TryGetArrayField(Key, Added) || Added->IsEmpty())
			{
				return false;
			}
		}
		const FRows& Pads = Report->GetArrayField(TEXT("pads"));
		const FDoc *Pier = nullptr, *Lines = nullptr;
		const FRows *Boats = nullptr, *Transfers = nullptr;
		if (Report->GetArrayField(TEXT("npc_spots")).Num() != 149 + ConcordCount
			|| Pads.Num() != 12 || !Pads[3]->TryGetObject(Pier)
			|| !SamePosition(*Pier, TEXT("centre"), Plan, TEXT("pier"), .001)
			|| !Report->TryGetObjectField(TEXT("high_line"), Lines)
			|| !(*Lines)->TryGetArrayField(TEXT("ferry_transfers"), Boats)
			|| !(*Lines)->TryGetArrayField(TEXT("transfers"), Transfers))
		{
			return false;
		}
		int32 MatchesFound = 0;
		for (const auto& Boat : *Boats)
		{
			const FDoc* Link = nullptr;
			int32 Dock = 0;
			if (Boat->TryGetObject(Link) && (*Link)->TryGetNumberField(TEXT("to"), Dock) && Dock == 4)
			{
				if (!SamePosition(*Link, TEXT("arrival"), Plan, TEXT("arrival"), .017)) { return false; }
				++MatchesFound;
			}
		}
		return MatchesFound >= 2 && SpacePlaceLayer::CheckPeople(Plan, Report, TEXT("quay_"));
	}

	static bool CheckServices(const FDoc& Plan)
	{
		const FRows *Lifts = nullptr, *Floors = nullptr, *Panels = nullptr, *Transfers = nullptr;
		const FDoc* Car = nullptr;
		FString Path;
		if (!Plan->TryGetArrayField(TEXT("elevators"), Lifts) || Lifts->Num() != 1 || !(*Lifts)[0]->TryGetObject(Car)
			|| !Vector(*Car, TEXT("cab_pos")) || !Vector(*Car, TEXT("cab_size_m"))
			|| !(*Car)->TryGetStringField(TEXT("cab_ue_static_mesh"), Path)
			|| Path != TEXT("/Game/Art/Modular/CapitalQuay/SM_cq01_cab.SM_cq01_cab")
			|| !(*Car)->TryGetArrayField(TEXT("stops"), Floors) || Floors->Num() != 3
			|| !(*Car)->TryGetArrayField(TEXT("call_panels"), Panels) || Panels->Num() != Floors->Num()
			|| !Plan->TryGetArrayField(TEXT("transfers"), Transfers) || Transfers->Num() != 10
			|| Plan->GetArrayField(TEXT("pads")).Num() != 5)
		{
			return false;
		}
		for (int32 I = 0; I < Floors->Num(); ++I)
		{
			const FDoc *Floor = nullptr, *Panel = nullptr;
			double Z = 0.;
			if (!(*Floors)[I]->TryGetObject(Floor) || !(*Panels)[I]->TryGetObject(Panel)
				|| !Vector(*Floor, TEXT("portal_pos")) || !Vector(*Floor, TEXT("door_facing")) || !Vector(*Panel, TEXT("pos"))
				|| !(*Floor)->TryGetNumberField(TEXT("z_m"), Z) || FMath::Abs(Z-(2.832+I*7.92))>.001)
			{
				return false;
			}
		}
		for (const auto& Item : *Transfers)
		{
			const FDoc* Link = nullptr;
			if (!Item->TryGetObject(Link) || !(*Link)->HasTypedField<EJson::String>(TEXT("label"))
				|| !Vector(*Link, TEXT("arrival")) || !Vector(*Link, TEXT("reader")) || !Vector(*Link, TEXT("heading")))
			{
				return false;
			}
		}
		for (const auto& Item : Plan->GetArrayField(TEXT("pads")))
		{
			const FDoc* Pad = nullptr;
			if (!Item->TryGetObject(Pad) || !(*Pad)->HasTypedField<EJson::String>(TEXT("name"))
				|| !Vector(*Pad, TEXT("centre")) || !Vector(*Pad, TEXT("nose")) || !Vector(*Pad, TEXT("size_m"), 2)
				|| !Vector(*Pad, TEXT("terminal_centre")) || !(*Pad)->HasTypedField<EJson::Number>(TEXT("clear_height_m")))
			{
				return false;
			}
		}
		return true;
	}

	void Apply(const FString& Name, const FString& Folder, const FDoc& Report, int32 ConcordCount)
	{
		if (Name != TEXT("meridian_next_v2") || FParse::Param(FCommandLine::Get(), TEXT("LegacyCapitalQuay"))) { return; }
		FString Text;
		FDoc Plan, Ferry;
		FRows Blocks, Ids, Rows, Updated;
		const FString Source = FPaths::Combine(Folder, TEXT("meridian_next_capital_quay_v1.json"));
		if (!FFileHelper::LoadFileToString(Text, *Source)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Plan) || !Plan
			|| !Matches(Report, Plan, ConcordCount) || !CheckServices(Plan)
			|| !PrepareCorner(Report, Plan, Ferry, Updated) || !SpacePlaceLayer::Resolve(Report, Plan, 35, Blocks, Ids, Rows))
		{
			UE_LOG(LogTemp, Display, TEXT("[capital-quay] optional layer unavailable, retaining Spice Pier"));
			return;
		}
		Ferry->SetArrayField(TEXT("points"), MoveTemp(Updated));
		Report->SetArrayField(TEXT("blocks"), MoveTemp(Blocks));
		Report->SetArrayField(TEXT("block_part_ids"), MoveTemp(Ids));
		SpacePlaceLayer::Append(Report, TEXT("instances"), Rows);
		for (const TCHAR* Key : {TEXT("pads"), TEXT("walk_paths"), TEXT("lights")})
		{
			SpacePlaceLayer::Append(Report, Key, Plan->GetArrayField(Key));
		}
		SpacePlaceLayer::Append(Report->GetObjectField(TEXT("high_line")), TEXT("transfers"), Plan->GetArrayField(TEXT("transfers")));
		Report->SetArrayField(TEXT("elevators"), Plan->GetArrayField(TEXT("elevators")));
		SpacePlaceLayer::MergeMarkers(Report, Plan);

		// FIndices reserves the original, trailing Atlas Walk roster even
		// when players load the expansions independently. Keep those posts last.
		const FRows& Added = Plan->GetArrayField(TEXT("npc_spots"));
		FRows Staff = Report->GetArrayField(TEXT("npc_spots"));
		Staff.Insert(Added, Staff.Num() - ConcordCount);
		Report->SetArrayField(TEXT("npc_spots"), MoveTemp(Staff));
		UE_LOG(LogTemp, Display, TEXT("[capital-quay] Capital Quay open, 5 berths, 10 transfers, %d residents, %d instances"),
			Added.Num(), Rows.Num());
	}
}
