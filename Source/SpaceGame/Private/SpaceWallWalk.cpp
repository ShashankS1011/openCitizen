#include "SpaceWallWalk.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace SpaceWallWalk
{
	static bool ReadNumber(const TSharedPtr<FJsonValue>& Field, double& Out)
	{
		return Field && Field->TryGetNumber(Out) && FMath::IsFinite(Out);
	}

	static bool MatchSource(const TSharedPtr<FJsonObject>& Item, const FString& Expected, const FRows& Parts,
		const FRows& Instances, int32& Index, const FRows*& Original)
	{
		const FRows* Base = nullptr;
		int32 Part = INDEX_NONE;
		if (!Item || !Item->TryGetNumberField(TEXT("instance"), Index) || !Instances.IsValidIndex(Index)
			|| !Instances[Index]->TryGetArray(Original) || (Original->Num() != 6 && Original->Num() != 9)
			|| !Item->TryGetArrayField(TEXT("base"), Base) || Original->Num() != Base->Num()
			|| !(*Original)[0]->TryGetNumber(Part) || !Parts.IsValidIndex(Part)
			|| Parts[Part]->AsString() != Expected)
		{
			return false;
		}
		for (int32 K = 0; K < Original->Num(); ++K)
		{
			double A = 0., B = 0.;
			if (!ReadNumber((*Original)[K], A) || !ReadNumber((*Base)[K], B) || FMath::Abs(A-B) > .002)
			{
				return false;
			}
		}
		return true;
	}

	bool Apply(const FString& SidecarFolder, const int32 Seed, FRows& Parts, FRows& Blocks, FRows& Instances, FRows& Towers)
	{
		if (FParse::Param(FCommandLine::Get(), TEXT("LegacyWallWalk"))) { return false; }
		const FString File = SidecarFolder / TEXT("mos_karran_medina_wall_walk_v1.json");
		TSharedPtr<FJsonObject> Overlay;
		FString Json, Schema;
		const FRows *Houses = nullptr, *Stalls = nullptr;
		int32 Base = 0, Count = 0;
		if (!FFileHelper::LoadFileToString(Json, *File)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Overlay) || !Overlay
			|| !Overlay->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("mos_karran_medina_wall_walk_v1")
			|| !Overlay->TryGetNumberField(TEXT("base_seed"), Base) || Base != Seed
			|| !Overlay->TryGetNumberField(TEXT("expected_instances"), Count) || Instances.Num() != Count
			|| !Overlay->TryGetArrayField(TEXT("houses"), Houses) || Houses->Num() != 25
			|| !Overlay->TryGetArrayField(TEXT("street_edits"), Stalls) || Stalls->Num() > 64)
		{
			return false;
		}
		TMap<FString,int32> Names;
		FRows AddedParts, AddedBlocks, Fitted;
		TMap<int32,TSharedPtr<FJsonValue>> Edits;
		TSet<FString> Addresses;
		for (const TCHAR* Part : {TEXT("ww01_spice"), TEXT("ww01_lodge"), TEXT("ww01_coppers"),
			TEXT("ww01_survey"), TEXT("ww01_weavers"), TEXT("ww01_dining")})
		{
			const FString Package = FString(TEXT("/Game/Art/Modular/WallWalk/SM_")) + Part;
			if (!FPackageName::DoesPackageExist(Package) || !FPackageName::DoesPackageExist(Package + TEXT("_c")))
			{
				return false;
			}
			Names.Add(Part, Parts.Num() + AddedParts.Num());
			AddedParts.Add(MakeShared<FJsonValueString>(Part));
			AddedBlocks.Add(MakeShared<FJsonValueString>(Package));
		}

		for (const auto& Item : *Houses)
		{
			const TSharedPtr<FJsonObject> Plan = Item->AsObject();
			const TSharedPtr<FJsonObject>* Home = nullptr;
			const FRows *Old = nullptr, *Foot = nullptr, *Cabs = nullptr, *Stops = nullptr;
			const TSharedPtr<FJsonObject>* Lift = nullptr;
			int32 Index = INDEX_NONE;
			FString Address, Part, Shaft;
			double Yaw = 0.;
			if (!MatchSource(Plan, TEXT("kwg_wall_attached_dome_house_16m"), Parts, Instances, Index, Old)
				|| Edits.Contains(Index) || Old->Num() != 6
				|| !Plan->TryGetObjectField(TEXT("unit"), Home)
				|| !(*Home)->TryGetStringField(TEXT("unit_id"), Address) || !Address.StartsWith(TEXT("bldg_"))
				|| Addresses.Contains(Address)
				|| !(*Home)->TryGetStringField(TEXT("parent_part_id"), Part) || !Names.Contains(Part)
				|| !(*Home)->TryGetArrayField(TEXT("origin"), Foot) || Foot->Num() != 3
				|| !(*Home)->TryGetNumberField(TEXT("yaw_deg"), Yaw)
				|| !FMath::IsFinite(Yaw) || FMath::Abs(Yaw - (*Old)[5]->AsNumber()) > .002
				|| !(*Home)->TryGetArrayField(TEXT("elevators"), Cabs) || Cabs->Num() != 1
				|| !(*Cabs)[0]->TryGetObject(Lift) || !(*Lift)->TryGetStringField(TEXT("shaft_id"), Shaft)
				|| Shaft != Address + TEXT("_elev_0")
				|| !(*Lift)->TryGetArrayField(TEXT("stops_z_m"), Stops) || Stops->Num() != 3)
			{
				return false;
			}
			FRows Row = *Old;
			for (int32 K = 0; K < 3; ++K)
			{
				double V = 0., H = 0.;
				if (!ReadNumber((*Foot)[K], V) || !ReadNumber((*Stops)[K], H)) { return false; }
				const double Delta = V - (*Old)[K+2]->AsNumber();
				if ((K < 2 && FMath::Abs(Delta) > .002) || (K == 2 && (Delta < .08 || Delta > .94))) { return false; }
				constexpr double Rise[] = {0., 3.98, 7.59};
				if (FMath::Abs(H-(*Foot)[2]->AsNumber()-Rise[K]) > .003) { return false; }
				Row[K+2] = (*Foot)[K];
			}
			Row[0] = MakeShared<FJsonValueNumber>(Names.FindChecked(Part));
			Edits.Add(Index, MakeShared<FJsonValueArray>(MoveTemp(Row)));
			Addresses.Add(Address);
			Fitted.Add(MakeShared<FJsonValueObject>(*Home));
		}

		for (const auto& Item : *Stalls)
		{
			const TSharedPtr<FJsonObject> Plan = Item->AsObject();
			const FRows *Old = nullptr, *After = nullptr;
			FString Part;
			int32 Index = INDEX_NONE;
			if (!Plan || !Plan->TryGetStringField(TEXT("part"), Part)
				|| !MatchSource(Plan, Part, Parts, Instances, Index, Old) || Edits.Contains(Index)
				|| !Plan->TryGetArrayField(TEXT("after"), After) || After->Num() != Old->Num())
			{
				return false;
			}
			for (int32 K = 0; K < After->Num(); ++K)
			{
				double V = 0.;
				if (!ReadNumber((*After)[K], V)) { return false; }
				const double Limit = K == 5 ? 360. : K >= 2 && K <= 4 ? 17. : .00001;
				if (FMath::Abs(V - (*Old)[K]->AsNumber()) > Limit) { return false; }
			}
			Edits.Add(Index, Plan->TryGetField(TEXT("after")));
		}

		// Commit all replacements together. No footprint or approach changes
		// if the optional kit or one surveyed house is missing.
		for (auto& Entry : Edits) { Instances[Entry.Key] = MoveTemp(Entry.Value); }
		Parts.Append(MoveTemp(AddedParts));
		Blocks.Append(MoveTemp(AddedBlocks));
		Towers.Append(MoveTemp(Fitted));
		UE_LOG(LogTemp, Display, TEXT("[site] Wall Walk loaded %d houses, %d resited fittings"), Houses->Num(), Stalls->Num());
		return true;
	}
}
