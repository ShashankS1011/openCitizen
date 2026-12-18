#include "SpaceTernHouse.h"

#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpacePlaceLayer.h"

namespace TernPlan
{
	using SpacePlaceLayer::FDoc;
	using SpacePlaceLayer::FRows;
	using SpacePlaceLayer::Numbers;

	static bool MatchingFile(const FDoc& Plan, const FString& Name)
	{
		// The tile and its room records are one overlay. Never put a new
		// shell on the street if only the old interior can be streamed.
		TArray<uint8> Bytes;
		FString Expected;
		const FString Path = FSpaceCityInteriorManifest::ResolveSidecarPath(Name);
		if (Path.IsEmpty() || !Plan->TryGetStringField(TEXT("interiors_sha1"), Expected) ||
			!FFileHelper::LoadFileToArray(Bytes, *Path)) { return false; }
		FSHAHash Digest;
		FSHA1::HashBuffer(Bytes.GetData(), Bytes.Num(), Digest.Hash);
		if (Digest.ToString().Equals(Expected, ESearchCase::IgnoreCase)) { return true; }
		UE_LOG(LogTemp, Display, TEXT("[tern] expected %s for %s, found %s"), *Expected, *Path, *Digest.ToString());
		return false;
	}

	static bool Vector(const FDoc& Row, const TCHAR* Key, FVector& Result)
	{
		const FRows* Values = nullptr;
		if (!Row->TryGetArrayField(Key, Values) || !Numbers(Values, 3)) { return false; }
		Result = FVector((*Values)[0]->AsNumber(), (*Values)[1]->AsNumber(), (*Values)[2]->AsNumber());
		return true;
	}

	static bool Arrays(const FDoc& Plan, const FDoc& Report, int32 Terrace)
	{
		FString Schema, Site;
		if (!Plan || !Plan->TryGetStringField(TEXT("schema"), Schema) || Schema != TEXT("tern_house_v1")
			|| !Plan->TryGetStringField(TEXT("site"), Site) || Site != TEXT("meridian_next_v2")
			|| Terrace < 0) { return false; }
		for (const TCHAR* Key : {TEXT("blocks"), TEXT("block_part_ids"), TEXT("instances"), TEXT("walk_paths"),
			TEXT("lights"), TEXT("npc_spots")})
		{
			const FRows *Values = nullptr, *Host = nullptr;
			if (!Plan->TryGetArrayField(Key, Values) || Values->IsEmpty() || !Report->TryGetArrayField(Key, Host)
				|| (FStringView(Key) == TEXT("npc_spots") && Host->Num() < Terrace+77)) { return false; }
		}
		return SpacePlaceLayer::CheckPeople(Plan, Report, TEXT("tern_"));
	}
}

bool FSpaceTernHouse::Validate(const FDoc& Plan)
{
	using namespace TernPlan;
	const FRows *Lamps = nullptr, *Houses = nullptr;
	if (!Plan->TryGetArrayField(TEXT("fixtures"), Lamps) || Lamps->IsEmpty() || Lamps->Num() > 64
		|| !Plan->TryGetArrayField(TEXT("hotels"), Houses) || Houses->Num() != 17) { return false; }
	for (const auto& Value : *Lamps)
	{
		const FDoc* Lamp = nullptr;
		FVector Colour, XYZ;
		double Lumens, Radius, Source;
		if (!Value->TryGetObject(Lamp) || !Vector(*Lamp,TEXT("point"),XYZ) || !Vector(*Lamp,TEXT("colour"),Colour)
			|| !(*Lamp)->TryGetNumberField(TEXT("lumens"),Lumens) || !(*Lamp)->TryGetNumberField(TEXT("radius_m"),Radius)
			|| !(*Lamp)->TryGetNumberField(TEXT("source_m"),Source) || Lumens <= 0. || Lumens > 12000.
			|| Radius < .5 || Radius > 7. || Source < .01 || Source > 1.) { return false; }
		Fixtures.Add({XYZ,FLinearColor(Colour.X,Colour.Y,Colour.Z),
			static_cast<float>(Lumens),static_cast<float>(Radius),static_cast<float>(Source)});
	}
	FSpaceCityInteriorManifest Layer;
	FString Problem;
	if (!Layer.LoadFromJsonObject(Plan, &Problem) || Layer.Buildings.Num() != Houses->Num())
	{
		UE_LOG(LogTemp, Display, TEXT("[tern] read %d of %d addresses, %s"), Layer.Buildings.Num(), Houses->Num(), *Problem);
		return false;
	}
	for (int32 I=0; I<Houses->Num(); ++I)
	{
		const FDoc* Spot = nullptr;
		const FRows* Origin = nullptr;
		FString Id;
		int32 Plot;
		const auto& Unit = Layer.Buildings[I];
		if (!(*Houses)[I]->TryGetObject(Spot) || !(*Spot)->TryGetNumberField(TEXT("plot"),Plot)
			|| !FSpaceGuestStay::ValidHost(Plot) || Branches.Contains(Plot) || !(*Spot)->TryGetStringField(TEXT("id"),Id)
			|| Id != FString::Printf(TEXT("mn_%05d"),Plot) || Unit.BuildingId != Id || !IsFitted(Unit)
			|| Unit.Rooms.Num() != 29 || Unit.InteriorDoors.Num() != 15 || Unit.Props.Num() != 17
			|| !(*Spot)->TryGetArrayField(TEXT("origin"),Origin) || !Numbers(Origin,4)) { return false; }
		const FVector Anchor((*Origin)[0]->AsNumber(),(*Origin)[1]->AsNumber(),(*Origin)[2]->AsNumber());
		const double Yaw = (*Origin)[3]->AsNumber();
		if (!Unit.LocalOriginM.Equals(Anchor,.002) || !FMath::IsNearlyEqual(Unit.YawDeg,Yaw,.002)) { return false; }
		Branches.Add(Plot, FBranch{Plot,Anchor,Yaw,Unit.District});
		for (int32 Room : {201,202,301,302})
		{
			const FString Label = FString::Printf(TEXT("tern_%d_room_%d"),Plot,Room);
			const double X = Room%2 ? -4.479 : 4.479;
			const FVector Threshold(X,1.36,(Room/100-1)*4.08);
			if (!Unit.InteriorDoors.ContainsByPredicate([&](const auto& D)
			{
				return D.DoorId == Label && D.LeafState == TEXT("locked") && !D.bIsOpenArch
					&& D.LocalPosM.Equals(Threshold,.01)
					&& D.WorldPosM.Equals(Branches[Plot].InSite(Threshold),.01);
			})) { return false; }
			Owners.Add(Label,FRoom{Plot,Room});
		}
	}
	Interiors = MoveTemp(Layer.Buildings);
	return true;
}

TSharedPtr<FSpaceTernHouse> FSpaceTernHouse::Apply(const FString& Name, const FString& Directory,
	const FDoc& Report, int32 ConcordCount)
{
	using namespace TernPlan;
	if (Name != TEXT("meridian_next_v2") || FParse::Param(FCommandLine::Get(),TEXT("LegacyTernHouse"))) { return nullptr; }
	FString Text;
	FDoc Plan;
	FRows Blocks, Ids, Extra;
	auto Houses = MakeShared<FSpaceTernHouse>();
	auto Decline = [](const TCHAR* Issue) -> TSharedPtr<FSpaceTernHouse>
	{
		UE_LOG(LogTemp, Display, TEXT("[tern] could not match %s, leaving the prior guest lobbies"), Issue);
		return nullptr;
	};
	if (!FFileHelper::LoadFileToString(Text,*(Directory/TEXT("meridian_next_tern_house_v1.json")))
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Plan))
	{
		return Decline(TEXT("meridian_next_tern_house_v1.json"));
	}
	if (!Arrays(Plan,Report,ConcordCount)) { return Decline(TEXT("street and staff records")); }
	if (!MatchingFile(Plan,Name)) { return Decline(TEXT("base interior manifest")); }
	if (!SpacePlaceLayer::Resolve(Report,Plan,62,Blocks,Ids,Extra)) { return Decline(TEXT("mesh packages")); }
	if (!Houses->Validate(Plan)) { return Decline(TEXT("rooms and locks")); }

	FRows Instances = Report->GetArrayField(TEXT("instances"));
	TSet<int32> Inserted, Remapped;
	auto Fit = [&](const FDoc& Record, const TCHAR* OldId, const TCHAR* NewId)
	{
		int32 Host, Entry, Old, Current;
		const FRows *Original = nullptr, *Fitted = nullptr, *Anchor = nullptr;
		if (!Record->TryGetNumberField(TEXT("host"),Host) || !Instances.IsValidIndex(Host) || Remapped.Contains(Host)
			|| !Instances[Host]->TryGetArray(Original) || !Numbers(Original,6)
			|| !(*Original)[0]->TryGetNumber(Old) || !Ids.IsValidIndex(Old) || Ids[Old]->AsString() != OldId
			|| !Record->TryGetNumberField(TEXT("entry"),Entry) || !Extra.IsValidIndex(Entry) || Inserted.Contains(Entry)
			|| !Extra[Entry]->TryGetArray(Fitted) || !Numbers(Fitted,6)
			|| !(*Fitted)[0]->TryGetNumber(Current) || !Ids.IsValidIndex(Current) || Ids[Current]->AsString() != NewId
			|| !Record->TryGetArrayField(TEXT("origin"),Anchor) || !Numbers(Anchor,4)) { return false; }
		for (int32 K=0; K<4; ++K)
		{
			if (FMath::Abs((*Original)[K+2]->AsNumber()-(*Anchor)[K]->AsNumber())>.001
				|| FMath::Abs((*Fitted)[K+2]->AsNumber()-(*Anchor)[K]->AsNumber())>.001) { return false; }
		}
		Inserted.Add(Entry);
		Remapped.Add(Host);
		Instances[Host] = Extra[Entry];
		return true;
	};
	const FDoc *Tile = nullptr, *StaffEdit = nullptr;
	if (!Plan->TryGetObjectField(TEXT("tile"), Tile)
		|| !Fit(*Tile,TEXT("meridian_next_chunk_17"),TEXT("th01_pier"))) { return Decline(TEXT("W06 pier")); }
	for (const auto& Hotel : Plan->GetArrayField(TEXT("hotels")))
	{
		if (!Fit(Hotel->AsObject(), TEXT("cdi2_interior_luxury_hotel_lobby_20m"), TEXT("th01_house")))
		{
			return Decline(*Hotel->AsObject()->GetStringField(TEXT("id")));
		}
	}
	for (int32 I=0; I<Extra.Num(); ++I)
	{
		if (!Inserted.Contains(I)) { Instances.Add(Extra[I]); }
	}
	FRows Staff = Report->GetArrayField(TEXT("npc_spots"));
	const FDoc *Original = nullptr, *Update = nullptr;
	int32 Clerk;
	FVector Old, Expected, New;
	if (!Plan->TryGetObjectField(TEXT("clerk"),StaffEdit) || !(*StaffEdit)->TryGetNumberField(TEXT("index"),Clerk)
		|| Clerk != 76 || !Staff[Clerk]->TryGetObject(Original)
		|| !(*StaffEdit)->TryGetObjectField(TEXT("previous"),Update) || !Vector(*Original,TEXT("point"),Old)
		|| !Vector(*Update,TEXT("point"),Expected) || !Expected.Equals(Old,.01)
		|| !(*StaffEdit)->TryGetObjectField(TEXT("fitted"),Update) || !Vector(*Update,TEXT("point"),New)
		|| !New.Equals(Houses->Branches[50646].InSite({0.,.111,0.}),.01)) { return Decline(TEXT("Crown Quay desk")); }
	Staff[Clerk] = MakeShared<FJsonValueObject>(*Update);
	Staff.Insert(Plan->GetArrayField(TEXT("npc_spots")), Staff.Num()-ConcordCount);

	// No changes to the live report until every address has matched.
	Report->SetArrayField(TEXT("blocks"),MoveTemp(Blocks));
	Report->SetArrayField(TEXT("block_part_ids"),MoveTemp(Ids));
	Report->SetArrayField(TEXT("instances"),MoveTemp(Instances));
	Report->SetArrayField(TEXT("npc_spots"),MoveTemp(Staff));
	SpacePlaceLayer::Append(Report,TEXT("walk_paths"),Plan->GetArrayField(TEXT("walk_paths")));
	SpacePlaceLayer::Append(Report,TEXT("lights"),Plan->GetArrayField(TEXT("lights")));
	SpacePlaceLayer::MergeMarkers(Report,Plan);
	Houses->AddedResidents = Plan->GetArrayField(TEXT("npc_spots")).Num();
	UE_LOG(LogTemp,Display,TEXT("[tern] %d hotels, %d guest doors, %d residents, %d links"),
		Houses->Branches.Num(), Houses->Owners.Num(), Houses->AddedResidents, Plan->GetArrayField(TEXT("walk_paths")).Num());
	return Houses;
}

void FSpaceTernHouse::Furnish(FSpaceCityInteriorManifest& City)
{
	// Only replace the local fit-out. The address, exterior door, district
	// and streaming indices belong to the original street and stay in place.
	int32 Count = 0;
	for (auto& Unit : City.Buildings)
	{
		if (Unit.ShellPartId != TEXT("cdi2_interior_luxury_hotel_lobby_20m")) { continue; }
		const auto* Fitted = Interiors.FindByPredicate([&](const auto& Row) { return Row.BuildingId == Unit.BuildingId; });
		if (!Fitted) { continue; }
		City.TotalInteriorDoors += Fitted->InteriorDoors.Num()-Unit.InteriorDoors.Num();
		City.TotalFurnitureProps += Fitted->Props.Num()-Unit.Props.Num();
		City.TotalInteriorWalls -= Unit.InteriorWalls.Num();
		City.TotalArchDetails -= Unit.ArchDetails.Num();
		Unit.ShellPartId = Fitted->ShellPartId;
		Unit.FloorCount = Fitted->FloorCount;
		Unit.FootprintM = Fitted->FootprintM;
		Unit.Rooms = Fitted->Rooms;
		Unit.InteriorWalls.Reset();
		Unit.ArchDetails.Reset();
		Unit.InteriorDoors = Fitted->InteriorDoors;
		Unit.Props = Fitted->Props;
		++Count;
	}
	UE_LOG(LogTemp,Display,TEXT("[tern] fitted %d walk-ins, %d suites"), Count, Count*4);
}

